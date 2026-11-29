#!/usr/bin/env python3
"""Independent final Manas navigation and HTTP cache audit; loopback only."""
import datetime
import hashlib
import json
import pathlib
import sqlite3
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB = sqlite3.connect((ROOT / 'work/corpus-postgres/expanded/union.sqlite').as_uri() + '?mode=ro', uri=True)
DB.row_factory = sqlite3.Row
PUBLIC = json.loads((ROOT / 'corpus/catalogs/releases/expanded-public.json').read_text())
RESEARCH = json.loads((ROOT / 'work/v3/expanded-research-release.json').read_text())
CHECKS = 0
REQUESTS = 0


def check(value, message):
    global CHECKS
    CHECKS += 1
    if not value:
        raise AssertionError(message)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def query(path, **values):
    return path + '?' + urllib.parse.urlencode(values)


def request(base, path, headers=None):
    global REQUESTS
    check(base in ['http://127.0.0.1:4317', 'http://127.0.0.1:4318'], 'Loopback restriction')
    check(path.startswith('/api/v3') and not urllib.parse.urlsplit(path).netloc, 'Relative API link restriction')
    REQUESTS += 1
    try:
        response = urllib.request.urlopen(urllib.request.Request(base + path, headers=headers or {}), timeout=30)
    except urllib.error.HTTPError as error:
        check(error.code == 304, 'Unexpected HTTP problem: ' + str(error.code))
        response = error
    with response:
        return response.status, response.headers, response.read()


def envelope(base, path):
    status, headers, body = request(base, path)
    check(status == 200 and len(body) <= 1048576, 'Navigation response bound/status')
    value = json.loads(body)
    manifest = RESEARCH if base.endswith('4318') else PUBLIC
    check(value['meta']['release'] == {k: manifest[k] for k in ['id', 'checksum']}, 'Release pin')
    if manifest is RESEARCH:
        check(headers['Cache-Control'] == 'private, no-store', 'Research responses must not cache')
    return value


def main():
    report = {'method': 'Independent Python stdlib HTTP plus read-only SQLite; no API/repository/importer imports',
              'auditorSha256': sha(pathlib.Path(__file__).read_bytes()),
              'releases': {name: {key: manifest[key] for key in ['id', 'checksum']}
                           for name, manifest in [('public', PUBLIC), ('research', RESEARCH)]},
              'fullAuditReceiptSha256': sha((ROOT / 'research/corpus-model/expanded-http-audit.json').read_bytes()),
              'implementationSha256': {name: sha((ROOT / name).read_bytes())
                                      for name in ['app/lib/v3/api.ts', 'app/lib/v3/http.ts']},
              'navigation': [], 'cache': []}
    try:
        work = next(w for w in RESEARCH['works'] if w['id'] == 'ramcharitmanas')
        for kanda in range(1, 8):
            for system in work['referenceSystems']:
                revision = system['anchorRevisions'][kanda-1]
                candidates = list(DB.execute('''SELECT e.id,e.path_json,u.ordinal,z.ref_ordinal FROM reference_entries e
                    JOIN realizations z ON z.reference_id=e.id JOIN units u ON u.id=z.unit_id
                    WHERE e.work_id='ramcharitmanas' AND e.system=? AND z.revision_id=?
                    ORDER BY u.ordinal,z.ref_ordinal''', (system['id'], revision)))
                check(bool(candidates), 'Every Manas system covers each supplied kanda')
                for selected in [candidates[0], candidates[-1]]:
                    reference_path = query('/api/v3/works/ramcharitmanas/references/' + selected['id'], system=system['id'])
                    reference = envelope('http://127.0.0.1:4318', reference_path)['data']
                    check(reference['anchorIndex'] == kanda-1 and reference['path'] == json.loads(selected['path_json']), 'Reference anchor identity')
                    link = reference['links']['passage']
                    params = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
                    descriptor = next(r for r in RESEARCH['revisions'] if r['id'] == revision)
                    check(params['revision'] == [revision] and ('/versions/' + descriptor['versionId'] + '/passages') in link, 'Reference link selects its kanda version')
                    actual = []
                    seen = set()
                    while link:
                        check(link not in seen, 'Passage pagination cycle')
                        seen.add(link)
                        value = envelope('http://127.0.0.1:4318', link)
                        actual.extend(value['data'])
                        check(value['meta']['resolution']['state'] in ['present', 'split'], 'Manas link must resolve supplied text')
                        link = value['links'].get('next')
                    expected = list(DB.execute('''SELECT z.*,u.text,u.text_checksum FROM realizations z
                        JOIN units u ON u.id=z.unit_id WHERE z.reference_id=? AND z.revision_id=?
                        ORDER BY u.ordinal,z.ref_ordinal''', (selected['id'], revision)))
                    check(len(actual) == len(expected) > 0, 'Linked passage parts')
                    for api, raw in zip(actual, expected):
                        exact = raw['text'].encode('utf-16-le')[2*raw['start_offset']:2*raw['end_offset']].decode('utf-16-le')
                        check(api['revisionId'] == revision and api['unitId'] == raw['unit_id']
                              and api['text'] == exact and api['checksum'] == sha(exact.encode())
                              and api['unitChecksum'] == raw['text_checksum'], 'Linked exact text slice and checksum')
                    report['navigation'].append({'kanda': kanda, 'system': system['id'], 'path': reference['path'],
                                                 'version': descriptor['versionId'], 'parts': len(actual)})
        for base, manifest, expected_cache in [('http://127.0.0.1:4317', PUBLIC, 'public, max-age=60'),
                                                ('http://127.0.0.1:4318', RESEARCH, 'private, no-store')]:
            for pinned in [False, True]:
                path = query('/api/v3/works', release=manifest['id']) if pinned else '/api/v3/works'
                status, headers, body = request(base, path)
                cache = 'public, max-age=31536000, immutable' if pinned and manifest is PUBLIC else expected_cache
                check(status == 200 and headers['Cache-Control'] == cache, 'Default/pinned cache policy')
                check(headers['X-Corpus-Release'] == manifest['id'], 'Release response header')
                check(headers['ETag'] == '"' + sha(body) + '"', 'Body ETag')
                check(urllib.parse.parse_qs(urllib.parse.urlsplit(headers['Content-Location']).query)['release'] == [manifest['id']], 'Content-Location release pin')
                conditional_status, conditional_headers, conditional_body = request(base, path, {'If-None-Match': headers['ETag']})
                check(conditional_status == 304 and conditional_body == b'' and conditional_headers['Cache-Control'] == cache, 'Conditional cache response')
                report['cache'].append({'profile': manifest['access'], 'pinned': pinned, 'policy': cache, 'conditionalStatus': conditional_status})
        # Recheck both publication boundaries on the final handlers.
        for work_id in ['ramcharitmanas', 'valmiki-ramayana', 'diamond-sutra-kumarajiva']:
            try:
                urllib.request.urlopen('http://127.0.0.1:4317/api/v3/works/' + work_id, timeout=30)
            except urllib.error.HTTPError as error:
                check(error.code == 404 and error.headers['Cache-Control'] == 'no-store', 'Private publication/cache boundary')
            else:
                check(False, 'Private work became public')
        report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['failure'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        report['checks'] = CHECKS
        report['httpRequests'] = REQUESTS + 3
        report['completedAt'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        output = ROOT / 'research/corpus-model/final-navigation-http-audit.json'
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({'status': report['status'], 'checks': CHECKS, 'requests': REQUESTS+3, 'navigationSelections': len(report['navigation'])}))


if __name__ == '__main__':
    main()

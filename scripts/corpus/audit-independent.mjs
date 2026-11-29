// Independent source checks deliberately do not import the production importers
// or their expected-record builders. Python parses raw XML and original Gita
// inputs, and queries the completed SQLite artifact directly.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { createGunzip } from 'node:zlib';
import { canonical, createStore, exportDataset, importDatasets, relatedReadings, resolveReference, sha256, validateDataset } from './model.mjs';
import { exportPortable, importPortable } from './portable.mjs';

const sourceChecks = JSON.parse(execFileSync('python3', ['-c', String.raw`
import collections,hashlib,json,pathlib,sqlite3,xml.etree.ElementTree as E
workspace=pathlib.Path.cwd(); root=workspace/'work/legacy-gita'; db=sqlite3.connect('file:work/corpus-model/reading.sqlite?mode=ro',uri=True); db.row_factory=sqlite3.Row
result={}; ns={'t':'http://www.tei-c.org/ns/1.0'}
revisions={r['edition_id']:dict(r) for r in db.execute('SELECT * FROM revisions')}
assert not db.execute("SELECT id FROM works WHERE id IN ('hebrew-bible','ashtavakragita')").fetchall()
result['datasetInventory']=[{'id':r['edition_id'],'checksum':r['checksum'],'records':r['record_count']} for r in sorted(revisions.values(),key=lambda r:r['edition_id'])]
def rows(edition):
 return [dict(r) for r in db.execute('SELECT * FROM units WHERE revision_id=? ORDER BY ordinal',(revisions[edition]['id'],))]
def text(e): return ''.join(e.itertext())
def compact(s): return ''.join(s.split())
# Every canonical representation and non-body field, from original source JSON.
g=json.loads((root/'corpus/gita/gita.json').read_text())
for field in ['devanagari','iast','english']:
 actual=rows('gita-'+field+'-'+g['corpusVersion']); assert len(actual)==len(g['verses'])==700
 for unit,original in zip(actual,g['verses']):
  assert unit['source_key']==original['id'] and unit['text']==original['representations'][field]
  saved=json.loads(unit['metadata_json'])
  for k,v in original.items():
   if k not in ['representations','variants']: assert saved[k]==v,(field,original['id'],k)
result['canonicalGitaRepresentations']=2100

# Independently execute checked-in SQL migrations, rather than trusting the
# importer's cached original-tables.json or its reconstruction templates.
original=sqlite3.connect(':memory:'); original.row_factory=sqlite3.Row
for migration in sorted((root/'drizzle').glob('*.sql')): original.executescript(migration.read_text())
editions={r['id']:dict(r) for r in original.execute('SELECT * FROM commentary_editions')}
authors={r['id']:dict(r) for r in original.execute('SELECT * FROM commentary_authors')}
sources={r['id']:dict(r) for r in original.execute('SELECT * FROM commentary_sources')}
chunks=collections.defaultdict(list)
for c in original.execute('SELECT * FROM commentary_unit_chunks ORDER BY unit_id,chunk_index'): chunks[c['unit_id']].append(c['content'])
stored={}
for e in editions.values():
 edition=e['id']+'-'+e['corpus_version']; meta=json.loads(revisions[edition]['metadata_json'])
 assert meta['edition']==e and meta['author']==authors[e['author_id']] and meta['source']==sources[e['source_id']]
 for row in rows(edition): stored[row['source_key']]=row
units=list(original.execute('SELECT * FROM commentary_units')); assert len(stored)==len(units)==21537
for old in units:
 new=stored[old['id']]; assert new['text']==''.join(chunks[old['id']]),old['id']
 meta=json.loads(new['metadata_json'])
 for key in old.keys(): assert meta[key]==old[key],(old['id'],key)
 assert meta['chunkLengths']==[len(s.encode('utf-16-le'))//2 for s in chunks[old['id']]]
 assert hashlib.sha256(new['text'].encode()).hexdigest()==old['display_checksum']
result['currentCommentaryUnitsAgainstFreshMigrations']=len(units)
result['originalSqlChunkCount']=sum(len(v) for v in chunks.values())
arnold=json.loads((root/'corpus/gita-translations/edwin-arnold/translation.json').read_text())
for verse in arnold['verses']:
 assert json.loads(stored[verse['id']]['metadata_json'])['original']=={k:v for k,v in verse.items() if k!='content'}
result['arnoldCompleteReviewAndAlignmentObjects']=len(arnold['verses'])

# Full prior public releases preserve source bodies and all review/provenance
# fields; this check knows only their public files and generic SQLite columns.
historical=0
for directory in [root/'public/data/gita-commentaries-0.1.0',root/'public/data/gita-commentaries-0.2.0']:
 for file in directory.glob('*.jsonl'):
  for line in file.read_text().splitlines():
   old=json.loads(line); edition=old.get('editionId',old['id'].split(':')[0])+'-'+directory.name
   found=db.execute('SELECT text,metadata_json FROM units WHERE revision_id=? AND source_key=?',(revisions[edition]['id'],old['id'])).fetchone()
   assert found and found['text']==old['content'],old['id']
   assert json.loads(found['metadata_json'])=={k:v for k,v in old.items() if k!='content'}
   historical+=1
assert historical==29400; result['historicalPublicRecords']=historical

q=E.parse('work/corpus-model/sources/abrahamic/quran-uthmani.xml').getroot()
qr={r['source_key']:r for r in rows('quran-tanzil-uthmani')}; ayahs=basmalas=0
for sura in q:
 for aya in sura:
  key=sura.get('index')+':'+aya.get('index'); assert qr[key]['text']==aya.get('text'); ayahs+=1
  if aya.get('bismillah'):
   assert qr[sura.get('index')+':basmala']['text']==aya.get('bismillah'); basmalas+=1
assert len(qr)==ayahs+basmalas==6348; result['quran']={'ayahs':ayahs,'unnumberedBasmalas':basmalas}
# Genuine crossing from the independent source metadata, not interval code.
qm=E.parse('work/corpus-model/sources/abrahamic/quran-data.xml').getroot()
assert qm.find('juzs')[1].get('sura')=='2' and qm.find('juzs')[1].get('aya')=='142'
assert len(q[0])==7 and len(q[1])==286
result['singleTreeCounterexample']='Juz 1 contains all surah 1 and surah 2:1-141; surah 2 also contains 142-286. Both overlap and each has exclusive content.'

w=E.parse('work/corpus-model/sources/abrahamic/web.usfx.xml').getroot(); wb=rows('bible-web-usfx')
source=''.join(s for b in w.findall('book') for s in b.itertext() if s.strip())
assert source==''.join(r['text'] for r in wb)
markers=sum(1 for b in w.findall('book') for e in b.iter('v')); assert markers==37654
result['web']={'sourceBookContainers':len(w.findall('book')),'verseMarkers':markers,'completeNonblankTextStream':True}

for file,edition,count in [('iliad.xml','iliad-perseus-book1',611),('aeneid.xml','aeneid-perseus-book1',756)]:
 t=E.parse('work/corpus-model/sources/diverse/'+file).getroot()
 book=next(e for e in t.findall('.//t:div',ns) if e.get('subtype','').lower()=='book' and e.get('n')=='1')
 source_lines=book.findall('.//t:l',ns); actual=rows(edition); assert len(source_lines)==len(actual)==count
 for raw,unit in zip(source_lines,actual): assert text(raw).strip()==unit['text']
 result[edition]={'completeScopedLines':count}

c=E.parse('work/corpus-model/sources/diverse/diamond.xml').getroot(); body=c.find('t:text/t:body',ns)
actual=rows('diamond-cbeta-t235'); lines=[r for r in actual if json.loads(r['metadata_json']).get('sourceLine')]
assert len(body.findall('.//t:lb',ns))==len(lines)==342
assert compact(text(body))==compact(''.join(r['text'] for r in lines))
back=c.find('t:text/t:back',ns); gaiji=list(back.findall('.//t:g',ns)); assert len(gaiji)==4
assert all('\U000F03CC' in text(g) for g in gaiji)
assert sum('\U000F03CC' in r['text'] for r in actual)==4
checks=[]
for edition in ['diamond-cbeta-t235','diamond-cbeta-t235-unpunctuated-derived']:
 for term in ['佛','菩薩']:
  source_expected=[r['source_key'] for r in rows(edition) if term in r['text']][:1000]
  found=[r[0] for r in db.execute('SELECT source_key FROM units WHERE revision_id=? AND instr(text,?)>0 ORDER BY ordinal LIMIT 1000',(revisions[edition]['id'],term))]
  assert found==source_expected and found
  checks.append({'edition':edition,'query':term,'exactOrderedHits':len(found)})
result['chinese']={'physicalLines':342,'gaijiOccurrences':4,'substringChecks':checks}

inventory=json.loads((workspace/'work/corpus-model/gita/source-inventory.json').read_text())
for entry in inventory:
 archived=(workspace/entry['assetPath']).read_bytes(); assert hashlib.sha256(archived).hexdigest()==entry['sha256']
 assert archived==(root/entry['path']).read_bytes()
result['originalGitaByteAssets']=len(inventory)
result['finalCounts']={t:db.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ['works','revisions','units','reference_entries','realizations','relations']}
result['sectionReaderBoundary']={}
for work,system,p in [('gita','gita-standard',['1']),('quran','quran-kufan',['2']),('bible','bible-web',['GEN','1'])]:
 count=db.execute('SELECT COUNT(*) FROM reference_entries WHERE work_id=? AND system=? AND path_json=?',(work,system,json.dumps(p,separators=(',',':')))).fetchone()[0]
 assert count==0
 result['sectionReaderBoundary'][system+':'+'.'.join(p)]='no declared section entry; generic section reader remains pending'
print(json.dumps(result,ensure_ascii=False))
`], { encoding: 'utf8', maxBuffer: 1024 * 1024 }));

const fixture = (text, extras = {}) => ({ id: 'audit-edition', workId: 'audit-work', title: 'Audit fixture', language: 'en', kind: 'root', source: { sha256: '0'.repeat(64), rights: 'Synthetic local fixture', localPath: 'fixture' }, records: [{ key: 'a', order: 0, kind: 'text', text, reference: { system: 's', path: ['1'] }, ...extras }] });
const attacks = [];
const check = (name, fn) => { fn(); attacks.push(name); };
const db = createStore();
try {
  const extras = fixture('A😀e\u0301', { $fields: 'source data', fields: [], extras: { value: 1 } });
  importDatasets(db, [extras]);
  check('record bookkeeping names round-trip without collision', () => assert.equal(canonical(exportDataset(db, extras.id)), canonical(extras)));
  check('UTF-16 surrogate split rejected', () => assert.throws(() => validateDataset(fixture('😀', { reference: { system: 's', path: ['1'], start: 1, end: 2 } })), /surrogate/));
  check('out-of-bounds span rejected', () => assert.throws(() => validateDataset(fixture('x', { reference: { system: 's', path: ['1'], end: 2 } })), /span/));
  check('undeclared empty body rejected', () => assert.throws(() => validateDataset(fixture('')), /empty/));
} finally { db.close(); }

const versions = createStore();
try {
  const linked = (text) => fixture(text, { targets: [{ workId: 'audit-work', system: 's', path: ['1'], relation: 'commentary_on' }] });
  const a = linked('v1'); const b = linked('v2'); importDatasets(versions, [a, b]);
  check('ambiguous edition requires an explicit historical revision', () => assert.throws(() => exportDataset(versions, a.id), /Explicit revision/));
  const ids = versions.prepare('SELECT id FROM revisions').all().map((r) => r.id);
  check('historical related readings identify distinct revisions', () => assert.equal(new Set(relatedReadings(versions, { workId: 'audit-work', system: 's', path: ['1'], revisionIds: ids }).map((r) => r.revision_id)).size, 2));
  const directory = await mkdtemp(path.join(tmpdir(), 'openartha-independent-'));
  try {
    const portable = path.join(directory, 'reading.jsonl'); await exportPortable(versions, portable);
    await assert.rejects(importPortable(portable, path.join(directory, 'wrong-hash.sqlite'), '0'.repeat(64)), /checksum/);
    attacks.push('portable byte checksum mismatch rejected');
    const lines = (await readFile(portable, 'utf8')).trimEnd().split('\n').map(JSON.parse);
    const realization = lines.find((row) => row.table === 'realizations');
    realization.row.revision_id = ids.find((id) => id !== realization.row.revision_id);
    const bytes = lines.map(canonical).join('\n') + '\n'; await writeFile(portable, bytes);
    await assert.rejects(importPortable(portable, path.join(directory, 'bad.sqlite'), sha256(bytes)), /Cross-revision realization/);
    attacks.push('correctly hashed semantically invalid portable revision rejected with original error');
    await assert.rejects(importPortable(path.join(directory, 'missing.gz'), path.join(directory, 'missing.sqlite'), '0'.repeat(64)), /ENOENT/);
    attacks.push('missing gzip rejects cleanly');
  } finally { await rm(directory, { recursive: true, force: true }); }
} finally { versions.close(); }
const mixed = createStore();
try {
  const data = fixture('present'); data.records.push({ key: 'absent', order: 1, kind: 'omission', text: '', reference: { system: 's', path: ['1'] } });
  importDatasets(mixed, [data]);
  check('mixed present and omitted realization reports partial', () => assert.equal(resolveReference(mixed, { editionId: data.id, workId: data.workId, system: 's', path: ['1'] }).state, 'partial'));
} finally { mixed.close(); }

const pipelineReport = JSON.parse(await readFile('research/corpus-model/results.json', 'utf8'));
const manifest = JSON.parse(await readFile('work/corpus-model/manifest.json', 'utf8'));
const { releaseChecksum, ...manifestBody } = manifest;
assert.equal(sha256(canonical(manifestBody)), releaseChecksum);
const sortedDatasets = [...manifest.datasets].sort((a, b) => a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
assert.equal(canonical(sortedDatasets), canonical(sourceChecks.datasetInventory));
let expectedPortable = pipelineReport.storage.portableSha256;
if (manifest.portable.sha256 !== expectedPortable) {
  const removal = JSON.parse(await readFile('work/corpus-model/removal.json', 'utf8'));
  assert.equal(removal.status, 'removed');
  assert.deepEqual([...removal.works].sort(), ['ashtavakragita', 'hebrew-bible']);
  const matches = removal.databases.filter((entry) => entry.path === 'work/corpus-model/reading.sqlite');
  assert.equal(matches.length, 1);
  assert.equal(matches[0].retainedUnchanged, true);
  assert.equal(matches[0].before.portableSha256, expectedPortable);
  expectedPortable = matches[0].after.portableSha256;
  assert.deepEqual(removal.portable, { path: 'work/corpus-model/reading.jsonl', sha256: expectedPortable });
} else {
  assert.equal(releaseChecksum, pipelineReport.releaseChecksum);
}
assert.equal(manifest.portable.sha256, expectedPortable);
const fileHash = async (stream) => {
  const hash = createHash('sha256');
  for await (const chunk of stream) hash.update(chunk);
  return hash.digest('hex');
};
assert.equal(await fileHash(createReadStream('work/corpus-model/reading.jsonl')), expectedPortable);
assert.equal(await fileHash(createReadStream('work/corpus-model/reading.jsonl.gz')), manifest.portable.compressed.sha256);
assert.equal(await fileHash(createReadStream('work/corpus-model/reading.jsonl.gz').pipe(createGunzip())), expectedPortable);
const report = { status: 'passed', releaseChecksum, sourceChecks, syntheticAttacks: attacks, archiveHashes: 'manifest, JSONL, gzip bytes, and decompressed JSONL agree' };
await writeFile('work/corpus-model/independent-audit.json', `${JSON.stringify(report, null, 2)}\n`);
console.log(JSON.stringify(report, null, 2));

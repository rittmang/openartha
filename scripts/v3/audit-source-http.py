#!/usr/bin/env python3
"""Compare a local V3 server with original Gita sources, without API imports.

Run after starting scripts/v3/serve-local.mjs against the disposable PostgreSQL
fixture. This auditor refuses non-loopback targets and never connects to a DB.
"""

import argparse
import collections
import concurrent.futures
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCE_COMMIT = "43dfc8db815d01e15a347ea294b089334cf2aa17"
SOURCE_DIGEST = "5e6beaafde250e47dafa3548c7cee916d4e6739f17566e96a6c8722d4afc871d"
SOURCE_COUNTS = [48, 73, 44, 43, 30, 48, 31, 29, 35, 43, 56, 21, 36, 28, 21, 25, 29, 79]
REPRESENTATIONS = {
    "gita-devanagari": "devanagari",
    "gita-iast": "iast",
    "gita-english": "english",
}
# Frozen bootstrap identities deliberately excluded from the publication manifest.
EXCLUDED = {
    "derived-search-projections": "rev_a939c08b7be76c0af1baae7623d8cec6b45be85ee4f308551b48a5a136802e0a",
    "migration-preservation": "rev_b13163fac4a64f90668126e02859939c8f637c8573d54bce923e0a9b8ac1409f",
    "raw-source-representation": "rev_06d107a547273d3f8158c013e5a593ed1d4bbacaf4e1dcd4a748fc7787235011",
}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def read_json(path):
    return json.loads(path.read_text())


def display(text):
    """Independently reproduce the existing, declared Vedic display projection."""
    text = unicodedata.normalize("NFC", text).replace("\u00a0", " ")
    text = re.sub("[ \t]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def with_query(path, **values):
    parts = urllib.parse.urlsplit(path)
    query = urllib.parse.parse_qs(parts.query)
    query.update({key: [str(value)] for key, value in values.items()})
    return parts.path + "?" + urllib.parse.urlencode(query, doseq=True)


class Audit:
    def __init__(self, base_url, source_dir):
        parsed = urllib.parse.urlsplit(base_url)
        check(parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1"),
              "Only an HTTP loopback server is permitted")
        check(not parsed.username and not parsed.password and not parsed.query and not parsed.fragment,
              "Credentials, query strings, and fragments are not accepted")
        self.base = base_url.rstrip("/")
        self.manifest_path = ROOT / "corpus/catalogs/releases/gita-bootstrap.json"
        self.manifest_bytes = self.manifest_path.read_bytes()
        self.manifest = json.loads(self.manifest_bytes)
        self.release = {key: self.manifest[key] for key in ("id", "checksum")}
        self.lock = threading.Lock()
        self.http = {"successfulRequests": 0, "bytes": 0, "largestResponseBytes": 0,
                     "expectedErrors": []}
        self.results = []
        self.failures = []
        self.root = read_json(ROOT / "corpus/works/gita/records/root.json")
        self.root_by_id = {verse["id"]: verse for verse in self.root["verses"]}
        self.arnold = read_json(ROOT / "corpus/works/gita/records/edwin-arnold.json")
        self.arnold_by_id = {verse["id"]: verse for verse in self.arnold["verses"]}
        authors = read_json(ROOT / "corpus/works/gita/sources/commentaries/authors.json")
        self.fields = {author["id"] + "-" + field: (author, field)
                       for author in authors for field in author["publicFields"]}
        check(len(self.fields) == 29, "Expected 29 public Vedic fields")
        source_dir = pathlib.Path(source_dir) if source_dir else next(
            (path for path in [ROOT / ".cache/commentaries/vedicscriptures-bhagavad-gita",
                               ROOT / "work/corpus-model/sources/gita/vedicscriptures-bhagavad-gita"]
             if (path / "slok").is_dir()), None)
        check(source_dir is not None, "Pinned local source is required; auditor never acquires sources")
        commit = subprocess.check_output(["git", "-C", str(source_dir), "rev-parse", "HEAD"],
                                         text=True).strip()
        check(commit == SOURCE_COMMIT, "Wrong upstream source commit")
        self.raw = {path.name: read_json(path) for path in (source_dir / "slok").glob("*.json")}
        files = sorted((source_dir / "slok").glob("*.json"),
                       key=lambda path: (self.raw[path.name]["chapter"], self.raw[path.name]["verse"]))
        check(len(files) == 719, "Expected all 719 upstream files")
        digest = sha("\n".join(path.name + ":" + hashlib.sha256(path.read_bytes()).hexdigest()
                               for path in files))
        check(digest == SOURCE_DIGEST, "Pinned raw source bytes changed")
        self.history = collections.defaultdict(list)
        self.history_files = {}
        for path in sorted((ROOT / "work/archives/gita-downloads").glob("gita-commentaries-*/*.jsonl")):
            if path.parent.name not in ("gita-commentaries-0.1.0", "gita-commentaries-0.2.0"):
                continue
            for line in path.read_text().splitlines():
                value = json.loads(line)
                key = (value.get("editionId", value["id"].split(":")[0]), path.parent.name)
                self.history[key].append(value)
                self.history_files[key] = path
        original_files = [ROOT / "corpus/works/gita/records/root.json",
                          ROOT / "corpus/works/gita/records/edwin-arnold.json",
                          *sorted(set(self.history_files.values()))]
        self.source_evidence = {
            "rawSourceCommit": commit, "rawSourceFiles": len(files), "rawSourceFilesSha256": digest,
            "checkedInFilesSha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                      for path in original_files},
        }

    def request(self, path):
        check(path.startswith("/api/v3") and not urllib.parse.urlsplit(path).netloc,
              "Refusing a link outside the local V3 API")
        try:
            with urllib.request.urlopen(self.base + path, timeout=30) as response:
                body = response.read()
                check(len(body) <= 1048576, "Response exceeds documented 1 MiB bound")
        except urllib.error.HTTPError:
            raise
        with self.lock:
            self.http["successfulRequests"] += 1
            self.http["bytes"] += len(body)
            self.http["largestResponseBytes"] = max(self.http["largestResponseBytes"], len(body))
        value = json.loads(body)
        check(value["meta"]["release"] == self.release, "Immutable release identity changed")
        check(value["meta"]["offsetUnit"] == "utf16-code-unit", "Wrong offset unit")
        check(value["meta"]["normalization"] == "none", "Unexpected API normalization")
        return value

    def pages(self, path):
        rows, seen, count, first, revision = [], set(), 0, None, None
        while path:
            check(path not in seen, "Pagination cycle")
            seen.add(path)
            value = self.request(path)
            first = first or value
            rows.extend(value["data"])
            count += 1
            selected = value["meta"]["selection"].get("revision")
            if selected:
                check(revision in (None, selected), "Revision changed during pagination")
                revision = selected
            path = value["links"].get("next")
            if path:
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
                check(query.get("release") == [self.release["id"]], "Unpinned next-page release")
                if revision:
                    check(query.get("revision") == [revision], "Unpinned next-page revision")
        return rows, count, first

    def expected_error(self, path, statuses):
        try:
            self.request(path)
        except urllib.error.HTTPError as error:
            check(error.code in statuses, "Unexpected HTTP failure: " + str(error.code))
            value = json.loads(error.read())
            check(value["status"] == error.code, "Problem response status mismatch")
            self.http["expectedErrors"].append({"path": path, "status": error.code, "code": value["code"]})
            return error.code
        raise AssertionError("Expected request to be refused: " + path)

    def verify_revision(self, revision):
        version = revision["versionId"]
        page_size = 5 if version == "swami-ramsukhdas-hc" else 100
        units, pages, _ = self.pages(with_query(revision["links"]["units"], limit=page_size))
        check(len(units) == revision["recordCount"], version + " record count")
        check([unit["ordinal"] for unit in units] == list(range(len(units))), version + " source order")
        check(len({unit["id"] for unit in units}) == len(units), version + " duplicate units")
        check(len({unit["sourceKey"] for unit in units}) == len(units), version + " duplicate source keys")
        for unit in units:
            check(unit["revisionId"] == revision["id"], version + " revision selection")
            check(sha(unit["text"]) == unit["checksum"], version + " body checksum")
        if version in REPRESENTATIONS:
            check(len(units) == 700, version + " coverage")
            for unit in units:
                old = self.root_by_id[unit["sourceKey"]]
                check(unit["text"] == old["representations"][REPRESENTATIONS[version]], "Root source text")
                for key, value in old.items():
                    if key not in ("representations", "variants"):
                        check(unit["metadata"][key] == value, "Root source metadata " + key)
            source_path = ROOT / "corpus/works/gita/records/root.json"
        elif not revision["current"]:
            corpus_version = revision["datasetId"][len(version) + 1:]
            expected = self.history[(version, corpus_version)]
            check(len(expected) == len(units), version + " historical count")
            for unit, old in zip(units, expected):
                check(unit["sourceKey"] == old["id"] and unit["text"] == old["content"],
                      version + " historical text/order")
                check(unit["metadata"] == {key: value for key, value in old.items() if key != "content"},
                      version + " historical metadata")
            source_path = self.history_files[(version, corpus_version)]
        elif version in self.fields:
            author, field = self.fields[version]
            expected = []
            for name, obj in sorted(self.raw.items(), key=lambda item: (item[1]["chapter"], item[1]["verse"])):
                text = obj.get(author["sourceKey"], {}).get(field)
                if text is None:
                    check(author["id"] == "prabhupada", "Unexpected absent upstream field")
                    continue
                chapter, source_verse = obj["chapter"], obj["verse"]
                prabhupada = author["id"] == "prabhupada"
                paratext = (chapter == 13 and source_verse == 1
                            or not prabhupada and source_verse == SOURCE_COUNTS[chapter - 1])
                canonical = (None if paratext else source_verse - 1 if chapter == 13
                             else source_verse + 1 if prabhupada and chapter == 1 and source_verse >= 37
                             else source_verse)
                expected.append((f"{version}:source:{chapter}.{source_verse}", text, name,
                                 chapter, source_verse, canonical))
                if prabhupada and chapter == 1 and source_verse == 36:
                    expected.append((f"{version}:source:1.36:canonical:1.37", text, name, chapter, source_verse, 37))
            check(len(expected) == len(units), version + " raw source count")
            for unit, (key, text, name, chapter, source_verse, canonical) in zip(units, expected):
                metadata = unit["metadata"]
                check(unit["sourceKey"] == key and unit["text"] == display(text), version + " raw display/order " + key)
                check(metadata["raw_checksum"] == sha(text), version + " raw checksum")
                check(metadata["display_checksum"] == unit["checksum"], version + " display checksum")
                check(metadata["source_locator"] == f"{name}#/{author['sourceKey']}/{field}", version + " locator")
                check((metadata["source_chapter"], metadata["source_verse"]) == (chapter, source_verse), "Source numbers")
                check(metadata["passage_id"] == (f"gita.{chapter}.{canonical}" if canonical else None), "Canonical number")
                check(unit["kind"] == ("text" if canonical else "paratext"), "Source unit kind")
                check(metadata["alignment_status"] == ("machine-validated; human review pending"
                      if canonical else "paratext-preserved"), "Inherited Vedic review status")
            source_path = ROOT / "corpus/works/gita/sources/commentaries/source.json"
        elif version == "edwin-arnold-et":
            by_key = {unit["sourceKey"]: unit for unit in units}
            for key, old in self.arnold_by_id.items():
                unit = by_key[key]
                check(unit["text"] == old["content"], "Arnold original body")
                check(unit["metadata"]["original"] == {key: value for key, value in old.items() if key != "content"},
                      "Arnold original metadata")
                check(unit["kind"] == ("omission" if old["alignmentRelation"] == "source-omission" else "text"),
                      "Arnold omission kind")
            check(sum(unit["kind"] == "omission" for unit in units) == 16, "Arnold omissions")
            check(sum(unit["kind"] == "paratext" for unit in units) == 22, "Arnold paratext")
            source_path = ROOT / "corpus/works/gita/sources/edwin-arnold/source/pg2388.txt"
        else:
            raise AssertionError("Unexpected published version " + version)

        detail = self.request(revision["links"]["self"])["data"]
        check(detail["source"]["localPath"] == str(source_path.relative_to(ROOT)), "Revision source path")
        check(detail["source"]["sha256"] == hashlib.sha256(source_path.read_bytes()).hexdigest(), "Revision source bytes")
        check(bool(detail["source"]["rights"]), "Missing source rights")
        check(detail["metadata"]["role"] == ("current-reading-edition" if revision["current"]
                                              else "historical-reading-edition"), "Wrong publication role")
        if version in REPRESENTATIONS:
            check(detail["metadata"]["rights"] == read_json(ROOT / "corpus/works/gita/sources/root/rights.json"), "Root rights metadata")
        elif revision["current"]:
            edition = detail["metadata"]["edition"]
            check(edition["public_text"] == 1 and edition["rights_status"] == "full-text-allowed", "Edition publication policy")
        # The version's passage link must be an immediately usable exact citation.
        link = detail["links"]["passages"]
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(link).query)
        check("path" in query, "Revision passage link lacks its first citation")
        first = self.request(link)
        check(len(first["data"]) >= 1, "Revision first-citation link has no reading")
        return {"version": version, "dataset": revision["datasetId"], "revision": revision["id"],
                "current": revision["current"], "units": len(units), "pages": pages, "pageSize": page_size,
                "textBytes": sum(len(unit["text"].encode()) for unit in units),
                "originalSource": str(source_path.relative_to(ROOT))}

    def passages(self, version, path, system="gita-standard", section=False):
        query = {"path": json.dumps(path), "system": system,
                 "limit": 5 if version == "swami-ramsukhdas-hc" else 100}
        if section:
            query["scope"] = "section"
        return self.pages("/api/v3/works/gita/versions/" + version + "/passages?"
                          + urllib.parse.urlencode(query))

    def run(self):
        self.request("/api/v3")
        versions, version_pages, _ = self.pages("/api/v3/works/gita/versions?limit=7")
        check(len(versions) == 33 and len({item["versionId"] for item in versions}) == 33, "Current versions")
        revisions = []
        for version in versions:
            rows, _, _ = self.pages("/api/v3/works/gita/versions/" + version["versionId"] + "/revisions?limit=2")
            revisions.extend(rows)
        check(len(revisions) == 75 and sum(item["current"] for item in revisions) == 33, "Published revisions")
        check({item["id"] for item in revisions} == {item["id"] for item in self.manifest["revisions"]}, "Publication set")
        by_id = {item["id"]: item for item in self.manifest["revisions"]}
        for revision in revisions:
            check(all(revision[key] == value for key, value in by_id[revision["id"]].items()), "Published revision summary")
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            tasks = {pool.submit(self.verify_revision, revision): revision for revision in revisions}
            for task in concurrent.futures.as_completed(tasks):
                revision = tasks[task]
                try:
                    result = task.result()
                    self.results.append(result)
                    print(json.dumps({"verified": result["dataset"], "units": result["units"]}), flush=True)
                except Exception as error:  # Preserve a failed receipt for review.
                    self.failures.append({"dataset": revision["datasetId"], "error": str(error)})
        check(not self.failures, "Revision parity failures; see report")

        mappings = 0
        current = list(self.fields) + list(REPRESENTATIONS) + ["edwin-arnold-et"]
        for version in current:
            for chapter in (1, 13):
                rows, _, _ = self.passages(version, [str(chapter)], section=True)
                count = 47 if chapter == 1 else 34
                check([row["descriptor"]["path"] for row in rows] == [[str(chapter), str(v)] for v in range(1, count + 1)],
                      "Canonical section sequence " + version)
                for part in rows:
                    verse = int(part["descriptor"]["path"][1])
                    reference = f"gita.{chapter}.{verse}"
                    check(part["checksum"] == sha(part["text"]), "Passage checksum")
                    omitted = version == "edwin-arnold-et" and self.arnold_by_id["edwin-arnold-et:" + reference]["alignmentRelation"] == "source-omission"
                    check(part["state"] == ("omitted" if omitted else "present"), "Passage state")
                    if version in self.fields:
                        author, field = self.fields[version]
                        prabhupada = author["id"] == "prabhupada"
                        source_verse = (verse + 1 if chapter == 13 else 36 if prabhupada and verse in (36, 37)
                                        else verse - 1 if prabhupada and chapter == 1 and verse >= 38 else verse)
                        text = self.raw[f"bhagavadgita_chapter_{chapter}_slok_{source_verse}.json"][author["sourceKey"]][field]
                        check(part["text"] == display(text) and part["metadata"]["source_verse"] == source_verse,
                              "Canonical/source alignment " + version + " " + reference)
                    elif version in REPRESENTATIONS:
                        check(part["text"] == self.root_by_id[reference]["representations"][REPRESENTATIONS[version]], "Root passage")
                    else:
                        check(part["text"] == self.arnold_by_id["edwin-arnold-et:" + reference]["content"], "Arnold passage")
                    mappings += 1
        self.canonical_checks = {"chapters": [1, 13], "versions": 33, "sections": 66, "passageMappings": mappings}

        self.source_views = []
        for version, (author, field) in self.fields.items():
            rows, _, _ = self.passages(version, ["13"], "gita-vedic-source", True)
            count = 35 if author["id"] == "prabhupada" else 36
            check(len(rows) == count, "Source chapter 13 coverage")
            for verse, part in enumerate(rows, 1):
                check(part["descriptor"]["path"] == ["13", str(verse)], "Source numbering sequence")
                text = self.raw[f"bhagavadgita_chapter_13_slok_{verse}.json"][author["sourceKey"]][field]
                check(part["text"] == display(text), "Source-numbered body")
            self.source_views.append({"version": version, "sourceReferences": count, "canonicalReferences": 34})

        groups, omissions = 0, 0
        for old in self.arnold["verses"]:
            grouped = len(old["alignment"]["references"]) > 1
            omitted = old["alignmentRelation"] == "source-omission"
            if not (grouped or omitted):
                continue
            rows, _, response = self.passages("edwin-arnold-et", [str(old["chapter"]), str(old["verse"])])
            check(len(rows) == 1, "Arnold exact canonical lookup")
            part = rows[0]
            targets, _, _ = self.pages(part["links"]["targets"])
            check([item["reference"]["path"] for item in targets] == [ref.split(".")[1:] for ref in old["alignment"]["references"]],
                  "Arnold complete target list")
            check(part["metadata"]["original"]["firstReview"] == old["firstReview"], "Arnold review evidence")
            check(part["metadata"]["original"]["firstReview"]["secondReview"] == "pending", "Arnold review promoted")
            groups += int(grouped)
            if omitted:
                check(part["text"] == "" and part["state"] == response["meta"]["resolution"]["state"] == "omitted", "Omission erased")
                omissions += 1
        check((groups, omissions) == (21, 16), "Arnold grouped/omission coverage")
        self.arnold_checks = {"groupedUnits": groups, "omissions": omissions, "allTargetsRetained": True,
                              "secondReviewPendingRetained": True}
        self.reference_pages = []
        for system, total in [("gita-standard", 700), ("gita-vedic-source", 719), ("gita-arnold-canonical-alignment", 718)]:
            rows, pages, _ = self.pages("/api/v3/works/gita/references?" + urllib.parse.urlencode({"system": system, "limit": 37}))
            check(len(rows) == len({row["id"] for row in rows}) == total, "Reference pagination " + system)
            self.reference_pages.append({"system": system, "references": total, "pages": pages})
        rows, _, _ = self.passages("gita-english", ["13", "1"])
        check(rows[0]["text"] == "O son of Kuntī ! is called Kṣetra", "Known source truncation changed")
        check(rows[0]["metadata"]["review"] == self.root_by_id["gita.13.1"]["review"], "Quality evidence changed")
        self.example = {"text": rows[0]["text"], "review": rows[0]["metadata"]["review"]}
        self.denials = []
        for role, revision in EXCLUDED.items():
            path = "/api/v3/works/gita/versions/gita-devanagari/units?" + urllib.parse.urlencode({"revision": revision, "limit": 1})
            status = self.expected_error(path, (400, 404))
            self.denials.append({"role": role, "status": status})
        for revision in revisions:
            if revision["versionId"] == "swami-ramsukhdas-hc":
                # The first large page can fit; a later one crosses the byte bound.
                path = with_query(revision["links"]["units"], limit=100)
                refused = False
                while path:
                    try:
                        response = self.request(path)
                    except urllib.error.HTTPError as error:
                        check(error.code == 413, "Unexpected large-page failure")
                        problem = json.loads(error.read())
                        check(problem["status"] == 413, "Wrong bounded-response problem status")
                        self.http["expectedErrors"].append({"path": path, "status": 413, "code": problem["code"]})
                        refused = True
                        break
                    path = response["links"].get("next")
                check(refused, "Expected at least one oversized Ramsukhdas page")
        check(self.manifest_path.read_bytes() == self.manifest_bytes, "Publication manifest changed during audit")
        return version_pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:4317")
    parser.add_argument("--source-dir", help="Existing pinned upstream checkout; never fetched")
    parser.add_argument("--output", default=str(ROOT / "research/corpus-model/v3-source-http-audit.json"))
    args = parser.parse_args()
    started = time.monotonic()
    audit = Audit(args.base_url, args.source_dir)
    version_pages = None
    try:
        version_pages = audit.run()
    except Exception as error:
        audit.failures.append({"stage": "audit", "error": str(error)})
    report = {
        "status": "failed" if audit.failures else "passed",
        "verifiedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "target": audit.base + "/api/v3", "release": audit.release,
        "releaseManifestSha256": hashlib.sha256(audit.manifest_bytes).hexdigest(),
        "auditor": "scripts/v3/audit-source-http.py",
        "auditorSha256": hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
        "method": "Independent real HTTP GETs with pinned pagination, compared directly to original JSON/JSONL and pinned upstream bytes. No API, repository or importer imports; no database access.",
        "http": audit.http, "elapsedSeconds": round(time.monotonic() - started, 3),
        "currentVersions": 33, "publicRevisions": 75, "versionsCatalogPages": version_pages,
        "revisionsVerified": len(audit.results), "unitsVerified": sum(item["units"] for item in audit.results),
        "results": sorted(audit.results, key=lambda item: item["dataset"]),
        "canonicalChapterChecks": getattr(audit, "canonical_checks", None),
        "sourceChapter13Checks": getattr(audit, "source_views", None),
        "arnoldEndpointChecks": getattr(audit, "arnold_checks", None),
        "referencePagination": getattr(audit, "reference_pages", None),
        "publicationDenials": getattr(audit, "denials", None),
        "examples": {"telang13_1": getattr(audit, "example", None)},
        "originalSourceEvidence": audit.source_evidence, "failures": audit.failures,
        "boundedResponseChecks": "Large Ramsukhdas limit100 pages must return413; complete current/historical bodies are checked at page size5.",
        "scope": {"browser": False, "production": False, "credentials": False, "d1": False, "databaseAccess": False},
        "limitations": ["Parity verifies preservation, not expert textual correctness or a new review.",
                        "Read endpoints only; no performance or load testing."],
    }
    pathlib.Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("status", "release", "revisionsVerified", "unitsVerified", "failures")}), flush=True)
    return 1 if audit.failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

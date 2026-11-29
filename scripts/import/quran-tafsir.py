#!/usr/bin/env python3
"""Freeze the copyright-free Tazkirul Quran as explicitly mapped commentary.

Default and --check are offline. --acquire creates a consciously reviewed first
snapshot lock; --fetch only retrieves those already pinned bytes. No database or
browser access. Copyright-free grant comes from the publisher's book, not from
the Quran.com API or a third-party scraper's software licence.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
import importlib.util
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "work/reading-layers/quran/tafsir"
LOCK = ROOT / "corpus/works/quran/sources/quran-tafsir-sources.lock.json"
OUTPUT = ROOT / "corpus/works/quran/records/quran-tafsir.json"
PUBLISHER_URL = "https://www.cpsglobal.org/sites/default/files/2025-01/Quran-Commentary.pdf"
API = "https://api.quran.com/api/v4/tafsirs/817"
SOURCE_ID = "tazkirul-quran-wahiduddin-khan-en"
COPYRIGHT_GRANT = "This translation and commentary of the Quran is copyright free"
spec = importlib.util.spec_from_file_location("quran_layers", Path(__file__).with_name("quran.py"))
quran = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quran)
check = quran.check
sha = quran.sha


class TextProjection(HTMLParser):
    """Preserve every text node, retaining source HTML alongside the projection."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        check(tag not in {"script", "style", "iframe", "img"}, "Unexpected non-text commentary HTML")
        if tag == "br":
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"p", "div", "li", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n\n")

    def handle_data(self, text):
        self.parts.append(text)


def project_html(value):
    parser = TextProjection()
    parser.feed(value)
    parser.close()
    # Strip only the outside whitespace and paragraph-edge ASCII spacing. The
    # raw source HTML is retained, so the display projection is reversible.
    text = "\n".join(line.strip(" \t\r") for line in "".join(parser.parts).split("\n")).strip()
    check(text.strip(), "Empty commentary projection")
    return text, sorted(parser.tags)


def download(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error", "--max-time", "60",
                    "--retry", "2", url, "--output", str(path)], check=True)
    return {"url": url, "sha256": sha(path.read_bytes())}


def complete_mappings(cache, inputs):
    # Quran.com's group response intentionally lists only the first ten verses,
    # including when the requested reference falls later in the group. Fetch
    # every otherwise-unlisted reference explicitly. Its endpoint response must
    # identify exactly the same source group and body during offline validation.
    covered = set()
    for name in inputs:
        if name.startswith("group-"):
            covered.update(json.loads((cache / name).read_bytes())["tafsir"]["verses"])
    missing = [key.replace("/", ":") for key in quran.numbered_keys() if key.replace("/", ":") not in covered]

    def reference(key):
        surah, ayah = key.split(":")
        name = f"reference-{int(surah):03d}-{int(ayah):03d}.json"
        evidence = download(f"{API}/by_ayah/{key}", cache / name)
        return name, evidence

    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, evidence in pool.map(reference, missing):
            inputs[name] = evidence


def acquire(cache, lock_path):
    check(not lock_path.exists(), "Snapshot lock already exists; review and remove it explicitly to reacquire")
    inputs = {}
    copyright_pdf = cache.parent / "tazkirul-commentary.pdf"
    inputs["publisher.pdf"] = download(PUBLISHER_URL, copyright_pdf)
    (cache / "publisher.pdf").write_bytes(copyright_pdf.read_bytes())

    def chapter(surah):
        name = f"chapter-{surah:03d}.json"
        evidence = download(f"{API}/by_chapter/{surah}?per_page=300", cache / name)
        document = json.loads((cache / name).read_bytes())
        page = document["pagination"]
        check(page["total_records"] == quran.COUNTS[surah - 1] and page["next_page"] is None,
              f"Incomplete commentary chapter {surah}")
        return name, evidence, document

    with ThreadPoolExecutor(max_workers=6) as pool:
        chapters = list(pool.map(chapter, range(1, 115)))
    groups = {}
    for name, evidence, chapter_document in chapters:
        inputs[name] = evidence
        for entry in chapter_document["tafsirs"]:
            check(entry["resource_id"] == 817 and entry["slug"] == "tazkirul-quran-en", "Wrong commentary resource")
            check(entry["id"] not in groups, "Duplicate source commentary group ID")
            groups[entry["id"]] = entry

    def group(entry):
        name = f'group-{entry["id"]}.json'
        evidence = download(f'{API}/by_ayah/{entry["verse_key"]}', cache / name)
        return name, evidence

    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, evidence in pool.map(group, groups.values()):
            inputs[name] = evidence
    complete_mappings(cache, inputs)
    lock = {"schemaVersion": 1, "resourceId": 817, "publisherGrant": COPYRIGHT_GRANT,
            "publisherGrantPdfPage": 5, "inputs": dict(sorted(inputs.items()))}
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n")


def fetch(cache, lock):
    for name, evidence in lock["inputs"].items():
        path = cache / name
        if path.is_file() and sha(path.read_bytes()) == evidence["sha256"]:
            continue
        downloaded = download(evidence["url"], path)
        check(downloaded["sha256"] == evidence["sha256"], f"Upstream changed: {name}; review before repinning")


def build(cache, lock):
    check(lock["resourceId"] == 817 and lock["publisherGrant"] == COPYRIGHT_GRANT
          and lock["publisherGrantPdfPage"] == 5, "Commentary licence identity differs")
    raw = {}
    for name, evidence in lock["inputs"].items():
        raw[name] = (cache / name).read_bytes()
        check(sha(raw[name]) == evidence["sha256"], "Input checksum mismatch: " + name)
    check(raw["publisher.pdf"].startswith(b"%PDF-"), "Publisher rights evidence is not a PDF")
    source_groups, chapter_coverage = {}, []
    for surah, expected_count in enumerate(quran.COUNTS, 1):
        chapter = json.loads(raw[f"chapter-{surah:03d}.json"])
        page = chapter["pagination"]
        check(page["total_records"] == expected_count and page["total_pages"] == 1 and page["next_page"] is None,
              f"Source chapter incomplete: {surah}")
        chapter_coverage.append(expected_count)
        for entry in chapter["tafsirs"]:
            check(entry["resource_id"] == 817 and entry["slug"] == "tazkirul-quran-en" and entry["language_id"] == 38,
                  "Unexpected source commentary identity")
            check(int(entry["verse_key"].split(":")[0]) == surah, "Commentary chapter mismatch")
            check(entry["id"] not in source_groups, "Repeated source group ID")
            source_groups[entry["id"]] = entry
    reference_files = {name for name in raw if re.fullmatch(r"reference-\d{3}-\d{3}\.json", name)}
    check(set(raw) == {"publisher.pdf", *[f"chapter-{s:03d}.json" for s in range(1, 115)],
                       *[f"group-{identity}.json" for identity in source_groups], *reference_files}, "Unaccounted source files")
    # Bind the supplementary lookup to its source group by both the exact HTML
    # and its explicit initial verse map. Equal text at unrelated groups cannot
    # accidentally merge them.
    signatures = {}
    explicit_paths = {}
    for identity in source_groups:
        source = json.loads(raw[f"group-{identity}.json"])["tafsir"]
        signature = (tuple(source["verses"]), source["text"])
        check(signature not in signatures, "Ambiguous source group signature")
        signatures[signature] = identity
        explicit_paths[identity] = list(source["verses"])
    initially_covered = {key for paths in explicit_paths.values() for key in paths}
    supplemental_covered = set()
    for name in sorted(reference_files):
        surah, ayah = map(int, re.fullmatch(r"reference-(\d{3})-(\d{3})\.json", name).groups())
        key = f"{surah}:{ayah}"
        check(lock["inputs"][name]["url"] == f"{API}/by_ayah/{key}", "Supplementary source URL/reference mismatch")
        source = json.loads(raw[name])["tafsir"]
        check(source["resource_id"] == 817 and source["slug"] == "tazkirul-quran-en" and source["language_id"] == 38,
              "Unexpected supplementary source identity")
        identity = signatures.get((tuple(source["verses"]), source["text"]))
        check(identity is not None, "Supplementary reference does not identify an existing exact source group")
        check(key not in initially_covered and key not in supplemental_covered, "Unnecessary or repeated supplementary reference")
        explicit_paths[identity].append(key)
        supplemental_covered.add(key)
    groups, covered, source_tags = [], {}, set()
    ordered_keys = quran.numbered_keys()
    positions = {key: i for i, key in enumerate(ordered_keys)}
    for identity, entry in source_groups.items():
        filename = f"group-{identity}.json"
        source = json.loads(raw[filename])["tafsir"]
        check(source["resource_id"] == 817 and source["slug"] == "tazkirul-quran-en" and source["language_id"] == 38,
              "Unexpected grouped commentary identity")
        check(source["text"] == entry["text"], f"Chapter/group commentary mismatch: {identity}")
        paths = [key.split(":") for key in sorted(explicit_paths[identity], key=lambda key: positions.get(key.replace(":", "/"), -1))]
        keys = ["/".join(path) for path in paths]
        check(keys and all(key in positions for key in keys), "Unknown commentary reference")
        indices = [positions[key] for key in keys]
        check(indices == list(range(indices[0], indices[-1] + 1)), "Non-contiguous source group")
        check(entry["verse_key"].split(":") in paths, "Chapter anchor absent from explicit source mapping")
        for key in keys:
            check(key not in covered, "Overlapping independent commentary groups at " + key)
            covered[key] = identity
        text, tags = project_html(source["text"])
        source_tags.update(tags)
        start, end = ":".join(paths[0]), ":".join(paths[-1])
        label = start if start == end else start + "–" + end
        groups.append({"id": str(identity), "label": label, "paths": paths,
                       "interpretation": {"text": text, "sourceId": SOURCE_ID, "language": "en", "kind": "commentary",
                                          "label": "Tazkirul Quran · " + label, "sourceRange": label,
                                          "sourceGroupId": str(identity), "sourceHtml": source["text"],
                                          "sourceUrl": lock["inputs"][filename]["url"],
                                          "note": "One source commentary passage mapped to its complete explicit ayah group; stored once."}})
    check(set(covered) == set(ordered_keys), "Independent commentary is missing numbered ayahs")
    source = {
        "id": SOURCE_ID, "title": "Tazkirul Quran — Maulana Wahiduddin Khan (English: Prof. Farida Khanam)",
        "author": "Maulana Wahiduddin Khan", "translator": "Prof. Farida Khanam", "language": "en", "kind": "commentary",
        "url": "https://www.cpsglobal.org/", "rights": COPYRIGHT_GRANT + ". Publisher's explicit grant on PDF page 5.",
        "rightsUrl": PUBLISHER_URL, "sha256": sha(json.dumps(lock, sort_keys=True, separators=(",", ":")).encode()),
        "review": "Independent published tafsir; all 6,236 numbered references and source group boundaries verified. No new theological review.",
        "notices": ["Translation and commentary by Maulana Wahiduddin Khan; English translation by Prof. Farida Khanam.",
                    "Goodword Books, first published 2011, reprinted 2024. ISBN 978-81-7898-746-0.",
                    COPYRIGHT_GRANT + " — publisher's book, PDF page 5.",
                    "Digital transcript: Quran.com API, resource 817 (Tazkirul Quran). Its explicit verse groups are retained.",
                    "The plaintext display preserves source wording and paragraphs; original API HTML is retained with every group."],
        "metadata": {"publisher": "Goodword Books", "firstPublished": 2011, "publisherReprint": 2024,
                     "isbn": "978-81-7898-746-0", "publisherPdfSha256": lock["inputs"]["publisher.pdf"]["sha256"],
                     "publisherGrantPdfPage": 5, "apiResourceId": 817,
                     "sourceLock": str(LOCK.relative_to(ROOT)), "sourceLockSha256": sha(json.dumps(lock, sort_keys=True, separators=(",", ":")).encode())},
    }
    coverage = {"numberedAyahs": len(ordered_keys), "coveredReferences": len(covered), "commentaryGroups": len(groups),
                "groupedPassages": sum(len(group["paths"]) > 1 for group in groups),
                "maximumGroupReferences": max(len(group["paths"]) for group in groups),
                "sourceHtmlPreserved": True, "sourceGroupsExplicitlyMapped": True, "sourceTags": sorted(source_tags)}
    coverage["sourceGroupVerseListCap"] = 10
    coverage["supplementalReferenceLookups"] = len(reference_files)
    result = {"schemaVersion": 1, "work": "quran", "sources": [source], "readings": {}, "groups": groups, "coverage": coverage}
    evidence = {**coverage, "sourceInputs": len(raw), "allPinnedInputChecksumsVerified": True,
                "everyGroupBodyMatchesChapterSource": True, "everyReferenceCoveredExactlyOnce": True,
                "publisherGrant": COPYRIGHT_GRANT, "publisherGrantPdfPage": 5,
                "publisherPdfSha256": lock["inputs"]["publisher.pdf"]["sha256"],
                "numberedArabicOrTranslationMutations": False, "databaseWrites": False,
                "reviewLimit": "Source preservation and reference mapping verified; digital transcription has not been compared word-for-word to all 1,794 publisher PDF pages."}
    return result, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--acquire", action="store_true")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--lock", type=Path, default=LOCK)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    if args.acquire:
        acquire(args.cache, args.lock)
    lock = json.loads(args.lock.read_text())
    if args.fetch:
        fetch(args.cache, lock)
    result, evidence = build(args.cache, lock)
    serialized = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode()
    if args.check:
        check(args.output.read_bytes() == serialized, "Tafsir output differs from pinned inputs")
    else:
        args.output.write_bytes(serialized)
    evidence["artifactSha256"] = sha(serialized)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

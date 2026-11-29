#!/usr/bin/env python3
"""Build the small, public website section index from the frozen corpus.

Run from any directory with Python 3 (standard library only):
    python3 scripts/corpus/build-reader-navigation.py
    python3 scripts/corpus/build-reader-navigation.py --check

The database is opened read-only. No body text or private-work metadata is
exported. The index preserves first source occurrence, rather than sorting
reference labels or assuming that their numbers are continuous. Its counts are
distinct mapped references, not records or independently attested verse bodies.
"""

import argparse
import hashlib
import json
from collections import OrderedDict
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[2]
PUBLIC_WORKS = (
    "bible", "quran", "iliad", "aeneid"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def references(database, work_id, revision_id, system_id, path_depth):
    """Match the API catalogue's first-realization ordering and de-duplication."""
    rows = database.execute(
        """SELECT e.id, e.path_json
           FROM realizations AS z
           JOIN reference_entries AS e ON e.id = z.reference_id
           JOIN units AS u ON u.id = z.unit_id
           WHERE e.work_id = ? AND z.revision_id = ? AND e.system = ?
           ORDER BY u.ordinal, z.ref_ordinal, e.id""",
        (work_id, revision_id, system_id),
    )
    seen = set()
    result = []
    for row in rows:
        if row["id"] in seen:
            continue
        seen.add(row["id"])
        path = json.loads(row["path_json"])
        require(len(path) == path_depth, f"Unexpected {work_id}/{system_id} reference depth")
        require(all(isinstance(part, str) and part for part in path), "Invalid reference path")
        result.append(path)
    return result


def section_index(paths):
    sections = OrderedDict()
    for path in paths:
        key = tuple(path[:-1])
        section = sections.setdefault(key, {
            "path": list(key), "count": 0, "first": path[-1], "last": path[-1]
        })
        section["count"] += 1
        section["last"] = path[-1]
    return list(sections.values())


def bible_titles(database, revision_id):
    """Use the edition's own short table-of-contents titles, without a name map."""
    titles = {}
    for row in database.execute(
        """SELECT text, metadata_json FROM units
           WHERE revision_id = ? AND kind = 'heading' ORDER BY ordinal""",
        (revision_id,),
    ):
        metadata = json.loads(row["metadata_json"])
        if metadata.get("chapter") is not None:
            continue
        short_title = any(
            element["tag"] == "toc" and element.get("attributes", {}).get("level") == "2"
            for span in metadata.get("sourceSpans", [])
            for element in span.get("elements", [])
        )
        if short_title:
            title = row["text"].strip()
            book = metadata["book"]
            require(book not in titles, f"Duplicate Bible short title: {book}")
            require(title, f"Empty Bible short title: {book}")
            titles[book] = title
    return titles


def build(database_path, release_path):
    release = json.loads(release_path.read_text())
    require(release["access"] == "public", "Only a public release may supply website navigation")
    public = {work["id"]: work for work in release["works"]}
    require(set(PUBLIC_WORKS).issubset(public), "A required public work is absent")
    result = {
        "schemaVersion": 1,
        "release": release["id"],
        "releaseChecksum": release["checksum"],
        "corpusChecksum": release["corpusChecksum"],
        "inputs": {
            "databaseSha256": sha256_file(database_path),
            "releaseSha256": sha256_file(release_path),
        },
        "works": {},
    }
    with sqlite3.connect(database_path.resolve().as_uri() + "?mode=ro", uri=True) as database:
        database.row_factory = sqlite3.Row
        database.execute("PRAGMA query_only = ON")
        for work_id in PUBLIC_WORKS:
            work = public[work_id]
            current = [revision for revision in release["revisions"]
                       if revision["workId"] == work_id
                       and revision["versionId"] == work["defaultVersion"]
                       and revision["current"]]
            require(len(current) == 1, f"Expected exactly one current revision for {work_id}")
            revision = current[0]
            stored = database.execute("SELECT * FROM revisions WHERE id = ?", (revision["id"],)).fetchone()
            require(stored is not None, f"Missing frozen revision for {work_id}")
            for database_key, release_key in (
                ("work_id", "workId"), ("edition_id", "versionId"),
                ("checksum", "checksum"), ("record_count", "recordCount"),
                ("language", "language"),
            ):
                require(stored[database_key] == revision[release_key], f"Revision mismatch: {work_id}/{database_key}")
            metadata = json.loads(stored["metadata_json"])
            system = next(system for system in work["referenceSystems"] if system["id"] == work["defaultSystem"])
            require(system["anchorRevision"] == revision["id"], f"Unexpected default anchor for {work_id}")
            depth = len(system["components"]) - 1
            require(depth in system["sectionDepths"], f"Unsupported section depth for {work_id}")
            paths = references(database, work_id, revision["id"], system["id"], depth + 1)
            require(len(paths) == system["referenceCount"], f"Reference inventory mismatch for {work_id}")
            sections = section_index(paths)
            entry = {
                "version": work["defaultVersion"],
                "system": system["id"],
                "language": revision["language"],
                "revision": revision["id"],
                "sections": sections,
            }
            if work_id == "bible":
                titles = bible_titles(database, revision["id"])
                groups = OrderedDict()
                for section in sections:
                    book, chapter = section["path"]
                    title = titles[book]
                    section.update(title=f"{title} {chapter}", group=book, groupTitle=title)
                    group = groups.setdefault(book, {"id": book, "title": title, "chapters": 0})
                    group["chapters"] += 1
                inventory = metadata["books"]
                require(list(groups) == [book["id"] for book in inventory if book["chapterIds"]],
                        "Bible book source order mismatch")
                for book in inventory:
                    actual_chapters = [section["path"][1] for section in sections
                                       if section["group"] == book["id"]]
                    require(actual_chapters == book["chapterIds"],
                            f"Bible chapter source order mismatch: {book['id']}")
                require(len(sections) == metadata["coverage"]["chapters"], "Bible chapter inventory mismatch")
                entry["groups"] = list(groups.values())
                # Preface/glossary have no numbered bible-web references. They
                # remain separate, valid source-layout sections, in source order.
                layout_id = "bible-web-layout"
                layout_paths = references(database, work_id, revision["id"], layout_id, 2)
                layouts = {section["path"][0]: section for section in section_index(layout_paths)}
                entry["supplements"] = []
                for book in inventory:
                    if not book["chapterIds"]:
                        section = layouts[book["id"]]
                        section.update(title=titles[book["id"]], system=layout_id)
                        entry["supplements"].append(section)
            elif work_id == "quran":
                surahs = {surah["index"]: surah for surah in metadata["surahs"]}
                require([section["path"][0] for section in sections] == list(surahs), "Surah source order mismatch")
                for section in sections:
                    surah = surahs[section["path"][0]]
                    require(section["count"] == int(surah["ayas"]), "Surah ayah inventory mismatch")
                    section.update(title=surah["tname"], sourceTitle=surah["name"], translatedTitle=surah["ename"])
            else:
                for section in sections:
                    # This is a structural label from the public reference
                    # component, not a newly supplied edition heading.
                    section["title"] = f"{system['components'][0].capitalize()} {section['path'][0]}"
            require(all(section.get("title") for section in sections), f"Missing section title for {work_id}")
            result["works"][work_id] = entry
    return result


def serialize(manifest):
    """One section per line keeps the generated diff readable and file compact."""
    lines = ["{", '  "schemaVersion": 1,']
    for key in ("release", "releaseChecksum", "corpusChecksum", "inputs"):
        lines.append(f'  "{key}": ' + json.dumps(manifest[key], ensure_ascii=False, separators=(",", ":")) + ",")
    lines.append('  "works": {')
    work_items = list(manifest["works"].items())
    for work_index, (work_id, work) in enumerate(work_items):
        lines.append(f'    "{work_id}": {{')
        fields = list(work.items())
        for field_index, (key, value) in enumerate(fields):
            suffix = "," if field_index + 1 < len(fields) else ""
            if isinstance(value, list):
                lines.append(f'      "{key}": [')
                for index, item in enumerate(value):
                    item_suffix = "," if index + 1 < len(value) else ""
                    lines.append("        " + json.dumps(item, ensure_ascii=False, separators=(",", ":")) + item_suffix)
                lines.append("      ]" + suffix)
            else:
                lines.append(f'      "{key}": ' + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + suffix)
        lines.append("    }" + ("," if work_index + 1 < len(work_items) else ""))
    lines.extend(["  }", "}", ""])
    return "\n".join(lines).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT / "work/corpus-postgres/expanded/union.sqlite")
    parser.add_argument("--release", type=Path, default=ROOT / "corpus/catalogs/releases/expanded-public.json")
    parser.add_argument("--output", type=Path, default=ROOT / "corpus/catalogs/reader-navigation.json")
    parser.add_argument("--check", action="store_true", help="verify the existing index is byte-for-byte reproducible")
    args = parser.parse_args()
    manifest = build(args.database, args.release)
    generated = serialize(manifest)
    require(json.loads(generated) == manifest, "Serialization mismatch")
    if args.check:
        require(args.output.exists() and args.output.read_bytes() == generated, "Reader navigation is stale; regenerate it")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(generated)
    print(json.dumps({
        "mode": "verified" if args.check else "generated",
        "bytes": len(generated),
        "sha256": hashlib.sha256(generated).hexdigest(),
        "sections": {work_id: len(work["sections"]) for work_id, work in manifest["works"].items()},
        "references": {work_id: sum(section["count"] for section in work["sections"])
                       for work_id, work in manifest["works"].items()},
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

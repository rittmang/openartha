#!/usr/bin/env python3
"""Verify complete Bible readings independently of the importer and HTML reader.

Uses only the Python standard library, the pinned raw USFX, read-only frozen
SQLite, and (unless --offline-only) loopback GET HTML. The source oracle groups
text at actual source verse markers, skips complete note/printed-number trees,
and preserves every remaining substantive text node without normalization.
This intentionally checks semantic verse boundaries that fragment checks miss.
"""

import argparse
from collections import Counter, OrderedDict
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlencode, urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


def sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def file_sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def href(path=()):
    return "/bible" + ("/" + "/".join(quote(part, safe="") for part in path) if path else "")


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    @property
    def text(self):
        return "".join(item.text if isinstance(item, Node) else item for item in self.children)

    def find(self, tag=None, cls=None):
        found = [self] if (tag is None or tag == self.tag) and (cls is None or cls in self.attrs.get("class", "").split()) else []
        for item in self.children:
            if isinstance(item, Node):
                found.extend(item.find(tag, cls))
        return found

    @property
    def links(self):
        return [item.attrs["href"] for item in self.find("a") if "href" in item.attrs]


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root, self.stack, self.ignored = Node("document"), [], None
        self.stack.append(self.root)
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignored = tag
        if self.ignored:
            return
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.ignored:
            if self.ignored == tag:
                self.ignored = None
            return
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack = self.stack[:index]
                return

    def handle_data(self, text):
        if not self.ignored:
            self.stack[-1].children.append(text)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Verification:
    def __init__(self, args):
        parsed = urlparse(args.base_url)
        if (parsed.scheme not in ("http", "https") or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
                or parsed.username or parsed.password or parsed.path not in ("", "/") or parsed.query or parsed.fragment):
            raise ValueError("Verification accepts only a credential-free loopback base URL")
        self.args, self.base, self.started = args, args.base_url.rstrip("/"), time.monotonic()
        self.db = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA query_only=ON")
        self.checks, self.requests, self.reconstructions, self.suites = 0, [], [], []
        self.verses, self.sections, self.source_notes = OrderedDict(), OrderedDict(), []
        self.fragments, self.note_units, self.aliases = {}, {}, []
        self.opener = build_opener(NoRedirect())
        self.http_verses, self.http_notes, self.http_source_records, self.searches = 0, 0, 0, []

    def check(self, condition, message):
        self.checks += 1
        if not condition:
            raise AssertionError(message)

    def source(self):
        """A deliberately unsplit source oracle: collect by XML verse markers."""
        root = ET.parse(self.args.source).getroot()
        for book in root.findall("book"):
            current, chapter = None, None

            def add(value):
                if current is not None and value and value.strip():
                    self.verses[current]["parts"].append(value)

            def visit(node):
                nonlocal current, chapter
                if node.tag == "c":
                    chapter, current = node.attrib["id"], None
                    return
                if node.tag == "v":
                    current = (book.attrib["id"], chapter, node.attrib["id"])
                    self.check(current not in self.verses, "Unique source verse marker: " + str(current))
                    self.verses[current] = {"parts": [], "notes": []}
                    self.sections.setdefault(current[:2], []).append(current)
                    return
                if node.tag == "ve":
                    current = None
                    return
                if node.tag in ("f", "x"):
                    value = "".join(text for text in node.itertext() if text.strip())
                    self.source_notes.append((current, value, node.tag))
                    if current is not None:
                        self.verses[current]["notes"].append(value)
                    return
                if node.tag in ("vp", "cp"):
                    return
                add(node.text)
                for child in node:
                    visit(child)
                    add(child.tail)

            for element in book:
                visit(element)
                add(element.tail)
        for value in self.verses.values():
            value["text"] = "".join(value.pop("parts"))
        self.check(len(self.verses) == 37654, "All 37,654 printed source verse markers")
        self.check(len(self.sections) == 1391, "All 1,391 source chapters")
        self.check(len(self.source_notes) == 2872, "All 2,514 footnotes and 358 cross-reference notes")
        self.check(Counter(note[2] for note in self.source_notes) == {"f": 2514, "x": 358}, "Source note kinds")
        self.check(self.verses[("GEN", "1", "1")]["text"] == "In the beginning, God created the heavens and the earth.\n", "Independent complete Genesis 1:1 sentence")
        self.check(self.verses[("GEN", "1", "1")]["notes"] == ['The Hebrew word rendered “God” is “אֱלֹהִ֑ים” (Elohim).'], "Genesis 1:1 Elohim note remains distinct")
        self.suites.append("independent raw XML oracle: every source verse marker, complete body and separate notes")

    def storage(self):
        revision = self.db.execute("SELECT id,source_json FROM revisions WHERE work_id='bible' AND edition_id='bible-web-usfx'").fetchone()
        self.check(revision is not None, "Pinned Bible revision exists")
        self.revision = revision["id"]
        self.check(file_sha(self.args.source) == json.loads(revision["source_json"])["sha256"], "Pinned raw Bible source digest")
        grouped = OrderedDict()
        for row in self.db.execute("""SELECT e.path_json,u.id,u.ordinal,u.text,u.kind,u.metadata_json,
                z.start_offset,z.end_offset,z.state FROM realizations z
                JOIN units u ON u.id=z.unit_id JOIN reference_entries e ON e.id=z.reference_id
                WHERE z.revision_id=? AND e.work_id='bible' AND e.system='bible-web'
                ORDER BY u.ordinal,z.ref_ordinal,e.id""", (self.revision,)):
            path = tuple(json.loads(row["path_json"]))
            metadata = json.loads(row["metadata_json"])
            original = row["text"].encode("utf-16-le")
            text = original[row["start_offset"] * 2:row["end_offset"] * 2].decode("utf-16-le")
            value = dict(row)
            value["text"] = text
            grouped.setdefault(path, []).append(value)
            if metadata["sourceVerseLabel"] != path[-1]:
                self.aliases.append(path)
        self.check(len(grouped) == 37671, "Source markers plus 17 explicit joined-range aliases")
        self.check(len(set(self.aliases)) == 17, "All 17 numeric joined-range aliases distinguished")
        for path, expected in self.verses.items():
            self.check(path in grouped, "Source verse exists in storage: " + str(path))
            rows = grouped[path]
            self.check(all(row["kind"] in ("text", "omission") for row in rows), "Verse scripture excludes notes/headings/number markers: " + str(path))
            self.check("".join(row["text"] for row in rows) == expected["text"], "Complete source verse exactly reconstructed: " + str(path))
            self.check((all(row["state"] == "omitted" for row in rows)) == (not expected["text"]), "Explicit empty/omitted state: " + str(path))
            self.fragments[path] = rows
        actual_notes = list(self.db.execute("SELECT id,text,metadata_json FROM units WHERE revision_id=? AND kind='note' ORDER BY ordinal", (self.revision,)))
        self.check(len(actual_notes) == len(self.source_notes), "Stored source note count")
        targets = {}
        for row in self.db.execute("""SELECT r.unit_id,e.path_json FROM relations r JOIN units u ON u.id=r.unit_id
                JOIN reference_entries e ON e.id=r.target_reference_id WHERE u.revision_id=? AND r.predicate='note_on'
                AND e.work_id='bible' AND e.system='bible-web' ORDER BY u.ordinal,r.ordinal""", (self.revision,)):
            targets.setdefault(row["unit_id"], []).append(tuple(json.loads(row["path_json"])))
        for row, (expected_path, expected_text, expected_kind) in zip(actual_notes, self.source_notes):
            self.check(row["text"] == expected_text, "Exact source note text preserved: " + row["id"])
            self.check(json.loads(row["metadata_json"])["sourceElement"] == expected_kind, "Footnote/cross-reference distinction: " + row["id"])
            self.check(expected_path in targets.get(row["id"], []) if expected_path else not targets.get(row["id"]), "Correct note target or unbound paratext note: " + row["id"])
            if expected_path:
                self.note_units.setdefault(expected_path, []).append(dict(row))
        self.check(sum(not value["text"] for value in self.verses.values()) == 30, "All 30 source-declared omissions retained")
        self.check(sum("-" in path[-1] for path in self.verses) == 5, "All five joined printed verse labels retained")
        self.check(sum(len(rows) for rows in self.fragments.values() if rows[0]["kind"] == "text") == 55286, "All 55,286 scripture fragments contribute exactly once to canonical source verses")
        self.suites.append("all 37,654 complete source verses match stored slices; 2,872 notes, omissions, joined labels and aliases independently checked")

    def get(self, path, status=200):
        self.check(path.startswith("/") and not path.startswith("//"), "HTTP remains loopback")
        started = time.monotonic()
        try:
            response = self.opener.open(Request(self.base + path, headers={"Accept": "text/html"}), timeout=45)
        except HTTPError as error:
            response = error
        with response:
            body = response.read(8 * 1024 * 1024 + 1)
            code, content_type = response.code, response.headers.get("Content-Type", "")
        self.requests.append({"path": path, "status": code, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "elapsedMs": round((time.monotonic() - started) * 1000)})
        self.check(code == status, f"HTTP {code}, expected {status}: {path}")
        self.check(len(body) <= 8 * 1024 * 1024 and "text/html" in content_type, "Bounded HTML response: " + path)
        document = Document(body.decode("utf-8"))
        mains = document.root.find("main")
        self.check(len(mains) == 1, "Exactly one server-rendered main: " + path)
        self.check("temporarily unavailable" not in mains[0].text.lower(), "Reader backend available: " + path)
        return mains[0]

    def compare_card(self, card, path, context):
        expected = self.verses[path]
        refs = card.find(cls="reader-ref")
        self.check(len(refs) == 1 and href(path) in refs[0].links, "One complete canonical verse link: " + context)
        bodies = card.find("p", "reader-text")
        if expected["text"]:
            self.check(len(bodies) == 1 and bodies[0].text == expected["text"], "Exactly one complete unnormalized scripture body: " + context)
            self.check(bodies[0].attrs.get("lang") == "en" and bodies[0].attrs.get("dir") == "ltr", "English body language/direction: " + context)
        else:
            self.check(not bodies and "omitted" in card.text.lower(), "Omission shown without invented scripture: " + context)
        notes = [node.text for group in card.find("details", "reader-notes") for node in group.find("p", "reader-note-text")]
        self.check(notes == expected["notes"], "Inline source notes attached distinctly and exactly: " + context)
        for note in self.note_units.get(path, []):
            self.check(href(["source", note["id"]]) in card.links, "Attached note retains source record link: " + context)
        evidence = card.find("details", "reader-evidence")
        self.check(len(evidence) == 1, "One source evidence block per complete verse: " + context)
        for row in self.fragments[path]:
            self.check(href(["source", row["id"]]) in evidence[0].links, "Each exact source fragment still inspectable: " + context)
        self.http_verses += 1
        self.http_notes += len(notes)

    @staticmethod
    def canonical_path(card):
        refs = card.find(cls="reader-ref")
        if not refs:
            return None
        for link in refs[0].links:
            path = urlparse(link).path
            parts = [unquote(part) for part in path.split("/") if part]
            if len(parts) == 4 and parts[0] == "bible":
                return tuple(parts[1:])
        return None

    def more(self, main):
        links = [node.attrs["href"] for group in main.find(cls="reader-more") for node in group.find("a") if node.text.startswith("Continue ")]
        self.check(len(links) <= 1, "At most one continuation link")
        return links[0] if links else None

    def section(self, path):
        expected, seen, actual, pages, remaining = self.sections[path], set(), [], 0, href(path)
        while remaining:
            self.check(remaining not in seen and pages < 100, "Bounded acyclic chapter pagination: " + href(path))
            seen.add(remaining)
            main = self.get(remaining)
            cards = main.find("article", "reader-passage")
            self.check(0 < len(cards) <= 50, "Chapter pages count complete references, maximum 50: " + remaining)
            for card in cards:
                found = self.canonical_path(card)
                self.check(found is not None and found[:2] == path and found not in actual, "No repeated verse cards, aliases or split-page repeats: " + remaining)
                self.check(found in self.verses, "Chapter displays canonical source markers only: " + str(found))
                self.compare_card(card, found, remaining + "/" + str(found))
                actual.append(found)
            pages += 1
            remaining = self.more(main)
        self.check(actual == expected, "Every canonical verse exactly once, source order, complete chapter: " + href(path))
        self.reconstructions.append({"path": href(path), "pages": pages, "completeVerses": len(actual), "textSha256": sha("".join(self.verses[verse]["text"] for verse in actual)), "notes": sum(len(self.verses[verse]["notes"]) for verse in actual)})

    def http(self):
        # Fixed sentinels plus independent source-derived difficult cases.
        selected = OrderedDict.fromkeys([("GEN", "1"), ("PSA", "3"), ("PSA", "119"), ("S3Y", "1"), ("REV", "22")])
        hardest = sorted(self.fragments, key=lambda path: len(self.fragments[path]), reverse=True)[:3]
        most_notes = sorted(self.verses, key=lambda path: len(self.verses[path]["notes"]), reverse=True)[:3]
        for path in [*hardest, *most_notes, *(path for path in self.verses if not self.verses[path]["text"])]:
            selected[path[:2]] = None
        for path in self.sections if self.args.all_chapters else selected:
            self.section(path)
        for path in OrderedDict.fromkeys([("GEN", "1", "1"), ("PSA", "3", "1"), *hardest, *most_notes,
                                         *(path for path in self.verses if "-" in path[-1])]):
            main = self.get(href(path))
            cards = main.find("article", "reader-passage")
            self.check(len(cards) == 1, "One article for exact complete verse: " + href(path))
            self.compare_card(cards[0], path, href(path))
        for path in OrderedDict.fromkeys(self.aliases):
            main = self.get(href(path))
            cards = main.find("article", "reader-passage")
            self.check(len(cards) == 1 and not cards[0].find("p", "reader-text"), "Numeric alias has one source-declared empty reading: " + href(path))
            self.check("omitted" in cards[0].text.lower() and "combines verses" in cards[0].text.lower(), "Numeric alias explicitly explains grouped source coverage: " + href(path))
        # A term appearing in several pieces of one verse must not produce
        # repeated cards, even when source search and display page boundaries differ.
        for query in ("God", "created", "the", "Elohim", "God created"):
            remaining, paths, source_ids, pages = "/bible?" + urlencode({"q": query}), [], [], 0
            while remaining and pages < self.args.search_pages:
                main = self.get(remaining)
                for card in main.find("article", "reader-passage"):
                    found = self.canonical_path(card)
                    if found is None:
                        refs = card.find(cls="reader-ref")
                        source_links = [link for node in refs for link in node.links if link.startswith("/bible/source/unit_")]
                        self.check(len(source_links) == 1, "Unmapped search hit has one explicit source-record link: " + query)
                        source_id = source_links[0].split("/")[-1]
                        self.check(source_id not in source_ids, "Source search hit appears once across pages: " + source_id)
                        row = self.db.execute("SELECT text FROM units WHERE revision_id=? AND id=?", (self.revision, source_id)).fetchone()
                        bodies = card.find("p", "reader-text")
                        self.check(row is not None and len(bodies) == 1 and bodies[0].text == row["text"] and query in row["text"], "Unmapped search hit retains exact matching source content: " + source_id)
                        mapped = self.db.execute("""SELECT count(*) FROM realizations z JOIN reference_entries e ON e.id=z.reference_id
                                WHERE z.unit_id=? AND e.system='bible-web'""", (source_id,)).fetchone()[0]
                        targeted = self.db.execute("""SELECT count(*) FROM relations r JOIN reference_entries e ON e.id=r.target_reference_id
                                WHERE r.unit_id=? AND e.system='bible-web'""", (source_id,)).fetchone()[0]
                        self.check(not mapped and not targeted, "Scripture/attached-note matches never exposed as fragments: " + source_id)
                        source_ids.append(source_id)
                        self.http_source_records += 1
                        continue
                    self.check(found in self.verses and found not in paths, "Search returns complete unique verses across pages: " + query)
                    self.compare_card(card, found, remaining + "/" + str(found))
                    self.check(query in self.verses[found]["text"] or any(query in note for note in self.verses[found]["notes"]), "Search body/note match explained: " + query)
                    paths.append(found)
                remaining, pages = self.more(main), pages + 1
            if query in ("God", "created", "God created", "Elohim"):
                self.check(("GEN", "1", "1") in paths, "Genesis1:1 complete whether first or second fragment matches: " + query)
            self.searches.append({"query": query, "pages": pages, "uniqueCompleteVerses": len(paths), "unmappedSourceRecords": len(source_ids), "more": bool(remaining)})
        library = self.get("/texts")
        self.check("/iliad" not in library.links and "/aeneid" not in library.links, "Classical model test fixtures excluded from religious-text library")
        for work in ("iliad", "aeneid"):
            self.get("/" + work, 404)
        self.suites.append("actual SSR complete verses, note attachment, poetry, omission/range/printed-number cases, reference pagination and unique complete search results")

    def report(self, failure):
        implementation = ("app/lib/reading-assembler.ts", "app/lib/reading-groups.ts", "components/text-reader.tsx", "app/lib/text-catalog.ts", "app/lib/text-navigation.ts", "app/[text]/page.tsx", "app/[text]/[...reference]/page.tsx")
        return {"status": "failed" if failure else "passed", "verifiedAt": datetime.now(timezone.utc).isoformat(),
                "method": "Independent XML verse-marker traversal; read-only frozen SQLite UTF-16 slices; loopback SSR HTML GET with scripts excluded; Python standard library only; no browser",
                "limits": "No browser layout/hydration, remote or D1/database writes. All 37,654 scripture bodies and 2,872 notes checked against XML locally; HTTP covers the listed chapters/verses/search pages only unless --all-chapters.",
                "revision": getattr(self, "revision", None), "assertions": self.checks, "elapsedSeconds": round(time.monotonic() - self.started, 2),
                "sourceVerseMarkers": len(self.verses), "sourceNotes": len(self.source_notes), "sourceChapters": len(self.sections),
                "sourceScriptureTextSha256": sha("".join(value["text"] for value in self.verses.values())),
                "sourceVerseInventorySha256": sha("\n".join(".".join(path) for path in self.verses)),
                "storedScriptureFragments": sum(len(rows) for rows in self.fragments.values() if rows[0]["kind"] == "text"),
                "numericRangeAliases": len(set(self.aliases)), "httpCompleteVerseComparisons": self.http_verses, "httpAttachedNotes": self.http_notes, "httpUnmappedSourceRecords": self.http_source_records,
                "httpRequestCount": len(self.requests), "suites": self.suites, "completeChapterReconstructions": self.reconstructions, "searches": self.searches,
                "implementationSha256": {path: file_sha(ROOT / path) for path in implementation},
                "inputs": {"scriptSha256": file_sha(Path(__file__)), "sourceSha256": file_sha(self.args.source), "databaseSha256": file_sha(self.args.database)},
                **({"failure": str(failure)} if failure else {}), "http": self.requests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:5175")
    parser.add_argument("--database", type=Path, default=ROOT / "work/corpus-postgres/expanded/union.sqlite")
    parser.add_argument("--source", type=Path, default=ROOT / "work/corpus-model/sources/abrahamic/web.usfx.xml")
    parser.add_argument("--output", type=Path, default=ROOT / "research/corpus-model/complete-verses.json")
    parser.add_argument("--offline-only", action="store_true")
    parser.add_argument("--all-chapters", action="store_true")
    parser.add_argument("--search-pages", type=int, default=5)
    args = parser.parse_args()
    verification, failure = Verification(args), None
    try:
        verification.source()
        verification.storage()
        if not args.offline_only:
            verification.http()
    except Exception as error:
        failure = error
    finally:
        verification.db.close()
    report = verification.report(failure)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("status", "assertions", "sourceVerseMarkers", "sourceNotes", "httpRequestCount", "httpCompleteVerseComparisons", "elapsedSeconds")}))
    if failure:
        print(str(failure), file=sys.stderr)
    return int(failure is not None)


if __name__ == "__main__":
    sys.exit(main())

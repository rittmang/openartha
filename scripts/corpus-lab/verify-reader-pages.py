#!/usr/bin/env python3
"""Verify locally served reader HTML against frozen source data, without a browser.

Requires an already-built local preview and its disposable PostgreSQL backend.
Only loopback HTTP GET requests and read-only SQLite are permitted. HTML checks
inspect server-rendered main content, excluding scripts; source notices inside
expandable details are retained. This does not test browser layout or hydration.
"""

import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sqlite3
import sys
import time
from xml.etree import ElementTree
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urljoin, urlparse
from urllib.request import build_opener, HTTPRedirectHandler, Request


ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ("valmiki-ramayana", "ramcharitmanas", "diamond-sutra")
EXCLUDED = ("iliad", "aeneid", "hebrew-bible", "ashtavakragita")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
SEARCHES = {"bible": "God", "quran": "ٱللَّه"}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def text_hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def href(work, path=()):
    return "/" + work + ("/" + "/".join(quote(part, safe="") for part in path) if path else "")


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []
        self.first_data = True

    @property
    def text(self):
        return "".join(child.text if isinstance(child, Node) else child for child in self.children)

    def has_class(self, name):
        return name in self.attrs.get("class", "").split()

    def find(self, tag=None, cls=None):
        result = []
        if (not tag or self.tag == tag) and (not cls or self.has_class(cls)):
            result.append(self)
        for child in self.children:
            if isinstance(child, Node):
                result.extend(child.find(tag, cls))
        return result

    @property
    def links(self):
        return [node.attrs["href"] for node in self.find("a") if "href" in node.attrs]


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node("document")
        self.stack = [self.root]
        self.ignored = False
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignored = True
            return
        if self.ignored:
            return
        node = Node(tag, attrs)
        self.stack[-1].first_data = False
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignored = False
            return
        if self.ignored:
            return
        for position in range(len(self.stack) - 1, 0, -1):
            if self.stack[position].tag == tag:
                self.stack = self.stack[:position]
                break

    def handle_data(self, data):
        if not self.ignored:
            # HTML parsing removes one LF immediately after these start tags.
            # React SSR intentionally emits an extra LF to compensate. Apply
            # that HTML rule before comparing the actual resulting DOM text.
            if self.stack[-1].tag in ("pre", "textarea", "listing") and self.stack[-1].first_data:
                data = data.removeprefix("\n")
            self.stack[-1].first_data = False
            self.stack[-1].children.append(data)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Audit:
    def __init__(self, args):
        parsed = urlparse(args.base_url)
        if (parsed.scheme not in ("http", "https") or parsed.hostname not in ("localhost", "127.0.0.1", "::1")
                or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
            raise ValueError("Reader audit requires a credential-free loopback base URL")
        self.args, self.started = args, time.monotonic()
        self.base = args.base_url.rstrip("/")
        self.opener = build_opener(NoRedirect())
        self.database = sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)
        self.database.row_factory = sqlite3.Row
        self.database.execute("PRAGMA query_only = ON")
        self.release = json.loads(args.release.read_text())
        self.navigation = json.loads(args.navigation.read_text())
        self.works = {work: entry for work, entry in self.navigation["works"].items()
                      if work not in EXCLUDED}
        self.revisions = {work: next(revision for revision in self.release["revisions"]
                                    if revision["id"] == entry["revision"])
                          for work, entry in self.works.items()}
        self.requests, self.cache, self.catalogues = [], {}, {}
        self.assertions = 0
        self.compared_texts = 0
        self.section_links = 0
        self.reconstructions = []
        self.suites = []

    def check(self, condition, description):
        self.assertions += 1
        if not condition:
            raise AssertionError(description)

    def get(self, path, status=200):
        self.check(path.startswith("/") and not path.startswith("//"), "HTTP path must remain local")
        if path not in self.cache:
            request = Request(self.base + path, headers={"Accept": "text/html"})
            started = time.monotonic()
            try:
                response = self.opener.open(request, timeout=30)
            except HTTPError as error:
                response = error
            with response:
                data = response.read(8 * 1024 * 1024 + 1)
                self.check(len(data) <= 8 * 1024 * 1024, f"Oversized HTML response: {path}")
                self.check("text/html" in response.headers.get("Content-Type", ""), f"Expected HTML: {path}")
                code = response.code
            document = Document(data.decode("utf-8"))
            mains = document.root.find("main")
            self.check(len(mains) == 1, f"Exactly one SSR main element: {path}")
            self.requests.append({"path": path, "status": code, "bytes": len(data),
                                  "sha256": hashlib.sha256(data).hexdigest(),
                                  "elapsedMs": round((time.monotonic() - started) * 1000)})
            self.cache[path] = (code, mains[0], document.root)
        code, main, document = self.cache[path]
        self.check(code == status, f"HTTP status {code}, expected {status}: {path}")
        if status == 200:
            self.check("temporarily unavailable" not in main.text.lower(), f"Reader backend unavailable: {path}")
        return main

    def catalogue(self, work):
        if work not in self.catalogues:
            entry = self.works[work]
            rows = self.database.execute(
                """SELECT e.id,e.path_json FROM realizations z
                   JOIN reference_entries e ON e.id=z.reference_id JOIN units u ON u.id=z.unit_id
                   WHERE z.revision_id=? AND e.work_id=? AND e.system=?
                   ORDER BY u.ordinal,z.ref_ordinal,e.id""", (entry["revision"], work, entry["system"]))
            unique = OrderedDict()
            for row in rows:
                unique.setdefault(row["id"], tuple(json.loads(row["path_json"])))
            self.catalogues[work] = list(unique.values())
        return self.catalogues[work]

    def passage_rows(self, work, path, section=False):
        entry = self.works[work]
        paths = [candidate for candidate in self.catalogue(work)
                 if (tuple(path) == candidate[:len(path)] and len(candidate) > len(path))] if section else [tuple(path)]
        positions = {candidate: position for position, candidate in enumerate(paths)}
        clauses, values = ["z.revision_id=?", "e.work_id=?", "e.system=?"], [entry["revision"], work, entry["system"]]
        if section:
            for index, part in enumerate(path):
                clauses.append("json_extract(e.path_json,?)=?")
                values.extend((f"$[{index}]", part))
        else:
            clauses.append("e.path_json=?")
            values.append(json.dumps(path, separators=(",", ":"), ensure_ascii=False))
        rows = self.database.execute(
            """SELECT u.id,u.ordinal,u.text,u.kind,u.text_checksum,z.state,z.start_offset,z.end_offset,
                      z.ref_ordinal,e.path_json,e.id AS reference_id FROM realizations z
               JOIN reference_entries e ON e.id=z.reference_id JOIN units u ON u.id=z.unit_id
               WHERE """ + " AND ".join(clauses), values).fetchall()
        rows = sorted(rows, key=lambda row: (positions[tuple(json.loads(row["path_json"]))], row["ordinal"], row["ref_ordinal"]))
        result = []
        for row in rows:
            value = dict(row)
            # The persistent offsets are JavaScript UTF-16 code units, not
            # Python code-point indices. Never normalize the source string.
            value["text"] = row["text"].encode("utf-16-le")[row["start_offset"] * 2:row["end_offset"] * 2].decode("utf-16-le")
            value["checksum"] = text_hash(value["text"])
            value["path"] = json.loads(row["path_json"])
            result.append(value)
        if work == "quran" and section:
            basmala = self.database.execute("SELECT * FROM units WHERE revision_id=? AND source_key=?",
                                            (entry["revision"], path[0] + ":basmala")).fetchone()
            if basmala:
                result.insert(0, self.unit_row(basmala))
        return result

    def reading_rows(self, work, path, section=False):
        """Group independently reconstructed source slices into reading cards.

        Bible numbered readings/search have a separate exhaustive verse audit;
        this method covers the other public readers' source-slice composition.
        """
        self.check(work != "bible", "Bible reading semantics belong to verify-complete-verses.py")
        groups = OrderedDict()
        for row in self.passage_rows(work, path, section):
            if "path" not in row:  # Separate Qur'an opening basmala.
                groups[("unit", row["id"])] = row
                continue
            key = tuple(row["path"])
            if key not in groups:
                groups[key] = {**row, "parts": [], "notes": []}
            groups[key]["parts"].append(row)
        for row in groups.values():
            if "parts" not in row:
                continue
            parts = row["parts"]
            row["text"] = "\n".join(part["text"] for part in parts)
            row["checksum"] = text_hash(row["text"])
            row["state"] = ("omitted" if all(part["state"] == "omitted" for part in parts)
                            else "partial" if any(part["state"] == "partial" for part in parts) else "present")
            row["notes"] = [dict(note) for note in self.database.execute(
                """SELECT u.id,u.text FROM relations r JOIN units u ON u.id=r.unit_id
                   WHERE u.revision_id=? AND r.target_reference_id=? AND u.kind='note'
                   ORDER BY u.ordinal,r.ordinal""", (self.works[work]["revision"], row["reference_id"]))]
        return list(groups.values())

    @staticmethod
    def unit_row(row):
        value = dict(row)
        value["checksum"] = value["text_checksum"]
        value["state"] = "present"
        return value

    def unit_rows(self, work, query=None):
        filters, values = "revision_id=?", [self.works[work]["revision"]]
        if query is not None:
            filters += " AND instr(text,?)>0"
            values.append(query)
        return [self.unit_row(row) for row in self.database.execute(
            "SELECT * FROM units WHERE " + filters + " ORDER BY ordinal", values)]

    def rights(self, work, main, context):
        revision = self.revisions[work]
        self.check(revision["attribution"] in main.text, f"Source attribution missing: {context}")
        self.check(revision["source"]["rights"] in main.text, f"Source rights missing: {context}")
        for key in ("url", "rightsUrl"):
            expected = "https://tanzil.net" if work == "quran" and key == "url" else revision["source"][key]
            self.check(expected in main.links, f"Source {key} link missing: {context}")
        if work == "quran":
            notices = [node.text for details in main.find("details", "reader-notice") for node in details.find("pre")]
            self.check(notices == revision["notices"], f"Exact full Tanzil notice missing: {context}")

    def compare(self, work, main, expected, context):
        articles = main.find("article", "reader-passage")
        self.check(len(articles) == len(expected), f"Reading card count differs: {context} ({len(articles)} != {len(expected)})")
        language = self.works[work]["language"]
        direction = "rtl" if language in ("ar", "he") else "ltr"
        for index, (article, source) in enumerate(zip(articles, expected)):
            texts = article.find("p", "reader-text")
            checksums = article.find("code", "checksum")
            expected_checksums = [source["checksum"], *[part["checksum"] for part in source.get("parts", [])]]
            self.check([checksum.text for checksum in checksums] == expected_checksums,
                       f"Reading and fragment checksums differ: {context}/{index}")
            if source["state"] == "omitted":
                self.check(not texts and "source marks the reference as omitted" in article.text,
                           f"Omission marker differs: {context}/{index}")
            else:
                self.check(len(texts) == 1 and texts[0].text == source["text"], f"Exact Unicode differs: {context}/{index}")
                self.check(texts[0].attrs.get("lang") == language and texts[0].attrs.get("dir") == direction,
                           f"Reading language/direction differs: {context}/{index}")
                self.compared_texts += 1
            self.check(href(work, ["source", source["id"]]) in article.links, f"Source-record deep link missing: {context}/{index}")
            for part in source.get("parts", []):
                self.check(href(work, ["source", part["id"]]) in article.links,
                           f"Source-fragment deep link missing: {context}/{index}")
            notes = [node for details in article.find("details", "reader-notes")
                     for node in details.find("p", "reader-note-text")]
            self.check([node.text for node in notes] == [note["text"] for note in source.get("notes", [])],
                       f"Attached source notes differ: {context}/{index}")
            for note in source.get("notes", []):
                self.check(href(work, ["source", note["id"]]) in article.links,
                           f"Note source deep link missing: {context}/{index}")
            if source.get("path"):
                refs = article.find(cls="reader-ref")
                self.check(len(refs) == 1 and href(work, source["path"]) in refs[0].links,
                           f"Numbered reference deep link differs: {context}/{index}")
        self.rights(work, main, context)

    def more(self, main):
        links = [anchor.attrs["href"] for node in main.find(cls="reader-more")
                 for anchor in node.find("a") if anchor.text.startswith("Continue ")]
        self.check(len(links) <= 1, "At most one continuation link")
        return links[0] if links else None

    def paginated(self, work, path, expected, complete=False, page_limit=2):
        remaining, seen, count, offset = path, set(), 0, 0
        while remaining:
            self.check(remaining not in seen, f"Pagination cycle: {path}")
            seen.add(remaining)
            main = self.get(remaining)
            actual_count = len(main.find("article", "reader-passage"))
            self.check(actual_count > 0, f"Empty continuation page: {remaining}")
            self.compare(work, main, expected[offset:offset + actual_count], remaining)
            offset += actual_count
            count += 1
            remaining = self.more(main)
            if not complete and count >= page_limit:
                break
            self.check(count < 1000, "Bounded pagination")
        if complete:
            self.check(offset == len(expected) and remaining is None, f"Incomplete reconstruction: {path}")
            self.reconstructions.append({"path": path, "pages": count, "parts": offset,
                                         "textSha256": text_hash("".join(row["text"] for row in expected))})
        return offset

    def navigation_links(self, main):
        nodes = [node for node in main.find("nav") if node.attrs.get("aria-label") == "Reading navigation"]
        self.check(len(nodes) == 1, "One reading-navigation element")
        return nodes[0].links

    def discovery(self):
        home = self.get("/")
        library = self.get("/texts")
        sources = self.get("/sources")
        data = self.get("/data")
        all_ids = ("gita", *self.works, *PRIVATE)
        self.check(len(all_ids) == 6, "Six dedicated website landing pages")
        for work in all_ids:
            self.check(href(work) in library.links, f"Missing dedicated library page: {work}")
            main = self.get(href(work))
            self.check(bool(main.find("h1")), f"Missing dedicated title: {work}")
            if work in PRIVATE:
                self.check("awaiting" in main.text.lower() and not main.find("p", "reader-text"), f"Private availability page exposes no reading: {work}")
            else:
                self.check(href(work) in home.links, f"Missing homepage discovery link: {work}")
                self.check(f"/api/v3/works/{work}" in data.links, f"Missing global API discovery link: {work}")
                if work != "gita":
                    self.check(href(work) in sources.links, f"Missing global source-edition link: {work}")
        self.check("/api/v3/works" in data.links and "/api-spec/v3/openapi.json" in data.links, "Global V3 discovery/specification links")
        for work, entry in self.works.items():
            main = self.get(href(work))
            self.rights(work, main, href(work))
            sections = entry["sections"]
            groups = list(OrderedDict((section.get("group"), None) for section in sections if section.get("group")))
            if len(groups) > 1:
                actual = [link for node in main.find("ol", "chapter-grid") for link in node.links]
                self.check(actual == [href(work, [group]) for group in groups], f"Book navigation differs: {work}")
                for group in groups:
                    group_main = self.get(href(work, [group]))
                    actual = [link for node in group_main.find("ol", "chapter-grid") for link in node.links]
                    expected = [href(work, section["path"]) for section in sections if section.get("group") == group]
                    self.check(actual == expected, f"Chapter navigation differs: {work}/{group}")
                    self.section_links += len(expected)
            else:
                actual = [link for node in main.find("ol", "chapter-grid") for link in node.links]
                self.check(actual == [href(work, section["path"]) for section in sections], f"Section navigation differs: {work}")
                self.section_links += len(sections)
        for page, main in (("/", home), ("/texts", library), ("/sources", sources), ("/data", data)):
            for work in EXCLUDED:
                self.check(not any(urlparse(link).path in (href(work), f"/api/v3/works/{work}") for link in main.links),
                           f"Removed or hidden work excluded from website discovery: {page}/{work}")
                self.check(work not in main.text.lower(), f"Removed or hidden work name excluded: {page}/{work}")
        self.check(self.section_links == 1505, "All 1,505 retained website public section URLs are linked")
        self.suites.append("all six dedicated landings; three reading works; 84 Bible book indexes; library/home/source/API discovery; all 1,505 section links; removed works and epics excluded")

    def boundaries(self):
        for work, entry in self.works.items():
            # Numbered detail/chapter cards use the layered Gita-style reader.
            # Its exact content and adjacent references are independently checked
            # by scripts/reading-layers/verify-pages.py.
            units = self.unit_rows(work)
            for index in (0, len(units) - 1):
                row = units[index]
                path = href(work, ["source", row["id"]])
                main = self.get(path)
                self.compare(work, main, [row], path)
                adjacent = ([href(work, ["source", units[index - 1]["id"]])] if index else []) + [href(work)]
                if index + 1 < len(units):
                    adjacent.append(href(work, ["source", units[index + 1]["id"]]))
                self.check(self.navigation_links(main) == adjacent, f"Source-record adjacent links differ: {path}")
            self.paginated(work, href(work, ["edition"]), units)
        self.suites.append("first/final raw source records and source-order edition pagination retain exact frozen bodies/checksums and rights")

    def searching(self):
        for work, query in SEARCHES.items():
            empty = self.get(href(work) + "?" + urlencode({"q": "openarthaReaderMissingContent_1"}))
            self.check(not empty.find("p", "reader-text") and "No matches" in empty.text, f"Empty search: {work}")
        for suffix in ("?q=a&q=b", "?q=God&cursor=a&cursor=b", "?cursor=a&cursor=b", "?q=God&cursor=invalid", "?q=" + "a" * 129):
            main = self.get("/bible" + suffix)
            self.check(not main.find("p", "reader-text") and ("try again" in main.text or "1–128" in main.text), f"Malformed query is handled: {suffix}")
        for path in ("/quran/2?cursor=a&cursor=b", "/quran/1?cursor=invalid"):
            main = self.get(path)
            self.check(not main.find("p", "reader-text") and "try again" in main.text, f"Malformed section cursor is handled: {path}")
        self.suites.append("retained readers' empty/repeated/invalid query handling; layered search semantics audited separately")

    def exclusions(self):
        for work in EXCLUDED:
            for path in ([], ["1"], ["1", "1"], ["edition"], ["source", "unit_" + "0" * 64]):
                self.get(href(work, path), 404)
        for work in PRIVATE:
            for path in (["1"], ["edition"], ["source", "unit_" + "0" * 64]):
                self.get(href(work, path), 404)
        for work, entry in self.works.items():
            self.get(href(work, [*entry["sections"][0]["path"], "999999"]), 404)
            self.get(href(work, ["source", "unit_" + "0" * 64]), 404)
        self.get("/not-a-text", 404)
        self.get("/bible/NOT-A-BOOK", 404)
        self.get("/quran/2/basmala", 404)  # Unnumbered paratext is never a fabricated canonical ayah.
        # Existing Gita root/chapter use bundled corpus. Verse/commentary routes
        # can query legacy D1 and are intentionally excluded from this audit.
        self.get("/gita")
        chapter = self.get("/gita/1")
        self.check("/gita/1/1" in chapter.links and "/gita/1/47" in chapter.links, "Existing Gita chapter navigation retained")
        self.suites.append("private/unknown/removed/epic routes return 404; existing Gita root and chapter retained without D1 reads")

    def sitemap(self):
        started = time.monotonic()
        with self.opener.open(Request(self.base + "/sitemap.xml"), timeout=30) as response:
            data = response.read(8 * 1024 * 1024 + 1)
            self.check(response.code == 200 and len(data) <= 8 * 1024 * 1024, "Bounded successful sitemap response")
            self.check("xml" in response.headers.get("Content-Type", ""), "Sitemap XML content type")
        document = ElementTree.fromstring(data)
        paths = [urlparse(node.text).path for node in document.iter() if node.tag.rsplit("}", 1)[-1] == "loc"]
        for work in ("gita", *self.works, *PRIVATE):
            self.check(href(work) in paths, f"Sitemap landing included: {work}")
        for work in EXCLUDED:
            self.check(not any(path == href(work) or path.startswith(href(work) + "/") for path in paths),
                       f"Removed or hidden work excluded from sitemap: {work}")
        for work, entry in self.works.items():
            for section in entry["sections"]:
                self.check(href(work, section["path"]) in paths, f"Sitemap section included: {work}/{section['path']}")
        self.requests.append({"path": "/sitemap.xml", "status": 200, "bytes": len(data),
                              "sha256": hashlib.sha256(data).hexdigest(),
                              "elapsedMs": round((time.monotonic() - started) * 1000)})
        self.suites.append("six landing pages and all 1,505 retained reader sections in sitemap; no removed/epic sitemap routes")

    def run(self):
        self.check(self.navigation["release"] == self.release["id"], "Navigation release pin")
        self.check(file_hash(self.args.database) == self.navigation["inputs"]["databaseSha256"], "Frozen SQLite input digest")
        self.check(file_hash(self.args.release) == self.navigation["inputs"]["releaseSha256"], "Public release input digest")
        self.discovery()
        self.boundaries()
        self.searching()
        self.exclusions()
        self.sitemap()

    def report(self, status, failure=None):
        paths = ["app/[text]/page.tsx", "app/[text]/[...reference]/page.tsx", "components/text-reader.tsx",
                 "components/text-library.tsx", "app/lib/reader-data.ts", "app/lib/reader-worker.ts", "app/lib/reading-groups.ts",
                 "app/lib/text-navigation.ts", "app/lib/text-catalog.ts", "app/page.tsx", "app/layout.tsx", "app/sitemap.ts",
                 "app/sources/page.tsx", "app/data/page.tsx", "app/globals.css"]
        return {
            "status": status, "verifiedAt": datetime.now(timezone.utc).isoformat(),
            "baseUrl": self.base, "release": self.release["id"],
            "method": "Loopback GET HTML; parsed SSR main DOM with scripts excluded; exact frozen SQLite UTF-16 slices; no browser",
            "limits": "Does not test browser layout, hydration, production availability, remote databases or legacy D1 verse/commentary queries. Layered Bible/Quran detail/chapter readings and Quran English/Roman search are covered separately by scripts/reading-layers/verify-pages.py; Bible complete-verse search and aliases by scripts/corpus-lab/verify-complete-verses.py; this audit verifies Bible discovery, all 84 book indexes, raw source records, source-order pagination and query errors.",
            "assertions": self.assertions, "requests": len(self.requests), "exactTextParts": self.compared_texts,
            "sectionLinks": self.section_links, "elapsedSeconds": round(time.monotonic() - self.started, 2),
            "suites": self.suites, "completeReconstructions": self.reconstructions,
            "implementationSha256": {path: file_hash(ROOT / path) for path in paths},
            "inputSha256": {"navigation": file_hash(self.args.navigation), "release": file_hash(self.args.release),
                            "database": self.navigation["inputs"]["databaseSha256"], "script": file_hash(Path(__file__))},
            **({"failure": str(failure)} if failure else {}), "http": self.requests,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:5175")
    parser.add_argument("--database", type=Path, default=ROOT / "work/corpus-postgres/expanded/union.sqlite")
    parser.add_argument("--release", type=Path, default=ROOT / "corpus/releases/expanded-public.json")
    parser.add_argument("--navigation", type=Path, default=ROOT / "corpus/reader-navigation.json")
    parser.add_argument("--output", type=Path, default=ROOT / "research/corpus-model/reader-pages-corrected.json")
    args = parser.parse_args()
    audit = Audit(args)
    failure = None
    try:
        audit.run()
    except Exception as error:
        failure = error
    finally:
        audit.database.close()
    report = audit.report("failed" if failure else "passed", failure)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("status", "assertions", "requests", "exactTextParts", "sectionLinks", "elapsedSeconds")}))
    if failure:
        print(str(failure), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

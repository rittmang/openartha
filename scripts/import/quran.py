#!/usr/bin/env python3
"""Build the Quran's separately attributed reading layers from pinned snapshots.

Default: offline. --fetch obtains the pinned inputs, refusing changed bytes. --check
reconstructs the entire artifact and fails if committed output differs. Arabic remains
in the existing Tanzil revision; this artifact never copies or alters Arabic text.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "work/reading-layers/quran"
OUTPUT = ROOT / "corpus/works/quran/records/quran.json"
TANZIL = ROOT / "work/corpus-model/sources/abrahamic/quran-uthmani.xml"
TANZIL_SHA256 = "203f0f1bf3158b1e5be4ab9f8f6870e570aab6d9a626fe6192a70b75d4afe0fd"

# Independent standard Hafs/Kufan numbered-ayah table. An unnumbered opening
# basmala is not a new ayah: 1:1 is numbered, 9 has no opening basmala, and 27:30
# contains a basmala inside a numbered ayah.
COUNTS = [7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6]

INPUTS = {
    "roman-en.json": ("https://quran-json.risanb.com/transliteration/en/quran.json", "aaf3b88d3ca542a7ced6e31db395aafc267c6d8b3b02ef56814326a4a7baa3c8"),
    "roman-index.json": ("https://quran-json.risanb.com/transliteration/index.json", "5664ae4c729ff100bfe55ec2e4e3d66b90382fd4eaf10403b6e692e688fe537c"),
    "roman-README.md": ("https://raw.githubusercontent.com/risan/quran-json/main/README.md", "e51600adf71d8ae3f694550a2c5ca3163d8bb4bb1b1fbcb578197db318616724"),
    "roman-LICENSE.txt": ("https://raw.githubusercontent.com/risan/quran-json/main/LICENSE.txt", "7abe19ec9bb73b36141b999b861d24ad855e808bafe0f81e84cce28556f6c297"),
    "english-saheeh.xml": ("https://quranenc.com/en/home/d/xml/english_saheeh", "5b1b366710c9dcc969450157181aa755e2057bb35bb2f3224138f02571c09744"),
    "english-rowwad.xml": ("https://quranenc.com/en/home/d/xml/english_rwwad", "0e8a990b056344e6d607f0622854d9ca3fb19875bbc2b9b63a058e69c22f3d5c"),
    "quranenc-terms.html": ("https://quranenc.com/en/home/api", "d075c948934a165c76fc42123569bebbec8fba14fdb79fec499add5b7767c20d"),
}

TERMS = [
    "1. No modification, addition, or deletion of the content.",
    "2. Clearly referring to the publisher and the source (QuranEnc.com).",
    "3. Mentioning the version number when re-publishing the translation.",
    "4. Keeping the transcript information inside the document.",
    "5. Notifying the source (QuranEnc.com) of any note on the translation.",
    "6. Updating the translation according to the latest version issued from the source (QuranEnc.com).",
    "7. Inappropriate advertisements must not be included when displaying translations of the meanings of the Noble Quran.",
]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fetch_inputs(cache):
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in INPUTS.items():
        if (cache / name).is_file() and sha((cache / name).read_bytes()) == expected:
            continue
        # An update must be consciously reviewed and repinned. A moving URL is
        # not permission to silently change a published reading or its rights.
        with tempfile.TemporaryDirectory(dir=cache) as directory:
            temporary = Path(directory) / name
            subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error",
                            "--max-time", "60", url, "--output", str(temporary)], check=True)
            check(sha(temporary.read_bytes()) == expected, f"Upstream changed: {name}; review before repinning")
            temporary.replace(cache / name)


def numbered_keys():
    check(len(COUNTS) == 114 and sum(COUNTS) == 6236, "Invalid independent count table")
    return [f"{s}/{a}" for s, count in enumerate(COUNTS, 1) for a in range(1, count + 1)]


def parse_roman(raw):
    chapters = json.loads(raw)
    check([c["id"] for c in chapters] == list(range(1, 115)), "Roman chapter numbering")
    readings = {}
    for chapter, expected in zip(chapters, COUNTS):
        check(set(chapter) == {"id", "verses"}, "Unexpected Roman chapter fields")
        check([v["id"] for v in chapter["verses"]] == list(range(1, expected + 1)), "Roman ayah numbering")
        for verse in chapter["verses"]:
            check(set(verse) == {"id", "transliteration"}, "Unexpected Roman verse fields")
            value = verse["transliteration"]
            check(isinstance(value, str) and value.strip(), "Empty Roman ayah")
            check(not re.search(r"[\u0600-\u06ff]", value), "Unexpected Arabic in Roman reading aid")
            readings[f'{chapter["id"]}/{verse["id"]}'] = value
    check(list(readings) == numbered_keys(), "Roman verse-key mismatch")
    return readings


def parse_xml(raw, key, version):
    root = ET.fromstring(raw)
    check(root.tag == "translation_root" and [e.tag for e in root] == ["meta", "sura_list"], "Unexpected XML root")
    metadata = {e.tag: e.text for e in root.find("meta")}
    check(list(metadata) == ["title", "language", "id", "source", "url", "updated_at", "check_updates"], "Unaccounted transcript metadata")
    check(metadata["id"] == key and metadata["language"] == "English", "Wrong translation")
    check(metadata["updated_at"].endswith(f"(v{version})"), "Unexpected translation version")
    chapters = list(root.find("sura_list"))
    check([c.attrib for c in chapters] == [{"number": str(s)} for s in range(1, 115)], "XML surah numbering")
    readings, notes = {}, {}
    for chapter, count in zip(chapters, COUNTS):
        check(chapter.tag == "sura", "Unknown chapter element")
        check([v.attrib for v in chapter] == [{"number": str(a)} for a in range(1, count + 1)], "XML ayah numbering")
        for verse in chapter:
            check(verse.tag == "aya" and [e.tag for e in verse] == ["translation", "footnotes"], "Unaccounted XML verse content")
            check(all(not e.attrib and not list(e) for e in verse), "Unaccounted XML content")
            reference = f'{chapter.attrib["number"]}/{verse.attrib["number"]}'
            text, footnotes = verse[0].text, verse[1].text or ""
            check(isinstance(text, str) and text.strip(), f"Empty translation {reference}")
            readings[reference] = text
            if footnotes:
                notes[reference] = footnotes
    check(list(readings) == numbered_keys(), "XML verse-key mismatch")
    # Verify the XML parser did not change any literal CDATA content (for
    # example via XML newline normalization). Empty footnotes are not CDATA.
    literal_texts = [value.decode("utf-8") for value in re.findall(rb"<!\[CDATA\[(.*?)\]\]>", raw, re.S)]
    parsed_texts = []
    for reference, text in readings.items():
        parsed_texts.append(text)
        if reference in notes:
            parsed_texts.append(notes[reference])
    check(literal_texts == parsed_texts, "Literal XML CDATA text changed while parsing")
    return metadata, readings, notes


def verify_tanzil(path):
    raw = path.read_bytes()
    check(sha(raw) == TANZIL_SHA256, "Existing Tanzil snapshot differs")
    root = ET.fromstring(raw)
    check([s.attrib["index"] for s in root] == [str(i) for i in range(1, 115)], "Tanzil surah numbering")
    keys, basmalas = [], []
    opening_text = root[0][0].attrib["text"]
    for sura, count in zip(root, COUNTS):
        check([a.attrib["index"] for a in sura] == [str(i) for i in range(1, count + 1)], "Tanzil ayah counts differ")
        for aya in sura:
            key = f'{sura.attrib["index"]}/{aya.attrib["index"]}'
            keys.append(key)
            if "bismillah" in aya.attrib:
                # Tanzil preserves an initial ba shadda in 95 and 97. Account
                # for that exact pinned orthographic variant without modifying
                # either stored Arabic string or inventing a new Roman witness.
                expected_opening = ("بِّ" + opening_text[2:]) if sura.attrib["index"] in {"95", "97"} else opening_text
                check(aya.attrib["bismillah"] == expected_opening,
                      "Unnumbered basmala differs from its pinned wording")
                basmalas.append(key)
    check(keys == numbered_keys(), "New layers do not cover existing Arabic numbered ayahs")
    check(basmalas == [f"{s}/1" for s in range(2, 115) if s != 9], "Unnumbered basmala boundaries differ")
    return {"sha256": sha(raw), "numberedAyahs": len(keys), "unnumberedBasmalas": len(basmalas)}


def build(cache, tanzil):
    raw = {}
    for name, (_, expected) in INPUTS.items():
        raw[name] = (cache / name).read_bytes()
        check(sha(raw[name]) == expected, f"Input checksum mismatch: {name}")
    terms = raw["quranenc-terms.html"].decode("utf-8")
    check(all(term in terms for term in TERMS), "QuranEnc republication terms differ")
    # The cached provider's English catalog identifies the publisher behind its
    # legacy english_saheeh key. Do not infer authorship solely from that key.
    check("English Translation - Noor International Center" in terms, "Noor attribution missing")
    check("English Translation - Rowwad Translation Center" in terms, "Rowwad attribution missing")
    roman_index = json.loads(raw["roman-index.json"])
    roman_meta = next(e for e in roman_index["editions"] if e["edition"] == "transliteration_en")
    check(roman_meta["chapters"] == 114 and roman_meta["reading"] == roman_meta["verse_ids"] == "hafs", "Roman numbering convention differs")
    check(roman_meta["license"]["status"] == "granted" and "machine-generated" in roman_meta["review"], "Roman license/review differs")
    roman = parse_roman(raw["roman-en.json"])
    noor_meta, english, noor_notes = parse_xml(raw["english-saheeh.xml"], "english_saheeh", "1.1.2-xml.1")
    rowwad_meta, parallel, rowwad_notes = parse_xml(raw["english-rowwad.xml"], "english_rwwad", "1.0.21-xml.1")
    check(len(noor_notes) == 1613 and len(rowwad_notes) == 2216, "Translation note-block coverage differs")
    tanzil_evidence = verify_tanzil(tanzil)

    # Sentinels guard against the common basmala insertion/offset failure, as
    # well as full exact key equality and all 114 chapter-length checks above.
    check(roman["1/1"] == "Bismillāhir-raḥmānir-raḥīm", "Numbered opening basmala missing")
    check(roman["2/1"] == "Alif lām mīm" and english["2/1"] == "Alif, Lām, Meem.[7]", "Surah 2 shifted by an opening basmala")
    check("disassociation" in english["9/1"] and "disassociation" in parallel["9/1"], "Surah 9 shifted")
    check("Solomon" in english["27/30"] and "Solomon" in parallel["27/30"], "Internal basmala verse shifted")
    check(english["114/6"] == 'From among the jinn and mankind."[2017]', "Final ayah differs")

    roman_id, noor_id, rowwad_id = "quran-json-roman-en", "quranenc-english-saheeh", "quranenc-english-rowwad"
    sources = [{
        "id": roman_id, "title": "Roman reading aid — English transliteration with diacritics",
        "author": roman_meta["author"], "language": "ar-Latn", "kind": "transliteration",
        "url": INPUTS["roman-en.json"][0], "rights": roman_meta["license"]["text"],
        "rightsUrl": roman_meta["license"]["url"], "sha256": INPUTS["roman-en.json"][1],
        "review": roman_meta["review"],
        "notices": ["quran-json by Risan Bagja. Roman text reproduced without modification; CC BY-SA 4.0 applies to this reading aid.",
                    "Machine-generated reading aid; not yet reviewed by a qualified reader. It is not a pronunciation or recitation guarantee.",
                    roman_meta["method"]],
        "metadata": roman_meta,
    }]
    rights = "QuranEnc.com permits verbatim republication subject to its Terms and Policies. Retain attribution, transcript metadata, version and update links; preserve all translation text and notes."
    for source_id, filename, author, metadata in [
        (noor_id, "english-saheeh.xml", "Noor International Center", noor_meta),
        (rowwad_id, "english-rowwad.xml", "Rowwad Translation Center", rowwad_meta),
    ]:
        version = re.search(r"\((v[^)]+)\)$", metadata["updated_at"]).group(1)
        common = {
            "author": author, "language": "en", "url": metadata["url"],
            "rights": rights, "rightsUrl": "https://quranenc.com/en/home/api#terms_modal",
            "sha256": INPUTS[filename][1], "review": "Publisher-provided English witness; source numbering verified locally against all 6,236 existing Arabic ayahs; no new theological review.",
            "notices": [f"Published by {author}; source QuranEnc.com. {metadata['id']} {version}.",
                        f"Source updated: {metadata['updated_at']}. Check updates: {metadata['check_updates']}",
                        "Translation and translator notes reproduced without changes. Notes are the translator's annotations, not a separate tafsir edition.",
                        *TERMS],
            "metadata": {"transcript": metadata, "downloadUrl": INPUTS[filename][0], "version": version},
        }
        sources.append({"id": source_id, "title": f"English translation — {author} ({version})", "kind": "translation", **common})
        sources.append({"id": source_id + "-notes", "title": f"Translator notes — {author} ({version})", "kind": "commentary", **common})

    readings = {}
    for key in numbered_keys():
        interpretations = [{"text": parallel[key], "sourceId": rowwad_id, "language": "en", "kind": "translation"}]
        if key in noor_notes:
            interpretations.append({"text": noor_notes[key], "sourceId": noor_id + "-notes", "language": "en", "kind": "commentary"})
        if key in rowwad_notes:
            interpretations.append({"text": rowwad_notes[key], "sourceId": rowwad_id + "-notes", "language": "en", "kind": "commentary"})
        readings[key] = {
            "roman": {"text": roman[key], "sourceId": roman_id, "language": "ar-Latn"},
            "english": {"text": english[key], "sourceId": noor_id, "language": "en"},
            "interpretations": interpretations,
        }
    # An opening is paratext before the first ayah, never an invented ayah 0 or
    # a duplicate numbered 1. The existing Tanzil unit remains the Arabic
    # authority: the companion stores only its source key and independently
    # attributed reading aids. The basmala's wording is also numbered 1:1 (95
    # and 97 retain an initial ba shadda in Tanzil), so reuse those strings,
    # including the translator's note blocks required by the footnote markers.
    openings = {
        str(surah): {
            "sourceKey": f"{surah}:basmala", "referencePath": [str(surah), "1"],
            "context": "chapter-opening", "isUnnumbered": True,
            "reusedFromReference": ["1", "1"],
            "note": "Unnumbered opening basmala. Roman and English witnesses reuse the basmala at 1:1; ayah numbering is unchanged."
                    + (" Tanzil preserves an initial ba shadda here; the Roman aid is a separately sourced witness." if surah in {95, 97} else ""),
            **json.loads(json.dumps(readings["1/1"])),
        }
        for surah in range(2, 115) if surah != 9
    }
    check(len(openings) == 112 and "1" not in openings and "9" not in openings,
          "Unnumbered opening distribution differs")
    result = {"schemaVersion": 1, "work": "quran", "sources": sources,
              "readings": readings, "openings": openings}

    # Check the serialized data contract and every preserved source string,
    # including note blocks and each interpretation's own source attribution.
    source_ids = {s["id"] for s in sources}
    check(len(source_ids) == 5, "Duplicate source IDs")
    for key, reading in result["readings"].items():
        check(reading["roman"]["text"] == roman[key] and reading["english"]["text"] == english[key], f"Primary text loss: {key}")
        entries = reading["interpretations"]
        check(entries[0]["text"] == parallel[key], f"Parallel translation loss: {key}")
        for note_id, notes in [(noor_id + "-notes", noor_notes), (rowwad_id + "-notes", rowwad_notes)]:
            matching = [e for e in entries if e["sourceId"] == note_id]
            check([e["text"] for e in matching] == ([notes[key]] if key in notes else []), f"Note-block loss: {key}/{note_id}")
        check(all(e["sourceId"] in source_ids for e in [reading["roman"], reading["english"], *entries]), "Dangling source attribution")

    evidence = {
        "surahs": 114, "numberedAyahs": len(readings), "romanReadings": len(roman),
        "primaryEnglishTranslations": len(english), "parallelEnglishTranslations": len(parallel),
        "layeredUnnumberedOpenings": len(openings),
        "openingArabicStoredOnlyInExistingTanzilUnits": True,
        "openingWitnessReuseSourceReference": "1/1",
        "openingInitialBaShaddaSurahsPreserved": [95, 97],
        "noorTranslatorNoteBlocks": len(noor_notes), "rowwadTranslatorNoteBlocks": len(rowwad_notes),
        "exactSourceStringsVerified": len(roman) + len(english) + len(parallel) + len(noor_notes) + len(rowwad_notes),
        "arabicSource": tanzil_evidence, "basmalaOffsetSentinels": ["1/1", "2/1", "9/1", "27/30", "114/6"],
        "inputSha256": {name: expected for name, (_, expected) in INPUTS.items()},
        "review": "Numbering and byte preservation verified; Roman source remains machine-generated and unreviewed by a qualified reader.",
    }
    return result, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download missing inputs and reject changed hashes")
    parser.add_argument("--check", action="store_true", help="Compare regenerated output without changing files")
    parser.add_argument("--cache", type=Path, default=CACHE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--tanzil", type=Path, default=TANZIL, help="Existing pinned Arabic snapshot; read only")
    args = parser.parse_args()
    if args.fetch:
        fetch_inputs(args.cache)
    result, evidence = build(args.cache, args.tanzil)
    serialized = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.check:
        check(args.output.read_bytes() == serialized, "Quran layer artifact differs from pinned inputs")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(serialized)
    evidence["artifactSha256"] = sha(serialized)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

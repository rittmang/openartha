#!/usr/bin/env python3
"""Verify the bundled Hebrew font against every imported Hebrew reading.

Run with fonttools and uharfbuzz installed in a disposable Python environment.
This checks actual shaping and .notdef glyphs, without a browser.
"""
import hashlib
import json
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[2]


def main():
    path = ROOT / 'public/fonts/noto-serif-hebrew/NotoSerifHebrew.ttf'
    data = path.read_bytes()
    manifest = json.loads((path.parent / 'source.json').read_text())
    assert hashlib.sha256(data).hexdigest() == manifest['files'][path.name]['sha256']
    cmap = TTFont(path).getBestCmap()
    font = hb.Font(hb.Face(data))
    characters, shaped, lines = set(), 0, 0
    for name in ['bible.json', 'bible-witnesses.json', 'bible-headings.json']:
        document = json.loads((ROOT / 'corpus/works' / name.split('-')[0].split('.')[0] / 'records' / name).read_text())
        entries = list(document.get('readings', {}).values()) + document.get('headings', [])
        for entry in entries:
            for reading in [entry, *entry.get('variants', [])]:
                original = reading.get('original', {})
                if original.get('language') not in ('he', 'arc'):
                    continue
                text = original['text']
                characters.update(ord(char) for char in text if 0x0590 <= ord(char) <= 0x05FF)
                for line in text.splitlines():
                    buffer = hb.Buffer()
                    buffer.add_str(line)
                    buffer.guess_segment_properties()
                    hb.shape(font, buffer)
                    assert all(info.codepoint != 0 for info in buffer.glyph_infos), 'Missing shaped glyph: ' + line
                    lines += 1
                shaped += 1
    assert all(cp in cmap and cmap[cp] != '.notdef' for cp in characters)
    assert 0x05BA in characters and 0x05BA in cmap
    report = {'status': 'passed', 'fontSha256': hashlib.sha256(data).hexdigest(),
              'hebrewCodepoints': len(characters), 'shapedReadings': shaped, 'shapedLines': lines,
              'missingGlyphs': 0, 'holamHaserForVavCovered': True,
              'engine': 'HarfBuzz ' + hb.version_string(), 'browserUsed': False}
    (ROOT / 'research/corpus-model/hebrew-font-verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

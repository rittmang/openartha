# Shared corpus dataset import contract

Each importer exports an async function returning an array of datasets. Run from the repository root. Use built-in Node.js APIs or Python standard library; do not add runtime dependencies. Acquisition is separate from offline import, and saves exact response bytes with a pinned source manifest under `work/corpus-model/sources/`.

```js
{
  id: 'stable-edition-id',
  workId: 'stable-work-id',
  title: 'Edition title',
  tradition: 'structural family',
  language: 'BCP47',
  kind: 'root' | 'translation' | 'commentary',
  source: {
    url: 'actual requested source URL',
    revision: 'pinned commit or upstream version if available',
    sha256: 'hex digest of exact acquired bytes',
    rights: 'rights and redistribution constraints; no invented license',
    rightsUrl: 'source rights evidence URL',
    localPath: 'repo-relative cached raw file',
  },
  metadata: {}, // complete source/catalog metadata; no text bodies hidden here
  records: [{
    key: 'stable source record identity',
    order: 0, // explicit contiguous source order, not lexical ID order
    kind: 'text' | 'heading' | 'paratext' | 'omission' | 'note',
    text: 'exact imported display text; no automatic Unicode normalization',
    reference: { system: 'named-system', path: ['book', 'chapter', 'verse'], label: 'human locator' },
    // reference is optional for unnumbered content
    references: [], // optional extra references: same shape, independent system
    targets: [{ workId: 'gita', system: 'gita-standard', path: ['1','1'], relation: 'translation_of' }],
    // optional links to other content; preserve all grouped targets and omissions
    metadata: {}, // all remaining per-record source/review/provenance/rights data
  }],
}
```

Importers must fail on missing or malformed expected text, duplicate record keys, unaccounted source passages, failed checksums, or unsupported source structure. Record exact imported coverage and parsing limitations in dataset metadata. Keep complete raw bytes even when only a declared reading projection is extracted. Do not claim that raw retention alone proves semantic support for the markup.

Generated output belongs in ignored `work/`. Frozen source and normalized inputs belong under `corpus/works/<work-id>/{sources,records}` with the shared [manifest](../../corpus/README.md). Do not emit corpus bodies, generated SQL or indexes into `app/` or `public/`. No remote D1, deployment, browser use, or production mutation occurs during acquisition/offline import.

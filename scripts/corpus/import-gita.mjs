import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { copyFile, mkdir, mkdtemp, readFile, readdir, rename, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const WORKSPACE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const ROOT = path.join(WORKSPACE, 'work/legacy-gita');
const OUT = path.join(WORKSPACE, 'work/corpus-model/gita');
// Provenance keeps its original relative path; only the input root changes.
const inputPath = relative => path.join(relative.startsWith('.cache/') || relative.startsWith('work/') ? WORKSPACE : ROOT, relative);
const SOURCE_COMMIT = '43dfc8db815d01e15a347ea294b089334cf2aa17';
const CACHE_ROOT = '.cache/commentaries/vedicscriptures-bhagavad-gita';
const ACQUIRED_ROOT = 'work/corpus-model/sources/gita/vedicscriptures-bhagavad-gita';
const SOURCE_REPOSITORY = 'https://github.com/vedicscriptures/bhagavad-gita';
const SOURCE_FILES_DIGEST = '5e6beaafde250e47dafa3548c7cee916d4e6739f17566e96a6c8722d4afc871d';
const SOURCE_LICENSE_DIGEST = '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986';
const TEXT_MARKER = '$gitaText';
const hash = (value) => createHash('sha256').update(value).digest('hex');
const recordDigest = (records) => {
  const digest = createHash('sha256');
  for (const record of records) digest.update(JSON.stringify(record, (_, value) => value && typeof value === 'object' && !Array.isArray(value)
    ? Object.fromEntries(Object.keys(value).sort().map((key) => [key, value[key]])) : value)).update('\n');
  return digest.digest('hex');
};
const without = (value, keys) => Object.fromEntries(Object.entries(value).filter(([key]) => !keys.includes(key)));
const json = async (name) => JSON.parse(await readFile(inputPath(name), 'utf8'));
const numeric = (left, right) => left.localeCompare(right, 'en', { numeric: true });
const reference = (chapter, verse, system = 'gita-standard') => ({ system, path: [String(chapter), String(verse)], label: `${chapter}.${verse}` });
const target = (ref, relation) => {
  assert.match(ref, /^gita\.\d+\.\d+$/);
  const [, chapter, verse] = ref.split('.');
  return { workId: 'gita', system: 'gita-standard', path: [chapter, verse], relation };
};

async function filesBelow(relative) {
  const output = [];
  for (const entry of await readdir(inputPath(relative), { withFileTypes: true })) {
    const name = `${relative}/${entry.name}`;
    if (entry.isDirectory()) output.push(...await filesBelow(name));
    else if (entry.isFile()) output.push(name);
  }
  return output.sort(numeric);
}

async function validateRawSource(relative) {
  const absolute = inputPath(relative);
  const commit = execFileSync('git', ['rev-parse', 'HEAD'], { cwd: absolute, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
  assert.equal(commit, SOURCE_COMMIT, `Wrong source commit ${relative}`);
  const files = (await filesBelow(`${relative}/slok`)).filter((name) => name.endsWith('.json'));
  assert.equal(files.length, 719, `Wrong source file count ${relative}`);
  const entries = [];
  for (const file of files) entries.push(`${path.basename(file)}:${hash(await readFile(inputPath(file)))}`);
  const sourceFilesDigest = hash(entries.join('\n'));
  assert.equal(sourceFilesDigest, SOURCE_FILES_DIGEST, `Pinned source files changed ${relative}`);
  assert.equal(hash(await readFile(path.join(absolute, 'LICENSE'))), SOURCE_LICENSE_DIGEST, `Pinned source license changed ${relative}`);
  return { relative, files, commit, sourceFilesDigest, licenseSha256: SOURCE_LICENSE_DIGEST };
}

async function resolveRawSource(sourceDirectory) {
  if (sourceDirectory) return validateRawSource(sourceDirectory);
  const failures = [];
  for (const relative of [CACHE_ROOT, ACQUIRED_ROOT]) {
    try { return await validateRawSource(relative); }
    catch (error) { failures.push(`${relative}: ${error.message}`); }
  }
  throw new Error(`Pinned Gita source unavailable. Run the explicit acquisition step; offline import never fetches. ${failures.join('; ')}`);
}

/** Explicit acquisition for clean machines; never modifies the existing cache. */
export async function acquireGitaSources() {
  try {
    const existing = await validateRawSource(ACQUIRED_ROOT);
    return { ...without(existing, ['files']), repository: SOURCE_REPOSITORY, sourceUnits: existing.files.length };
  } catch {
    // A missing destination is normal; an existing invalid destination must not
    // be silently overwritten. rename below remains exclusive to our scratch.
    try {
      await readdir(path.join(WORKSPACE, ACQUIRED_ROOT));
      throw new Error(`Existing acquired Gita source is invalid: ${ACQUIRED_ROOT}; preserve it for inspection.`);
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
  }
  const parent = path.join(WORKSPACE, path.dirname(ACQUIRED_ROOT));
  await mkdir(parent, { recursive: true });
  const temporary = await mkdtemp(path.join(parent, '.acquire-'));
  try {
    execFileSync('git', ['init', '--quiet', temporary]);
    execFileSync('git', ['-C', temporary, 'fetch', '--quiet', '--depth=1', SOURCE_REPOSITORY, SOURCE_COMMIT], { env: { ...process.env, GIT_TERMINAL_PROMPT: '0' }, stdio: 'pipe', maxBuffer: 1024 * 1024 });
    execFileSync('git', ['-C', temporary, 'checkout', '--quiet', '--detach', 'FETCH_HEAD']);
    const validation = await validateRawSource(path.relative(WORKSPACE, temporary));
    await rename(temporary, path.join(WORKSPACE, ACQUIRED_ROOT));
    const manifest = { repository: SOURCE_REPOSITORY, revision: SOURCE_COMMIT, sourceUnits: validation.files.length, sourceFilesDigest: validation.sourceFilesDigest, licenseSha256: validation.licenseSha256, localPath: ACQUIRED_ROOT };
    await writeFile(path.join(parent, 'source.json'), `${JSON.stringify(manifest, null, 2)}\n`);
    return manifest;
  } catch (error) {
    await rm(temporary, { recursive: true, force: true });
    throw error;
  }
}

async function buildOriginalDatabase() {
  await mkdir(OUT, { recursive: true });
  // Python's bundled SQLite runs only an isolated copy of checked-in migrations.
  // No Wrangler command, Cloudflare credentials, or remote connection is used.
  execFileSync('python3', ['-c', String.raw`
import hashlib,json,pathlib,sqlite3,sys
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
files=sorted((root/'drizzle').glob('*.sql'))
digest=hashlib.sha256(b''.join(p.name.encode()+b'\0'+p.read_bytes()+b'\0' for p in files)).hexdigest()
stamp=out/'migration-sha256.txt'; dest=out/'original-tables.json'
if not (stamp.exists() and stamp.read_text()==digest and dest.exists()):
 db=out/'original.sqlite'
 if db.exists(): db.unlink()
 con=sqlite3.connect(db); con.row_factory=sqlite3.Row
 for p in files: con.executescript(p.read_text())
 con.commit()
 problems=list(con.execute('PRAGMA foreign_key_check'))
 if problems: raise RuntimeError(str(problems))
 names=[r['name'] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%_fts_%' ORDER BY name")]
 tables={name:[dict(row) for row in con.execute('SELECT * FROM '+name)] for name in names}
 dest.write_text(json.dumps(tables,ensure_ascii=False,separators=(',',':')))
 stamp.write_text(digest)
`, ROOT, OUT], { maxBuffer: 1024 * 1024 });
  return JSON.parse(await readFile(path.join(OUT, 'original-tables.json'), 'utf8'));
}

function sourceInfo(localPath, bytes, options = {}) {
  return {
    url: options.url ?? 'https://github.com/vedicscriptures/bhagavad-gita',
    revision: options.revision ?? SOURCE_COMMIT,
    sha256: hash(bytes),
    rights: options.rights ?? 'GPL-3.0 source dataset; existing source and edition rights metadata retained separately.',
    rightsUrl: options.rightsUrl ?? `https://github.com/vedicscriptures/bhagavad-gita/blob/${SOURCE_COMMIT}/LICENSE`,
    localPath,
  };
}

/**
 * Complete offline Gita preservation adapter for the shared corpus contract.
 * The common model receives all text as records, never opaque JSON text bodies.
 * Preservation templates are migration evidence, not another proposed storage model.
 */
export async function importGitaSources({ sourceDirectory } = {}) {
  await mkdir(OUT, { recursive: true });
  const datasets = [];
  const byId = new Map();
  const textIndex = new Map();
  const pointerById = new Map();
  const sourceObjects = new Map();
  const tables = await buildOriginalDatabase();
  const gita = await json('corpus/gita/gita.json');
  const arnold = await json('corpus/gita-translations/edwin-arnold/translation.json');
  const source = await json('corpus/gita-commentaries/source.json');
  const authors = await json('corpus/gita-commentaries/authors.json');
  assert.equal(gita.verses.length, 700);
  assert.equal(authors.length, 22);
  assert.equal(authors.reduce((sum, author) => sum + author.publicFields.length, 0), 29);
  const dbEditions = new Map(tables.commentary_editions.map((edition) => [edition.id, edition]));
  const dbAuthors = new Map(tables.commentary_authors.map((author) => [author.id, author]));
  const dbSources = new Map(tables.commentary_sources.map((item) => [item.id, item]));
  const chunks = new Map();
  for (const chunk of tables.commentary_unit_chunks) {
    if (!chunks.has(chunk.unit_id)) chunks.set(chunk.unit_id, []);
    chunks.get(chunk.unit_id).push(chunk);
  }
  const gitaSource = sourceInfo('corpus/gita/gita.json', await readFile(path.join(ROOT, 'corpus/gita/gita.json')), {
    url: gita.sources.find((item) => item.id === 'vedic-scriptures').url,
    revision: gita.corpusVersion,
    rights: 'Mixed witnesses: exact original source rights and attribution are preserved in metadata.sources and corpus/gita/rights.json.',
    rightsUrl: 'corpus/gita/rights.json',
  });
  const addDataset = (dataset) => {
    assert(!byId.has(dataset.id), `Duplicate dataset ${dataset.id}`);
    const result = { workId: 'gita', tradition: 'Hindu/Indic', metadata: {}, records: [], ...dataset };
    result.metadata = { ...result.metadata, coverage: result.metadata?.coverage ?? 'Complete declared local source; no automatic Unicode normalization.' };
    datasets.push(result); byId.set(result.id, result); return result;
  };
  const addRecord = (dataset, record) => {
    assert.equal(typeof record.text, 'string');
    const full = { ...record, order: dataset.records.length, metadata: record.metadata ?? {}, targets: record.targets ?? [] };
    const identity = `${dataset.id}\0${record.key}`;
    assert(!pointerById.has(identity), `Duplicate record ${identity}`);
    const pointer = { datasetId: dataset.id, key: record.key };
    pointerById.set(identity, pointer);
    dataset.records.push(full);
    if (!textIndex.has(full.text)) textIndex.set(full.text, pointer);
    return full;
  };
  const rootDatasets = {};
  const representationMetadata = {
    devanagari: { language: 'sa', kind: 'root', script: 'Deva', title: 'Gita canonical Sanskrit' },
    iast: { language: 'sa-Latn', kind: 'root', script: 'Latn', title: 'Gita canonical IAST' },
    english: { language: 'en', kind: 'translation', script: 'Latn', title: 'Gita Telang 1882 translation' },
  };
  for (const [field, metadata] of Object.entries(representationMetadata)) {
    rootDatasets[field] = addDataset({ id: `gita-${field}-${gita.corpusVersion}`, ...without(metadata, ['script']), source: gitaSource,
      metadata: { role: 'current-reading-edition', representation: field, script: metadata.script, sourceCatalog: without(gita, ['verses']), rights: await json('corpus/gita/rights.json') } });
  }
  const variants = addDataset({ id: 'gita-variants-gita-1.0.0-rc.1', title: 'Gita preserved recensional variants', language: 'mul', kind: 'root', source: gitaSource, metadata: { role: 'variant-witnesses' } });
  for (const verse of gita.verses) {
    assert.match(verse.id, /^gita\.\d+\.\d+$/);
    assert.equal(hash(JSON.stringify({ canonicalRef: verse.canonicalRef, representations: verse.representations, variants: verse.variants, provenance: verse.provenance })), verse.checksum, `Canonical passage checksum ${verse.id}`);
    for (const [field, dataset] of Object.entries(rootDatasets)) {
      assert.equal(typeof verse.representations[field], 'string');
      assert(verse.representations[field].length, `Missing ${field} ${verse.id}`);
      addRecord(dataset, { key: verse.id, kind: 'text', text: verse.representations[field], reference: reference(verse.chapter, verse.verse),
        targets: field === 'english' ? [target(verse.id, 'translation_of')] : [],
        metadata: { sourceIdentity: verse.id, representation: field, script: representationMetadata[field].script, ...without(verse, ['representations', 'variants']) } });
    }
    for (let index = 0; index < verse.variants.length; index++) {
      const variant = verse.variants[index];
      for (const field of ['devanagari', 'iast']) addRecord(variants, {
        key: `${verse.id}:variant:${index}:${field}`, kind: 'paratext', text: variant[field],
        reference: { system: 'gita-variant-prelude', path: [String(verse.chapter), String(index + 1), field], label: `Chapter ${verse.chapter} alternative opening (${field})` },
        targets: [target(verse.id, 'variant_of')], metadata: { sourceIdentity: `${verse.id}:variant:${index}`, representation: field, ...without(variant, ['devanagari', 'iast']) },
      });
    }
  }

  // All 719 source JSON files remain queryable in their original numbering.
  const rawValidation = await resolveRawSource(sourceDirectory);
  const rawRoot = rawValidation.relative;
  const rawFiles = rawValidation.files;
  const rawDatasets = new Map();
  const rawManifest = sourceInfo('corpus/gita-commentaries/source.json', await readFile(path.join(ROOT, 'corpus/gita-commentaries/source.json')));
  for (const field of ['slok', 'transliteration']) rawDatasets.set(field, addDataset({
    id: `gita-vedic-source-${field}-${SOURCE_COMMIT}`, title: `Gita raw source ${field}`, language: field === 'slok' ? 'sa' : 'sa-Latn', kind: 'root', source: rawManifest,
    metadata: { role: 'raw-source-representation', sourceSystem: 'gita-vedic-source', sourceCommit: SOURCE_COMMIT },
  }));
  for (const author of authors) for (const field of author.publicFields) {
    const edition = dbEditions.get(`${author.id}-${field}`);
    assert(edition);
    rawDatasets.set(`${author.sourceKey}/${field}`, addDataset({ id: `gita-vedic-raw-${edition.id}-${SOURCE_COMMIT}`, title: `${author.displayName} ${field}: exact raw source`, language: edition.language, kind: edition.content_type, source: rawManifest,
      metadata: { role: 'raw-source-representation', author, edition, sourceSystem: 'gita-vedic-source', sourceCommit: SOURCE_COMMIT } }));
  }
  const rawSourcePointers = new Map();
  const rawCanonicalTargets = new Map();
  for (const unit of tables.commentary_units) if (unit.passage_id) {
    if (!rawCanonicalTargets.has(unit.source_locator)) rawCanonicalTargets.set(unit.source_locator, []);
    rawCanonicalTargets.get(unit.source_locator).push(unit.passage_id);
  }
  const fieldNames = new Set(['slok', 'transliteration', 'ht', 'hc', 'et', 'ec', 'sc']);
  const knownSourceKeys = new Set(['_id', 'chapter', 'verse', 'speaker', 'slok', 'transliteration', ...authors.map((author) => author.sourceKey)]);
  for (const file of rawFiles) {
    const object = await json(file);
    assert(Object.keys(object).every((key) => knownSourceKeys.has(key)), `Unexpected source structure ${file}`);
    for (const author of authors) if (object[author.sourceKey]) assert(Object.keys(object[author.sourceKey]).every((key) => key === 'author' || author.availableFields.includes(key)), `Unaccounted author field ${file} ${author.sourceKey}`);
    sourceObjects.set(file, object);
    for (const [field, dataset] of rawDatasets) {
      const names = field.split('/');
      const text = names.length === 1 ? object[names[0]] : object[names[0]]?.[names[1]];
      if (text === undefined && names[0] === 'prabhu') continue;
      assert.equal(typeof text, 'string', `Missing source ${file} ${field}`);
      const key = `${object._id}:${field}`;
      const locator = `${path.basename(file)}#/${field}`;
      const defaultCanonicalVerse = object.chapter === 13 ? object.verse - 1 : object.verse;
      const defaultCanonicalRef = object.chapter === 13 && object.verse === 1 || object.verse === source.source.expectedChapterCounts[object.chapter - 1]
        ? [] : [`gita.${object.chapter}.${defaultCanonicalVerse}`];
      const canonicalRefs = rawCanonicalTargets.get(locator) ?? (names.length === 1 ? defaultCanonicalRef : []);
      addRecord(dataset, { key, kind: 'text', text, reference: reference(object.chapter, object.verse, 'gita-vedic-source'),
        targets: canonicalRefs.map((ref) => target(ref, dataset.kind === 'translation' ? 'translation_of' : dataset.kind === 'commentary' ? 'commentary_on' : 'source_witness_of')),
        metadata: { sourceIdentity: object._id, sourceLocator: locator, chapter: object.chapter, verse: object.verse, speaker: object.speaker, field, rawChecksum: hash(text) } });
      rawSourcePointers.set(locator, { datasetId: dataset.id, key });
    }
  }

  // Migrations contain paratext and structural facts omitted by public JSONL.
  const currentEditions = new Map();
  for (const edition of tables.commentary_editions) {
    const author = dbAuthors.get(edition.author_id);
    const current = addDataset({ id: `${edition.id}-${edition.corpus_version}`, title: `${author.display_name} (${edition.field_code})`, language: edition.language, kind: edition.content_type,
      source: edition.author_id === 'edwin-arnold' ? sourceInfo('corpus/gita-translations/edwin-arnold/source/pg2388.txt', await readFile(path.join(ROOT, 'corpus/gita-translations/edwin-arnold/source/pg2388.txt')), {
        url: arnold.source.textUrl, revision: arnold.source.sha256, rights: arnold.source.rights, rightsUrl: arnold.source.licenseUrl,
      }) : rawManifest,
      metadata: { role: 'current-reading-edition', author, edition, source: dbSources.get(edition.source_id), sourceManifest: edition.author_id === 'edwin-arnold' ? without(arnold, ['chapters', 'verses', 'notes', 'paratext']) : source } });
    currentEditions.set(edition.id, current);
  }
  const arnoldVerses = new Map(arnold.verses.map((verse) => [verse.id, verse]));
  const orderedUnits = [...tables.commentary_units].sort((a, b) => numeric(a.edition_id, b.edition_id) || a.source_chapter - b.source_chapter || a.source_verse - b.source_verse || numeric(a.id, b.id));
  for (const unit of orderedUnits) {
    const dataset = currentEditions.get(unit.edition_id);
    const parts = (chunks.get(unit.id) ?? []).sort((a, b) => a.chunk_index - b.chunk_index);
    parts.forEach((item, index) => assert.equal(item.chunk_index, index, `Noncontiguous chunks ${unit.id}`));
    const text = parts.map((chunk) => chunk.content).join('');
    assert.equal(hash(text), unit.display_checksum, `Display checksum ${unit.id}`);
    const authored = arnoldVerses.get(unit.id);
    const relation = dataset.kind === 'translation' ? 'translation_of' : 'commentary_on';
    const targets = authored?.alignment?.references?.map((ref) => target(ref, relation)) ?? (unit.passage_id ? [target(unit.passage_id, relation)] : []);
    const record = addRecord(dataset, { key: unit.id, kind: unit.alignment_relation === 'source-omission' ? 'omission' : unit.unit_type === 'passage-commentary' ? 'text' : 'paratext', text,
      ...(unit.passage_id ? { reference: reference(...unit.passage_id.split('.').slice(1)) } : {}),
      references: [reference(unit.source_chapter, unit.source_verse, unit.edition_id === 'edwin-arnold-et' ? 'gita-arnold-canonical-alignment' : 'gita-vedic-source')],
      targets, metadata: { ...unit, sourceIdentity: unit.id, ...(authored ? { original: without(authored, ['content']) } : {}),
        rawSource: rawSourcePointers.get(unit.source_locator) ?? null, chunkLengths: parts.map((chunk) => chunk.content.length) } });
    if (!authored && unit.edition_id !== 'edwin-arnold-et') {
      const raw = record.metadata.rawSource;
      assert(raw, `Missing raw text ${unit.source_locator}`);
      const rawDataset = byId.get(raw.datasetId);
      const rawText = rawDataset.records.find((item) => item.key === raw.key).text;
      assert.equal(hash(rawText), unit.raw_checksum, `Raw checksum ${unit.id}`);
    }
    let offset = 0;
    for (const chunk of parts) {
      if (chunk.content.length) textIndex.set(chunk.content, { datasetId: dataset.id, key: unit.id, start: offset, end: offset + chunk.content.length });
      offset += chunk.content.length;
    }
  }
  assert.equal(tables.commentary_units.length, 21537);

  // The source chapter reading, headings, notes and unaligned paratext are text.
  const arnoldSource = currentEditions.get('edwin-arnold-et').source;
  const arnoldAux = addDataset({ id: 'gita-arnold-source-structure-gita-edwin-arnold-1.0.0', title: 'Arnold source chapters, headings, notes and paratext', language: 'en', kind: 'translation', source: arnoldSource,
    metadata: { role: 'source-reading-structure', sourceNotes: arnold.sourceNotes } });
  const arnoldRaw = await readFile(inputPath(arnoldSource.localPath));
  assert.equal(hash(arnoldRaw), arnold.source.sha256, 'Arnold pinned source checksum');
  addRecord(arnoldAux, { key: 'source:gutenberg-2388', kind: 'text', text: arnoldRaw.toString('utf8'), metadata: { role: 'exact-complete-raw-source', sha256: arnold.source.sha256, source: arnold.source } });
  for (const chapter of arnold.chapters) {
    addRecord(arnoldAux, { key: `${chapter.id}:heading`, kind: 'heading', text: chapter.sourceHeading, reference: { system: 'gita-arnold-chapter', path: [String(chapter.chapter), 'heading'], label: chapter.sourceHeading }, metadata: { sourceIdentity: chapter.id } });
    addRecord(arnoldAux, { key: `${chapter.id}:title`, kind: 'heading', text: chapter.title, metadata: { chapter: chapter.chapter } });
    addRecord(arnoldAux, { key: chapter.id, kind: 'text', text: chapter.text, reference: { system: 'gita-arnold-chapter', path: [String(chapter.chapter)], label: chapter.chapterRef }, metadata: without(chapter, ['text', 'title', 'sourceHeading']) });
    assert.equal(hash(chapter.text), chapter.checksum);
  }
  for (const note of arnold.notes) addRecord(arnoldAux, { key: `note:${note.number}`, kind: 'note', text: note.text, reference: { system: 'gita-arnold-notes', path: [String(note.number)], label: note.marker }, metadata: without(note, ['text']) });
  for (const [index, paratext] of arnold.paratext.entries()) addRecord(arnoldAux, { key: `paratext:${index}`, kind: 'paratext', text: paratext.text, metadata: without(paratext, ['text']) });

  // Historical releases remain independent immutable readings and review states.
  const historicalFiles = (await filesBelow('public/data')).filter((name) => /gita-commentaries-0\.[12]\.0\/.*\.jsonl$/.test(name));
  for (const file of historicalFiles) {
    const version = file.split('/')[2];
    const values = (await readFile(inputPath(file), 'utf8')).trimEnd().split('\n').map((line) => JSON.parse(line));
    sourceObjects.set(file, values);
    for (const value of values) {
      const editionId = value.editionId ?? value.id.split(':')[0];
      const datasetId = `${editionId}-${version}`;
      let dataset = byId.get(datasetId);
      if (!dataset) dataset = addDataset({ id: datasetId, title: `${value.author} historical ${version}`, language: value.language, kind: value.contentType, source: sourceInfo(file, await readFile(inputPath(file))), metadata: { role: 'historical-reading-edition', corpusVersion: version, editionId } });
      assert.equal(hash(value.content), value.checksum, `${file} ${value.id} historical display checksum`);
      addRecord(dataset, { key: value.id, kind: 'text', text: value.content, reference: reference(...value.canonicalRef.split('.').slice(1)), targets: [target(value.canonicalRef, value.contentType === 'translation' ? 'translation_of' : 'commentary_on')], metadata: without(value, ['content']) });
    }
  }

  // Search normalizations are derived readings, not silently normalized originals.
  const search = await json('corpus/gita/search-index.json');
  const searchDataset = addDataset({ id: `gita-search-projections-${gita.corpusVersion}`, title: 'Existing Gita search projections', language: 'mul', kind: 'root', source: gitaSource, metadata: { role: 'derived-search-projections', ...without(search, ['passages']) } });
  for (const [ref, fields] of Object.entries(search.passages)) for (const [field, value] of Object.entries(fields)) {
    addRecord(searchDataset, { key: `${ref}:${field}`, kind: 'text', text: value.normalized, reference: { system: 'gita-search-projection', path: [...ref.split('.').slice(1), field], label: `${ref} ${field}` }, targets: [target(ref, 'search_projection_of')], metadata: { field, ...without(value, ['normalized']) } });
  }

  // This generic reconstruction layer proves that nothing in existing JSON/SQL
  // was discarded; every body is a pointer to a common, queryable text record.
  const bodyFields = new Set(['text', 'content', 'devanagari', 'iast', 'english', 'normalized', ...fieldNames]);
  const encode = (value, key = '') => {
    if (typeof value === 'string') {
      const link = textIndex.get(value);
      if (link && (bodyFields.has(key) || value.length > 80)) return { [TEXT_MARKER]: link };
      if (bodyFields.has(key) && value.length > 0) throw new Error(`Unaccounted text body ${key}: ${value.slice(0, 100)}`);
      return value;
    }
    if (Array.isArray(value)) return value.map((item) => encode(item));
    if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([name, item]) => [name, encode(item, name)]));
    return value;
  };
  const catalog = addDataset({ id: 'gita-preservation-catalog-v1', title: 'Gita source inventories and migration reconstruction maps', language: 'mul', kind: 'root', source: gitaSource,
    metadata: { role: 'migration-preservation', templateFormat: 'Every $gitaText value addresses an actual text record, optionally using JavaScript UTF-16 slice offsets.', sqlTableCounts: Object.fromEntries(Object.entries(tables).map(([name, rows]) => [name, rows.length])), assertions: { canonicalPassages: 700, vedicAuthors: 22, vedicPublicFields: 29, arnoldCanonicalReferences: 700, expectedVedicParatext: 515, sourceCommit: SOURCE_COMMIT } } });
  const inventoryPaths = [...await filesBelow('corpus'), ...await filesBelow('public/data'), ...await filesBelow('drizzle'), ...rawFiles, `${rawRoot}/LICENSE`];
  const inventory = [];
  await mkdir(path.join(OUT, 'assets'), { recursive: true });
  for (const file of inventoryPaths) {
    const bytes = await readFile(inputPath(file));
    const digest = hash(bytes);
    const assetPath = `work/corpus-model/gita/assets/${digest}`;
    await copyFile(inputPath(file), path.join(WORKSPACE, assetPath));
    const format = file.endsWith('.jsonl') ? 'jsonl' : file.endsWith('.json') ? 'json' : 'opaque-source-asset';
    const item = { path: file, bytes: bytes.length, sha256: digest, assetPath, format };
    inventory.push(item);
    if (file.endsWith('/checksums.sha256')) {
      for (const line of bytes.toString('utf8').trim().split('\n')) {
        const match = /^([a-f0-9]{64})\s+(.+)$/.exec(line);
        assert(match, `Malformed release checksum ${file}`);
        assert.equal(hash(await readFile(path.join(ROOT, path.dirname(file), match[2]))), match[1], `Existing release checksum ${file} ${match[2]}`);
      }
    }
    if (format === 'json' || format === 'jsonl') {
      const original = sourceObjects.get(file) ?? (format === 'json' ? JSON.parse(bytes.toString('utf8')) : bytes.toString('utf8').trimEnd().split('\n').map((line) => JSON.parse(line)));
      addRecord(catalog, { key: `file:${file}`, kind: 'note', text: '', metadata: { allowEmpty: true, role: 'reconstruction-map', ...item, template: encode(original) } });
    }
  }
  for (const [name, rows] of Object.entries(tables)) addRecord(catalog, { key: `sql:${name}`, kind: 'note', text: '', metadata: { allowEmpty: true, role: 'reconstruction-map', table: name, rowCount: rows.length, template: encode(rows) } });
  catalog.metadata.inventory = inventory;
  catalog.metadata.coverage = 'Every corpus and public/data file, every checked-in SQL migration, and the pinned 719-file upstream source cache. JSON/JSONL and logical SQLite tables reconstruct semantically; all source artifact bytes are independently archived and hashed. XML/CSV exports are byte-retained, not generalized TEI/XML markup imports.';
  for (const dataset of datasets) {
    dataset.metadata.recordsSha256 = recordDigest(dataset.records);
    dataset.metadata.recordCount = dataset.records.length;
  }
  await writeFile(path.join(OUT, 'source-inventory.json'), `${JSON.stringify(inventory, null, 2)}\n`);
  const summary = { datasets: datasets.length, records: datasets.reduce((sum, dataset) => sum + dataset.records.length, 0), assets: inventory.length, sqlTableCounts: catalog.metadata.sqlTableCounts,
    recordsByRole: Object.fromEntries([...new Set(datasets.map((dataset) => dataset.metadata.role))].map((role) => [role, datasets.filter((dataset) => dataset.metadata.role === role).reduce((sum, dataset) => sum + dataset.records.length, 0)])),
    datasetsByRole: Object.fromEntries([...new Set(datasets.map((dataset) => dataset.metadata.role))].map((role) => [role, datasets.filter((dataset) => dataset.metadata.role === role).length])) };
  await writeFile(path.join(OUT, 'import-summary.json'), `${JSON.stringify(summary, null, 2)}\n`);
  return datasets;
}

/** Reconstruct from datasets retrieved from the tested storage adapter. */
export async function verifyGitaRoundTrip(actualDatasets) {
  const selected = actualDatasets.filter((dataset) => dataset.workId === 'gita');
  const datasetById = new Map(selected.map((dataset) => [dataset.id, dataset]));
  const records = new Map();
  for (const dataset of selected) {
    assert.equal(dataset.records.length, dataset.metadata.recordCount, `Stored record count changed ${dataset.id}`);
    assert.equal(recordDigest(dataset.records), dataset.metadata.recordsSha256, `Stored record integrity changed ${dataset.id}`);
    dataset.records.forEach((record, index) => {
      assert.equal(record.order, index, `Source ordering changed ${dataset.id} ${record.key}`);
      const identity = `${dataset.id}\0${record.key}`;
      assert(!records.has(identity), `Duplicate retrieved identity ${identity}`);
      records.set(identity, record);
      if (record.metadata?.display_checksum) assert.equal(hash(record.text), record.metadata.display_checksum, `Retrieved SQL display checksum ${identity}`);
      if (record.metadata?.rawChecksum && dataset.metadata.role === 'raw-source-representation') assert.equal(hash(record.text), record.metadata.rawChecksum, `Retrieved raw checksum ${identity}`);
    });
  }
  const catalog = datasetById.get('gita-preservation-catalog-v1');
  assert(catalog, 'Missing source reconstruction catalog');
  const decode = (value) => {
    if (Array.isArray(value)) return value.map(decode);
    if (value && typeof value === 'object') {
      if (TEXT_MARKER in value) {
        const item = value[TEXT_MARKER];
        const record = records.get(`${item.datasetId}\0${item.key}`);
        assert(record, `Missing stored text ${item.datasetId} ${item.key}`);
        return item.start === undefined ? record.text : record.text.slice(item.start, item.end);
      }
      return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, decode(item)]));
    }
    return value;
  };
  let filesVerified = 0;
  let sourceAssetsVerified = 0;
  const sqlVerified = {};
  const originalTables = await buildOriginalDatabase();
  for (const item of catalog.metadata.inventory) {
    const originalBytes = await readFile(inputPath(item.path));
    assert.equal(hash(originalBytes), item.sha256, `Original asset changed ${item.path}`);
    const storedBytes = await readFile(path.join(WORKSPACE, item.assetPath));
    assert.equal(hash(storedBytes), item.sha256, `Archived asset changed ${item.path}`);
    assert.equal(storedBytes.length, item.bytes);
    sourceAssetsVerified++;
  }
  for (const record of catalog.records) {
    if (record.key.startsWith('file:')) {
      const file = record.metadata.path;
      const raw = await readFile(inputPath(file), 'utf8');
      const original = record.metadata.format === 'jsonl' ? raw.trimEnd().split('\n').map((line) => JSON.parse(line)) : JSON.parse(raw);
      if (Array.isArray(original)) {
        assert.equal(record.metadata.template.length, original.length, `Source record count ${file}`);
        record.metadata.template.forEach((item, index) => assert.deepEqual(decode(item), original[index], `Source JSON reconstruction failed ${file}:${index}`));
      } else assert.deepEqual(decode(record.metadata.template), original, `Source JSON reconstruction failed ${file}`);
      filesVerified++;
    } else if (record.key.startsWith('sql:')) {
      const name = record.metadata.table;
      assert.equal(record.metadata.template.length, originalTables[name].length, `SQLite row count ${name}`);
      record.metadata.template.forEach((item, index) => assert.deepEqual(decode(item), originalTables[name][index], `SQLite logical table reconstruction failed ${name}:${index}`));
      sqlVerified[name] = record.metadata.template.length;
    }
  }
  assert.equal(Object.keys(sqlVerified).length, Object.keys(originalTables).length);
  const root = selected.filter((dataset) => dataset.metadata.role === 'current-reading-edition' && dataset.metadata.representation);
  assert.equal(root.length, 3);
  for (const dataset of root) assert.equal(dataset.records.length, 700);
  const current = selected.filter((dataset) => dataset.metadata.role === 'current-reading-edition' && dataset.metadata.edition);
  assert.equal(current.length, 30);
  const vedic = current.filter((dataset) => dataset.metadata.edition.author_id !== 'edwin-arnold');
  assert.equal(vedic.length, 29);
  assert.equal(vedic.reduce((sum, dataset) => sum + dataset.records.filter((record) => record.kind === 'paratext').length, 0), 515);
  for (const dataset of current) assert.equal(dataset.records.filter((record) => record.reference).length, 700);
  const arnold = current.find((dataset) => dataset.metadata.edition.author_id === 'edwin-arnold');
  assert.equal(arnold.records.filter((record) => record.kind === 'omission').length, 16);
  const multi = arnold.records.filter((record) => record.targets.length > 1);
  assert(multi.length > 0, 'Arnold grouped targets disappeared');
  for (const dataset of vedic) for (const record of dataset.records.filter((item) => item.kind === 'text')) {
    assert.match(record.metadata.alignment_status, /human review pending/);
    assert(!record.metadata.original?.firstReview, 'Vedic machine validation was promoted to independent review');
  }
  for (const record of arnold.records.filter((item) => item.reference)) {
    assert.equal(record.metadata.original.firstReview.reviewKind, 'independent-model-review');
    assert.equal(record.metadata.original.firstReview.secondReview, 'pending');
  }
  const report = { status: 'passed', datasetsVerified: selected.length, recordsVerified: records.size, sourceAssetsVerified, jsonDocumentsReconstructed: filesVerified, sqlTablesReconstructed: sqlVerified,
    canonicalRepresentations: { sanskrit: 700, iast: 700, telang: 700 }, currentVedicFields: vedic.length, vedicParatext: 515,
    arnold: { canonicalReferences: 700, omissions: 16, groupedRecords: multi.length, notes: 37, chapters: 18 },
    limits: ['Checks verify preservation and structure, not expert correctness or a new independent human review.', 'XML/CSV source bytes are archived; this adapter does not claim generic XML/TEI apparatus semantics.', 'Review metadata is preserved exactly; existing machine/model/human labels are not upgraded.'] };
  await writeFile(path.join(OUT, 'verification-report.json'), `${JSON.stringify(report, null, 2)}\n`);
  return report;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const datasets = await importGitaSources();
  const report = await verifyGitaRoundTrip(datasets);
  process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
}

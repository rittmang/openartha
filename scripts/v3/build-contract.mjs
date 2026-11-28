import { mkdir, writeFile } from 'node:fs/promises';

const string = { type: 'string' }, integer = { type: 'integer', minimum: 0 };
const object = (properties, required = Object.keys(properties), extra = false) => ({ type: 'object', properties, required, additionalProperties: extra });
const ref = (name) => ({ $ref: `#/$defs/${name}` });
const array = (items) => ({ type: 'array', items });
const links = { type: 'object', properties: { self: string, root: string }, required: ['self', 'root'], additionalProperties: { type: ['string', 'null'] } };
const resourceLinks = { type: 'object', additionalProperties: string };
const openObject = { type: 'object', additionalProperties: true };
const path = { type: 'array', minItems: 1, maxItems: 16, items: { type: 'string', minLength: 1, maxLength: 128 } };
const checksum = { type: 'string', pattern: '^[a-f0-9]{64}$' };
const state = { enum: ['unmapped', 'omitted', 'partial', 'split', 'present'] };
const defs = {
  Meta: object({ apiVersion: { const: '3.0.0-preview.1' }, release: object({ id: string, checksum }),
    selection: openObject, offsetUnit: { const: 'utf16-code-unit' }, normalization: { const: 'none' },
    resolution: object({ state, parts: integer, mappedReferences: integer, requestedReferences: integer }),
    coverage: { enum: ['mapped-descendants', 'selected-reference'] }, searchProfile: { const: 'unicode-literal-substring-v1' },
    sources: array(object({ revisionId: string, url: string, attribution: string, notices: array(string) }, ['revisionId'], true)),
  }, ['apiVersion', 'release', 'selection', 'offsetUnit', 'normalization']),
  Discovery: object({ contract: string, status: { const: 'preview' }, capabilities: array(string), limits: openObject,
    search: openObject, documentation: string, licensePolicy: string }),
  Release: object({ id: string, checksum, corpusChecksum: checksum, workCount: integer, versionCount: integer, revisionCount: integer,
    status: { const: 'preview' }, publication: string }),
  ReferenceEntry: object({ id: string, path, ordinal: integer, refOrdinal: integer, anchorIndex: integer }, ['id', 'path', 'ordinal', 'refOrdinal']),
  ReferenceSystem: object({ id: string, title: string, components: array(string), sectionDepths: array(integer), anchorRevision: string, referenceCount: integer,
    storage: { const: 'database' }, anchorRevisions: array(string), firstReference: ref('ReferenceEntry') },
  ['id', 'title', 'components', 'sectionDepths', 'anchorRevision', 'referenceCount']),
  Work: object({ id: string, title: string, originalTitle: string, language: string, defaultVersion: string, defaultSystem: string,
    referenceSystems: array(ref('ReferenceSystem')), links: resourceLinks, coverage: {} },
  ['id', 'title', 'originalTitle', 'language', 'defaultVersion', 'defaultSystem', 'referenceSystems', 'links']),
  RevisionSummary: object({ id: string, versionId: string, datasetId: string, workId: string, title: string, language: string,
    kind: string, checksum, recordCount: integer, current: { type: 'boolean' }, links: resourceLinks,
    source: openObject, attribution: string, notices: array(string), coverage: {}, firstReference: object({ system: string, path }) },
  ['id', 'versionId', 'datasetId', 'workId', 'title', 'language', 'kind', 'checksum', 'recordCount', 'current', 'links']),
  Reference: object({ id: string, path, ordinal: integer, refOrdinal: integer, workId: string, system: string, links: resourceLinks, anchorIndex: integer },
  ['id', 'path', 'ordinal', 'refOrdinal', 'workId', 'system', 'links']),
  Unit: object({ id: string, revisionId: string, sourceKey: string, ordinal: integer, kind: string, text: string, checksum,
    metadata: openObject, extras: openObject, links: resourceLinks }),
  Part: object({ referenceId: string, position: integer, unitId: string, revisionId: string, unitOrdinal: integer, mappingOrdinal: integer,
    state: { enum: ['omitted', 'partial', 'present'] }, via: { enum: ['realization', 'relation'] }, predicate: { type: ['string', 'null'] },
    descriptor: openObject, start: integer, end: integer, text: string, checksum, unitChecksum: checksum, metadata: openObject,
    versionId: string, links: resourceLinks }),
  Problem: object({ type: { type: 'string', format: 'uri' }, title: string, status: { type: 'integer', minimum: 400, maximum: 599 },
    detail: string, instance: string, code: string, apiVersion: { const: '3.0.0-preview.1' }, release: string }),
};
const mappingBase = { id: string, ordinal: integer, reference: object({ id: string, workId: string, system: string, path }), descriptor: openObject };
defs.Realization = object({ ...mappingBase, role: { enum: ['primary', 'additional'] }, state: { enum: ['omitted', 'partial', 'present'] }, start: integer, end: integer });
defs.Target = object({ ...mappingBase, predicate: string });
defs.Mapping = { oneOf: [ref('Realization'), ref('Target')] };
defs.RevisionDetail = object({ ...defs.RevisionSummary.properties, source: openObject, metadata: openObject, header: openObject }, [...defs.RevisionSummary.required, 'source', 'metadata', 'header']);
const envelopes = {
  discovery: ref('Discovery'), release: ref('Release'), works: array(ref('Work')), work: ref('Work'),
  versions: array(ref('RevisionSummary')), revisions: array(ref('RevisionSummary')), revision: ref('RevisionDetail'),
  systems: array(ref('ReferenceSystem')), references: array(ref('Reference')), reference: ref('Reference'),
  units: array(ref('Unit')), unit: ref('Unit'), mappings: array(ref('Mapping')), passages: array(ref('Part')), search: array(ref('Unit')),
};
for (const [key, data] of Object.entries(envelopes)) defs[key] = object({ data, meta: ref('Meta'), links });
defs.passages.properties.meta = { ...defs.Meta, required: [...defs.Meta.required, 'resolution', 'coverage'] };
defs.search.properties.meta = { ...defs.Meta, required: [...defs.Meta.required, 'searchProfile'] };
const id = 'https://openartha.rittmang.xyz/api-spec/v3/schema.json';
const schema = { $schema: 'https://json-schema.org/draft/2020-12/schema', $id: id, $defs: defs };
const parameter = (name, description, schema = string) => ({ name, in: 'query', description, schema });
const parameters = {
  release: parameter('release', 'Immutable release ID; omission resolves to the current release once per request.'),
  format: parameter('format', 'Overrides Accept. Errors always use application/problem+json.', { enum: ['json', 'markdown'] }),
  limit: parameter('limit', 'Page size, bound into the cursor.', { type: 'integer', minimum: 1, maximum: 100, default: 20 }),
  cursor: parameter('cursor', 'Opaque continuation returned by links.next. Other selections and page size must remain identical.', { type: 'string', maxLength: 2048 }),
  revision: parameter('revision', 'Published immutable revision ID belonging to the selected version; default is its current revision in the release.'),
  system: parameter('system', 'Declared reference system ID; default is work.defaultSystem.'),
  path: { ...parameter('path', 'JSON array of 1–16 nonempty string components, each at most 128 UTF-16 code units. Exact, case-sensitive, no normalization.'), content: { 'application/json': { schema: path } } },
  scope: parameter('scope', 'section selects mapped descendants at a declared sectionDepth, not a claim of complete edition text.', { enum: ['exact', 'section'], default: 'exact' }),
  q: { ...parameter('q', 'Exact Unicode literal substring; no normalization, wildcard syntax, stemming or tokenization. Maximum 128 UTF-16 code units (stricter than JSON Schema codepoint maxLength). No NUL.', { type: 'string', minLength: 1, maxLength: 128, pattern: '^[^\\u0000]*$' }), required: true },
  version: parameter('version', 'Optional single version filter for related readings. revision requires version; default is all current versions in this release.'),
};
delete parameters.path.schema;
const routes = [
  ['', 'discovery', [], 'Discover the reading API'],
  ['/releases/{releaseId}', 'release', [], 'Inspect the immutable release'],
  ['/works', 'works', ['limit', 'cursor'], 'List works in release order'],
  ['/works/{work}', 'work', [], 'Inspect work and reference defaults'],
  ['/works/{work}/versions', 'versions', ['limit', 'cursor'], 'List current reading versions in manifest order'],
  ['/works/{work}/versions/{version}/revisions', 'revisions', ['limit', 'cursor'], 'List published revisions in manifest order'],
  ['/works/{work}/versions/{version}/revisions/{revisionId}', 'revision', [], 'Inspect source, rights and original review metadata'],
  ['/works/{work}/reference-systems', 'systems', ['limit', 'cursor'], 'List declared reference systems'],
  ['/works/{work}/references', 'references', ['system', 'path', 'scope', 'limit', 'cursor'], 'Resolve or list references in declared source order'],
  ['/works/{work}/references/{referenceId}', 'reference', ['system'], 'Inspect abstract reference and neighboring citations'],
  ['/works/{work}/versions/{version}/passages', 'passages', ['revision', 'system', 'path', 'scope', 'limit', 'cursor'], 'Read citation mappings with whole-resolution state'],
  ['/works/{work}/versions/{version}/units', 'units', ['revision', 'limit', 'cursor'], 'Read all units in source ordinal order, including unnumbered text'],
  ['/works/{work}/versions/{version}/units/{unitId}', 'unit', ['revision'], 'Read a complete source unit with previous/next navigation'],
  ['/works/{work}/versions/{version}/units/{unitId}/references', 'mappings', ['revision', 'limit', 'cursor'], 'List unit realizations by refOrdinal'],
  ['/works/{work}/versions/{version}/units/{unitId}/targets', 'mappings', ['revision', 'limit', 'cursor'], 'List unit relation targets by ordinal'],
  ['/works/{work}/related', 'passages', ['system', 'path', 'version', 'revision', 'limit', 'cursor'], 'Read current or pinned related edition mappings'],
  ['/works/{work}/versions/{version}/search', 'search', ['revision', 'q', 'limit', 'cursor'], 'Search one revision with the unicode-literal-substring-v1 profile'],
];
const paths = {};
for (const [route, shape, keys, summary] of routes) {
  const selected = ['release', 'format', ...keys].map((key) => structuredClone(parameters[key]));
  if (shape === 'passages') selected.find((p) => p.name === 'path').required = true;
  for (const name of route.matchAll(/\{([^}]+)\}/g)) selected.push({ name: name[1], in: 'path', required: true, schema: { type: 'string', minLength: 1, maxLength: 256 } });
  const headers = Object.fromEntries(['ETag', 'Content-Location', 'X-Corpus-Release', 'X-API-Version', 'Cache-Control', 'Vary'].map((key) => [key, { schema: string }]));
  paths[`/api/v3${route}`] = {
    get: { operationId: `get_${shape}_${Object.keys(paths).length}`, summary, parameters: selected,
      responses: {
        200: { description: 'Successful reading envelope. Empty lists and empty text are valid. See resolution state.', headers,
          content: { 'application/json': { schema: { $ref: `./schema.json#/$defs/${shape}` } }, 'text/markdown': { schema: { type: 'string', description: 'Same JSON envelope, pretty-printed in a fenced json block.' } } } },
        304: { description: 'Matching If-None-Match; no body.', headers },
        default: { description: 'RFC 9457 error. 400 invalid input; 404 unknown selection; 405 unsupported method; 406 media; 413 oversized complete response; 414 URI; 422 section exceeding 10,000 references; 503 database or integrity failure. Errors are no-store.', content: { 'application/problem+json': { schema: { $ref: `./schema.json#/$defs/Problem` } } } },
      } },
    head: { summary: `Headers for: ${summary}`, parameters: selected, responses: { 200: { description: 'Same status and headers as GET; no body.' }, default: { description: 'Same error status as GET; no body.' } } },
    options: { summary: 'CORS preflight', parameters: selected.filter((p) => p.in === 'path'), responses: { 204: { description: 'GET, HEAD, OPTIONS permitted; Access-Control-Allow-Origin: *.' } } },
  };
}
const openapi = { openapi: '3.1.2', jsonSchemaDialect: 'https://json-schema.org/draft/2020-12/schema',
  info: { title: 'OpenArtha reading API', version: '3.0.0-preview.1', description: 'Generic reading core over immutable corpus releases. Preview. Public editions and exact coverage are declared by the release manifest; private research editions are excluded. Historical Gita release remains addressable. Unknown or repeated query parameters are rejected. UTF-16 offsets; no Unicode normalization. No write API.' },
  servers: [{ url: '/' }], paths };
await mkdir('public/api-spec/v3', { recursive: true });
await writeFile('public/api-spec/v3/schema.json', `${JSON.stringify(schema, null, 2)}\n`);
await writeFile('public/api-spec/v3/openapi.json', `${JSON.stringify(openapi, null, 2)}\n`);
console.log(`Built ${routes.length} OpenAPI routes and ${Object.keys(defs).length} reusable schemas.`);

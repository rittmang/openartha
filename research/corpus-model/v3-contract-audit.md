# V3 contract audit

Date: 2026-11-14. Contract: `3.0.0-preview.1`.

Independent review of `app/lib/v3/`, the route handlers, the release generator, the OpenAPI/JSON Schema generator and the API documentation. This review accessed no production service, D1, credentials or browser. The only database-backed requests went through the existing disposable local Worker preview at `http://localhost:5175`.

Result: the concrete issues found in this review are resolved. No remaining material blocker was found within this review's scope. This is a preview-contract assessment, not publication approval or a claim of complete support for every textual tradition.

## Findings and resolutions

| Finding | Original reproduction or consequence | Resolution verified |
| --- | --- | --- |
| JSON-null cursor escaped input validation | `/api/v3/works?cursor=bnVsbA` returned 503 instead of an invalid-cursor response. | Cursor parsing requires a non-null object; direct-handler and local Worker requests return 400. |
| Release identity omitted public projection choices | Changing defaults, the publication allowlist or navigation order changed the manifest under the same immutable release URL. | Release ID hashes the complete public manifest payload. The portable export has its separate `corpusChecksum`. Recomputed both identity and checksum independently. |
| Incomplete section coverage reported present | One present mapping for two requested references produced `present`. | Any partly mapped selection reports `partial`; wholly unmapped and wholly omitted selections retain distinct states. Tested present and omitted parts with missing references. |
| Revision detail accepted undocumented pagination | A revision resource accepted `?limit=0&cursor=garbage` and ignored both parameters. | Detail resources reject these parameters before opening a database connection; revision lists retain pagination. |
| Discovery documentation link was unserved | `/docs/api/v3` identified a repository document without a corresponding served route. | Discovery points to `/api-spec/v3/openapi.json`; following it in the local Worker returns 200. |
| Response schemas accepted incomplete mapping/state data | A mapping without offsets/state or predicate validated; passages without resolution and search without its profile also validated. | Realization and target schemas require their respective fields and are exclusive through `oneOf`. Passage metadata requires resolution/coverage; search metadata requires its profile. Negative schema checks pass. |
| Search schema did not reject NUL | The runtime rejected input that its request schema permitted. | The published search pattern rejects NUL. The description explicitly distinguishes the runtime UTF-16 limit from JSON Schema's code-point limit. |

## Verification

- **45 focused source/schema checks passed:** complete-manifest identity/checksum recomputation, malformed cursor handling, revision-detail validation without database access, section-state cases, strict Ajv compilation of every schema definition, valid/invalid mapping variants, and required operation-specific metadata.
- **24 local Worker HTTP checks passed:** discovery, works, references, a real Sanskrit passage, its complete source unit and mapping endpoints; actual response validation against the published schemas; external-origin CORS; `Vary: Accept`; served OpenAPI link; weak conditional ETag returning 304; HEAD; and malformed cursor returning 400.
- Read-only inspection confirmed parameterized, schema-qualified SQL; read-only repeatable-read transactions; transaction-local SQL/lock timeouts; verified remote TLS; per-request client cleanup; no named prepared statements; explicit published-revision selection; complete returned-text checksums; and UTF-16 span boundaries.
- An additional local frozen-corpus inventory check found no published reference missing from the selected navigation anchors: canonical 700, Vedic source 719, Arnold alignment 718. This inspected the already-restored local SQLite artifact only.

Audited release: `release_c011b22330af97a6d9b1489612a5a14f974dbd28abb6558062a58c3d950f6d28`.

Manifest checksum: `be8f3b24b0b7063c434366a7a9b2a512284632429ed083e29b5929037d205658`.

## Limits

This focused audit does not replace the separate full-corpus preservation, cross-tradition fixture and independent HTTP verification. It performed no hosted PostgreSQL compatibility/performance check, production load test, deployment or historical-backup/retention exercise. Search is a bounded, unindexed literal-substring operation. Section responses are mapping occurrences, with source-unit identity retained; they are not concatenated chapter text. Only allowlisted Gita reading revisions are published. Other traditions remain local fixtures, and the original preservation datasets remain stored without becoming public reading editions. V1/V2 and their D1 configuration remain outside this implementation's new read path.

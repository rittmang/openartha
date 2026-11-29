# Tool boundaries

Use pnpm commands in [CONTRIBUTING.md](../CONTRIBUTING.md) for routine validation. Full corpus bodies, generated SQL, exports, caches and database fixtures belong in ignored `work/`; none of these tools is a runtime dependency.

- `corpus/`: six-table model, base-source adapters, portable storage, inventory validation and archive restoration. `build-derived.mjs` writes reproducible Gita search/TEI scratch files. Source acquisition is explicit; offline imports do not fetch.
- `import/`: companion-source generators and independent source tests, plus manifest-driven COPY package preparation and guarded PostgreSQL import. Work-specific sources/locks are under `corpus/works/<id>/sources/`.
- `corpus-postgres/`: the existing schema, initial preservation/expansion operators and local rehearsals. Shared import connection safeguards live in `safety.py`; one-time work-removal commands have been retired.
- `publication/`: read-only master parity, offline HTML/JSON compilation, output verification, B2 staging and local artifact serving.
- `v3/`: contract generation and bounded API fixture checks. HTTP audit tools require an explicitly supplied local/staged origin; they are not automatic post-deployment probes.
- `review/<work-id>/`: source parsers and independent alignment/review tooling. Generated review packets go to ignored `work/`; completed review evidence remains under `research/`. See [review tools](review/README.md).
- `api/`: independent V1/V2 compatibility audits against pinned exports. See [local audit usage](api/README.md).

Keep executable tools out of the `scripts/` root. `pnpm repository:validate` checks this placement, resolved runtime imports, bounded metadata catalogues, public-asset boundaries and maintained documentation links. The regular corpus validation and test commands include it. `pnpm corpus:validate` additionally derives and checks the Gita inputs, current commentary records and TEI; per-work validators live beside the shared corpus inventory tools.

The initial Gita adapter preserved the D1-era corpus and all of its historical exports exactly. Replaying that migration is an exceptional audit operation, not the workflow for a new work or correction. Run `pnpm corpus:restore-legacy` to recover its pinned input tree from **local Git history** into `work/legacy-gita/`; the adapter reads that isolated tree. Upstream source acquisition is still explicit. Historical file paths remain stable source identities. The normal app build and tests never restore this tree or execute D1 SQL.

The Ramayana/Manas structural replay uses the original multi-source lock retained with [its research evidence](../research/corpus-model/README.md). Research-only sources are not automatically approved corpus inputs. New work and edition inputs must use `corpus/works/<work-id>/sources/`, rather than adding source locks beside executable tools.

For publication or historical download audits, `pnpm corpus:restore-downloads` downloads only immutable checksummed B2 objects into `work/archives/gita-downloads/`. `pnpm exec node scripts/corpus/downloads.mjs` checks existing local bodies without network access. The publisher refuses missing/changed bodies. It never fetches mutable URLs or adds those bodies to the app bundle.

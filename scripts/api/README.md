# Compatibility API audits

`audit-compatibility.mjs` independently compares the Gita V1/V2 APIs with checksum-pinned original exports. Restore those offline reference bodies with `pnpm corpus:restore-downloads` before use.

```sh
pnpm exec node scripts/api/audit-compatibility.mjs \
  --base-url http://localhost:5175 \
  --output work/api/compatibility-audit.json
```

The origin is always explicit. Use an already-running local Worker preview for routine verification. This tool is never an automatic post-deployment check. The V3 contract and its independent fixture/HTTP audits live under `scripts/v3/`.

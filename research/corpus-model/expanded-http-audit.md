# Expanded V3 source and HTTP verification

The independent local audit passed. It compared every field of all **87,958 non-Gita units across 16 revisions** with the frozen, read-only SQLite union, and independently checked the pinned source XML/JSON. No browser, production credentials, D1, or hosted database connection was used.

| Local publication profile | Units compared | Ordered reference entries | Reference systems | Passage selections | Exact passage parts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Public | 67,329 | 84,239 | 21 | 109 | 13,968 |
| Research | 20,629 additional private units | 154,603, including the public catalogs again | 29 | 179 | 27,869 |

The full run completed 923,669 assertions, plus 135,311 assertions in the separate independent raw-source auditor, with 4,331 successful HTTP GETs. All expected publication denials passed. Every returned unit's text, checksum, source key, source order, kind, metadata, and extras matched direct SQL. Tests also covered full reference pagination/order, previous/next links, source-specific exact and section slices, related content, multilingual literal search, source rights, and the full verbatim Tanzil notice in JSON and Markdown.

The full audit and focused navigation follow-up were rerun successfully after the final hosted-driven SQL optimization. The final full run took 352.07 seconds; its receipt replaces the earlier successful run, and the focused receipt pins this final full receipt.

The raw-source extension checked every supplied Valmiki group (18,761), line (38,043), and every source block (1,074) in all seven Ramcharitmanas files, including every derived meter, chaupai-line, and printed-label span. The combined source audits verified all 23 pinned source and evidence files.

After the Manas passage links were changed to select their own kanda's revision, a separate audit of the final handlers passed **967 assertions in 123 HTTP requests**. It followed the first and last reference of every Manas system in all seven kandas (56 selections), compared the resulting exact slices/checksums to SQL, checked public default and pinned cache policies, research `private, no-store` including conditional responses, and rechecked public denials of research-only works.

Receipts and reproducible auditors:

- [Full machine-readable receipt](expanded-http-audit.json) and [independent auditor](../../scripts/v3/audit-expanded-http.py).
- [Final navigation/cache receipt](final-navigation-http-audit.json) and [independent auditor](../../scripts/v3/audit-navigation-http.py). This receipt pins the full receipt and the final API/HTTP source hashes.
- [Source scope and rights review](expanded-source-review.md).

Run against the two disposable local handlers:

```sh
python3 scripts/v3/audit-expanded-http.py --research-base http://127.0.0.1:4318/api/v3
python3 scripts/v3/audit-navigation-http.py
```

This verifies the stated pinned sources and their API representation. It does not certify scholarly completeness or cross-edition equivalence. Ruth and the Greek/Latin imports retain their declared partial scopes; Valmiki covers the supplied GRETIL critical-edition body; the Manas source omits opening invocations and has unresolved text provenance. CBETA, Valmiki, and Manas remain restricted to the local research publication profile under the current publication policy. The Gita has its own earlier independent source/HTTP receipt; this expanded audit does not replace it.

# Page Open Graph images

Status: using the shared card. Per-page cards were explored and then dropped.

## Decision

Every page uses `public/og.png`, the existing 1200×630 OpenArtha card. A page-specific image would have to be painted while publishing, about 45,000 JPEGs and a few gigabytes of bucket storage, because the Workers Free plan allows 10ms of CPU per request and cannot draw the card on demand.

## Why the shared card was missing

The root layout already declared `/og.png`. Production does not use that layout metadata. Published HTML is built in `scripts/publication/render.tsx`, and that head had no `og:image`. Gita chapter and verse metadata also set `images` to an empty list, which removed the inherited image on any request that reached Next.

The publication head now emits `og:image`, its width, height, and alt, plus a Twitter large-image card, all pointing at `https://openartha.rittmang.xyz/og.png`. Chapter and verse metadata point at the same file instead of clearing it. Other pages inherit the layout image.

The card appears in shared links after the next publication. It is already the file served at `/og.png`.

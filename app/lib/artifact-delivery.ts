import { createHash } from 'node:crypto';
import pin from '../../corpus/publication/active.json' with { type: 'json' };
import { wantsMarkdown, publicHeaders } from './http.ts';
import { sharedSocialImageVersion } from './shared-social-image.ts';

const digest = (value: unknown) => createHash('sha256').update(JSON.stringify(value)).digest('hex');
export function artifactFor(request: Request): { key: string; api: boolean; work?: string } | undefined {
  const url = new URL(request.url), path = url.pathname.replace(/\/$/, '') || '/';
  if (request.method !== 'GET' && request.method !== 'HEAD') return;
  if (request.headers.has('rsc') || url.searchParams.has('_rsc')) return;
  const reading = path.match(/^\/api\/reader\/([a-z][a-z0-9-]{0,63})\/(.+)$/);
  if (reading) {
    const parts = reading[2].split('/');
    if (parts.length > 16 || parts.some(p => !/^[A-Za-z0-9._~-]{1,128}$/.test(p))) return;
    const scope = url.searchParams.get('scope');
    if (scope && scope !== 'exact' && scope !== 'section' || url.searchParams.getAll('scope').length > 1) return;
    if (!scope && !['bible','quran'].includes(reading[1])) return;
    const exact = scope ? scope === 'exact' : parts.length === (reading[1] === 'bible' ? 3 : 2);
    const query: Record<string,string> = { path: JSON.stringify(parts), scope: exact ? 'exact' : 'section', limit: exact ? '1' : '50', layers: '1' };
    if ([...url.searchParams.keys()].some(k => k !== 'cursor' && k !== 'scope') || url.searchParams.getAll('cursor').length > 1 || exact && url.searchParams.has('cursor')) return;
    if (url.searchParams.has('cursor')) query.cursor = url.searchParams.get('cursor')!;
    return { key: 'read/' + digest([reading[1], 'passages', Object.entries(query).sort(([a],[b]) => a.localeCompare(b))]) + '.json', api: true, work: reading[1] };
  }
  if (path.startsWith('/data/')) {
    if (url.search || path.includes('..') || /%2f|%5c/i.test(path)) return;
    return { key: 'downloads' + path, api: false, work: 'gita' };
  }
  if (/^\/api\/v2\/commentaries\/authors\/[a-z0-9-]+\/chapters\/\d+$/.test(path)) {
    const format = wantsMarkdown(request) ? 'markdown' : 'json';
    return { key: `api/${digest([path, format])}.${format === 'markdown' ? 'md' : 'json'}`, api: true, work: 'gita' };
  }
  if (/^\/api\/v[12]\/(?:passages\/gita|works\/gita\/passages)\/\d+\/\d+$/.test(path)) {
    const format = wantsMarkdown(request) ? 'markdown' : 'json';
    const canonical = path.replace(/\/works\/gita\/passages\//, '/passages/gita/');
    return { key: `api/${digest([canonical, format])}.${format === 'markdown' ? 'md' : 'json'}`, api: true, work: 'gita' };
  }
  const html = /^\/(?:gita(?:\/(?:\d+(?:\/\d+)?|commentaries(?:\/[a-z0-9-]+(?:\/\d+)?)?))?|bible(?:\/[A-Z0-9]+(?:\/\d+(?:\/[\d-]+)?)?)?|quran(?:\/\d+(?:\/\d+)?)?|texts|commentaries|sources|data|methodology|valmiki-ramayana|ramcharitmanas|diamond-sutra)?$/.test(path);
  const futureReading = /^\/[a-z][a-z0-9-]{0,63}(?:\/[A-Za-z0-9._~-]{1,128}){0,16}$/.test(path) && !/^\/(api|_next|commentaries)(?:\/|$)/.test(path) && !/\/(edition|source)(?:\/|$)/.test(path);
  if (!html && !futureReading) return;
  const entries = [...url.searchParams.entries()];
  if (entries.some(([k]) => k !== 'cursor') || entries.length > 1) return;
  return { key: `html/${digest([path, entries.sort(([a],[b]) => a.localeCompare(b))])}.html`, api: false, work: path.split('/')[1] || undefined };
}

export function createArtifactDelivery(options: { origin?: string; release?: string; fetch?: typeof fetch; cache?: Cache; waitUntil?: (promise: Promise<unknown>) => void; rewriteHtml?: (response: Response) => Response } = {}) {
  const origin = options.origin || pin.origin;
  const get = options.fetch || fetch;
  return async (request: Request): Promise<Response | undefined> => {
    const optionsRequest = request.method === 'OPTIONS';
    const selected = artifactFor(optionsRequest ? new Request(request.url, { method: 'GET', headers: request.headers }) : request);
    if (!selected) return;
    if (selected.api && optionsRequest) return new Response(null, { status: 204, headers: { Allow: 'GET, HEAD, OPTIONS', 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS', 'Access-Control-Allow-Headers': 'Accept, If-None-Match', 'Cache-Control': 'no-store' } });
    if (optionsRequest) return;
    const workPins: Record<string,string> = pin.workReleases;
    const release = options.release || (selected.work && Object.hasOwn(workPins, selected.work) && workPins[selected.work]) || pin.release;
    const source = `${origin}/pub/${release}/${selected.key}`;
    const rewriteHtml = selected.key.startsWith('html/') ? options.rewriteHtml : undefined;
    const cacheKey = new Request(source + '?delivery=decoded-stream-v2' + (rewriteHtml ? `&html=${sharedSocialImageVersion}` : ''), { method: 'GET' });
    let response: Response | undefined;
    try { response = await options.cache?.match(cacheKey); } catch { /* A cache outage still permits an origin read. */ }
    if (!response) {
      try { response = await get(source, { headers: { 'Accept-Encoding': 'gzip' }, cf: { cacheEverything: true, cacheTtl: 31536000 } } as RequestInit); }
      catch { return failure(request, 503, selected.api); }
      if (!response.ok) return failure(request, response.status === 404 ? 404 : 503, selected.api);
      if (Number(response.headers.get('content-length')) > pin.maxObjectBytes) return failure(request, 503, selected.api);
      const sourceEtag = response.headers.get('x-bz-info-sha256') ? `"${response.headers.get('x-bz-info-sha256')}"` : response.headers.get('etag') || `"${release}-${selected.key.split('/').at(-1)}"`;
      const stored = new Response(response.body, { headers: { 'Content-Type': response.headers.get('content-type') || 'application/octet-stream',
        ETag: rewriteHtml ? `W/${sourceEtag.replace(/^W\//, '').replace(/"$/, `-${sharedSocialImageVersion}"`)}` : sourceEtag,
        'Cache-Control': 'public, max-age=31536000, immutable', 'X-Content-Type-Options': 'nosniff' } });
      response = rewriteHtml ? rewriteHtml(stored) : stored;
      if (options.cache && options.waitUntil) options.waitUntil(options.cache.put(cacheKey, response.clone()).catch(() => {}));
    }
    const headers = new Headers(response.headers);
    // Fetch exposes a decoded stream even when the origin headers describe
    // stored gzip bytes. Cache and return that stream without stale encoding
    // or length headers; no corpus parsing or buffering is involved.
    headers.delete('Content-Encoding');
    headers.delete('Content-Length');
    // Public page URLs can select a newer pin after deployment. Immutable
    // cache keys are internal to the CDN, never year-long browser page caches.
    headers.set('Cache-Control', 'public, max-age=60, must-revalidate');
    headers.set('X-Publication', release);
    if (/^\/api\/v[12]\//.test(new URL(request.url).pathname)) { for (const [key,value] of Object.entries(publicHeaders)) if (key.startsWith('x-')) headers.set(key,value); }
    if (selected.api) { headers.set('Access-Control-Allow-Origin', '*'); headers.set('Vary', 'Accept'); headers.set('Access-Control-Expose-Headers', 'ETag, X-Publication'); }
    const matches = request.headers.get('if-none-match')?.split(',').some(v => v.trim() === '*' || v.trim().replace(/^W\//,'') === headers.get('etag')?.replace(/^W\//,''));
    return new Response(matches || request.method === 'HEAD' ? null : response.body, { status: matches ? 304 : 200, headers });
  };
}
function failure(request: Request, status: number, api: boolean) {
  return new Response(request.method === 'HEAD' ? null : api ? JSON.stringify({ error: { code: status === 404 ? 'NOT_FOUND' : 'CORPUS_UNAVAILABLE', message: status === 404 ? 'Unknown reading.' : 'The published reading is temporarily unavailable.' } }) : status === 404 ? 'Reading not found.' : 'The published reading is temporarily unavailable. Please try again shortly.', {
    status, headers: { 'Content-Type': api ? 'application/json; charset=utf-8' : 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', ...(status === 503 ? { 'Retry-After': '30' } : {}), ...(api ? { 'Access-Control-Allow-Origin': '*' } : {}) },
  });
}

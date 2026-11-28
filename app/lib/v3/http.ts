import { ApiError, CONTRACT, MAX_RESPONSE, currentRelease, hash, publicReleases, requireValue, resolveRelease } from './core.ts';
import { createApi } from './api.ts';
import type { OpenReader, Release } from './types.ts';

export function representation(request: Request): 'json' | 'markdown' {
  const format = new URL(request.url).searchParams.get('format');
  if (format !== null) {
    requireValue(format === 'json' || format === 'markdown', 400, 'INVALID_FORMAT', 'format must be json or markdown.');
    return format;
  }
  const ranges = (request.headers.get('accept') || '*/*').split(',').map((entry, index) => {
    const [media, ...parameters] = entry.trim().toLowerCase().split(';').map((s) => s.trim());
    const qValues = parameters.filter((p) => p.startsWith('q=')).map((p) => p.slice(2));
    const valid = qValues.length <= 1 && (!qValues.length || /^(?:0(?:\.\d{0,3})?|1(?:\.0{0,3})?)$/.test(qValues[0]));
    return { media, q: valid ? Number(qValues[0] ?? 1) : 0, index };
  });
  const score = (mime: string) => {
    const [type] = mime.split('/');
    const matches = ranges.filter((r) => [mime, `${type}/*`, '*/*'].includes(r.media))
      .map((r) => ({ ...r, specificity: r.media === mime ? 2 : r.media === '*/*' ? 0 : 1 }))
      .sort((a, b) => b.specificity - a.specificity || a.index - b.index);
    return matches[0]?.q || 0;
  };
  const json = score('application/json'), markdown = score('text/markdown');
  requireValue(json > 0 || markdown > 0, 406, 'NOT_ACCEPTABLE', 'Supported representations are application/json and text/markdown.');
  return markdown > json ? 'markdown' : 'json';
}

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, HEAD, OPTIONS',
  'Access-Control-Allow-Headers': 'Accept, If-None-Match',
  'Access-Control-Expose-Headers': 'ETag, Content-Location, X-Corpus-Release, X-API-Version, Retry-After',
  'X-Content-Type-Options': 'nosniff',
};
export function createHandler(open: OpenReader, fallback: Release = currentRelease, available: readonly Release[] = fallback === currentRelease ? publicReleases : [fallback]) {
  const api = createApi(open, fallback, available);
  return async (request: Request): Promise<Response> => {
    let release = fallback;
    const common = { ...cors, 'X-API-Version': CONTRACT, 'X-Corpus-Release': release.id, Vary: 'Accept' };
    const head = request.method === 'HEAD';
    try {
      if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...common, Allow: 'GET, HEAD, OPTIONS', 'Cache-Control': 'no-store' } });
      requireValue(request.method === 'GET' || head, 405, 'METHOD_NOT_ALLOWED', 'Use GET, HEAD or OPTIONS for the reading API.');
      const url = new URL(request.url);
      release = resolveRelease(url, fallback, available);
      common['X-Corpus-Release'] = release.id;
      const format = representation(request), payload = await api(url);
      const json = JSON.stringify(payload, null, format === 'markdown' ? 2 : undefined);
      // Markdown is a lossless fenced JSON envelope, with the same schema and metadata.
      const body = format === 'markdown' ? `# OpenArtha API V3\n\n\`\`\`json\n${json}\n\`\`\`\n` : json;
      const size = new TextEncoder().encode(body).length;
      requireValue(size <= MAX_RESPONSE, 413, 'RESPONSE_TOO_LARGE', 'The complete response exceeds 1 MiB. Request a smaller page; individual units are never truncated.');
      const etag = `"${hash(body)}"`;
      const headers = { ...common, 'Content-Type': `${format === 'json' ? 'application/json' : 'text/markdown'}; charset=utf-8`,
        'Content-Location': payload.links.self!, ETag: etag,
        'Cache-Control': release.access === 'local-research' ? 'private, no-store' : url.searchParams.has('release') || url.pathname.includes('/releases/')
          ? 'public, max-age=31536000, immutable' : 'public, max-age=60',
      };
      const matches = request.headers.get('if-none-match')?.split(',').some((v) => v.trim() === '*' || v.trim().replace(/^W\//, '') === etag);
      if (matches) return new Response(null, { status: 304, headers });
      return new Response(head ? null : body, { headers: { ...headers, 'Content-Length': String(size) } });
    } catch (error) {
      const problem = error instanceof ApiError ? error : new ApiError(503, 'CORPUS_UNAVAILABLE', 'The selected corpus release is temporarily unavailable.');
      const body = JSON.stringify({ type: `https://openartha.rittmang.xyz/problems/${problem.code.toLowerCase().replaceAll('_', '-')}`,
        title: problem.code, status: problem.status, detail: problem.message, instance: new URL(request.url).pathname,
        code: problem.code, apiVersion: CONTRACT, release: release.id });
      return new Response(head ? null : body, { status: problem.status, headers: { ...common,
        'Content-Type': 'application/problem+json; charset=utf-8', 'Cache-Control': 'no-store',
        'Content-Length': String(new TextEncoder().encode(body).length),
        ...(problem.status === 405 ? { Allow: 'GET, HEAD, OPTIONS' } : {}),
        ...(problem.status === 503 ? { 'Retry-After': '30' } : {}),
      } });
    }
  };
}

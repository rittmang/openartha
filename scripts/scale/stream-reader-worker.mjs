// Capacity experiment only: a generic streamer for already-published readings.
// No corpus imports, PostgreSQL connections, HTML rendering or body parsing.
const fail = (status, message) => new Response(message, {
  status, headers: { 'Cache-Control': 'no-store', 'Content-Type': 'text/plain; charset=utf-8' },
});

export default {
  async fetch(request, env) {
    if (!['GET', 'HEAD'].includes(request.method)) return fail(405, 'Use GET or HEAD.');
    const url = new URL(request.url);
    let parts;
    try { parts = url.pathname.slice(1).split('/').map(decodeURIComponent); }
    catch { return fail(400, 'Malformed path.'); }
    const [work, ...reference] = parts;
    if (url.pathname.length > 512 || !/^[a-z][a-z0-9-]{0,63}$/.test(work)
      || reference.length < 2 || reference.length > 4
      || reference.some((part) => !/^[A-Za-z0-9-]{1,32}$/.test(part))) return fail(404, 'Unknown reading.');
    if ([...url.searchParams.keys()].some((key) => key !== 'release') || url.searchParams.getAll('release').length > 1) return fail(400, 'Invalid selection.');
    const pinned = url.searchParams.get('release');
    if (pinned !== null && !/^[a-f0-9]{64}$/.test(pinned)) return fail(400, 'Invalid release.');
    try {
      // This bounded per-work pointer replaces an application-wide catalogue.
      const pointer = await env.READINGS.get(`catalog/${work}.json`);
      if (!pointer) return fail(404, 'Unknown work.');
      if (pointer.size > 2048) return fail(503, 'Invalid publication pointer.');
      const manifest = await pointer.json();
      if (manifest.work !== work || !manifest.public || !/^[a-f0-9]{64}$/.test(manifest.release)) return fail(503, 'Invalid publication pointer.');
      const release = pinned || manifest.release;
      const key = `published/${work}/${release}/${reference.join('/')}.html`;
      const page = request.method === 'HEAD' ? await env.READINGS.head(key) : await env.READINGS.get(key);
      if (!page) return fail(404, 'Unknown reading.');
      const headers = new Headers();
      page.writeHttpMetadata(headers);
      headers.set('ETag', page.httpEtag);
      headers.set('Content-Length', String(page.size));
      headers.set('X-Corpus-Release', release);
      headers.set('X-Content-Type-Options', 'nosniff');
      headers.set('Cache-Control', pinned ? 'public, max-age=31536000, immutable' : 'public, max-age=60');
      const tags = request.headers.get('If-None-Match')?.split(',').map((tag) => tag.trim().replace(/^W\//, ''));
      if (tags?.some((tag) => tag === '*' || tag === page.httpEtag)) return new Response(null, { status: 304, headers });
      // Forward the body stream; never buffer or rebuild the reading here.
      return new Response(request.method === 'HEAD' ? null : page.body, { headers });
    } catch {
      return fail(503, 'Published reading temporarily unavailable.');
    }
  },
};

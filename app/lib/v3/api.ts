import { CONTRACT, currentRelease, cursorContext, makeCursor, MAX_SECTION_REFERENCES, pageLimit, parsePath, publicReleases, readCursor, requireValue, resolveRelease } from './core.ts';
import * as repository from './repository.ts';
import type { OpenReader, ReferenceEntry, ReferenceSelection, ReferenceSystem, Release, Revision, Session, Work } from './types.ts';

export function createApi(open: OpenReader, fallback: Release = currentRelease, available: readonly Release[] = fallback === currentRelease ? publicReleases : [fallback]) {
  return async (url: URL) => {
    const params = url.searchParams;
    const release = resolveRelease(url, fallback, available);
    requireValue(url.pathname.length <= 2048 && url.search.length <= 8192, 414, 'URI_TOO_LONG', 'The request URI exceeds the supported limit.');
    let segments: string[];
    try { segments = url.pathname.replace(/\/$/, '').split('/').slice(3).map(decodeURIComponent); }
    catch { requireValue(false, 400, 'INVALID_PATH', 'Malformed URL encoding.'); }
    requireValue(segments.every((s) => s.length > 0 && s.length <= 256 && s.isWellFormed()), 400, 'INVALID_PATH', 'Invalid resource identifier.');
    let session: Session | undefined;
    const verified = new Set<string>();
    const reader = async (revisions: Revision[] = []) => {
      const connected = (session ??= await open(release)).reader;
      const pending = revisions.filter((r) => !verified.has(r.id));
      if (pending.length) {
        const rows = await connected.query('SELECT id,checksum,edition_id,record_count FROM openartha.revisions WHERE id=ANY($1::text[])', [pending.map((r) => r.id)]);
        requireValue(rows.length === pending.length && pending.every((revision) => rows.some((row) => row.id === revision.id
          && row.checksum === revision.checksum && row.edition_id === revision.datasetId && Number(row.record_count) === revision.recordCount)),
        503, 'CORPUS_INTEGRITY', 'The selected revision is missing or inconsistent.');
        pending.forEach((r) => verified.add(r.id));
      }
      return connected;
    };
    const link = (path: string, values: Record<string, string | number | undefined> = {}) => {
      const q = new URLSearchParams({ release: release.id });
      for (const [key, value] of Object.entries(values)) if (value !== undefined) q.set(key, String(value));
      if (params.has('format')) q.set('format', params.get('format')!);
      return `/api/v3${path}?${q}`;
    };
    const self = (overrides: Record<string, string | number | undefined> = {}) => {
      const q = new URLSearchParams(params);
      q.set('release', release.id);
      for (const [key, value] of Object.entries(overrides)) { if (value === undefined) q.delete(key); else q.set(key, String(value)); }
      return `${url.pathname}?${q}`;
    };
    const allowed = (...keys: string[]) => {
      const permitted = new Set(['release', 'format', ...keys]);
      const seen = new Set<string>();
      for (const key of params.keys()) {
        requireValue(permitted.has(key) && !seen.has(key), 400, 'INVALID_QUERY', `Unknown or repeated query parameter: ${key}.`);
        requireValue(params.get(key) !== '', 400, 'INVALID_QUERY', `Query parameter ${key} cannot be empty.`);
        seen.add(key);
      }
    };
    let selection: Record<string, unknown> = {};
    let sources: Record<string, unknown>[] = [];
    const envelope = (data: unknown, links: Record<string, string | null> = {}, extra: Record<string, unknown> = {}) => ({ data,
      meta: { apiVersion: CONTRACT, release: { id: release.id, checksum: release.checksum }, selection,
        offsetUnit: release.offsetUnit, normalization: release.normalization, ...(sources.length ? { sources } : {}), ...extra },
      links: { self: self(), root: link(''), ...links } });
    const context = (operation: string, filters: unknown) => cursorContext(release, operation, { filters, limit: pageLimit(params) });
    const list = <T>(values: T[], operation: string, filters: unknown, extra: Record<string, unknown> = {}) => {
      const limit = pageLimit(params), ctx = context(operation, filters), cursor = readCursor(params.get('cursor'), ctx);
      requireValue(!cursor || cursor.length === 1 && typeof cursor[0] === 'number', 400, 'INVALID_CURSOR', 'Invalid list position.');
      const offset = cursor ? Number(cursor[0]) : 0;
      requireValue(offset <= values.length, 400, 'INVALID_CURSOR', 'List position is outside the selected list.');
      return envelope(values.slice(offset, offset + limit), {
        next: offset + limit < values.length ? self({ cursor: makeCursor(ctx, [offset + limit]) }) : null,
      }, extra);
    };
    const workView = (work: Work) => ({ ...work, referenceSystems: work.referenceSystems.map(({ references, ...s }) => ({ ...s, referenceCount: references?.length ?? s.referenceCount! })),
      links: { self: link(`/works/${work.id}`), versions: link(`/works/${work.id}/versions`), references: link(`/works/${work.id}/references`, { system: work.defaultSystem }) } });
    const revisionBase = (work: Work, revision: Revision) => `/works/${work.id}/versions/${revision.versionId}`;
    const revisionView = (work: Work, revision: Revision) => ({ ...revision, links: {
      self: link(`${revisionBase(work, revision)}/revisions/${revision.id}`),
      units: link(`${revisionBase(work, revision)}/units`, { revision: revision.id }),
      passages: link(`${revisionBase(work, revision)}/passages`, { revision: revision.id, system: revision.firstReference?.system || work.defaultSystem,
        path: JSON.stringify(revision.firstReference?.path || work.referenceSystems.find((s) => s.id === work.defaultSystem)!.references?.[0]?.path
          || work.referenceSystems.find((s) => s.id === work.defaultSystem)!.firstReference!.path) }),
    } });
    const referenceView = (work: Work, system: string, reference: ReferenceEntry) => {
      const catalogue = work.referenceSystems.find((s) => s.id === system)!;
      // A catalogue assembled from separate source sections must link each
      // reference to the edition that actually contains it (e.g. all 7 kāṇḍas).
      const anchor = catalogue.anchorRevisions?.[reference.anchorIndex || 0];
      const reading = release.revisions.find((r) => r.workId === work.id && (anchor
        ? r.id === anchor : r.versionId === work.defaultVersion && r.current))!;
      return { ...reference, workId: work.id, system,
        links: { self: link(`/works/${work.id}/references/${reference.id}`, { system }),
          passage: link(`/works/${work.id}/versions/${reading.versionId}/passages`, { system, path: JSON.stringify(reference.path), revision: reading.id }),
          related: link(`/works/${work.id}/related`, { system, path: JSON.stringify(reference.path) }) } };
    };
    try {
      if (segments.length === 0) {
        allowed();
        return envelope({ contract: CONTRACT, status: 'preview', capabilities: ['catalog', 'references', 'sections', 'passages', 'source-order', 'related', 'literal-search', 'json', 'markdown'],
          limits: { defaultPageSize: 20, maxPageSize: 100, maxResponseBytes: 1048576, maxSearchCodeUnits: 128, maxSectionReferences: MAX_SECTION_REFERENCES },
          search: { profile: 'unicode-literal-substring-v1', normalization: 'none', indexed: false },
          documentation: '/api-spec/v3/openapi.json', licensePolicy: 'Source-specific rights and review claims are retained on each revision and unit.' },
        { works: link('/works'), release: link(`/releases/${release.id}`), ...(release.previousRelease && available.some((r) => r.id === release.previousRelease)
          ? { previousRelease: link(`/releases/${release.previousRelease}`, { release: release.previousRelease }) } : {}) });
      }
      if (segments[0] === 'releases' && segments.length === 2) {
        allowed();
        requireValue(segments[1] === release.id, 404, 'RELEASE_NOT_FOUND', 'Unknown corpus release.');
        return envelope({ id: release.id, checksum: release.checksum, corpusChecksum: release.corpusChecksum,
          workCount: release.works.length, versionCount: release.revisions.filter((r) => r.current).length, revisionCount: release.revisions.length,
          status: 'preview', publication: 'Explicit reading-revision allowlist; raw and reconstruction records are not public.' }, { works: link('/works') });
      }
      requireValue(segments[0] === 'works', 404, 'ROUTE_NOT_FOUND', 'Unknown V3 resource.');
      if (segments.length === 1) {
        allowed('limit', 'cursor');
        return list(release.works.map(workView), 'works', {});
      }
      const work = release.works.find((w) => w.id === segments[1]);
      requireValue(work, 404, 'WORK_NOT_FOUND', 'Unknown work.');
      selection = { work: work.id };
      if (segments.length === 2) { allowed(); return envelope(workView(work)); }
      const systemForRequest = () => {
        const system = work.referenceSystems.find((s) => s.id === (params.get('system') || work.defaultSystem));
        requireValue(system, 404, 'REFERENCE_SYSTEM_NOT_FOUND', 'Unknown reference system for this work.');
        selection.system = system.id;
        return system;
      };
      const anchorReader = async (system: ReferenceSystem) => {
        const ids = system.anchorRevisions || [system.anchorRevision];
        const anchors = ids.map((id) => release.revisions.find((r) => r.id === id && r.workId === work.id));
        requireValue(anchors.every(Boolean), 503, 'CORPUS_INTEGRITY', 'The reference catalogue has an unpublished anchor revision.');
        return reader(anchors as Revision[]);
      };
      const referenceQuery = (system: ReferenceSystem, path?: string[], scope?: 'exact' | 'section'): ReferenceSelection => ({ workId: work.id, system, path, scope });
      const neighborsFor = async (system: ReferenceSystem, reference: ReferenceEntry) => {
        if (system.references) {
          const index = system.references.findIndex((r) => r.id === reference.id);
          return { previous: system.references[index - 1], next: system.references[index + 1] };
        }
        const connected = await anchorReader(system), position = repository.referencePosition(reference), query = referenceQuery(system);
        const previous = await repository.listReferences(connected, query, position, 1, true);
        const next = await repository.listReferences(connected, query, position, 1);
        return { previous: previous[0], next: next[0] };
      };
      const refsForRequest = (sectionAllowed: boolean) => {
        const system = systemForRequest(), path = parsePath(params.get('path')), scope = params.get('scope') || 'exact';
        requireValue(scope === 'exact' || sectionAllowed && scope === 'section', 400, 'INVALID_SCOPE', 'scope must be exact or section where supported.');
        requireValue(scope !== 'section' || system.sectionDepths.includes(path.length), 400, 'INVALID_SECTION', 'This reference system does not declare a section at this path depth.');
        const refs = system.references?.filter((r) => scope === 'exact'
          ? r.path.length === path.length && r.path.every((p, i) => p === path[i])
          : r.path.length > path.length && path.every((p, i) => p === r.path[i]));
        requireValue(!refs || refs.length, 404, 'REFERENCE_NOT_FOUND', 'No reference matches this path in the selected system.');
        Object.assign(selection, { path, scope });
        return { system, refs, scope: scope as 'exact' | 'section', query: referenceQuery(system, path, scope as 'exact' | 'section') };
      };
      if (segments[2] === 'reference-systems' && segments.length === 3) {
        allowed('limit', 'cursor');
        return list(workView(work).referenceSystems, 'systems', { work: work.id });
      }
      if (segments[2] === 'references' && segments.length <= 4) {
        allowed('system', 'path', 'scope', 'limit', 'cursor');
        const system = systemForRequest();
        if (segments.length === 4) {
          requireValue(!params.has('path') && !params.has('scope') && !params.has('cursor') && !params.has('limit'), 400, 'INVALID_QUERY', 'A reference resource only accepts system selection.');
          const reference = system.references ? system.references.find((r) => r.id === segments[3])
            : await repository.getReference(await anchorReader(system), referenceQuery(system), segments[3]);
          requireValue(reference, 404, 'REFERENCE_NOT_FOUND', 'Unknown reference in the selected system.');
          const neighbors = await neighborsFor(system, reference);
          return envelope(referenceView(work, system.id, reference), {
            previous: neighbors.previous ? link(`/works/${work.id}/references/${neighbors.previous.id}`, { system: system.id }) : null,
            next: neighbors.next ? link(`/works/${work.id}/references/${neighbors.next.id}`, { system: system.id }) : null,
          });
        }
        requireValue(params.has('path') || !params.has('scope'), 400, 'INVALID_QUERY', 'scope requires path.');
        const selected = params.has('path') ? refsForRequest(true) : { refs: system.references, query: referenceQuery(system) };
        if (selected.refs) return list(selected.refs.map((r) => referenceView(work, system.id, r)), 'references', selection);
        const limit = pageLimit(params), ctx = context('references', selection), cursor = readCursor(params.get('cursor'), ctx);
        requireValue(!cursor || cursor.length === 4 && cursor.slice(0, 3).every((v) => typeof v === 'number') && typeof cursor[3] === 'string', 400, 'INVALID_CURSOR', 'Invalid reference position.');
        const rows = await repository.listReferences(await anchorReader(system), selected.query, cursor, limit + 1);
        requireValue(!params.has('path') || rows.length || cursor, 404, 'REFERENCE_NOT_FOUND', 'No reference matches this path in the selected system.');
        return envelope(rows.slice(0, limit).map((r) => referenceView(work, system.id, r)), {
          next: rows.length > limit ? self({ cursor: makeCursor(ctx, repository.referencePosition(rows[limit - 1])) }) : null,
        });
      }
      const allRevisions = release.revisions.filter((r) => r.workId === work.id);
      if (segments[2] === 'versions' && segments.length === 3) {
        allowed('limit', 'cursor');
        return list(allRevisions.filter((r) => r.current).map((r) => revisionView(work, r)), 'versions', selection);
      }
      let revisions: Revision[];
      let revision: Revision | undefined;
      const related = segments[2] === 'related' && segments.length === 3;
      if (related) {
        allowed('system', 'path', 'version', 'revision', 'limit', 'cursor');
        const version = params.get('version');
        requireValue(!params.has('revision') || version, 400, 'INVALID_QUERY', 'revision requires version.');
        revisions = version ? allRevisions.filter((r) => r.versionId === version && (params.has('revision') ? r.id === params.get('revision') : r.current)) : allRevisions.filter((r) => r.current);
        requireValue(revisions.length, 404, 'VERSION_NOT_FOUND', 'Unknown published version or revision.');
        selection.revisions = revisions.map((r) => r.id);
      } else {
        requireValue(segments[2] === 'versions' && segments.length >= 5, 404, 'ROUTE_NOT_FOUND', 'Unknown V3 resource.');
        const versions = allRevisions.filter((r) => r.versionId === segments[3]);
        requireValue(versions.length, 404, 'VERSION_NOT_FOUND', 'Unknown version.');
        if (segments[4] === 'revisions') {
          if (segments.length === 5) {
            allowed('limit', 'cursor');
            selection.version = segments[3];
            return list(versions.map((r) => revisionView(work, r)), 'revisions', { ...selection, version: segments[3] });
          }
          allowed();
          requireValue(segments.length === 6, 404, 'ROUTE_NOT_FOUND', 'Unknown V3 resource.');
          const pinned = versions.find((r) => r.id === segments[5]);
          requireValue(pinned, 404, 'REVISION_NOT_FOUND', 'Unknown published revision.');
          selection = { ...selection, version: pinned.versionId, revision: pinned.id };
          return envelope({ ...await repository.revisionMetadata(await reader(), pinned), links: revisionView(work, pinned).links });
        }
        revision = versions.find((r) => params.has('revision') ? r.id === params.get('revision') : r.current);
        requireValue(revision, 404, 'REVISION_NOT_FOUND', 'Unknown published revision.');
        revisions = [revision];
        selection = { ...selection, version: revision.versionId, revision: revision.id };
      }
      sources = revisions.filter((r) => r.source).map((r) => ({ revisionId: r.id, ...r.source, attribution: r.attribution || '', ...(r.notices ? { notices: r.notices } : {}) }));
      const pinnedSelf = () => related ? self() : self({ revision: revision!.id });
      const unitView = (value: ReturnType<typeof repository.unit>, rev: Revision) => ({ ...value, links: {
        self: link(`${revisionBase(work, rev)}/units/${value.id}`, { revision: rev.id }),
        references: link(`${revisionBase(work, rev)}/units/${value.id}/references`, { revision: rev.id }),
        targets: link(`${revisionBase(work, rev)}/units/${value.id}/targets`, { revision: rev.id }),
        source: link(`${revisionBase(work, rev)}/revisions/${rev.id}`),
      } });
      if (!related && segments[4] === 'units' && segments.length >= 6) {
        allowed('revision', ...(segments.length === 7 ? ['limit', 'cursor'] : []));
        requireValue(segments.length <= 7 && (segments.length === 6 || ['references', 'targets'].includes(segments[6])), 404, 'ROUTE_NOT_FOUND', 'Unknown V3 resource.');
        const { value, neighbors } = await repository.getUnit(await reader(revisions), revision!.id, segments[5]);
        if (segments.length === 6) return envelope(unitView(value, revision!), {
          self: pinnedSelf(), ...Object.fromEntries(neighbors.map((n) => [String(n.direction), link(`${revisionBase(work, revision!)}/units/${n.id}`, { revision: revision!.id })])),
        });
        const limit = pageLimit(params), ctx = context(`unit-${segments[6]}`, { ...selection, unit: value.id });
        const cursor = readCursor(params.get('cursor'), ctx);
        requireValue(!cursor || cursor.length === 1 && typeof cursor[0] === 'number', 400, 'INVALID_CURSOR', 'Invalid mapping position.');
        const rows = await repository.unitMappings(await reader(), revision!.id, value.id, segments[6] as 'references' | 'targets', cursor ? Number(cursor[0]) : -1, limit + 1);
        return envelope(rows.slice(0, limit), { self: pinnedSelf(), next: rows.length > limit ? self({ revision: revision!.id, cursor: makeCursor(ctx, [rows[limit - 1].ordinal]) }) : null });
      }
      if (!related && ['units', 'search'].includes(segments[4]) && segments.length === 5) {
        const searching = segments[4] === 'search';
        allowed('revision', 'limit', 'cursor', ...(searching ? ['q'] : []));
        const query = searching ? params.get('q') : undefined;
        requireValue(!searching || typeof query === 'string' && query.length > 0 && query.length <= 128 && query.isWellFormed() && !query.includes('\0'), 400, 'INVALID_SEARCH', 'q must contain 1–128 well-formed UTF-16 code units without NUL.');
        const limit = pageLimit(params), ctx = context(segments[4], { ...selection, query });
        const cursor = readCursor(params.get('cursor'), ctx);
        requireValue(!cursor || cursor.length === 1 && typeof cursor[0] === 'number', 400, 'INVALID_CURSOR', 'Invalid unit position.');
        const rows = await repository.units(await reader(revisions), revision!.id, cursor ? Number(cursor[0]) : -1, limit + 1, query ?? undefined);
        return envelope(rows.slice(0, limit).map((u) => unitView(u, revision!)), {
          self: pinnedSelf(), source: link(`${revisionBase(work, revision!)}/revisions/${revision!.id}`),
          next: rows.length > limit ? self({ revision: revision!.id, cursor: makeCursor(ctx, [rows[limit - 1].ordinal]) }) : null,
        }, searching ? { searchProfile: 'unicode-literal-substring-v1' } : {});
      }
      requireValue(related || segments[4] === 'passages' && segments.length === 5, 404, 'ROUTE_NOT_FOUND', 'Unknown V3 resource.');
      if (!related) allowed('revision', 'system', 'path', 'scope', 'limit', 'cursor');
      const { system, refs, scope, query } = refsForRequest(!related);
      const limit = pageLimit(params), ctx = context(related ? 'related' : 'passages', selection);
      const cursor = readCursor(params.get('cursor'), ctx);
      requireValue(!cursor || cursor.length === 4 && typeof cursor[0] === 'number' && typeof cursor[1] === 'string'
        && typeof cursor[2] === 'number' && typeof cursor[3] === 'number', 400, 'INVALID_CURSOR', 'Invalid passage position.');
      const connected = await reader(revisions);
      const result = refs ? await repository.passages(connected, refs.map((r) => r.id), revisions.map((r) => r.id), cursor, limit + 1)
        : await repository.dynamicPassages(await anchorReader(system), query, revisions.map((r) => r.id), cursor, limit + 1);
      const items = result.items.slice(0, limit).map((part) => {
        const rev = revisions.find((r) => r.id === part.revisionId)!;
        return { ...part, versionId: rev.versionId, links: {
          unit: link(`${revisionBase(work, rev)}/units/${part.unitId}`, { revision: rev.id }),
          source: link(`${revisionBase(work, rev)}/revisions/${rev.id}`),
          targets: link(`${revisionBase(work, rev)}/units/${part.unitId}/targets`, { revision: rev.id }),
        } };
      });
      const last = items.at(-1);
      const neighbors: Record<string, string | null> = {};
      if (!related && scope === 'exact') {
        const reference = refs?.[0] || await repository.getReference(await anchorReader(system), query);
        const adjacent = await neighborsFor(system, reference);
        for (const [name, ref] of [['previous', adjacent.previous], ['nextReference', adjacent.next]] as const) {
          neighbors[name] = ref ? link(`${revisionBase(work, revision!)}/passages`, { revision: revision!.id, system: system.id, path: JSON.stringify(ref.path) }) : null;
        }
      }
      return envelope(items, { self: pinnedSelf(), ...neighbors,
        next: result.items.length > limit && last ? self({ revision: revision?.id, cursor: makeCursor(ctx, [last.position, last.revisionId, last.unitOrdinal, last.mappingOrdinal]) }) : null,
      }, { resolution: result.summary, coverage: scope === 'section' ? 'mapped-descendants' : 'selected-reference' });
    } finally { await session?.close(); }
  };
}

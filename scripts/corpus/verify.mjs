import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { canonical, exportDataset, navigate, relatedReadings, resolveReference, searchSubstring, sha256 } from './model.mjs';

function crossingReferences(dataset) {
  const groups = new Map();
  for (const record of dataset.records) {
    for (const ref of [record.reference, ...(record.references ?? [])].filter(Boolean)) {
      for (let depth = 1; depth <= ref.path.length; depth++) {
        const path = ref.path.slice(0, depth);
        const key = canonical([ref.system, path]);
        const previous = groups.get(key);
        if (previous) { previous.end = record.order; previous.members.add(record.order); }
        else groups.set(key, { system: ref.system, path, start: record.order, end: record.order, members: new Set([record.order]) });
      }
    }
  }
  const intervals = [...groups.values()].sort((a, b) => a.start - b.start || b.end - a.end);
  const active = [];
  const crossings = [];
  for (const interval of intervals) {
    while (active.length && active.at(-1).end < interval.start) active.pop();
    const parent = active.at(-1);
    if (parent && interval.end > parent.end && interval.start <= parent.end && crossings.length < 12) {
      crossings.push({ first: { system: parent.system, path: parent.path, interval: [parent.start, parent.end] }, second: { system: interval.system, path: interval.path, interval: [interval.start, interval.end] } });
    }
    active.push(interval);
  }
  return { groups: groups.size, noncontiguousGroups: intervals.filter((item) => item.members.size !== item.end - item.start + 1).length, crossings };
}

export function compareModels(datasets) {
  const evidence = datasets.map((dataset) => {
    const refs = dataset.records.flatMap((record) => [record.reference, ...(record.references ?? [])].filter(Boolean));
    const fixedFailures = refs.filter((ref) => ref.path.length !== 2 || ref.path.some((part) => !/^[1-9][0-9]*$/.test(part)));
    const trees = crossingReferences(dataset);
    return {
      edition: dataset.id,
      records: dataset.records.length,
      unnumbered: dataset.records.filter((record) => !record.reference).length,
      omitted: dataset.records.filter((record) => record.kind === 'omission').length,
      multipleReferences: dataset.records.filter((record) => (record.references?.length ?? 0) > 0).length,
      multipleTargets: dataset.records.filter((record) => (record.targets?.length ?? 0) > 1).length,
      fixedChapterVerseUnsupportedReferences: fixedFailures.length,
      fixedExamples: fixedFailures.slice(0, 3),
      tree: trees,
    };
  });
  const fixedLoss = evidence.reduce((total, row) => total + row.fixedChapterVerseUnsupportedReferences, 0);
  const crossingEditions = evidence.filter((row) => row.tree.crossings.length).map((row) => row.edition);
  return {
    method: 'Representability checks on real imported reference paths and exact source-order memberships; no claim of measuring every possible encoding.',
    candidates: [
      { id: 'fixed-chapter-verse', tablesOrConcepts: 'Current numeric chapter + verse with passage-bound readings', verdict: fixedLoss ? 'fails' : 'passes-reference-shape-only', evidence: { unsupportedReferences: fixedLoss }, requiredExtensions: ['variable-depth/opaque coordinates', 'unnumbered ordered content', 'alternate and overlapping reference systems', 'range links'] },
      { id: 'single-tree', tablesOrConcepts: 'One arbitrary-depth hierarchy owns every content unit', verdict: crossingEditions.length ? 'fails' : 'not-falsified-by-current-imports', evidence: { crossingEditions }, requiredExtensions: ['separate citation mappings', 'cross-links/ranges independent of the primary hierarchy'] },
      { id: 'ordered-content-with-references', tablesOrConcepts: '6 core tables plus immutable source files/release manifest', verdict: 'pending-execution', evidence: {}, requiredExtensions: ['specialized scholarly modules only when their actual data is imported'] },
    ],
    evidence,
  };
}

export async function verifySources(datasets) {
  const checked = new Map();
  for (const dataset of datasets) {
    const source = dataset.source;
    const previous = checked.get(source.localPath);
    if (previous && previous.sha256 !== source.sha256) throw new Error(`Inconsistent source identity: ${source.localPath}`);
    if (!previous) {
      // Historical source paths are stable corpus identities. The removed D1
      // inputs can be restored in scratch without restoring them to the repo.
      const localPath = existsSync(source.localPath) ? source.localPath : `work/legacy-gita/${source.localPath}`;
      const bytes = await readFile(localPath);
      assert.equal(sha256(bytes), source.sha256, `Acquired source bytes: ${source.localPath}`);
      checked.set(source.localPath, { path: source.localPath, sha256: source.sha256, bytes: bytes.length, rights: source.rights });
    }
  }
  return [...checked.values()];
}

export function verifyDataset(db, dataset) {
  const started = performance.now();
  const restored = exportDataset(db, dataset.id);
  assert.equal(canonical(restored), canonical(dataset), `Complete dataset round-trip: ${dataset.id}`);
  const references = new Map();
  for (const record of dataset.records) {
    for (const ref of [record.reference, ...(record.references ?? [])].filter(Boolean)) {
      const key = canonical([ref.system, ref.path]);
      if (!references.has(key)) references.set(key, { ref, expected: [] });
      references.get(key).expected.push({ key: record.key, text: record.text.slice(ref.start ?? 0, ref.end ?? record.text.length), kind: record.kind });
    }
  }
  let referenceChecks = 0;
  const lookupTimes = [];
  for (const { ref, expected } of references.values()) {
    const before = performance.now();
    const result = resolveReference(db, { workId: dataset.workId, editionId: dataset.id, system: ref.system, path: ref.path });
    lookupTimes.push(performance.now() - before);
    assert.deepEqual(result.parts.map((part) => ({ key: part.source_key, text: part.text, kind: part.kind })), expected, `Reference resolution: ${dataset.id}/${ref.system}/${ref.path.join('.')}`);
    if (expected.every((part) => part.kind === 'omission')) assert.equal(result.state, 'omitted');
    referenceChecks++;
  }
  // Every record's order was round-tripped. Independently exercise both ends
  // and interior navigation through the query interface.
  const samples = [...new Set([0, Math.floor(dataset.records.length / 2), dataset.records.length - 1])];
  for (const index of samples) {
    const record = dataset.records[index];
    const actual = navigate(db, dataset.id, record.key);
    assert.equal(actual.previous?.source_key ?? null, dataset.records[index - 1]?.key ?? null);
    assert.equal(actual.current.text, record.text);
    assert.equal(actual.next?.source_key ?? null, dataset.records[index + 1]?.key ?? null);
  }
  const unknown = resolveReference(db, { workId: dataset.workId, editionId: dataset.id, system: 'corpus-lab-unknown', path: ['not-a-reference'] });
  assert.equal(unknown.state, 'unknown');
  // A non-ASCII source substring, never a normalized replacement, must survive.
  const body = dataset.records.find((record) => record.text && /[^\u0000-\u007F]/.test(record.text)) ?? dataset.records.find((record) => record.text);
  let search = null;
  if (body) {
    const term = [...body.text].find((character) => /[\p{L}\p{N}]/u.test(character));
    if (term) {
      const before = performance.now();
      const hits = searchSubstring(db, dataset.id, term, 1000);
      assert.ok(hits.length > 0 && hits.every((row) => row.text.includes(term)));
      search = { query: term, hitsReturned: hits.length, limit: 1000, milliseconds: performance.now() - before, mode: 'exact source substring; scan baseline' };
    }
  }
  lookupTimes.sort((a, b) => a - b);
  return {
    restored,
    report: { edition: dataset.id, records: dataset.records.length, references: referenceChecks, exactRoundTrip: true, navigationSamples: samples.length, unknownReferenceRejected: true,
      lookupMilliseconds: { p50: lookupTimes[Math.floor(lookupTimes.length * 0.5)] ?? null, p95: lookupTimes[Math.floor(lookupTimes.length * 0.95)] ?? null, max: lookupTimes.at(-1) ?? null },
      search, totalMilliseconds: performance.now() - started },
  };
}

export function verifyRelations(db, datasets) {
  const revisionIds = db.prepare('SELECT id FROM revisions').all().map((row) => row.id);
  const expected = new Map();
  for (const dataset of datasets) {
    for (const record of dataset.records) {
      for (const target of record.targets ?? []) {
        const key = canonical([target.workId, target.system, target.path]);
        if (!expected.has(key)) expected.set(key, { target, count: 0, examples: [] });
        const group = expected.get(key);
        group.count++;
        if (group.examples.length < 3) group.examples.push({ edition: dataset.id, key: record.key, text: record.text, predicate: target.relation });
      }
    }
  }
  let checked = 0;
  for (const { target, count, examples } of expected.values()) {
    // Relation equality is also exhaustively checked by dataset round-trip.
    // This independently tests reverse lookup for the bounded current surface.
    const actual = relatedReadings(db, { ...target, revisionIds, limit: 1000 });
    assert.equal(actual.length, Math.min(count, 1000));
    if (count <= 1000) for (const example of examples) assert.ok(actual.some((row) => row.edition_id === example.edition && row.source_key === example.key && row.text === example.text && row.predicate === example.predicate));
    checked++;
  }
  return { targetReferences: checked, relationRows: [...expected.values()].reduce((sum, item) => sum + item.count, 0), pinnedRevisions: revisionIds.length };
}

export function verifyChineseSearch(db, datasets) {
  const chinese = datasets.filter((dataset) => /^(?:zh|lzh)(?:-|$)/.test(dataset.language)
    && dataset.records.some((record) => record.kind === 'text'));
  assert.ok(chinese.length, 'Expected imported Chinese fixture; search checks must not silently skip it');
  const checks = [];
  for (const dataset of chinese) {
    for (const query of ['佛', '菩薩']) {
      const expected = dataset.records.filter((record) => record.text.includes(query)).slice(0, 1000).map((record) => record.key);
      const actual = searchSubstring(db, dataset.id, query, 1000);
      assert.ok(expected.length, `Chinese source contains ${query}: ${dataset.id}`);
      assert.deepEqual(actual.map((record) => record.source_key), expected, `Chinese ${query.length}-character search: ${dataset.id}`);
      checks.push({ edition: dataset.id, query, exactKeysVerified: expected.length });
    }
  }
  return checks;
}

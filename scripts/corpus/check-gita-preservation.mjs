import assert from 'node:assert/strict';
import { importGitaSources, verifyGitaRoundTrip } from './import-gita.mjs';

// Adversarial checks exercise data loss that an ordinary successful import
// cannot detect. They mutate the supplied storage output, never source files.
const datasets = await importGitaSources();
const baseline = await verifyGitaRoundTrip(datasets);
const root = datasets.find((dataset) => dataset.metadata.representation === 'devanagari');
const arnold = datasets.find((dataset) => dataset.metadata.edition?.author_id === 'edwin-arnold');
const grouped = arnold.records.find((record) => record.targets.length > 1);
const reviewed = arnold.records.find((record) => record.metadata.original?.firstReview);
const chunked = datasets.flatMap((dataset) => dataset.records).find((record) => record.metadata.chunkLengths?.length > 1);
const catalog = datasets.find((dataset) => dataset.metadata.role === 'migration-preservation');
const cases = [];

async function rejectMutation(name, mutate, restore, pattern = /Stored record (integrity|count) changed/) {
  mutate();
  try {
    await assert.rejects(verifyGitaRoundTrip(datasets), pattern, name);
    cases.push(name);
  } finally {
    restore();
  }
}

const originalText = root.records[0].text;
await rejectMutation('changed Unicode text', () => { root.records[0].text += '\u0301'; }, () => { root.records[0].text = originalText; });
const originalPath = root.records[0].reference.path[1];
await rejectMutation('changed reference coordinate', () => { root.records[0].reference.path[1] = '999'; }, () => { root.records[0].reference.path[1] = originalPath; });
let removed;
await rejectMutation('dropped passage', () => { removed = root.records.pop(); }, () => { root.records.push(removed); });
await rejectMutation('changed explicit order', () => { root.records[0].order = 1; }, () => { root.records[0].order = 0; });
let removedTarget;
await rejectMutation('flattened shared-target group', () => { removedTarget = grouped.targets.pop(); }, () => { grouped.targets.push(removedTarget); });
const pending = reviewed.metadata.original.firstReview.secondReview;
await rejectMutation('promoted review state', () => { reviewed.metadata.original.firstReview.secondReview = 'verified'; }, () => { reviewed.metadata.original.firstReview.secondReview = pending; });
const chunkLength = chunked.metadata.chunkLengths[0];
await rejectMutation('lost original chunk boundary', () => { chunked.metadata.chunkLengths[0] += 1; }, () => { chunked.metadata.chunkLengths[0] = chunkLength; });
const sourceHash = catalog.metadata.inventory[0].sha256;
await rejectMutation('changed source inventory hash', () => { catalog.metadata.inventory[0].sha256 = '0'.repeat(64); }, () => { catalog.metadata.inventory[0].sha256 = sourceHash; }, /Original asset changed/);

process.stdout.write(`${JSON.stringify({ status: 'passed', baseline, rejectedMutations: cases }, null, 2)}\n`);

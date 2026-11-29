import { env } from 'cloudflare:workers';
import { createHash } from 'node:crypto';
import { publishedJson } from './publication';
import type { ReadingPage } from './reading-assembler';
import { createWebsiteReader } from './reading-assembler.ts';
import { postgresReader } from './v3/postgres.ts';

const dynamicRead = createWebsiteReader(postgresReader(() => env.OPENARTHA_DATABASE_URL));
export async function readText(work: string, operation: 'passages' | 'units' | 'search' | 'unit', query: Record<string,string>) {
  if (operation !== 'passages') return dynamicRead(work, operation, query);
  const key = JSON.stringify([work, operation, Object.entries(query).sort(([a],[b]) => a.localeCompare(b))]);
  return publishedJson<ReadingPage>(`read/${createHash('sha256').update(key).digest('hex')}.json`, work);
}

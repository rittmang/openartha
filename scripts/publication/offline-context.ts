import type { ReadingPage } from '../../app/lib/reading-assembler';
import type { Commentary } from '../../app/lib/commentaries';
export const context = { readings: new Map<string, ReadingPage>(), commentaries: [] as Commentary[] };
export const key = (work: string, operation: string, query: Record<string,string>) => JSON.stringify([work, operation, Object.entries(query).sort(([a],[b]) => a.localeCompare(b))]);
export async function readText(work: string, operation: string, query: Record<string,string>) {
  const page = context.readings.get(key(work, operation, query));
  if (!page) throw new Error(`Missing offline reading: ${key(work,operation,query)}`);
  return page;
}
export async function getPassageCommentaries(chapter: number, verse: number) { return context.commentaries.filter(c=>c.chapter===chapter&&c.verse===verse); }
export async function getAuthorChapterCommentaries(author: string, chapter: number) { return context.commentaries.filter(c=>c.authorId===author&&c.chapter===chapter).sort((a,b)=>a.verse-b.verse||a.contentType.localeCompare(b.contentType)||a.language.localeCompare(b.language)||a.id.localeCompare(b.id)); }

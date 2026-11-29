import navigation from '../../corpus/catalogs/reader-navigation.json' with { type: 'json' };
import { currentRelease } from './v3/core.ts';
import { textHref, type TextInfo } from './text-catalog.ts';

export interface TextSection {
  path: string[];
  title: string;
  sourceTitle?: string;
  translatedTitle?: string;
  group?: string;
  groupTitle?: string;
  count: number;
  first: string;
  last: string;
}
interface Navigation {
  release: string;
  works: Record<string, { version: string; system: string; language: string; sections: TextSection[] }>;
}
const index = navigation as Navigation;
if (index.release !== currentRelease.id) throw new Error('Reader navigation must match the public corpus release.');
export const sectionsFor = (text: TextInfo) => index.works[text.id]?.sections || [];
export const readingLanguage = (text: TextInfo) => index.works[text.id]?.language || text.language;
export const samePath = (a: readonly string[], b: readonly string[]) => a.length === b.length && a.every((part, i) => part === b[i]);
export const sectionFor = (text: TextInfo, path: string[]) => sectionsFor(text).find((section) => samePath(section.path, path));
export function referenceLabel(text: TextInfo, path: string[]) {
  const section = sectionFor(text, path.slice(0, -1));
  const last = path.at(-1);
  if (section) return `${section.title} · ${text.unit === 'lines' ? 'line' : text.id === 'quran' ? 'ayah' : 'verse'} ${last === 'basmala' ? '(opening basmala)' : last}`;
  return path.join(' · ');
}
export function nextPageHref(base: string, link: string | null | undefined, query: Record<string, string> = {}) {
  if (!link) return undefined;
  const cursor = new URL(link, 'http://openartha.local').searchParams.get('cursor');
  return cursor ? `${base}?${new URLSearchParams({ ...query, cursor })}` : undefined;
}
export function adjacentHref(text: TextInfo, link: string | null | undefined, source = false) {
  if (!link) return undefined;
  const url = new URL(link, 'http://openartha.local');
  if (source) return textHref(text, ['source', decodeURIComponent(url.pathname.split('/').at(-1)!)]);
  const path = JSON.parse(url.searchParams.get('path') || 'null');
  return Array.isArray(path) ? textHref(text, path) : undefined;
}

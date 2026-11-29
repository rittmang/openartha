import type { MetadataRoute } from 'next';
import { corpus } from '@/app/lib/gita';
import { publicCommentaryAuthors } from '@/app/lib/commentaries';
import { texts, textHref } from '@/app/lib/text-catalog';
import { sectionsFor } from '@/app/lib/text-navigation';

export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? 'https://openartha.rittmang.xyz';
  const staticRoutes = ['', '/texts', '/commentaries', ...texts.map((text) => textHref(text)), '/gita/commentaries', '/sources', '/data', '/methodology'];
  return [
    ...staticRoutes.map((route) => ({ url: `${base}${route}`, changeFrequency: 'monthly' as const, priority: route === '' ? 1 : .8 })),
    ...texts.filter((text) => text.available && text.id !== 'gita').flatMap((text) => [
      ...new Set(sectionsFor(text).map((section) => section.group).filter(Boolean)),
    ].map((group) => ({ url: `${base}${textHref(text, [group!])}`, changeFrequency: 'monthly' as const, priority: .7 }))),
    ...texts.filter((text) => text.available).flatMap((text) => sectionsFor(text).map((section) => ({ url: `${base}${textHref(text, section.path)}`, changeFrequency: 'monthly' as const, priority: .7 }))),
    ...Array.from({ length: 18 }, (_, index) => ({ url: `${base}/gita/${index + 1}`, changeFrequency: 'monthly' as const, priority: .7 })),
    ...corpus.chapterCounts.flatMap((count, index) => Array.from({ length: count }, (_, verse) => ({ url: `${base}/gita/${index + 1}/${verse + 1}`, changeFrequency: 'yearly' as const, priority: .6 }))),
    ...publicCommentaryAuthors.flatMap((author) => [
      { url: `${base}/gita/commentaries/${author.id}`, changeFrequency: 'yearly' as const, priority: .5 },
      ...Array.from({ length: 18 }, (_, index) => ({ url: `${base}/gita/commentaries/${author.id}/${index + 1}`, changeFrequency: 'yearly' as const, priority: .4 })),
    ]),
  ];
}

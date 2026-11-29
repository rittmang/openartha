import { readingTexts } from '@/app/lib/text-catalog';

export function WorkNavigation({ label }: { label: string }) {
  return <nav className="reader-tools" aria-label={label}>
    {readingTexts.map((text) => <a key={text.id} href={`#${text.id}`}>{text.title}</a>)}
  </nav>;
}

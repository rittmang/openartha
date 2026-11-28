import { texts, textDirection, textHref } from '@/app/lib/text-catalog';

export function TextLibrary({ pending = false }: { pending?: boolean }) {
  return <div className="text-library">{texts.filter((text) => text.available !== pending).map((text) => (
    <a className="text-library-card" key={text.id} href={textHref(text)}>
      <div className="text-card-edition">{text.edition}</div>
      <h3>{text.title}</h3>
      <p className="text-original" lang={text.language} dir={textDirection(text.language)}>{text.original}</p>
      <p>{text.description}</p>
      <div className="text-card-footer"><span>{text.scope}</span><span aria-hidden="true">↗</span></div>
    </a>
  ))}</div>;
}

import React from 'react';
import { renderToReadableStream } from 'react-dom/server';
import Layout from '../../app/layout';
import * as Home from '../../app/page';
import * as Gita from '../../app/gita/page';
import * as GitaChapter from '../../app/gita/[chapter]/page';
import * as GitaVerse from '../../app/gita/[chapter]/[verse]/page';
import * as Interpretations from '../../app/commentaries/page';
import * as Authors from '../../app/gita/commentaries/page';
import * as Author from '../../app/commentaries/[author]/page';
import * as AuthorChapter from '../../app/commentaries/[author]/[chapter]/page';
import * as Landing from '../../app/[text]/page';
import * as TextReading from '../../app/[text]/[...reference]/page';
import * as Library from '../../app/texts/page';
import * as Data from '../../app/data/page';
import * as Sources from '../../app/sources/page';
import * as Methodology from '../../app/methodology/page';
import { toCommentary } from '../../app/lib/commentary-record';
import { readingMetadataById } from './offline-translations';
export { context, key } from './offline-context';
export { toCommentary, readingMetadataById };
export { publicPassage, passageAsMarkdown } from '../../app/lib/gita';
export { publicCommentaryAuthors } from '../../app/lib/commentaries';
export async function render(pathname: string, search: Record<string,string>, css: string) {
 const p=pathname.split('/').filter(Boolean);
 // The compiler dispatches server page modules with several distinct prop types.
 // eslint-disable-next-line @typescript-eslint/no-explicit-any
 let mod: any; let values: Record<string,unknown>={};
 if(!p.length)mod=Home;
 else if(p[0]==='gita'){
  if(p[1]==='commentaries') {mod=p.length===2?Authors:p.length===3?Author:AuthorChapter;values={author:p[2],chapter:p[3]};}
  else {mod=p.length===1?Gita:p.length===2?GitaChapter:GitaVerse;values={chapter:p[1],verse:p[2]};}
 }else if(p[0]==='texts')mod=Library;
 else if(p[0]==='commentaries'&&p.length===1)mod=Interpretations;
 else if(p[0]==='data')mod=Data;
 else if(p[0]==='sources')mod=Sources;
 else if(p[0]==='methodology')mod=Methodology;
 else {mod=p.length===1?Landing:TextReading;values={text:p[0],reference:p.slice(1)};}
 const props={params:Promise.resolve(values),searchParams:Promise.resolve(search)};
 const meta=mod.generateMetadata?await mod.generateMetadata(props):mod.metadata||{};
 const title=typeof meta.title==='string'?meta.title:'OpenArtha — Find meaning. Follow it to the source.';
 const description=meta.description||'Read primary texts with translations, interpretations and their sources.';
 const canonical='https://openartha.rittmang.xyz'+pathname;
 const imageUrl='https://openartha.rittmang.xyz/og.png';
 const imageAlt='OpenArtha — Find meaning. Follow it to the source.';
 // eslint-disable-next-line @next/next/no-head-element
 const head=await new Response(await renderToReadableStream(<head><title>{title}</title><meta name="viewport" content="width=device-width, initial-scale=1"/><meta name="description" content={description}/><link rel="canonical" href={canonical}/><link rel="stylesheet" href={css}/><link rel="icon" href="/favicon.svg"/><meta property="og:title" content={title}/><meta property="og:description" content={description}/><meta property="og:url" content={canonical}/><meta property="og:image" content={imageUrl}/><meta property="og:image:width" content="1200"/><meta property="og:image:height" content="630"/><meta property="og:image:alt" content={imageAlt}/><meta name="twitter:card" content="summary_large_image"/><meta name="twitter:image" content={imageUrl}/>{meta.robots?.index===false?<meta name="robots" content="noindex,follow"/>:null}</head>)).text();
 const document=await new Response(await renderToReadableStream(<Layout>{React.createElement(mod.default,props)}</Layout>)).text();
 return document.includes('<head>') ? document.replace('<head>',head.slice(0,-7)) : document.replace(/(<html[^>]*>)/,'$1'+head);

}

import { GET as v1Passage } from '../../app/api/v1/passages/gita/[chapter]/[verse]/route';
import { GET as v2Passage } from '../../app/api/v2/passages/gita/[chapter]/[verse]/route';
export async function legacyPassage(version: number, chapter: number, verse: number, format: string) {
  const request = new Request(`https://openartha.local/api/v${version}/passages/gita/${chapter}/${verse}?format=${format}`);
  return (version===1?v1Passage:v2Passage)(request,{params:Promise.resolve({chapter:String(chapter),verse:String(verse)})});
}

import { GET as authorChapter } from '../../app/api/v2/commentaries/authors/[author]/chapters/[chapter]/route';
export async function legacyAuthorChapter(author: string, chapter: number, format: string) {
  return authorChapter(new Request(`https://openartha.local/api/v2/commentaries/authors/${author}/chapters/${chapter}?format=${format}`),{params:Promise.resolve({author,chapter:String(chapter)})});
}

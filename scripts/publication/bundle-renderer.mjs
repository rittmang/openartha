import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import path from 'node:path';
const require=createRequire(import.meta.url);
const {build}=createRequire(require.resolve('wrangler/package.json'))('esbuild');
await build({entryPoints:['scripts/publication/render.tsx'],outfile:'work/publication/render.mjs',platform:'node',format:'esm',bundle:true,packages:'external',jsx:'automatic',plugins:[{name:'offline',setup(b){
 b.onResolve({filter:/next\/navigation$/},()=>({path:'navigation',namespace:'offline'}));
 b.onLoad({filter:/.*/,namespace:'offline'},()=>({contents:"export function notFound(){throw new Error('Offline route not found')}"}));
 b.onLoad({filter:/\.css$/},()=>({contents:'',loader:'js'}));
 b.onResolve({filter:/app\/lib\/gita$|^\.\/gita$/},()=>({path:path.resolve('scripts/publication/offline-corpus.ts')}));
 b.onResolve({filter:/app\/lib\/translations$|^\.\/translations$/},()=>({path:path.resolve('scripts/publication/offline-translations.ts')}));
 b.onResolve({filter:/app\/lib\/reader$|^\.\/reader$/},()=>({path:path.resolve('scripts/publication/offline-context.ts')}));
 b.onLoad({filter:/app\/lib\/commentaries.ts$/},args=>{
  let contents=readFileSync(args.path,'utf8').replace("import { env } from 'cloudflare:workers';", "import { getPassageCommentaries, getAuthorChapterCommentaries } from '../../scripts/publication/offline-context'; export { getPassageCommentaries, getAuthorChapterCommentaries };");
  const start=contents.indexOf('export async function getPassageCommentaries');const end=contents.indexOf('function matchEvidence(');
  contents=contents.slice(0,start)+contents.slice(end);
  contents=contents.slice(0,contents.indexOf('export async function searchCommentaries'))+"export async function searchCommentaries() { throw new Error('Search cannot run during static publication'); }";
  return {contents,loader:'ts',resolveDir:path.dirname(args.path)};
 });
}}]});

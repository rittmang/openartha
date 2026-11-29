import { verifyDownloads, downloadDirectory } from '../corpus/downloads.mjs';
// Offline compiler. A parity-verified, SELECT-only local replica is mandatory.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync, renameSync } from 'node:fs';
import { gzipSync, gunzipSync } from 'node:zlib';
import pg from 'pg';
import { createWebsiteReader } from '../../app/lib/reading-assembler.ts';
import { currentRelease } from '../../app/lib/v3/core.ts';
import { sectionsFor } from '../../app/lib/text-navigation.ts';
import { getText } from '../../app/lib/text-catalog.ts';
import { verseLayers } from '../../app/lib/verse-layers.ts';
import { layerManifest } from '../../app/lib/reading-layers.ts';
const requestedWorks=process.argv.flatMap((argument,index)=>argument==='--work'?[process.argv[index+1]]:[]);
const selectedWorks=requestedWorks.length?[...new Set(requestedWorks)]:['gita','bible','quran'];assert(selectedWorks.every(w=>['gita','bible','quran'].includes(w)),'Unsupported work');
const sha=x=>createHash('sha256').update(x).digest('hex');
// Source metadata can change without changing the immutable text revision ID.
const layerManifestChecksum=sha(JSON.stringify(layerManifest));
const parity=JSON.parse(readFileSync('work/publication/master-parity.json','utf8'));assert.equal(parity.status,'passed');assert.equal(parity.release,currentRelease.id);
let release='reading-'+sha(JSON.stringify([currentRelease.checksum,layerManifest.id,parity.tables,readFileSync('scripts/publication/render.tsx','utf8')])).slice(0,24);
let directory='work/publication/'+release;mkdirSync(directory+'/objects',{recursive:true});
const R=await import('../../work/publication/render.mjs');
const recovered=JSON.parse(readFileSync('work/publication/source/reconstructed.json','utf8'));
const corpus=recovered.files['corpus/gita/gita.json'];
const tables=recovered.tables,by=(name)=>new Map(tables[name].map(r=>[r.id,r]));
const editions=by('commentary_editions'),authors=by('commentary_authors'),sources=by('commentary_sources'),passages=by('passages');
const chunks=new Map();for(const c of tables.commentary_unit_chunks){if(!chunks.has(c.unit_id))chunks.set(c.unit_id,[]);chunks.get(c.unit_id).push(c);}
for(const u of tables.commentary_units){const e=editions.get(u.edition_id);if(!e.public_text)continue;const a=authors.get(e.author_id),s=sources.get(e.source_id),p=passages.get(u.passage_id);if(!p)continue;
 const content=(chunks.get(u.id)||[]).sort((a,b)=>a.chunk_index-b.chunk_index).map(c=>c.content).join('');assert.equal(sha(content),u.display_checksum);
 R.context.commentaries.push(R.toCommentary({...u,...e,canonical_ref:u.passage_id,chapter:p.chapter,verse:p.verse,display_name:a.display_name,edition_id:e.id,id:u.id,content,repository_url:s.repository_url,commit_sha:s.commit_sha,license:s.license},R.readingMetadataById.get(u.id)));
}
R.context.commentaries.sort((a,b)=>a.author.localeCompare(b.author)||a.contentType.localeCompare(b.contentType)||a.language.localeCompare(b.language)||a.id.localeCompare(b.id));
assert.equal(R.context.commentaries.length,21000,'All thirty public witnesses must cover 700 references, including explicit omissions');
const db=new pg.Client({connectionString:JSON.parse(readFileSync('work/v3/local-postgres.json','utf8')).url,query_timeout:600000});await db.connect();await db.query('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY');await db.query("SET LOCAL statement_timeout='600s'");
const read=createWebsiteReader(async()=>({reader:{query:async(sql,values)=>(await db.query(sql,values)).rows},close:async()=>{}}));
const objects=[],routes=[],counts={gita:0,bible:0,quran:0,openingBasmalas:0,psalmHeadings:0,explicitOmissions:0},coverage={};let rawBytes=0,maxObjectBytes=0;
function object(key,value,contentType){const raw=Buffer.from(typeof value==='string'?value:JSON.stringify(value));assert(raw.length<=(key.startsWith('downloads/')?64:8)*1024*1024,`Object exceeds publication bounds: ${key}`);const body=gzipSync(raw,{level:6});const file='objects/'+sha(key)+'.gz';writeFileSync(directory+'/'+file,body);objects.push({key:`pub/${release}/${key}`,file,sha256:sha(body),decodedSha256:sha(raw),bytes:body.length,decodedBytes:raw.length,contentType,encoding:'gzip'});rawBytes+=raw.length;maxObjectBytes=Math.max(maxObjectBytes,key.startsWith('downloads/')?0:raw.length);return key;}
const routeKey=(path,search={})=>sha(JSON.stringify([path,Object.entries(search).sort(([a],[b])=>a.localeCompare(b))]));
const cssFiles=readdirSync('dist/client/_next/static/css').filter(f=>f.endsWith('.css'));assert(cssFiles.length,'Build CSS first');const css='/_next/static/css/'+cssFiles[0];
async function html(path,search={}){const result=await R.render(path,search,css);assert(!result.includes('temporarily unavailable'),`Unavailable state generated: ${path}`);object('html/'+routeKey(path,search)+'.html',result,'text/html; charset=utf-8');routes.push([path,search]);}
function reading(work,query,page){R.context.readings.set(R.key(work,'passages',query),page);object('read/'+sha(R.key(work,'passages',query))+'.json',page,'application/json; charset=utf-8');}
function refLink(work,path){const w=currentRelease.works.find(w=>w.id===work);return path?`/api/v3/works/${work}/versions/${w.defaultVersion}/passages?${new URLSearchParams({path:JSON.stringify(path)})}`:null;}
try{
 for(const work of selectedWorks.filter(w=>w!=='gita')){
  const text=getText(work),sections=sectionsFor(text);const all=[];
  for(const section of sections){
   let cursor;do{
    const query={path:JSON.stringify(section.path),scope:'section',limit:'50',layers:'1',...(cursor?{cursor}:{})};
    const cacheFile='work/publication/cache/'+sha(JSON.stringify([parity.tables,layerManifestChecksum,query,work]))+'.gz';
    const page=existsSync(cacheFile)?JSON.parse(gunzipSync(readFileSync(cacheFile))):await read(work,'passages',query);
    mkdirSync('work/publication/cache',{recursive:true});if(!existsSync(cacheFile))writeFileSync(cacheFile,gzipSync(Buffer.from(JSON.stringify(page))));
    function verify(value){if(!value||typeof value!=='object')return;if(typeof value.text==='string'&&typeof value.checksum==='string')assert.equal(sha(value.text),value.checksum);if(typeof value.displayText==='string')assert.equal(sha(value.displayText),value.displayChecksum);for(const v of Object.values(value))verify(v);}
    verify(page);reading(work,query,page);
    for(const item of page.data){
     if(item.label?.includes('basmala')){counts.openingBasmalas++;continue;}
     counts.psalmHeadings+=item.headings?.length||0;
     if(!item.path)continue;
     const layers=verseLayers(text,item);
     if(item.state==='omitted')counts.explicitOmissions++;
     else assert(layers.original?.text&&layers.roman?.text&&layers.english?.text,`Missing reading layer: ${work}/${item.path.join('/')}`);
     all.push(item);counts[work]++;
    }
    await html('/'+work+'/'+section.path.join('/'),cursor?{cursor}:{});
    cursor=page.links.next?new URL(page.links.next,'http://local').searchParams.get('cursor'):null;
   }while(cursor);
   if((sections.indexOf(section)+1)%100===0)console.log(JSON.stringify({work,chapters:sections.indexOf(section)+1,verses:counts[work]}));
  }
  for(let i=0;i<all.length;i++){
   const item=structuredClone(all[i]),path=item.path;for(const part of item.parts||[])part.position=1;const query={path:JSON.stringify(path),scope:'exact',limit:'1',layers:'1'};
   const page={data:[item],links:{next:null,previous:refLink(work,all[i-1]?.path),nextReference:refLink(work,all[i+1]?.path)},total:1,range:{start:1,end:1}};
   // Independent SQL-backed exact samples verify the chapter-derived projection.
   if(i%997===0){const exact=await read(work,'passages',query);assert.deepEqual(JSON.parse(JSON.stringify(item)),JSON.parse(JSON.stringify(exact.data[0])));assert.equal(page.links.previous,exact.links.previous);assert.equal(page.links.nextReference,exact.links.nextReference);}
   reading(work,query,page);await html('/'+work+'/'+path.join('/'));
   R.context.readings.delete(R.key(work,'passages',query));
  }
  coverage[work]={readings:all.length,chapters:sections.length};
 }
 if(selectedWorks.includes('gita')) {
 for(const p of corpus.verses){
  const records=R.context.commentaries.filter(c=>c.chapter===p.chapter&&c.verse===p.verse);assert.equal(records.length,30);
  object(`gita/verses/${p.chapter}/${p.verse}.json`,{passage:p,commentaries:records},'application/json; charset=utf-8');
  await html(`/gita/${p.chapter}/${p.verse}`);counts.gita++;
  for(const version of [1,2])for(const format of ['json','markdown']){const response=await R.legacyPassage(version,p.chapter,p.verse,format);assert.equal(response.status,200);object('api/'+sha(JSON.stringify([`/api/v${version}/passages/gita/${p.chapter}/${p.verse}`,format]))+(format==='json'?'.json':'.md'),await response.text(),response.headers.get('content-type'));}
 }
 for(let chapter=1;chapter<=18;chapter++){
  object(`gita/chapters/${chapter}.json`,{passages:corpus.verses.filter(p=>p.chapter===chapter),commentaries:R.context.commentaries.filter(c=>c.chapter===chapter)},'application/json; charset=utf-8');
  await html('/gita/'+chapter);
  for(const author of R.publicCommentaryAuthors){await html(`/gita/commentaries/${author.id}/${chapter}`);
   for(const format of ['json','markdown']){const response=await R.legacyAuthorChapter(author.id,chapter,format);assert.equal(response.status,200);object('api/'+sha(JSON.stringify([`/api/v2/commentaries/authors/${author.id}/chapters/${chapter}`,format]))+(format==='json'?'.json':'.md'),await response.text(),response.headers.get('content-type'));}
  }
 }
 for(const author of R.publicCommentaryAuthors)await html(`/gita/commentaries/${author.id}`);
 }
 for(const path of ['/','/texts','/commentaries','/gita','/bible','/quran','/gita/commentaries','/data','/sources','/methodology','/valmiki-ramayana','/ramcharitmanas','/diamond-sutra'])await html(path);
 for(const group of new Set(sectionsFor(getText('bible')).map(s=>s.group)))if(group)await html('/bible/'+group);
 if(selectedWorks.includes('gita')) object('gita/search-index.json',readFileSync('work/derived/gita-search-index.json','utf8'),'application/json; charset=utf-8');
 if(selectedWorks.includes('gita')) object('gita/core.json',corpus,'application/json; charset=utf-8');
 // Restore/verify archival bytes explicitly before publication; URLs stay stable.
 if(selectedWorks.includes('gita')) for(const file of await verifyDownloads()) {
  const path=downloadDirectory+'/'+file.path.slice(5);
  const contentType=({'json':'application/json','jsonl':'application/x-ndjson','xml':'application/xml','csv':'text/csv'}[file.path.split('.').at(-1)]||'text/plain')+'; charset=utf-8';
  object('downloads/'+file.path,readFileSync(path).toString('utf8'),contentType);
 }
 const metadata={...corpus};delete metadata.verses;object('gita/metadata.json',metadata,'application/json; charset=utf-8');
 if(selectedWorks.includes('gita'))assert.equal(counts.gita,700);if(selectedWorks.includes('bible')){assert.equal(counts.bible,37654);assert.equal(counts.psalmHeadings,138);assert.equal(counts.explicitOmissions,30);}if(selectedWorks.includes('quran')){assert.equal(counts.quran,6236);assert.equal(counts.openingBasmalas,112);}
 const finalRelease='reading-'+sha(JSON.stringify(objects.map(o=>[o.key.replace(`pub/${release}/`,''),o.decodedSha256,o.contentType]).sort(([a],[b])=>a.localeCompare(b)))).slice(0,24);
 if(finalRelease!==release){const old=release;renameSync(directory,'work/publication/'+finalRelease);release=finalRelease;directory='work/publication/'+release;for(const o of objects)o.key=o.key.replace(`pub/${old}/`,`pub/${release}/`);}
 const report={status:'passed',release,works:selectedWorks,masterParity:parity.tables,counts,coverage,commentaries:R.context.commentaries.length,objects:objects.length,rawBytes,storedBytes:objects.reduce((s,o)=>s+o.bytes,0),maxObjectBytes,maxObjectLimit:8*1024*1024,browserUsed:false,activeReleaseChanged:false};
 writeFileSync(directory+'/verification.json',JSON.stringify(report,null,2)+'\n');
 writeFileSync(directory+'/routes.json',JSON.stringify(routes));
 writeFileSync(directory+'/upload-manifest.json',JSON.stringify({release,objects}));
 mkdirSync('corpus/publication',{recursive:true});writeFileSync('corpus/catalogs/gita-metadata.json',JSON.stringify(metadata));
 const priorPin=JSON.parse(readFileSync('corpus/publication/active.json','utf8'));const workReleases={...priorPin.workReleases,...Object.fromEntries(selectedWorks.map(w=>[w,release]))};
 writeFileSync(directory+'/pin.json',JSON.stringify({release,workReleases,origin:'https://f000.backblazeb2.com/file/openartha',maxObjectBytes:8*1024*1024},null,2)+'\n');
 writeFileSync('work/publication/current-build.json',JSON.stringify({directory}));
 console.log(JSON.stringify(report,null,2));
}finally{await db.query('ROLLBACK');await db.end();}

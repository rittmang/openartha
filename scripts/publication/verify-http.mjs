import assert from'node:assert/strict';import{writeFileSync}from'node:fs';
const base=process.argv[2]||'http://localhost:5175';const checks=[];
for(const path of ['/','/texts','/gita','/gita/1','/gita/1/1','/gita/13/1','/gita/commentaries/edwin-arnold/1','/bible','/bible/GEN/1','/bible/GEN/1/1','/bible/PSA/3','/bible/NEH/7/68','/bible/2ES/7/36','/quran/2','/quran/2/255']){
 const r=await fetch(base+path);assert.equal(r.status,200,path);const h=await r.text();assert.equal((h.match(/<head>/g)||[]).length,1,path);assert(h.includes('rel="stylesheet"'),path);assert(!h.includes('temporarily unavailable'),path);
 if(['/bible/GEN/1/1','/quran/2/255'].includes(path))for(const layer of ['original','roman','english'])assert(h.includes(`data-layer="${layer}"`),path+' '+layer);
 if(path==='/gita/1/1')assert(h.includes('Sanskrit · Devanagari')&&h.includes('Sanskrit · IAST')&&h.includes('commentaries'));
 if(path==='/bible/PSA/3')assert(h.includes('Psalm heading'));
 if(path==='/quran/2')assert(h.includes('Opening basmala'));
 const css=h.match(/rel="stylesheet" href="([^\"]+)"/)[1];assert.equal((await fetch(base+css)).status,200,'CSS '+css);checks.push({path,status:200,styles:200});
}
for(const path of ['/api/v1/passages/gita/1/1','/api/v2/passages/gita/1/1','/api/v2/works/gita/passages/1/1','/api/v2/commentaries/authors/edwin-arnold/chapters/1','/api/reader/bible/GEN/1/1','/api/reader/quran/2/255']){
 const r=await fetch(base+path);assert.equal(r.status,200,path);const payload=await r.json();assert(payload.data,path);if(path.includes('/v2/') && path.includes('/passages/'))assert.equal(payload.data.commentaries.length,30);checks.push({path,status:200});
 const head=await fetch(base+path,{method:'HEAD'});assert.equal(head.status,200);assert.equal(await head.text(),'');
 const conditional=await fetch(base+path,{headers:{'if-none-match':r.headers.get('etag')}});assert.equal(conditional.status,304);
}
const md=await fetch(base+'/api/v2/passages/gita/1/1',{headers:{accept:'text/markdown'}});assert.match(md.headers.get('content-type'),/markdown/);assert.match(await md.text(),/Supplied translations and commentaries/);
for(const path of ['/bible/GEN/999/999','/api/reader/quran/999/999']){const r=await fetch(base+path);assert.equal(r.status,404);assert.equal(r.headers.get('cache-control'),'no-store');}
const report={status:'passed',base,browserUsed:false,checks};writeFileSync('work/publication/local-http-verification.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));

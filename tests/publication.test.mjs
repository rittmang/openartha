import test from 'node:test';
import assert from 'node:assert/strict';
import { artifactFor, createArtifactDelivery } from '../app/lib/artifact-delivery.ts';
const request=(path,init)=>new Request('https://openartha.test'+path,init);
test('bounded routes: ordinary pages and APIs select artifacts, dynamic searches remain separate',()=>{
 for(const path of ['/','/commentaries','/bible/GEN/1','/bible/GEN/1/1','/quran/2/255','/gita/2/47','/gita/commentaries/edwin-arnold/1','/api/reader/bible/GEN/1/1','/api/v2/passages/gita/2/47','/data/gita-1.0.0-rc.1/gita.json'])assert(artifactFor(request(path)),path);
 for(const path of ['/bible?q=light','/bible/edition','/bible/source/unit_abc','/api/v3/works','/gita?cursor=a&cursor=b','/gita?_rsc=a'])assert.equal(artifactFor(request(path)),undefined,path);
 assert.equal(artifactFor(request('/gita',{method:'POST'})),undefined);
 assert.equal(artifactFor(request('/gita',{headers:{rsc:'1'}})),undefined);
 const a=artifactFor(request('/api/v1/passages/gita/2/47'));
 assert.deepEqual(a,artifactFor(request('/api/v1/works/gita/passages/2/47')));
 assert.notEqual(a.key,artifactFor(request('/api/v1/passages/gita/2/47',{headers:{Accept:'text/markdown'}})).key);
});
test('cold delivery streams without reading or parsing content; HEAD and conditionals are correct',async()=>{
 let calls=0;
 const get=async()=>{calls++;const r=new Response('exact original text',{headers:{'content-type':'text/html; charset=utf-8','x-bz-info-sha256':'abc'}});r.json=()=>{throw Error('body parsed')};r.arrayBuffer=()=>{throw Error('body buffered')};return r;};
 const deliver=createArtifactDelivery({origin:'https://origin.test',release:'test',fetch:get});
 const r=await deliver(request('/bible/GEN/1/1'));assert.equal(r.status,200);assert.equal(await r.text(),'exact original text');assert.equal(r.headers.get('X-Publication'),'test');assert.match(r.headers.get('cache-control'),/max-age=60/);
 const head=await deliver(request('/bible/GEN/1/1',{method:'HEAD'}));assert.equal(head.status,200);assert.equal(await head.text(),'');
 const unchanged=await deliver(request('/bible/GEN/1/1',{headers:{'if-none-match':'W/"abc"'}}));assert.equal(unchanged.status,304);assert.equal(await unchanged.text(),'');assert.equal(calls,3);
});
test('failures never become cached successful empty readings',async()=>{
 for(const [status,expected] of [[404,404],[429,503],[500,503]]){
  let cached=false;const d=createArtifactDelivery({fetch:async()=>new Response('',{status}),cache:{match:async()=>undefined,put:async()=>{cached=true;}},waitUntil:()=>{}});
  const r=await d(request('/quran/2/255'));assert.equal(r.status,expected);assert.equal(r.headers.get('cache-control'),'no-store');assert.equal(cached,false);
 }
 const d=createArtifactDelivery({fetch:async()=>{throw Error('offline')}});assert.equal((await d(request('/gita'))).status,503);
});
test('cached responses are release-scoped and avoid an origin request',async()=>{
 let key;const d=createArtifactDelivery({origin:'https://origin.test',release:'pin-a',fetch:async()=>{throw Error('origin touched')},cache:{match:async(k)=>{key=k.url;return new Response('cached',{headers:{etag:'"cached"'}})}}});
 const r=await d(request('/api/reader/quran/2/255'));assert.equal(await r.text(),'cached');assert.match(key,/\/pub\/pin-a\/read\//);assert.equal(r.headers.get('access-control-allow-origin'),'*');
});
test('layered API preflight never reaches storage, and author chapters are published reads',async()=>{
 assert(artifactFor(request('/api/v2/commentaries/authors/edwin-arnold/chapters/1')));
 assert(artifactFor(request('/api/reader/valmiki-ramayana/1/1/1?scope=exact')));
 const d=createArtifactDelivery({fetch:async()=>{throw Error('storage reached for OPTIONS')}});
 const r=await d(request('/api/reader/bible/GEN/1/1',{method:'OPTIONS'}));assert.equal(r.status,204);assert.match(r.headers.get('access-control-allow-methods'),/HEAD/);
});

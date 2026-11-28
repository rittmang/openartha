// Local artifact server. Incremental releases reuse unchanged, immutable B2
// objects through the existing pin; no database or deployed application reads.
import { createServer } from 'node:http';
import { readFileSync,existsSync,statSync } from 'node:fs';
import { resolve,extname } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { artifactFor, createArtifactDelivery } from '../../app/lib/artifact-delivery.ts';
const directory=process.argv[2];if(!directory)throw Error('Provide work/publication/<release>');
const manifest=JSON.parse(readFileSync(directory+'/upload-manifest.json'));
const files=new Map(manifest.objects.map(o=>[o.key,o]));
const deliver=createArtifactDelivery({release:manifest.release,origin:'http://artifact.local',fetch:async url=>{
 const o=files.get(new URL(url).pathname.slice(1));if(!o)return new Response(null,{status:404});
 // Match native fetch semantics: the delivery helper receives decoded bytes.
 return new Response(gunzipSync(readFileSync(directory+'/'+o.file)),{headers:{'content-type':o.contentType,'x-bz-info-sha256':o.sha256}});
}});
const unchanged=createArtifactDelivery();
const dynamicOrigin=process.env.PREVIEW_DYNAMIC_ORIGIN;
if(dynamicOrigin&&!['127.0.0.1','localhost','[::1]'].includes(new URL(dynamicOrigin).hostname))throw Error('Dynamic preview must use a loopback server');
const server=createServer(async(req,res)=>{try{
 const request=new Request('http://localhost:5175'+req.url,{method:req.method,headers:req.headers});
 const selected=artifactFor(request);
 let response=selected&&files.has(`pub/${manifest.release}/${selected.key}`)?await deliver(request):await unchanged(request);
 if(!response){const root=resolve('dist/client');const path=resolve(root,'.'+decodeURIComponent(new URL(request.url).pathname));
  if(path.startsWith(root+'/')&&existsSync(path)&&statSync(path).isFile())response=new Response(readFileSync(path),{headers:{'content-type':({'.css':'text/css','.woff2':'font/woff2','.svg':'image/svg+xml','.png':'image/png','.js':'text/javascript'}[extname(path)]||'application/octet-stream')}});
 }
 if(!response&&dynamicOrigin&&['GET','HEAD'].includes(req.method)){
  const headers=new Headers(req.headers);headers.delete('host');
  response=await fetch(new URL(req.url,dynamicOrigin),{method:req.method,headers,redirect:'manual'});
 }
 response??=new Response('This offline preview covers published readings. Dynamic API/search remains available through pnpm preview.',{status:404});
 const headers=new Headers(response.headers);headers.delete('content-encoding');headers.delete('content-length');
 res.writeHead(response.status,Object.fromEntries(headers));res.end(Buffer.from(await response.arrayBuffer()));
 }catch{res.writeHead(500,{'cache-control':'no-store'});res.end('Local preview failed');}});
server.listen(Number(process.env.PORT||5175),'0.0.0.0',()=>console.log('Offline publication preview: http://localhost:'+(process.env.PORT||5175)));

import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import pg from 'pg';
const destination='work/publication/source';mkdirSync(destination,{recursive:true});
const db=new pg.Client({connectionString:JSON.parse(readFileSync('work/v3/local-postgres.json','utf8')).url});
await db.connect();await db.query('BEGIN READ ONLY');
try {
 const parity=JSON.parse(readFileSync('work/publication/master-parity.json','utf8'));assert.equal(parity.status,'passed');
 const rows=(await db.query("SELECT u.*,r.edition_id FROM openartha.units u JOIN openartha.revisions r ON r.id=u.revision_id WHERE r.work_id='gita' AND r.id=ANY($1::text[])",[parity.masterRevisions])).rows;
 const records=new Map(rows.map(u=>[`${u.edition_id}\0${u.source_key}`,u]));
 const decode=value=>{
  if(Array.isArray(value))return value.map(decode);
  if(value&&typeof value==='object'){
   if('$gitaText'in value){const p=value.$gitaText;const u=records.get(`${p.datasetId}\0${p.key}`);assert(u,'Missing Gita preservation record');assert.equal(createHash('sha256').update(u.text).digest('hex'),u.text_checksum);return p.start===undefined?u.text:u.text.slice(p.start,p.end);}
   return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,decode(v)]));
  }return value;
 };
 const files={},tables={};
 for(const u of rows.filter(u=>u.edition_id==='gita-preservation-catalog-v1')){
  const m=JSON.parse(u.metadata_json);
  if(u.source_key.startsWith('file:')){const value=decode(m.template);files[u.source_key.slice(5)]=value;
   const original=readFileSync(u.source_key.slice(5),'utf8');const expected=m.format==='jsonl'?original.trimEnd().split('\n').map(JSON.parse):JSON.parse(original);assert.deepEqual(value,expected,'Gita local input diverges from master reconstruction');
  }else if(u.source_key.startsWith('sql:'))tables[m.table]=decode(m.template);
 }
 assert.equal(files['corpus/gita/gita.json'].verses.length,700);
 writeFileSync(destination+'/gita.json',JSON.stringify(files['corpus/gita/gita.json']));
 writeFileSync(destination+'/reconstructed.json',JSON.stringify({files,tables}));
 console.log(JSON.stringify({status:'recovered',verses:700,jsonDocuments:Object.keys(files).length,tables:Object.fromEntries(Object.entries(tables).map(([k,v])=>[k,{rows:v.length,columns:Object.keys(v[0]||{})}]))}));
}finally{await db.query('ROLLBACK');await db.end();}

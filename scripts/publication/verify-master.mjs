// Compare every field in the offline read replica against a single read-only
// master transaction. No source selection relies on an old filesystem export.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { parseEnv } from 'node:util';
import pg from 'pg';
import { connectionOptions } from '../../app/lib/v3/postgres.ts';
import { createHash } from 'node:crypto';
import { currentRelease } from '../../app/lib/v3/core.ts';
import assert from 'node:assert/strict';
const directory='work/publication';mkdirSync(directory,{recursive:true});
const values=parseEnv(readFileSync(process.argv[2] || '../spam/.dev.vars','utf8'));
const value=values.OPENARTHA_DATABASE_URL || values.DATABASE_ADMIN_URL || values.PLANETSCALE_ADMIN_DATABASE_URL || values.DATABASE_URL || values.PLANETSCALE_DATABASE_URL;
const config=connectionOptions(value);config.port=5432;config.query_timeout=600000;
const target=createHash('sha256').update(`${config.host}:${config.port}/${config.database}`).digest('hex');
assert.equal(target,'4935a4a8d6b2eb69e5ff04886c148c6f49759a758504e741397f79a72c6f0d4b','Unexpected master target');
config.ssl={...config.ssl,minVersion:'TLSv1.3',maxVersion:'TLSv1.3',ciphers:'TLS_CHACHA20_POLY1305_SHA256'};
const remote=new pg.Client(config),local=new pg.Client({connectionString:JSON.parse(readFileSync('work/v3/local-postgres.json','utf8')).url,query_timeout:600000});
const tables={works:["t.id=ANY($1::text[])",'t.id'],revisions:["t.id=ANY($2::text[])",'t.id'],units:["t.revision_id=ANY($2::text[])",'t.id'],reference_entries:["t.work_id=ANY($1::text[])",'t.id'],realizations:["t.revision_id=ANY($2::text[])",'t.unit_id,t.ref_ordinal'],relations:["t.unit_id IN (SELECT u.id FROM openartha.units u JOIN openartha.revisions r ON r.id=u.revision_id WHERE r.id=ANY($2::text[]))",'t.id']};
const report={targetFingerprint:target,verifiedTls:true,status:'pending',readOnly:true,works:['gita','bible','quran'],release:currentRelease.id,tables:{}};
try{
 await remote.connect();remote.connection.stream.setMaxSendFragment(4096);await local.connect();
 for(const db of [remote,local]){await db.query('BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY');await db.query("SET LOCAL statement_timeout='600s'");}
 const revisions=(await remote.query('SELECT id FROM openartha.revisions WHERE work_id=ANY($1::text[])',[report.works])).rows.map(r=>r.id);
 report.masterRevisions=revisions;
 for(const [name,[where,order]] of Object.entries(tables)){
   const sql=`SELECT count(*)::int AS rows,md5(string_agg(md5(to_jsonb(t)::text),'' ORDER BY ${order})) AS fingerprint FROM openartha.${name} t WHERE ${where} AND cardinality($1::text[])>0 AND cardinality($2::text[])>0`;
   const expected=(await remote.query(sql,[report.works,revisions])).rows[0];const actual=(await local.query(sql,[report.works,revisions])).rows[0];

   assert.deepEqual(actual,expected,`Offline ${name} differs from authoritative master`);report.tables[name]=expected;
   console.log(JSON.stringify({table:name,...expected,parity:'passed'}));
 }
 report.status='passed';writeFileSync(directory+'/master-parity.json',JSON.stringify(report,null,2)+'\n');
}catch(e){console.error(JSON.stringify({status:'failed',type:e.code||e.name,message:e instanceof assert.AssertionError?e.message:'Master verification failed (private connection details omitted)'}));process.exitCode=1;}
finally{for(const db of [remote,local]){await db.query('ROLLBACK').catch(()=>{});await db.end().catch(()=>{});}}

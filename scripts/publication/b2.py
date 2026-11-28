#!/usr/bin/env python3
"""Publication-only Backblaze operator. Never prints credentials or touches another bucket."""
import argparse, base64, concurrent.futures, hashlib, http.client, json, os, threading, urllib.error, urllib.request
from pathlib import Path
BUCKET = 'openartha'

def request(url, payload=None, token=None, headers=None, raw=False):
    data = payload if raw else json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={**({'Authorization':token} if token else {}), **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            detail=json.loads(error.read());error.b2_code=detail.get('code');error.b2_message=detail.get('message')
        except Exception:pass
        raise

def credentials(filename):
    # These two credentials in ror-php are literal values, not interpolated URLs.
    values = {}
    for line in Path(filename).read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            k,v=line.split('=',1);values[k.strip()]=v.strip().strip('\"\'')
    return values['B2_KEY_ID'],values['B2_APP_KEY']

def authorize(filename):
    key,secret=credentials(filename)
    token='Basic '+base64.b64encode((key+':'+secret).encode()).decode()
    return request('https://api.backblazeb2.com/b2api/v2/b2_authorize_account',token=token)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['setup','upload','verify']);parser.add_argument('--credentials',default='../ror-php/.env');parser.add_argument('--directory');parser.add_argument('--workers',type=int,default=12)
    args=parser.parse_args();account=authorize(args.credentials)
    def api(name,payload):return request(account['apiUrl']+'/b2api/v2/'+name,payload,account['authorizationToken'])
    buckets=api('b2_list_buckets',{'accountId':account['accountId'],'bucketName':BUCKET})['buckets']
    if not buckets and args.action!='setup':raise RuntimeError('Missing openartha bucket; run explicit setup first')
    if not buckets:
        bucket=api('b2_create_bucket',{'accountId':account['accountId'],'bucketName':BUCKET,'bucketType':'allPublic','bucketInfo':{'Cache-Control':'public, max-age=31536000, immutable'},'corsRules':[{'corsRuleName':'public-reading','allowedOrigins':['*'],'allowedHeaders':['range','if-none-match'],'allowedOperations':['b2_download_file_by_name'],'exposeHeaders':['ETag','Content-Length','Content-Type','Content-Encoding'],'maxAgeSeconds':86400}]})
    else: bucket=buckets[0]
    if bucket['bucketName']!=BUCKET or bucket['bucketType']!='allPublic':raise RuntimeError('Expected public openartha bucket; no existing settings changed')
    public=account['downloadUrl']+'/file/'+BUCKET
    print(json.dumps({'bucket':BUCKET,'bucketId':bucket['bucketId'],'publicBase':public,'region':'us-west-000','otherBucketsChanged':False}),flush=True)
    if args.action=='setup':return
    directory=Path(args.directory).resolve();manifest=json.loads((directory/'upload-manifest.json').read_text())
    if args.action=='verify':
        expected={entry['key']:entry for entry in manifest['objects']};seen=set();start=None
        while True:
            payload={'bucketId':bucket['bucketId'],'prefix':'pub/'+manifest['release']+'/','maxFileCount':5000}
            if start:payload['startFileName']=start
            page=api('b2_list_file_names',payload)
            for item in page['files']:
                name=item['fileName']
                if name not in expected:raise RuntimeError('Unexpected remote object')
                entry=expected[name]
                if item['fileInfo'].get('sha256')!=entry['sha256'] or item['contentLength']!=entry['bytes'] or item['contentType']!=entry['contentType']:raise RuntimeError('Remote metadata mismatch')
                seen.add(name)
            start=page.get('nextFileName')
            if not start:break
        if seen!=set(expected):raise RuntimeError('Remote publication incomplete')
        report={'status':'passed','bucket':BUCKET,'publication':manifest['release'],'objectsVerified':len(seen),'storedBytes':sum(entry['bytes'] for entry in expected.values()),'checks':['complete object inventory','compressed byte lengths','SHA-256 metadata','MIME types','server-validated SHA-1 per upload'],'activeReleaseChanged':False}
        (directory/'b2-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);return
    local=threading.local()
    def upload_request(endpoint,body,headers):
        import urllib.parse
        target=urllib.parse.urlsplit(endpoint['uploadUrl'])
        if getattr(local,'upload_host',None)!=target.netloc or not getattr(local,'connection',None):
            local.connection=http.client.HTTPSConnection(target.netloc,timeout=120)
            local.upload_host=target.netloc
        local.connection.request('POST',target.path,body=body,headers={**headers,'Authorization':endpoint['authorizationToken'],'Content-Length':str(len(body))})
        response=local.connection.getresponse();payload=response.read()
        if response.status>=400:
            error=urllib.error.HTTPError(endpoint['uploadUrl'],response.status,'Backblaze upload failed',response.headers,None)
            try:
                detail=json.loads(payload);error.b2_code=detail.get('code');error.b2_message=detail.get('message')
            except Exception:pass
            raise error
        return json.loads(payload)
    def upload(entry):
        # Exact immutable key, checksum metadata, resumable idempotent upload.
        body=(directory/entry['file']).read_bytes()
        if hashlib.sha256(body).hexdigest()!=entry['sha256']:raise RuntimeError('Local object changed')
        if not hasattr(local,'endpoint'):local.endpoint=api('b2_get_upload_url',{'bucketId':bucket['bucketId']})
        import urllib.parse, time
        for attempt in range(5):
            try:
                result=upload_request(local.endpoint,body,{'X-Bz-File-Name':urllib.parse.quote(entry['key'],safe='/'),'Content-Type':entry['contentType'],'X-Bz-Content-Sha1':hashlib.sha1(body).hexdigest(),'X-Bz-Info-sha256':entry['sha256'],'X-Bz-Info-b2-cache-control':urllib.parse.quote('public, max-age=31536000, immutable',safe=''),**({'X-Bz-Info-b2-content-encoding':'gzip'} if entry.get('encoding')=='gzip' else {})})
                if result['contentSha1']!=hashlib.sha1(body).hexdigest():raise RuntimeError('Upload integrity mismatch')
                return entry['key']
            except (urllib.error.URLError, OSError, http.client.HTTPException) as error:
                if isinstance(error,urllib.error.HTTPError) and error.code not in [401,408,429,500,502,503,504]:raise
                time.sleep(min(2**attempt,16));
                if getattr(local,'connection',None):local.connection.close();local.connection=None
                local.endpoint=api('b2_get_upload_url',{'bucketId':bucket['bucketId']})
        raise RuntimeError('Upload retries exhausted')
    receipt=directory/'uploaded.jsonl';done=set()
    if receipt.exists():done={json.loads(line)['key'] for line in receipt.read_text().splitlines()}
    pending=[e for e in manifest['objects'] if e['key'] not in done]
    with receipt.open('a') as stream,concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i,key in enumerate(pool.map(upload,pending)):
            stream.write(json.dumps({'key':key})+'\n');stream.flush()
            if (i+1)%500==0:print(json.dumps({'uploaded':len(done)+i+1,'total':len(manifest['objects'])}),flush=True)
    print(json.dumps({'status':'staged','objects':len(manifest['objects']),'publicBase':public,'activeReleaseChanged':False}),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as error:
        # urllib exceptions may contain signed URLs. Report only class/status.
        print(json.dumps({'status':'failed','type':type(error).__name__,'httpStatus':getattr(error,'code',None),'providerCode':getattr(error,'b2_code',None),'providerMessage':getattr(error,'b2_message',None),'reasonType':type(getattr(error,'reason',None)).__name__}));raise SystemExit(1)

"""Read-only CKAN catalogue discovery. No dataset auto-downloads."""
import json
from datetime import datetime, timezone
from . import __version__
from urllib.parse import urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler

ENDPOINTS = {'ireland': 'https://data.gov.ie/api/3/action/package_search'}
MAX_BYTES = 5_000_000

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Catalogue redirect refused; update the verified endpoint before retrying')

def fetch_json(url):
    req=Request(url,headers={'User-Agent':f'DataSuitabilityAtlas/{__version__} (metadata evaluation)','Accept':'application/json'})
    with build_opener(NoRedirect).open(req,timeout=20) as response:
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError('Catalogue response exceeds 5 MB limit')
    return json.loads(raw)

def search_remote(query, provider='ireland', limit=20, page_size=10, fetcher=fetch_json):
    if provider not in ENDPOINTS: raise ValueError('Unsupported catalogue provider')
    if not isinstance(query,str) or not query.strip() or len(query)>500: raise ValueError('Query must contain 1–500 characters')
    if type(limit) is not int or type(page_size) is not int or not 1<=limit<=100 or not 1<=page_size<=50: raise ValueError('Limit 1–100; page size 1–50')
    items, pages, seen=[],[],set()
    start=0
    retrieved=datetime.now(timezone.utc).isoformat()
    for _ in range(100):
        url=ENDPOINTS[provider]+'?'+urlencode({'q':query,'rows':min(page_size,limit-len(items)),'start':start})
        payload=fetcher(url)
        if not isinstance(payload,dict) or payload.get('success') is not True: raise ValueError('Catalogue returned an unsuccessful response')
        result=payload.get('result',{})
        if not isinstance(result,dict): raise ValueError('Unexpected catalogue result schema')
        batch=result.get('results')
        if not isinstance(batch,list) or type(result.get('count')) is not int or result.get('count', -1)<0: raise ValueError('Unexpected catalogue response schema')
        pages.append({'url':url,'retrieved_at':retrieved,'response':payload})
        if not batch: break
        before=len(items)
        for entry in batch:
            if not isinstance(entry,dict): raise ValueError('Catalogue entry must be an object')
            identity=entry.get('id')
            if not isinstance(identity,str) or not identity: raise ValueError('Catalogue dataset lacks a valid ID')
            if identity in seen: continue
            seen.add(identity)
            organization=entry.get('organization') or {}
            if not isinstance(organization,dict): raise ValueError('Catalogue organization must be an object')
            for key in ('tags','resources'):
                if key in entry and (not isinstance(entry[key],list) or not all(isinstance(v,dict) for v in entry[key])):
                    raise ValueError('Catalogue '+key+' must be a list of objects')
            items.append({'id':provider+':'+identity,'title':entry.get('title') or identity,
                'description':entry.get('notes') or '', 'tags':[t.get('name','') for t in entry.get('tags',[])],
                'publisher':organization.get('title') or entry.get('author') or '',
                'source':'https://data.gov.ie/dataset/'+str(entry.get('name') or identity),
                'license':entry.get('license_id') or '', 'license_evidence':entry.get('license_url') or '',
                'resources':[{'url':r.get('url'), 'format':r.get('format'), 'name':r.get('name')} for r in entry.get('resources',[])],
                'retrieved_at':retrieved,'scope':'unknown',
                'evidence_note':'Publisher-supplied catalogue metadata. No geographic, licence-restriction or population assumptions added.'})
            if len(items)>=limit: break
        start+=len(batch)
        if len(items)>=limit or start>=result['count']: break
        if len(items)==before: raise ValueError('Catalogue repeated a page without new records')
    return {'provider':provider,'query':query,'retrieved_at':retrieved,'total_matches':pages[0]['response']['result']['count'],
            'returned':len(items),'catalog':items,'pages':pages}

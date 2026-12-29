"""Optional network diagnostics; network errors never become verified media claims."""
import argparse, concurrent.futures, json, urllib.request, urllib.error
from validate_content import load

def probe(url):
 try:
  req=urllib.request.Request(url,method='HEAD',headers={'User-Agent':'PacificFrequenciesResearch/0.1 (link check)'})
  with urllib.request.urlopen(req,timeout=8) as r:return {'url':url,'status':r.status,'note':'HTTP response only; content/playback not verified'}
 except urllib.error.HTTPError as e:return {'url':url,'status':e.code,'note':'HTTP response; HEAD may be restricted'}
 except Exception as e:return {'url':url,'status':None,'note':str(e)}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=0);a=parser.parse_args();d=load();urls=list(dict.fromkeys([s['url'] for s in d['sources']]+[m['url'] for m in d['media'] if m.get('url')]))
 if a.limit:urls=urls[:a.limit]
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:result=list(pool.map(probe,urls))
 print(json.dumps(result,indent=2));raise SystemExit(1 if any(not isinstance(r['status'],int) or not 200<=r['status']<400 for r in result) else 0)

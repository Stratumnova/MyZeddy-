#!/usr/bin/env python3
"""Optional portable standard-library client. The app remains the sole owner of model state."""
import argparse,getpass,json,os,urllib.request
def main():
    p=argparse.ArgumentParser(description='MyZeddy local assistant — read and propose only')
    p.add_argument('--url',default='http://127.0.0.1:18765/mcp')
    p.add_argument('method',choices=['list','call','propose'])
    p.add_argument('name',nargs='?',default='status')
    p.add_argument('arguments',nargs='?',default='{}')
    a=p.parse_args()
    from urllib.parse import urlsplit
    u=urlsplit(a.url)
    if u.scheme!='http' or u.hostname not in ('127.0.0.1','localhost') or u.path!='/mcp' or u.username or u.password:raise SystemExit('Use a trusted local/forwarded loopback URL only.')
    token=os.environ.get('ZEDDY_MCP_TOKEN') or getpass.getpass('Temporary MyZeddy token: ')
    if not token:raise SystemExit('Token required.')
    def rpc(method,params):
        req=urllib.request.Request(a.url,data=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','Accept':'application/json, text/event-stream'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=15) as r:
            result=json.load(r)
            if 'error' in result:raise RuntimeError(result['error'])
            return result['result']
    rpc('initialize',{})
    if a.method=='list':result=rpc('tools/list',{})
    else:
        args=json.loads(a.arguments)
        if not isinstance(args,dict):raise SystemExit('Arguments must be a JSON object.')
        if a.method=='propose':args=dict(action=a.name.replace('_','-'),arguments=args);name='propose_control'
        else:name=a.name.replace('-','_')
        result=rpc('tools/call',dict(name=name,arguments=args))
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

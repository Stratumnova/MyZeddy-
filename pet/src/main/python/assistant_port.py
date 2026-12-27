"""Optional loopback MCP endpoint. Remote cloud assistants need a trusted local relay.
All model-changing operations remain local, owner-confirmed and gated.
"""
import json,secrets,hmac,time,threading
from http.server import HTTPServer,BaseHTTPRequestHandler
PORT=18765
SERVER=None;TOKEN=None;EXPIRES=0;PROPOSAL=None
TOOLS={
'status':('Current local model and runtime status',{}),
'run-report':('Export a pre/during/post Markdown report',{'phase':{'type':'string','enum':['pre','during','post']}}),
'queue-info':('Read planned set summaries, never release',{}),
'engine-exams':('List sealed exam identifiers, not questions',{}),
'sequence-status':('Read optional sequence state',{}),
'first-preview':('Inspect the unreleased first set',{}),
'draft':('Inspect the current lesson draft',{}),
'draft-check':('Validate the draft against curriculum, queue and sealed exam catalog',{}),
'queue-preview':('Preview the draft for queue placement',{}),
'queue-check':('Recheck the current queue',{}),
'queue-get':('Read a planned set',{'id':{'type':'string'}}),
'engine-boundary':('Inspect the committed exam boundary',{}),
'rollback-list':('List verified rollback candidates',{}),
'rollback-preview':('Inspect exact rollback plan without applying',{'step':{'type':'integer'}}),
'rollback-recovery-preview':('Inspect interrupted rollback evidence',{}),
'exam-recovery-preview':('Inspect aggregate exam recovery evidence',{}),
'release-preview':('Inspect next release; no release',{}),
'sequence-preview':('Inspect exact sequence; never arm',{}),
'engine-preview':('Inspect owner control request without executing',{'action':{'type':'string'},'arguments':{'type':'object'}}),
'generate-check':('Preview 1 to 100 new character-copy lessons, checked against sealed exams, history and queue; no draft changes',{'count':{'type':'integer','minimum':1,'maximum':100},'bytes':{'type':'string','enum':['all','1','2','3','4']},'style':{'type':'string','enum':['plain','period','space-period']}}),
'import-check':('Validate a proposed Markdown lesson pack without importing',{'markdown':{'type':'string'}}),
'xray-history':('Verified checkpoint timeline',{}),
'xray-weight-history':('Track one pathway across verified checkpoint history',{'key':{'type':'string'},'offset':{'type':'integer'}}),
'xray-brain':('Paged committed brain inventory',{'step':{'type':'integer'},'offset':{'type':'integer'}}),
'xray-pathways':('Paged weights by family or node',{'step':{'type':'integer'},'offset':{'type':'integer'},'family':{'type':'string','enum':['d','i','r','o']},'node':{'type':'integer'}}),
'xray-characters':('Character exposure and byte connections',{'step':{'type':'integer'},'offset':{'type':'integer'}}),
'xray-answers':('Free answers and forced EOS margins for trained lessons',{'step':{'type':'integer'},'offset':{'type':'integer'}}),
'xray-sleep':('Paged active Sleep telemetry; not committed weights',{'step':{'type':'integer'},'offset':{'type':'integer'}}),
'xray-exam':('Sealed exam aggregates only',{'step':{'type':'integer'}}),
'talk':('Read-only generation from committed model',{'question':{'type':'string'},'step':{'type':'integer'}}),
'propose-control':('Submit a control suggestion for owner review in MyZeddy; never execute',{'action':{'type':'string','enum':['start','stop','sleep','presleep','stop-at','set','growth','prune','watch','clear-stop','stop-now','release','sequence-arm','sequence-hold','rollback-apply','rollback-recover','exam-recover','draft-import','draft-generate','queue-add','queue-assign-exam','queue-move','queue-remove','queue-mode','queue-hold','draft-first','draft-add','draft-delete','cancel-launch']},'arguments':{'type':'object'}}),
}
def definitions():
    return [dict(name=k.replace('-','_'),description=d,inputSchema=dict(type='object',properties=p,additionalProperties=False)) for k,(d,p) in TOOLS.items()]
def info(show_token=False):
    active=SERVER is not None and time.time()<EXPIRES
    r=dict(enabled=active,url=f'http://127.0.0.1:{PORT}/mcp',expires_unix=EXPIRES if active else None,scope='read-only and owner-reviewed suggestions')
    if active and show_token:r['token']=TOKEN
    return r
def stop():
    global SERVER,TOKEN,EXPIRES,PROPOSAL
    old=SERVER;SERVER=None;TOKEN=None;EXPIRES=0;PROPOSAL=None
    if old:threading.Thread(target=lambda:(old.shutdown(),old.server_close()),daemon=True).start()
    return info()
def start(base):
    global SERVER,TOKEN,EXPIRES,PORT
    if SERVER and time.time()<EXPIRES:return info(True)
    if SERVER:raise ValueError('Previous session expired. Disconnect, then reconnect.')
    from portable_bridge import request
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def setup(self):super().setup();self.connection.settimeout(5)
        def reply(self,code,data=None):
            b=b'' if data is None else json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
            self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
        def do_GET(self):self.reply(405)
        def do_POST(self):
            global PROPOSAL
            if self.path!='/mcp' or self.headers.get('Host') not in (f'127.0.0.1:{PORT}',f'localhost:{PORT}'):return self.reply(403)
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'):return self.reply(403)
            if not TOKEN or time.time()>=EXPIRES or not hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+TOKEN):return self.reply(401)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=65536:return self.reply(413)
                x=json.loads(self.rfile.read(n));ident=x.get('id');method=x.get('method');p=x.get('params',{})
                if x.get('jsonrpc')!='2.0':raise ValueError('JSON-RPC 2.0 required')
                if method=='initialize':result=dict(protocolVersion='2025-03-26',capabilities={'tools':{}},serverInfo=dict(name='Zeddybase local',version='0.1'))
                elif method=='notifications/initialized' or ident is None:return self.reply(202)
                elif method=='ping':result={}
                elif method=='tools/list':result=dict(tools=definitions())
                elif method=='tools/call':
                    name=p.get('name','').replace('_','-');a=p.get('arguments',{})
                    if name not in TOOLS or type(a) is not dict or any(k not in TOOLS[name][1] for k in a):raise ValueError('Unknown tool or argument.')
                    if name=='propose-control':
                        if a.get('action') not in TOOLS[name][1]['action']['enum'] or not isinstance(a.get('arguments',{}),dict):raise ValueError('Invalid suggestion.')
                        allowed={
                            'release':set(),'sequence-arm':set(),'sequence-hold':set(),'rollback-apply':{'step'},'rollback-recover':set(),'exam-recover':set(),
                            'draft-import':{'markdown'},'draft-generate':{'count','bytes','style'},'queue-add':set(),'queue-assign-exam':{'id','exam'},
                            'queue-move':{'id','direction'},'queue-remove':{'id','restore'},'queue-mode':{'mode'},'queue-hold':{'held'},
                            'draft-first':set(),'draft-add':{'question','answer','kind'},'draft-delete':{'index'},'cancel-launch':set(),
                            'start':set(),'stop':set(),'sleep':set(),'presleep':{'enabled'},'stop-at':{'step'},'set':{'name','value'},'growth':{'amount'},
                            'prune':set(),'watch':{'method','key'},'clear-stop':set(),'stop-now':set()}
                        if not set(a.get('arguments',{}))<=allowed[a['action']]:raise ValueError('Unexpected proposal fields.')
                        PROPOSAL=dict(action=a['action'],arguments=a.get('arguments',{}),created=time.time())
                        response=dict(ok=True,data=dict(proposed=True,executed=False))
                    else:response=json.loads(request(str(base),name,json.dumps(a)))
                    result=dict(content=[dict(type='text',text=json.dumps(response,ensure_ascii=False))],isError=not response.get('ok'))
                else:return self.reply(200,dict(jsonrpc='2.0',id=ident,error=dict(code=-32601,message='Method not found')))
                return self.reply(200,dict(jsonrpc='2.0',id=ident,result=result))
            except Exception:return self.reply(400,dict(jsonrpc='2.0',id=None,error=dict(code=-32602,message='Invalid request')))
    SERVER=HTTPServer(("127.0.0.1",PORT),Handler);PORT=SERVER.server_port;TOKEN=secrets.token_urlsafe(32);EXPIRES=time.time()+900
    threading.Thread(target=SERVER.serve_forever,daemon=True).start()
    session=TOKEN
    def expire():
        if TOKEN==session:stop()
    timer=threading.Timer(900,expire);timer.daemon=True;timer.start()
    return info(True)
def proposal():
    return dict(proposal=PROPOSAL if info()['enabled'] else None)
def clear():
    global PROPOSAL
    PROPOSAL=None;return dict(cleared=True)

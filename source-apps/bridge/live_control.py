"""Application engine adapter: fixed owner commands, explicit authorization, no shell.
No authorization file is installed by this project. Tests use fixture roots and mocked commands.
"""
import datetime,hashlib,json,math,os,re,subprocess,sys,time
from pathlib import Path
import exchange as ex
import curriculum_policy as cp
GATE='live-authorization.json'
SETTINGS='z111/engine/z111-settings.json'; RUN='z111/engine/r12-run.json'
APP_VERSION='0.4'
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def load(p):return ex.load(p)
class Refused(ValueError):pass
class Engine:
    def __init__(self,root,state,runner=None):
        self.root=Path(root);self.state=Path(state);self.runner=runner or subprocess.run
    def cmd(self,args,timeout=30,json_result=False):
        r=self.runner([sys.executable,'-I',*args],cwd=self.root,capture_output=True,text=True,timeout=timeout)
        if r.returncode:raise Refused('Engine refused: '+(r.stderr or r.stdout).strip()[-600:])
        if json_result:return json.loads(r.stdout)
        return r.stdout.strip()[-700:]
    def cfg(self):return load(self.root/RUN)
    def settings(self):return load(self.root/SETTINGS)
    def status(self):return self.cmd(['z111/engine/owner.py','status'],json_result=True)
    def head(self):
        r=self.runner(['git','rev-parse','HEAD'],cwd=self.root,capture_output=True,text=True,timeout=10)
        if r.returncode:raise Refused('Cannot verify audited engine revision.')
        return r.stdout.strip()
    def gate(self,permission):
        path=self.state/GATE
        if path.is_symlink() or not path.is_file():raise Refused('Owner launch authorization is absent. No engine writes or training allowed.')
        if path.stat().st_mode & 0o077:raise Refused('Authorization file must be owner-only.')
        g=load(path);cfg=self.cfg()
        if g.get('schema')!='zeddy-app-authorization-v1' or g.get('app')!=APP_VERSION or g.get('run')!=cfg['run_id'] or g.get('engine_commit')!=self.head():raise Refused('Authorization does not match this engine, model or app version.')
        expiry=g.get('expires_unix')
        if isinstance(expiry,bool) or not isinstance(expiry,(int,float)) or not math.isfinite(expiry) or expiry<=time.time():raise Refused('Authorization expired or malformed.')
        if not isinstance(g.get('permissions'),list) or permission not in g['permissions']:raise Refused('Owner has not authorized this action.')
        return g
    def available(self,perm):
        try:self.gate(perm);return True
        except (ValueError,OSError,subprocess.SubprocessError,TypeError,KeyError):return False
    def evidence(self,status=None):
        cfg=self.cfg();s=status or self.status();run=Path(cfg['run_dir'])
        # A stale approval must not cross a save, a change in run/settings, or a new Sleep marker.
        files={}
        for k in ('owner-stop.json','owner-sleep-approval.json','owner-pause.json','trainer-started.json','owner-presleep.json','owner-decision.json','owner-boundary-prune.json'):
            f=run/k
            if f.is_file() and not f.is_symlink():files[k]=ex.sha(f)
        step=s.get('last_save')
        if step is not None:
            f=run/f'joint-{step:05d}.json'
            if f.is_file() and not f.is_symlink():files[f.name]=ex.sha(f)
        w=s.get('waiting_before_sleep')
        if w is not None:
            f=run/f'presleep-{w:05d}.json'
            if f.is_file() and not f.is_symlink():files[f.name]=ex.sha(f)
        return dict(run=cfg['run_id'],config_sha=ex.sha(self.root/RUN),settings_sha=ex.sha(self.root/SETTINGS),save=step,
                    running=s.get('running'),trainer_started=s.get('trainer_started'),unconfirmed=s.get('unconfirmed'),waiting=w,stop=s.get('stop_request'),growth=s.get('growth_pause'),markers=files)
    def fixed_command(self,action,args,s):
        cfg=self.cfg();st=self.settings();owner='z111/engine/owner.py'
        if action=='start':
            if not cfg.get('curriculum_file'):raise Refused('Prepare and release a set first.')
            if s.get('running') or s.get('unconfirmed') or s.get('stop_request'):raise Refused('Trainer already active, ambiguous or has a waiting stop request.')
            if s.get('last_save') is not None and s['last_save']>=cfg['stop_at'] and s.get('waiting_before_sleep') is None:raise Refused('The current released set has reached its stop point.')
            return 'launch',[owner,'start']
        if action=='stop':
            if not s.get('running'):raise Refused('No confirmed running trainer.')
            return 'control',[owner,'stop']
        if action=='stop-now':
            if not s.get('running'):raise Refused('No confirmed running trainer.')
            return 'developer',[owner,'stop','--now']
        if action=='clear-stop':
            if s.get('running') or s.get('unconfirmed') or not s.get('stop_request'):raise Refused('No stopped run with a stale stop request.')
            return 'developer',[owner,'stop','--clear']
        if action=='presleep':
            if not cfg.get('curriculum_file'):raise Refused('Release the birth set before setting pre-Sleep pause.')
            if type(args.get('enabled')) is not bool:raise Refused('Choose on or off.')
            return 'control',[owner,'presleep','on' if args['enabled'] else 'off']
        if action=='sleep':
            if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is None:raise Refused('No confirmed waiting Sleep.')
            return 'control',[owner,'sleep']
        if action=='stop-at':
            n=args.get('step')
            if type(n) is not int or n<=0 or n%25 or n>cfg['lessons'] or (s.get('last_save') is not None and n<s['last_save']) or (s.get('waiting_before_sleep') is not None and n<s['waiting_before_sleep']):raise Refused('Stop point must be a valid 25-lesson boundary, not below the save or waiting Sleep.')
            return 'developer',[owner,'stop-at',str(n)]
        if action=='set':
            name=args.get('name');v=args.get('value')
            if name not in ('stop_share','space_share','reward_step_pct','steep_hit_points','steep_hit_cap_per_set') or isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):raise Refused('Invalid runtime setting.')
            if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None:raise Refused('Settings require a stopped, committed state.')
            if not cfg.get('curriculum_file'):raise Refused('Birth settings are applied by the separate birth operation.')
            import settings_policy as sp,share_policy as shares
            trial=dict(st,**{name:v});sp.validate(trial);shares.check(trial,load(self.root/cfg['curriculum_file']))
            return ('control' if name in ('stop_share','space_share') else 'developer'),[owner,'set',name,str(v)]
        if action=='growth':
            n=args.get('amount')
            if type(n) is not int or n not in (50,200,500) or not s.get('growth_pause') or s.get('running') or s.get('unconfirmed'):raise Refused('No valid paused growth request.')
            return 'developer',[owner,'grow',str(n)]
        if action=='prune':
            if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None or s.get('last_save') is None:raise Refused('Pruning requires a committed stopped checkpoint.')
            return 'developer',[owner,'prune']
        if action=='watch':
            method=args.get('method');key=args.get('key')
            import settings_policy as sp
            if method not in ('add','remove') or sp.watch_key_problem(key):raise Refused('Invalid watch key or method.')
            if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None:raise Refused('Watch changes require a committed stopped state.')
            return 'developer',[owner,'watch',method,key]
        if action=='start-watcher':
            if not s.get('running') or s.get('unconfirmed'):raise Refused('No confirmed trainer.')
            return 'developer',[owner,'start-watcher']
        raise Refused('Unknown or unavailable engine action.')
    def preview(self,action,args):
        s=self.status();perm,cmd=self.fixed_command(action,args,s)
        token=digest(dict(action=action,args=args,evidence=self.evidence(s),command=cmd))
        return dict(action=action,args=args,approval=token,authorized=self.available(perm),permission=perm,save=s.get('last_save'),waiting_sleep=s.get('waiting_before_sleep'))
    def execute(self,action,args,approval):
        s=self.status();perm,cmd=self.fixed_command(action,args,s)
        self.gate(perm)
        token=digest(dict(action=action,args=args,evidence=self.evidence(s),command=cmd))
        if approval!=token:raise Refused('Action approval is stale; review the current state again.')
        # Owner tool independently enforces process identity, locking, journal and policy.
        result=self.cmd(cmd,timeout=920 if action=='start' else 45)
        return dict(message=result,status=self.status())
    def exams(self):
        _,listed,_=cp.load_catalog(self.root)
        return [dict(id=f,label=Path(f).name) for f in listed if not cp.schema_problem((self.root/f).read_bytes(),f)]
    def exam_boundary(self):
        cfg=self.cfg();s=self.status();step=s.get('last_save')
        if s.get('running') or s.get('unconfirmed') or s.get('waiting_before_sleep') is not None or s.get('stop_request') or s.get('growth_pause') or not step or step!=cfg['lessons'] or step%100:raise Refused('Current set has not reached an idle committed 100-lesson boundary.')
        checkpoint=Path(cfg['run_dir'])/f'joint-{step:05d}.json'
        timeline=ex.checkpoint_reports(self.root,cfg)
        if not timeline or timeline[-1]['step']!=step:raise Refused('Committed checkpoint integrity not established.')
        scheduled=next((e.get('exam') for e in cfg['sets'] if e['end']==step),None)
        if not scheduled:raise Refused('Completed set has no scheduled exam.')
        p=Path(cfg['run_dir']).with_name(Path(cfg['run_dir']).name+'-exam')/f'exam-g1-{step:05d}.json'
        if not p.is_file() or p.is_symlink() or p.stat().st_mtime_ns<checkpoint.stat().st_mtime_ns:raise Refused('Awaiting verified examination result for this checkpoint.')
        report=load(p)
        if report.get('step')!=step or report.get('report_version')!=2:raise Refused('Exam report identity mismatch.')
        admins=report.get('administrations',[])
        # The watcher administers every scheduled file in order, including repeated administrations.
        if [x.get('file') for x in admins]!=cfg.get('g1_exams') or not admins or admins[-1].get('file')!=scheduled:raise Refused('Exam administration schedule mismatch.')
        if any(x.get('content_sha256')!=ex.sha(self.root/x['file']) for x in admins):raise Refused('Exam catalog content mismatch.')
        subjects=report.get('packets',{}).get(admins[-1].get('administration'))
        if not isinstance(subjects,dict) or not subjects:raise Refused('Exam result incomplete.')
        result=[]
        for name,x in subjects.items():
            n=x.get('n');free=x.get('free')
            if type(n) is not int or type(free) is not int or n<=0 or not 0<=free<=n:raise Refused('Exam counts invalid.')
            result.append(dict(n=n,free=free,passed=free>=.65*n))
        if sum(x['n'] for x in result)!=admins[-1].get('items'):raise Refused('Exam item counts incomplete.')
        return dict(step=step,exam_ready=True,passed=all(x['passed'] for x in result),subjects=result,checkpoint_sha=ex.sha(checkpoint),report_sha=ex.sha(p))

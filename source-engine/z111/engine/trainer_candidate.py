"""zeddy111 trainer (the R12-R17-zz engine line, born fresh from 0 weights). Owner-release-locked; run settings come from
r12-run.json, training settings from z111-settings.json."""
import copy,runpy,json,hashlib,os
from pathlib import Path
import numpy as np
from engine_candidate import CompletionBranch
from src.core.raw_checkpoint import GenericAdam
from connected_governance import Controller
from regulated_growth_candidate import regulated_grow
from completion_candidate import training_targets
from sleep_transaction import cycle
from joint_commit import publish,recover
from maintenance_candidate import maintain,birth_protected
from completion_candidate import observe
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
RUN=json.loads((ROOT/"r12-run.json").read_text())
SETTINGS=json.loads((ROOT/"z111-settings.json").read_text())
END=int(RUN["lessons"])
STOP_AT=RUN.get("stop_at")  # Batch 03 (D01): enforced; checked by run_control.stop_at_problem before anything starts
RELEASE={"operator":"Zed","action":"launch","start":0,"end":END}
def curriculum_digest(rows):return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
GrowthGate=runpy.run_path(str(ROOT/"owner_growth_gate_candidate.py"))["GrowthGate"]
adapter=runpy.run_path(str(ROOT/"checkpoint_adapter_candidate.py"))
class Trainer:
    def __init__(self):
        self.model=CompletionBranch();self.opt=GenericAdam(self.model.params,1200)
        self.c=Controller(self.model,self.opt);self.rng=np.random.default_rng(int(SETTINGS["seed"]))
        self.meta=dict(step=0,absolute_lesson_step=0,growth_policy={},sleep_updates=0,reward_births={},data_hash="fixture",branch="main",share_mode=SETTINGS["share_mode"],stall=True,sat=0.,window=[],previous_loss=float(np.log(257)),last={},anchors={},seed=int(SETTINGS["seed"]),birth_values={},intervene=[])
        self.items={};self.recent=[];self.pause=None;self.contrasts={};self.skills={};self.tags=[]
        self.groups=RUN["growth_groups"]
    def birth(self,bf):
        """Start a fresh run from another run's save (owner setting birth_from, written by birth_from.py).
        The weights, optimizer state and random state come from that save; lessons, Sleeps, rewards and the growth
        allowance start over in this run (the allowance counts from the inherited weight count)."""
        f=Path(bf["checkpoint"])
        if hashlib.sha256(f.read_bytes()).hexdigest()!=bf["checkpoint_sha256"]:raise PermissionError("birth checkpoint changed")
        m,o,r,meta=adapter["load"](f,bf["data_hash"],"main")
        if meta.get("absolute_lesson_step",meta["step"])!=bf["step"]:raise ValueError("birth checkpoint step")
        n=CompletionBranch(m.width);n.__dict__.update(m.__dict__);o.params=n.params
        o.step=0  # the optimizer step counts this run's lessons (saves record it as the lesson step; resume checks it)
        self.model=n;self.opt=o;self.c=Controller(n,o);self.rng=r
        self.meta["sleep_updates"]=meta["sleep_updates"]
        self.meta["birth_from"]=dict(bf,weights=len(n.params))
    def bind_curriculum(self):
        expected=RUN["curriculum_sha256"]
        if not expected:raise PermissionError("R12 curriculum not released (r12-run.json curriculum_sha256 empty)")
        rows=json.loads((REPO/RUN["curriculum_file"]).read_text())
        if len(rows)!=END or curriculum_digest(rows)!=expected:raise ValueError("curriculum lock")
        digest=expected
        import share_policy,settings_policy  # Zeddybase Batch 01: one share check; Batch 02: every setting has a role and a valid value
        try:settings_policy.validate(SETTINGS)
        except settings_policy.SettingsError as e:raise PermissionError("settings: "+str(e))
        if SETTINGS["eos_gate"]:raise PermissionError("zeddy111 runs with the EOS gate off")
        if SETTINGS["set_length"]!=100:raise PermissionError("set_length must be 100: saves, Sleep and set exams are fixed at 100 lessons per set (F06)")
        accf=REPO/"z111/curriculum/accepted-answers.json";acc=hashlib.sha256(accf.read_bytes()).hexdigest() if accf.exists() else None
        if RUN.get("accepted_answers_sha256")!=acc:raise PermissionError("accepted-answers.json changed since the release: release the plan again")
        import curriculum_policy  # Zeddybase R3: every catalogued sealed exam unchanged, none uncatalogued, same catalog as the release
        try:_,listed,cat=curriculum_policy.load_catalog(REPO)
        except curriculum_policy.CurriculumError as e:raise PermissionError("sealed exams: "+str(e))
        if RUN.get("sealed_catalog_sha256")!=cat:raise PermissionError("the sealed exam catalog changed since the release: release the plan again")
        for f in dict.fromkeys(x for x in list(RUN.get("g1_exams") or [])+[RUN.get("sealed_exam_file")] if x):  # B2-R2: scheduled exams complete
            if f not in listed:raise PermissionError("sealed exams: a scheduled exam is not in the catalog: "+f)
            why=curriculum_policy.schema_problem((REPO/f).read_bytes(),f)
            if why:raise PermissionError("sealed exams: "+why)
        try:fair=share_policy.check(SETTINGS,rows)["fair_share"]
        except share_policy.ShareError as e:raise PermissionError("share policy: "+str(e))
        self.meta["fair_share"]=share_policy.display(fair)
        if self.meta["step"]==0:self.meta["data_hash"]=digest
        elif self.meta["data_hash"]!=digest:
            # A new pack continues this run (continue_pack.py): the save's plan must be a listed earlier plan, and the
            # save must not be past the lessons kept from it (the new plan repeats those lessons exactly, then the pack).
            prev=[p for p in RUN.get("lineage",[]) if p["sha256"]==self.meta["data_hash"] and self.meta["step"]<=p["lessons_kept"]]
            if not prev:raise ValueError("resume curriculum")
            self.meta["data_hash"]=digest;self.meta.setdefault("lineage",[]).append(dict(prev[0],joined_at=self.meta["step"]))
        self.skills={i:row[0] for i,row in enumerate(rows,1)}
        self.contrasts={}
        pending={}
        for i,(skill,q,a) in enumerate(rows,1):
            key=(skill,q.encode()[-1:])
            pool=pending.setdefault(key,[])
            match=next((j for j in pool if rows[j-1][2]!=a),None)
            if match is None:pool.append(i)
            else:
                pool.remove(match);self.contrasts[i]=match;self.contrasts[match]=i
        return rows
    def curriculum_step(self,rows):
        k=self.meta["step"]+1
        if not 1<=k<=END:raise ValueError("curriculum range")
        skill,q,a=rows[k-1]
        return self.fixture_step(skill,k,q.encode(),a.encode())
    def curriculum_awake(self,rows):
        """Batch 03 (D03): only the awake part of the next lesson (the pre-Sleep pause saves after it)."""
        k=self.meta["step"]+1
        if not 1<=k<=END:raise ValueError("curriculum range")
        skill,q,a=rows[k-1]
        return self.awake(skill,k,q.encode(),a.encode())
    def authorize(self,n,a,source):
        if type(a) is not int or not 0<=a<=500:raise ValueError("expansion")
        state=copy.deepcopy(self.meta["growth_policy"])
        g=GrowthGate(state,self.groups)
        if not g.request(n,a):
            if self.pause is None:return False
            self.pause(a)
            return self.authorize(n,a,source)
        self.meta["growth_policy"].update(state);return True
    def fixture_step(self,skill,k,q,a):
        event,loss,step=self.awake(skill,k,q,a)
        self.finish(step)
        return event,loss
    def awake(self,skill,k,q,a):
        """Batch 03 (D03): the awake part of a lesson (growth, wake, presented/recent, saturation, anchors). The code and its
        order are unchanged; it is only split from finish() so the optional pre-Sleep pause can save between the two."""
        step=self.meta["step"]+1
        GrowthGate(self.meta["growth_policy"],self.groups).enter(step,len(self.model.params))
        self.skills[k]=skill
        seq=list(q)+list(training_targets(a))
        keys=regulated_grow(self.model,self.opt,seq,len(q),self.authorize) if self.meta["stall"] or self.meta["sat"]>=.8 else []
        ob=observe(self.model,q)
        if ob.raw.startswith(a) and not (ob.terminated and ob.raw==a):
            keys+=regulated_grow(self.model,self.opt,seq,len(q),self.authorize,eos_only=True)
        for key in keys:self.meta["reward_births"][key]=step;self.meta.setdefault("birth_sleeps",{})[key]=self.meta.get("sleep_cycles",0)
        for key in keys:self.meta.setdefault("birth_values",{})[key]=[step,"wake",float(self.model.params[key][0])]
        self.opt.step+=self.meta["sleep_updates"]
        try:event,loss=self.c.wake(skill,k,q,a,step)
        finally:self.opt.step-=self.meta["sleep_updates"]
        if (step-1)%100==0:self.meta["awake_attempts"]=[]
        self.meta.setdefault("awake_attempts",[]).append(dict(lesson=k,step=step,**event["attempt_bytes"]))
        if event.get("intervene"):self.meta.setdefault("intervene",[]).append(dict(step=step,lesson=k,steep_in_set=event["steep_in_set"]))
        self.items[k]=(q,a,None);self.recent.append(k)
        partner=self.contrasts.get(k)
        if partner in self.items:
            group=min(k,partner)
            pq,pa,_=self.items[partner]
            self.items[partner]=(pq,pa,group);self.items[k]=(q,a,group)
        self.meta["window"]=(self.meta["window"]+[list(self.model.sat_counts)])[-25:]
        self.meta["sat"]=sum(x[0] for x in self.meta["window"])/max(1,sum(x[1] for x in self.meta["window"]))
        for key,v in self.model.params.items():
            if key not in self.meta["anchors"] or abs(float(v[0])-self.meta["anchors"][key])>=.0001:
                self.meta["last"][key]=step;self.meta["anchors"][key]=float(v[0])
        return event,loss,step
    def finish(self,step):
        """Batch 03 (D03): the rest of the lesson, unchanged: the Sleep at every 100th lesson, birth values, maintenance every 25
        lessons, then the lesson counter."""
        if step%100==0:
            report=cycle(self.c,self.items,self.recent,self.meta,step,self.authorize,skills=self.skills,automatic=True)
            self.meta.setdefault("sleep_reports",[]).append(dict(step=step,**report));self.recent=[]
        bv=self.meta.setdefault("birth_values",{})
        for key,v in self.model.params.items():
            if key not in bv:bv[key]=[step,"sleep" if step%100==0 else "maintenance",float(v[0])]
        if step%25==0:
            seqs=[(list(q)+list(training_targets(a)),len(q)) for q,a,_ in self.items.values()]
            maintenance=maintain(self.model,self.opt,seqs,step,self.meta["reward_births"],self.meta["last"],frozen=tuple(k for tag in self.tags for k in tag.keys),protected=birth_protected(self.meta))
            self.meta["last_maintenance"]=maintenance
            now=float(np.mean([self.model.loss_and_grad(*x)[0] for x in seqs]))
            prev=self.meta["previous_loss"];self.meta["stall"]=(prev-now)/max(prev,1e-12)<.0025 or step%100==0;self.meta["previous_loss"]=now  # seed 26 (Zed 2026-12-25): after every Sleep the next set starts with wake growth on; the Sleep gain no longer reads as "not stalled"
        self.meta.update(step=step,absolute_lesson_step=step)
    def consume_restored_tags(self,root):
        from governance_checkpoint import digest
        from sleep_transaction import anchor
        from dataclasses import replace,asdict
        from reward_tags import resolve
        from completion_candidate import observe
        step=self.meta["step"]
        checkpoint=digest(Path(root)/f"neural-{step:05d}.npz")
        resolve(self.tags,self.model.params,checkpoint,step)
        if len(self.tags)!=1:raise PermissionError("single attributed tag required")
        tag=self.tags[0]
        if tag.reason not in ("runaway","context_collapse","premature_eos"):raise PermissionError("unsupported restored diagnosis")
        from byte_tracking import STOP_METRIC_VERSION
        history=[x for x in self.meta.get("intervention_history",[]) if x["behavior"]==tag.reason and (tag.reason!="premature_eos" or x.get("metric_version")==STOP_METRIC_VERSION)]
        actual=anchor(self.model,self.opt,step)
        rebound=replace(tag,checkpoint=actual)
        from sleep_transaction import debt_failures
        ids=self.meta.get("intervention_cohorts",{}).get(tag.reason,[])
        if not ids:raise PermissionError("restored tag lacks fixed cohort")
        cohort={k:(self.items[k][0],self.items[k][1],self.items[k][2] if tag.reason=="context_collapse" else None) for k in ids}
        bad=debt_failures(self.c,cohort,{"runaway":"runaway","context_collapse":"collapse","premature_eos":"premature_eos"}[tag.reason])
        if not bad:raise PermissionError("restored tag lacks debt evidence")
        gradients={k:np.zeros_like(v) for k,v in self.model.params.items()}
        for k in bad:
            q,a,_=self.items[k];_,g=self.model.loss_and_grad(list(q)+list(training_targets(a)),len(q))
            for key in gradients:gradients[key]+=g[key]/len(bad)
        offset=self.meta["sleep_updates"];self.opt.step+=offset
        try:result=self.c.correct(gradients,self.items,[rebound],actual,step,history,tag.reason,cohort=cohort)
        finally:self.opt.step-=offset
        if result["accepted"]:self.opt.step-=1;self.meta["sleep_updates"]+=1
        self.meta.setdefault("rehabilitation",[]).append(dict(step=step,tag=asdict(tag),result=result))
        self.tags=[]
        return result
    def measurements(self):
        from recurrent_behavior import compare
        from collections import Counter
        stats=self.c.assess(self.items,track_bytes=True)
        pairs={}
        for q,a,g in self.items.values():
            if g is not None:pairs.setdefault(g,[]).append(q)
        rr=compare(self.model,[tuple(v) for v in pairs.values() if len(v)==2])
        bt=stats["current_set_byte_tracking"]; positions=bt["position_accuracy"]
        attempts=self.meta.get("awake_attempts",[])
        return dict(awake_attempts=len(attempts),awake_attempts_exact=sum(x["complete"] for x in attempts),
                    awake_attempts_early_stops=sum(x["premature_stop"] for x in attempts),
                    awake_attempts_prefix_bytes=sum(x["prefix"] for x in attempts),
                    awake_attempts_positional_bytes=sum(sum(x["positions"]) for x in attempts),
                    awake_attempts_target_bytes=sum(len(x["positions"]) for x in attempts),
                    current_set_exact=bt["complete"],current_set_attempts=bt["lessons"],
                    current_set_early_stops=bt["premature_stop"],current_set_empty_stops=bt["empty_stop"],
                    current_set_prefix_bytes=bt["ordered_prefix_bytes"],current_set_positional_bytes=bt["positional_bytes_correct"],
                    current_set_target_bytes=bt["answer_bytes"],current_set_overruns=bt["overrun"],
                    **{f"current_set_{role}_right":v[0] for role,v in positions.items()},
                    **{f"current_set_{role}_total":v[1] for role,v in positions.items()},
                    reward_positive=sum(v["positive"] for v in self.c.reward.state.values()),reward_debt=sum(v["debt"] for v in self.c.reward.state.values()),reward_lessons=len(self.c.reward.state),complete=stats["complete"],premature_eos=stats["premature_eos"],byte_tracking=stats["byte_tracking"],current_set_byte_tracking=stats["current_set_byte_tracking"],runaway=stats["runaway"],collapse=stats["collapse"],matched_pairs=stats["same_ending_pairs"],recurrent_normal_same=sum(x["same_output"] for x in rr["normal"]),recurrent_ablated_same=sum(x["same_output"] for x in rr["ablated"]),recurrent_logit_distance=sum(x["logits"] for x in rr["normal"]),ablated_logit_distance=sum(x["logits"] for x in rr["ablated"]),edges=dict(Counter(k.split(":")[0] for k in self.model.params)),low_weights=sum(int(abs(v[0])<.01) for v in self.model.params.values()),protected_weights=len(birth_protected(self.meta)&set(self.model.params)),sleep_cycles=self.meta.get("sleep_cycles",0),saturation=self.meta["sat"],rehabilitation_attempts=len(self.meta.get("rehabilitation",[])))
    def save(self,root,parent=None):
        step=self.meta["step"];f=Path(root)/f"neural-{step:05d}.npz"
        if self.meta["data_hash"]!="fixture":
            if step%25:raise ValueError("production checkpoint interval")
            if (Path(root)/f"joint-{step:05d}.json").exists():raise FileExistsError("committed checkpoint")
            for orphan in (f,Path(root)/f"governance-{step:05d}.json"):
                if orphan.exists():orphan.unlink()
        adapter["save"](f,self.model,self.opt,self.rng,dict(self.meta,presented=[[k,q.hex(),a.hex(),g] for k,(q,a,g) in self.items.items()],recent=self.recent))
        return publish(root,step,f,self.model.params,self.c.reward,self.tags,self.meta.get("intervention_history",[]),self.meta.get("rehabilitation",[]),parent,run_id=Path(root).name if self.meta["data_hash"]!="fixture" else None)
    @staticmethod
    def load_neural(f):
        with np.load(f,allow_pickle=False) as z:
            raw=json.loads(str(z["meta"].item()))
        identity=raw["data_hash"]
        expected=RUN["curriculum_sha256"]
        if identity not in ("fixture",expected) and identity not in [p["sha256"] for p in RUN.get("lineage",[])]:raise ValueError("curriculum identity")
        m,o,r,meta=adapter["load"](f,identity,"main")
        n=CompletionBranch(m.width);n.__dict__.update(m.__dict__);o.params=n.params
        return n,o,meta
    @classmethod
    def resume(cls,root):
        m,o,meta,reward,tags,state,parent=recover(root,cls.load_neural)
        t=cls();t.model=m;t.opt=o;t.meta=meta;t.c=Controller(m,o);t.c.reward=reward
        t.items={k:(bytes.fromhex(q),bytes.fromhex(a),g) for k,q,a,g in meta["presented"]}
        t.recent=list(meta["recent"])
        t.tags=tags;t.meta["intervention_history"]=state["history"];t.meta["rehabilitation"]=state["rehabilitation"]
        f=Path(root)/f'neural-{meta["step"]:05d}.npz'
        _,_,t.rng,_=adapter["load"](f,meta["data_hash"],"main")
        return t,parent
    def save_presleep(self,root,parent,loss):
        """Batch 03 (D03): snapshot after the awake part of lesson k (a multiple of 100), before its Sleep. Not a joint: the
        chain, resume and the exam watcher never read it. Marker written last; npz/governance without a marker never resume."""
        import run_control as rc,tempfile
        from governance_checkpoint import save as gsave,digest,encode,publish_noreplace
        root=Path(root);k=self.meta["step"]+1
        if k%100 or self.meta["data_hash"]=="fixture":raise ValueError("pre-Sleep snapshot step")
        npz,gov,mk=(root/n for n in rc.presleep_names(k))
        if mk.exists():raise FileExistsError(mk)
        for orphan in (npz,gov):
            if orphan.exists():orphan.unlink()  # left by a crash before its marker: never resumable, replaced
        adapter["save"](npz,self.model,self.opt,self.rng,dict(self.meta,presented=[[k2,q.hex(),a.hex(),g] for k2,(q,a,g) in self.items.items()],recent=self.recent,presleep=dict(step=k,loss=float(loss))))
        with npz.open("rb") as f:os.fsync(f.fileno())
        gsave(gov,npz,k,self.model.params,self.c.reward,self.tags,self.c.reward.rates,self.meta.get("intervention_history",[]),self.meta.get("rehabilitation",[]))
        row=dict(kind="pre-sleep",phase="awake part done, Sleep pending",step=k,run_id=root.name,checkpoint=npz.name,neural_sha=digest(npz),governance=gov.name,governance_sha=digest(gov),parent=parent,curriculum_sha256=RUN["curriculum_sha256"],settings_sha256=hashlib.sha256((ROOT/"z111-settings.json").read_bytes()).hexdigest(),seed=self.meta.get("seed"),share_mode=self.meta.get("share_mode"))
        fd,tmp=tempfile.mkstemp(dir=root)
        try:
            with os.fdopen(fd,"wb") as f:f.write(encode(row));f.flush();os.fsync(f.fileno())
            publish_noreplace(tmp,mk)
            d=os.open(root,os.O_RDONLY)
            try:os.fsync(d)
            finally:os.close(d)
        finally:Path(tmp).unlink(missing_ok=True)
        return digest(mk)
    @classmethod
    def resume_presleep(cls,root,step,marker,parent):
        """Batch 03 (D03): load the snapshot of lesson `step`, only if its marker matches the snapshot, the chain (parent = the
        last joint, step = last joint + 25), the run, the released plan, the settings, the seed and the share mode. An invalid
        marker is never ignored: the start is refused and every file is left in place."""
        import run_control as rc
        from governance_checkpoint import load as gload,digest
        root=Path(root);npz,gov,mk=(root/n for n in rc.presleep_names(step))
        x=json.loads(Path(marker).read_bytes());tip=rc.joint_steps(root)[-1]
        want=dict(kind="pre-sleep",step=tip+25,run_id=root.name,checkpoint=npz.name,governance=gov.name,parent=parent,curriculum_sha256=RUN["curriculum_sha256"],settings_sha256=hashlib.sha256((ROOT/"z111-settings.json").read_bytes()).hexdigest(),seed=int(SETTINGS["seed"]),share_mode=SETTINGS["share_mode"])
        bad=[n for n,v in want.items() if x.get(n)!=v]
        if Path(marker).name!=mk.name or step%100 or step!=tip+25:bad.append("marker name/step")
        if not bad and not (npz.is_file() and gov.is_file()):bad.append("snapshot files missing")
        if not bad and (digest(npz)!=x["neural_sha"] or digest(gov)!=x["governance_sha"]):bad.append("content digests")
        if bad:raise ValueError("invalid pre-Sleep marker "+mk.name+": "+", ".join(bad)+" (left in place; never ignored)")
        m,o,meta=cls.load_neural(npz)
        ps=meta.pop("presleep",None)
        if not isinstance(ps,dict) or ps.get("step")!=step:raise ValueError("pre-Sleep snapshot stage")
        reward,tags,state=gload(gov,npz,step,m.params)
        t=cls();t.model=m;t.opt=o;t.meta=meta;t.c=Controller(m,o);t.c.reward=reward
        t.items={k:(bytes.fromhex(q),bytes.fromhex(a),g) for k,q,a,g in meta["presented"]}
        t.recent=list(meta["recent"])
        t.tags=tags;t.meta["intervention_history"]=state["history"];t.meta["rehabilitation"]=state["rehabilitation"]
        _,_,t.rng,_=adapter["load"](npz,meta["data_hash"],"main")
        t.meta.update(step=step-1,absolute_lesson_step=step-1)  # the awake part of `step` is done; the lesson is not
        return t,ps["loss"]
def _commit(t,root,parent,loss):
    report=dict(step=t.meta["step"],set=(t.meta["step"]-1)//int(SETTINGS["set_length"])+1,weights=len(t.model.params),width=t.model.width,loss=loss,sleep_updates=t.meta["sleep_updates"],intervene=len(t.meta.get("intervene",[])),steep_in_set=t.c.reward.steep_count(t.meta["step"]))
    report.update(t.measurements())
    report["maintenance"]=t.meta.get("last_maintenance",{})
    report["last_sleep"]=t.meta.get("sleep_reports",[])[-1:]
    t.meta["mailbox_report"]=report
    parent=t.save(root,parent)
    report_mailbox(report)
    print(json.dumps(report),flush=True)
    return parent
def _me():
    from proc_match import start_time
    return os.getpid(),start_time(os.getpid())
def _stop_check(t,root):
    """Batch 03 (D02): at a committed boundary. True = a stop request for this run and this trainer process was consumed."""
    import run_control as rc
    x=rc.read_stop(root)
    if x is None:return False
    if not rc.stop_for_me(x,root.name,*_me()):raise PermissionError("a stop request in the run folder is not for this run or this trainer process: the run stopped here (safe); owner.py stop --clear archives it")
    done=rc.consume_stop(root,t.meta["step"],x)
    print(json.dumps(dict(stopped_at=t.meta["step"],reason="owner stop request",request=x["request_id"],archived=done.name)),flush=True)
    return True
def _launch(root=None,release=None,decision=None,guard=None):
    if release!=RELEASE:raise PermissionError("R12 owner authorization required")
    if root is None:raise ValueError("output required")
    from owner_pause_candidate import request,apply,external_decision,pruning_decision,boundary_prune,boundary_surgery,validate_journal
    import run_control as rc
    why=rc.stop_at_problem(RUN)
    if why:raise PermissionError("stop_at: "+why)
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    x=rc.read_stop(root)  # Batch 03 (D02): a request found at start must be for this very process (owner.py stop right after start)
    if x is not None and not rc.stop_for_me(x,root.name,*_me()):raise PermissionError("a stop request from an earlier process is waiting in the run folder: owner.py stop --clear, then start again")
    pending=None
    if list(root.glob("joint-*.json")):
        t,parent=Trainer.resume(root)
        if t.meta["data_hash"]=="fixture":raise ValueError("fixture cannot enter production")
        if t.meta.get("seed")!=int(SETTINGS["seed"]):raise ValueError("seed differs from z111-settings.json")
        if "share_mode" in t.meta and t.meta["share_mode"]!=SETTINGS["share_mode"]:raise ValueError("share_mode differs from the run's birth (birth-locked, B2-R3)")
        if STOP_AT<t.meta["step"]:raise PermissionError(f"stop_at {STOP_AT} is below the last committed save {t.meta['step']}: a run is never rolled back implicitly")
        for s,_ in rc.presleep_markers(root):  # Batch 03 (D03): a snapshot whose lesson is already committed (crash before cleanup)
            if s<=t.meta["step"]:print(json.dumps(dict(archived_presleep=rc.archive_presleep(root,s),reason="its lesson is already committed: archived, not run")),flush=True)
        pend=rc.pending_presleep(root)
        if pend is not None and STOP_AT<pend[0]:raise PermissionError(f"stop_at {STOP_AT} is below the waiting Sleep of lesson {pend[0]}")
    else:
        pend=None
        if rc.presleep_markers(root):raise ValueError("a pre-Sleep marker without any committed save")
    if pend is not None:  # Batch 03 (D03): resume the paused lesson, only with Zed's approval of exactly that marker
        why=rc.approval_problem(root,pend[1],root.name)
        if why:raise PermissionError(f"paused before the Sleep of lesson {pend[0]}: {why}")
        for name,done in (("owner-boundary-prune.json","owner_pruning"),("owner-boundary-surgery.json","owner_surgery")):
            if (root/name).exists() and json.loads((root/name).read_bytes()) not in t.meta.get(done,[]):raise PermissionError(f"{name} is waiting: it applies at a committed save, not at a pre-Sleep pause (finish the Sleep first)")
        t,pending=Trainer.resume_presleep(root,pend[0],pend[1],parent)
    elif list(root.glob("joint-*.json")):
        pruning_file=root/"owner-boundary-prune.json"
        if pruning_file.exists():
            approval=json.loads(pruning_file.read_bytes())
            if approval not in t.meta.get("owner_pruning",[]):boundary_prune(t,root,approval)
        surgery_file=root/"owner-boundary-surgery.json"
        if surgery_file.exists():
            approval=json.loads(surgery_file.read_bytes())
            if approval not in t.meta.get("owner_surgery",[]):boundary_surgery(t,root,approval)
        if t.tags:t.consume_restored_tags(root)
    else:
        t=Trainer();parent=None
        if RUN.get("birth_from"):t.birth(RUN["birth_from"])
    rows=t.bind_curriculum()
    validate_journal(t,root,root.name)
    if root==Path(RUN["run_dir"]):mailbox_dir().mkdir(exist_ok=True)  # Zeddybase R6; Batch 03: only after the plan and the saved state are checked
    if t.meta["step"]:
        report=t.meta.get("mailbox_report")
        if report is None:raise ValueError("committed mailbox report missing")
        report_mailbox(report)
    if t.meta["step"]==0 and parent is None:parent=t.save(root)
    def pause(a):
        req=request(t,root.name,a)
        response=decision(req) if decision is not None else external_decision(t,root,req,root.name)
        if response.get("action") in ("assess_pruning","prune"):pruning_decision(t,root,req,response)
        apply(t,root,req,response,root.name)
    t.pause=pause
    import time as _time  # Batch 04: owner.py start reports "running" only once this marker names this process
    rc.write_atomic(root/rc.STARTED,dict(pid=os.getpid(),pid_start=_me()[1],run_id=root.name,launch_nonce=os.environ.get("ZEDDY_LAUNCH_NONCE"),save=t.meta["step"],resuming_sleep=(t.meta["step"]+1) if pending is not None else None,stop_at=STOP_AT,time=_time.strftime("%Y-%m-%d %H:%M:%S UTC",_time.gmtime())))
    if pending is not None:  # Batch 03 (D03): the approved Sleep of the paused lesson; committed once, as joint `step`
        if guard is not None and (guard.stop_req or not guard.enforce_affinity()[2]):raise RuntimeError("resource guard stop")
        k=t.meta["step"]+1
        t.finish(k)
        parent=_commit(t,root,parent,pending)
        print(json.dumps(dict(presleep_resolved=k,archived=rc.archive_presleep(root,k))),flush=True)
    while True:
        if t.meta["step"]%25==0 and _stop_check(t,root):return t  # Batch 03 (D02): only at committed boundaries
        if t.meta["step"]>=STOP_AT:break
        if guard is not None and (guard.stop_req or not guard.enforce_affinity()[2]):raise RuntimeError("resource guard stop")
        k=t.meta["step"]+1
        if k%100==0 and rc.presleep_on(root):  # Batch 03 (D03): owner pre-Sleep pause
            event,loss,_=t.curriculum_awake(rows)
            d=t.save_presleep(root,parent,loss)
            print(json.dumps(dict(paused_before_sleep=k,marker=rc.presleep_names(k)[2],marker_sha256=d,next="owner.py sleep, then owner.py start")),flush=True)
            return t
        event,loss=t.curriculum_step(rows)
        if t.meta["step"]%25==0:parent=_commit(t,root,parent,loss)
    print(json.dumps(dict(stopped_at=t.meta["step"],reason="stop_at")),flush=True)
    return t


def mailbox_dir():
    """Zeddybase R6: this run's own mailbox, beside its run and exam folders; never a shared /storage or /mnt Zeddy folder."""
    return Path(RUN["run_dir"]).parent/(RUN["run_id"]+"-mailbox")
def report_mailbox(report,base_override=None):
    import os
    f=(Path(base_override)/"mailbox" if base_override is not None else mailbox_dir())/"ab_live_report.md"
    if not f.parent.is_dir():raise RuntimeError("mailbox unavailable")
    tmp=f.with_suffix(".tmp")
    with tmp.open("w") as out:
        out.write("| Metric | Value |\n|---|---|\n"+"".join(f"| {k} | {v} |\n" for k,v in report.items()))
        out.flush();os.fsync(out.fileno())
    os.replace(tmp,f)
def launch(root=None,release=None,decision=None):
    if release!=RELEASE:raise PermissionError("R12 owner authorization required")
    import release_journal  # Zeddybase Batch 01: the trainer holds the release lock (shared) for the whole run, so no release can change files under it
    try:lock=release_journal.Lock(ROOT,shared=True).__enter__()
    except release_journal.ReleaseError as e:raise PermissionError(str(e))
    try:
        verify_loaded_settings()
        verify_release_integrity()
        preflight(root)
        return _launch_guarded(root,release,decision)
    finally:lock.__exit__()
def preflight(root):
    """Batch 03 (item 5): what can be checked without writing, before any run folder or mailbox exists: stop_at, and for a
    run with no save the released plan, settings, shares and exams (the same bind the trainer does)."""
    import run_control as rc
    why=rc.stop_at_problem(RUN)
    if why:raise PermissionError("stop_at: "+why)
    if root is None:raise ValueError("output required")
    x=rc.read_stop(root)  # D02: a leftover stop request refuses before anything is touched (checked again in _launch)
    if x is not None and not rc.stop_for_me(x,Path(root).name,*_me()):raise PermissionError("a stop request from an earlier process is waiting in the run folder: owner.py stop --clear, then start again")
    why=rc.rollback_problem(root)  # rollback.py: never start on a half-done rollback
    if why:raise PermissionError(why)
    steps=rc.joint_steps(root)
    if any(s>0 and s%100==0 for s in steps):  # 2026-12-27: never continue past a Sleep save whose sealed exam is not published and verified (exam_admin.py)
        import importlib.util
        try:_s=importlib.util.spec_from_file_location("exam_admin",REPO/"z111/exam/exam_admin.py");_ea=importlib.util.module_from_spec(_s);_s.loader.exec_module(_ea)
        except OSError:raise PermissionError("z111/exam/exam_admin.py is missing: the exam evidence of the Sleep saves cannot be checked")
        why=_ea.evidence_problem(REPO)
        if why:raise PermissionError(why)
    if steps and STOP_AT<steps[-1]:raise PermissionError(f"stop_at {STOP_AT} is below the last committed save {steps[-1]}: a run is never rolled back implicitly")
    if steps:  # Batch 04 (B3-R1): a waiting Sleep at lesson p commits save p, so stop_at may not be below p
        try:pend=rc.pending_presleep(root)
        except rc.ControlError as e:raise PermissionError(str(e))
        if pend is not None and STOP_AT<pend[0]:raise PermissionError(f"stop_at {STOP_AT} is below the waiting Sleep of lesson {pend[0]}: its approved Sleep would commit save {pend[0]}; set stop_at {pend[0]} or higher")
    if not steps:
        if rc.presleep_markers(root):raise ValueError("a pre-Sleep marker without any committed save")
        t=Trainer()
        if RUN.get("birth_from"):t.birth(RUN["birth_from"])
        t.bind_curriculum()
def verify_loaded_settings():
    """Zeddybase R1: with the release lock held, the run file and settings every module loaded at import must equal the files
    on disk (which verify_release_integrity then checks against the manifest). A release published between import and lock refuses."""
    import engine_candidate,regulated_growth_candidate,reward_v2,maintenance_candidate
    run=json.loads((ROOT/"r12-run.json").read_text());st=json.loads((ROOT/"z111-settings.json").read_text())
    if RUN!=run:raise PermissionError("the run file changed after the trainer loaded it: start again")
    for name,loaded in (("trainer",SETTINGS),("engine",engine_candidate.SETTINGS),("growth",regulated_growth_candidate.SETTINGS),("reward",reward_v2.SETTINGS),("maintenance",maintenance_candidate.SETTINGS)):
        if loaded!=st:raise PermissionError(f"settings changed after the {name} module loaded them: start again")
def _launch_guarded(root,release,decision):
    from src.core.ab_resource import ABResourceGuard
    guard=ABResourceGuard(RUN["resource_name"],4,REPO/"benchmarks/core-ab")
    try:
        guard.acquire()
        if not guard.affinity_ok:raise RuntimeError("resource affinity failed")
        if root is None:raise ValueError("output required")
        import fcntl
        root=Path(root);root.mkdir(parents=True,exist_ok=True)  # Batch 03: after preflight; the mailbox comes after the bind in _launch
        with (root/".writer.lock").open("a") as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise PermissionError("run already has a writer")
            return _launch(root,release,decision,guard)
    finally:guard.release()


def verify_release_integrity():
    base=Path(__file__).parent
    import release_journal  # Zeddybase Batch 01: never start on a half-published release, a manifest for another run, or an unlisted engine file
    if release_journal.pending(base):raise PermissionError("an unfinished release journal exists: run release_curriculum.py --recover first")
    audit=json.loads((base/"release-audit.json").read_text())
    if audit.get("run")!=RUN["run_id"]:raise PermissionError("release integrity: the manifest is for another run")
    present={p.name for p in base.iterdir() if p.is_file() and p.suffix in(".py",".json") and p.name!="release-audit.json"}
    if present!=set(audit["locked_sha256"]):raise PermissionError("release integrity: engine files not matching the manifest: "+", ".join(sorted(present^set(audit["locked_sha256"]))))
    for name,digest in audit["locked_sha256"].items():
        if hashlib.sha256((base/name).read_bytes()).hexdigest()!=digest:raise PermissionError("release integrity: "+name)
    for name,digest in audit["dependency_sha256"].items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:raise PermissionError("dependency integrity: "+name)

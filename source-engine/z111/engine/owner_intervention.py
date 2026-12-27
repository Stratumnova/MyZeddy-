"""Exceptional intervention proposal validation; no live update authority."""
from dataclasses import dataclass,asdict
import hashlib,json,math
@dataclass(frozen=True)
class Proposal:
    checkpoint: str
    run_id: str
    weight: str
    multiplier: float
    diagnosis: str
    evidence: str
    step: int
    expires_step: int

def proposal_id(p):
    for h in (p.checkpoint,p.evidence):
        if len(h)!=64 or any(c not in "0123456789abcdef" for c in h):raise ValueError("digest")
    if not p.run_id or not p.weight or not p.diagnosis:raise ValueError("scope")
    if not math.isfinite(p.multiplier) or not 5<p.multiplier<=15:raise ValueError("exception range")
    if type(p.step) is not int or type(p.expires_step) is not int or not 0<=p.step<p.expires_step:raise ValueError("window")
    return hashlib.sha256(json.dumps(asdict(p),sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def validate_request(p,approval,checkpoint,run_id,step,params):
    if approval!={"operator":"Zed","action":"isolated_trial_only","proposal":proposal_id(p)}:raise ValueError("exact owner approval required")
    if checkpoint!=p.checkpoint or run_id!=p.run_id or not p.step<=step<p.expires_step or p.weight not in params:raise ValueError("scope mismatch")
    return {"status":"TRIAL_REQUEST_VALIDATED_NOT_EXECUTABLE","proposal":proposal_id(p),"live_authority":False}

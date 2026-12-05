"""Asynchronous variability signatures. Statistical similarity, not physical identity."""
import math
import numpy as np
from topa_capsule_light_dna import curve,fingerprint
BINS=((2,10),(10,30),(30,100),(100,300))
def features(a):
    a=curve(a)
    if len(a)<40 or len(a)>4000:return {"status":"HOLD_EPOCHS"}
    t,y=a.T
    i,j=np.triu_indices(len(a),1);dt=t[j]-t[i];dy=np.abs(y[j]-y[i])
    vals=[];counts=[]
    for lo,hi in BINS:
        x=dy[(dt>=lo)&(dt<hi)]
        counts.append(len(x))
        if len(x)<30:return {"status":"HOLD_LAG_SUPPORT","counts":counts}
        vals.append(float(np.log(max(np.median(x),1e-4))))
    return {"status":"FEATURES","vector":vals,"counts":counts,"bins_observer_days":BINS,"epochs":len(a),"scope":"log median absolute magnitude increments; no rest frame or photometric error correction"}
def distance(a,b):
    if a.get("status")!="FEATURES" or b.get("status")!="FEATURES":return None
    x,y=np.asarray(a["vector"],float),np.asarray(b["vector"],float)
    if x.shape!=(4,) or y.shape!=(4,) or not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError("features")
    return float(np.sqrt(np.mean((x-y)**2)))
def calibrate(positive,negative):
    p,n=np.asarray(positive,float),np.asarray(negative,float)
    if p.ndim!=1 or n.ndim!=1 or min(len(p),len(n))<3 or not np.isfinite(p).all() or not np.isfinite(n).all() or min(p.min(),n.min())<0:raise ValueError("calibration")
    values=np.unique(np.r_[0,p,n]);thresholds=np.r_[0,(values[1:]+values[:-1])/2,values[-1]+1e-9]
    # Balance class error; conservative smallest cutoff on ties.
    t=min(thresholds,key=lambda x:(float(np.mean(p>x)+np.mean(n<=x)),x))
    return {"threshold":float(t),"positive":len(p),"negative":len(n),"calibration_false_accept":int(np.sum(n<=t)),"calibration_false_reject":int(np.sum(p>t)),"probability_calibrated":False}
def decide(q,refs,threshold,margin=.1):
    if not math.isfinite(threshold) or threshold<0 or not math.isfinite(margin) or margin<0:raise ValueError("threshold")
    d={k:distance(q,v) for k,v in refs.items()}
    if len(d)<2 or any(v is None for v in d.values()):return {"status":"HOLD_SUPPORT","candidate":None,"distances":d}
    keys=sorted(d,key=lambda k:(d[k],k));a,b=keys[:2]
    gap=d[b]-d[a]
    status="CANDIDATE_ONLY" if d[a]<=threshold and gap>=margin else "ABSTAIN"
    return {"status":status,"candidate":a if status=="CANDIDATE_ONLY" else None,"distances":d,"ranking":keys,"margin":gap,"identity_confirmed":False}
def fusion(temporal,spectral=None,geometry=None):
    # Missing or contradictory modalities never strengthen a candidate.
    states={"temporal":temporal,"spectral":spectral,"geometry":geometry}
    if any(v not in (None,"CONSISTENT","CONFLICT") for v in states.values()):raise ValueError("modality")
    return {"modalities":states,"status":"CONFLICT" if "CONFLICT" in states.values() else ("ELIGIBLE_FOR_REVIEW" if all(v=="CONSISTENT" for v in states.values()) else "HOLD_MISSING_EVIDENCE"),"identity_confirmed":False}

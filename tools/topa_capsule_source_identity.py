"""R5.2 open-set source candidate screening. Fixed pilot thresholds, not calibrated probabilities."""
import math
import numpy as np
from topa_capsule_light_dna import compare, fingerprint, consistency

def decide(scores, min_score=.75, min_margin=.20):
    if not 0<=min_score<=1 or not 0<=min_margin<=2:raise ValueError("threshold")
    if len(scores)<2 or any(v is None or not math.isfinite(v) or abs(v)>1 for v in scores.values()):
        return {"status":"HOLD_INSUFFICIENT_COMPARISON","candidate":None}
    ranked=sorted(scores,key=lambda k:(-scores[k],k))
    best,second=ranked[:2];margin=scores[best]-scores[second]
    status="CANDIDATE_ONLY" if scores[best]>=min_score and margin>=min_margin else "ABSTAIN"
    return {"status":status,"candidate":best if status=="CANDIDATE_ONLY" else None,
        "ranking":ranked,"margin":margin,"best_score":scores[best],"thresholds":{"min_score":min_score,"min_margin":min_margin},"identity_confirmed":False}

def line_consistency(a,b,z_a,z_b):
    """Corresponding identified lines only. Inputs observed wavelength and 1-sigma error in metres.
    Redshifts treated as fixed; no line discovery or shared-redshift covariance."""
    a,b=np.asarray(a,float),np.asarray(b,float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=2 or len(a)<2 or not np.isfinite(a).all() or not np.isfinite(b).all() or np.any(a<=0) or np.any(b<=0) or not all(math.isfinite(z) and z>-1 for z in (z_a,z_b)):raise ValueError("lines")
    a=a/(1+z_a);b=b/(1+z_b)
    chi=float(np.sum((a[:,0]-b[:,0])**2/(a[:,1]**2+b[:,1]**2)))
    return {"chi2":chi,"lines":len(a),"scope":"fixed redshift; identified line pairs; independent measurement errors","identity_confirmed":False}

def assess(query,refs,lags):
    r=compare(query,refs,lags)
    if r["status"]!="MATCHED_SUPPORT":
        return {"comparison":r,"decision":{"status":r["status"],"candidate":None}}
    return {"comparison":r,"decision":decide(r["scores"])}

def synthetic_exam():
    rng=np.random.default_rng(5201);rows=[]
    for i in range(100):
        x=rng.normal(0,.08,3);scores={str(j):float(np.clip(v,-1,1)) for j,v in enumerate(x)}
        if i<50:scores["0"]=.94
        if 50<=i<75:scores.update({"0":.95,"1":.92})
        r=decide(scores);expected="CANDIDATE_ONLY" if i<50 else "ABSTAIN"
        rows.append({"expected":expected,"actual":r["status"]})
    return {"cases":len(rows),"correct":sum(x["actual"]==x["expected"] for x in rows),"scope":"synthetic score-level policy controls only"}

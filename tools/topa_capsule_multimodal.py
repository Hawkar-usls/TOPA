"""R5.4 rest-frame variability, photometric noise, conservative multimodal gate."""
import math
import numpy as np
BINS=((1,3),(3,10),(10,30))
def features(a,z,detrend=False):
    a=np.asarray(a,float)
    if a.ndim!=2 or a.shape[1]!=3 or not np.isfinite(a).all() or np.any(a[:,2]<=0) or np.any(np.diff(a[:,0])<=0) or not math.isfinite(z) or z<=-1:raise ValueError("time, magnitude, error, redshift")
    if not 40<=len(a)<=4000:return {"status":"HOLD_EPOCHS"}
    t,y,e=a.T;t=(t-t[0])/(1+z)
    if detrend:
        x=t-t.mean();design=np.c_[np.ones(len(x)),x];y=y-design@np.linalg.lstsq(design,y,rcond=None)[0]
    i,j=np.triu_indices(len(a),1);dt=t[j]-t[i];v=(y[j]-y[i])**2;noise=e[j]**2+e[i]**2
    values=[];counts=[]
    for lo,hi in BINS:
        ok=(dt>=lo)&(dt<hi);n=int(ok.sum());counts.append(n)
        if n<30:return {"status":"HOLD_LAG_SUPPORT","pairs":counts}
        signal=float(np.mean(v[ok]-noise[ok]))
        if signal<=0:return {"status":"HOLD_NOISE_DOMINATED","pairs":counts}
        values.append(.5*math.log(signal))
    return {"status":"FEATURES","vector":values,"pairs":counts,"bins_rest_days":BINS,"detrended":detrend,"scope":"independent zero-mean photometric errors; pair dependence not independent sample count; linear trend is nuisance sensitivity, not microlensing separation"}
def distance(a,b):
    if a.get("status")!="FEATURES" or b.get("status")!="FEATURES":return None
    x,y=np.asarray(a["vector"]),np.asarray(b["vector"])
    if x.shape!=(3,) or y.shape!=(3,) or not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError("feature vector")
    return float(np.sqrt(np.mean((x-y)**2)))
def compare(q,refs,threshold,margin=.1):
    if not math.isfinite(threshold) or threshold<0 or margin<0:raise ValueError("cutoffs")
    ds={k:distance(q,v) for k,v in refs.items()}
    if len(ds)<2 or any(v is None for v in ds.values()):return {"status":"HOLD_SUPPORT","candidate":None,"distances":ds}
    keys=sorted(ds,key=lambda k:(ds[k],k));a,b=keys[:2]
    return {"status":"CANDIDATE_ONLY" if ds[a]<=threshold and ds[b]-ds[a]>=margin else "ABSTAIN","candidate":a if ds[a]<=threshold and ds[b]-ds[a]>=margin else None,"distances":ds}
def admission(raw,detrended,*,spectral=None,geometry=None):
    for v in (spectral,geometry):
        if v not in (None,"CONSISTENT","CONFLICT"):raise ValueError("evidence")
    same=raw.get("candidate") is not None and raw.get("candidate")==detrended.get("candidate")
    if "CONFLICT" in (spectral,geometry):status="REJECT_CONFLICT"
    elif not same:status="HOLD_TEMPORAL_INSTABILITY"
    elif spectral!="CONSISTENT" or geometry!="CONSISTENT":status="HOLD_MISSING_INDEPENDENT_EVIDENCE"
    else:status="ELIGIBLE_FOR_REVIEW"
    return {"status":status,"candidate":raw.get("candidate") if status=="ELIGIBLE_FOR_REVIEW" else None,"temporal_agreement":same,"identity_confirmed":False}

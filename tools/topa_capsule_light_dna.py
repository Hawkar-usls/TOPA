"""LIGHT DNA: conditional source similarity, not unique physical identity.
Temporal features use observed magnitudes and MHJD; no intrinsic luminosity inference.
"""
import numpy as np
from topa_capsule_photon_history import digest

def curve(a):
    a=np.asarray(a,float)
    if a.ndim!=2 or a.shape[1]!=2 or len(a)<3 or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0):raise ValueError("ordered time/magnitude")
    return a

def interpolate(a,t,lag,max_gap=18):
    a=curve(a);q=np.asarray(t,float)-lag
    k=np.clip(np.searchsorted(a[:,0],q),1,len(a)-1)
    ok=(q>=a[0,0])&(q<=a[-1,0])&((a[k,0]-a[k-1,0])<=max_gap)
    return np.interp(q,a[:,0],a[:,1]),ok

def similarity(t,a,b):
    """Remove linear nuisance independently; positive correlation only."""
    x=t-t.mean();design=np.c_[np.ones(len(x)),x]
    u=a-design@np.linalg.lstsq(design,a,rcond=None)[0]
    v=b-design@np.linalg.lstsq(design,b,rcond=None)[0]
    n=np.linalg.norm(u)*np.linalg.norm(v)
    return float(np.clip(u@v/n,-1,1)) if n>1e-12 else None

def fit(query,reference,lags=range(-120,121,2)):
    q=curve(query);r=curve(reference);rows=[]
    for lag in lags:
        p,ok=interpolate(r,q[:,0],lag)
        if ok.sum()<30:continue
        s=similarity(q[ok,0],q[ok,1],p[ok])
        if s is not None:rows.append({"lag_days":int(lag),"score":s,"pairs":int(ok.sum())})
    if not rows:return []
    support=max(a["pairs"] for a in rows)
    return sorted([a for a in rows if a["pairs"]>=.5*support],key=lambda x:(-x["score"],abs(x["lag_days"]),x["lag_days"]))

def compare(query,refs,chosen):
    """All reference candidates evaluated on the same query epochs, at fixed train lags."""
    q=curve(query)
    if not refs or set(refs)!=set(chosen):raise ValueError("candidate mismatch")
    valid=np.ones(len(q),bool);pred={}
    for k in refs:
        pred[k],ok=interpolate(refs[k],q[:,0],chosen[k]);valid &=ok
    n=int(valid.sum())
    if n<30:return {"status":"HOLD_LOW_COMMON_SUPPORT","pairs":n,"scores":{}}
    scores={k:similarity(q[valid,0],q[valid,1],p[valid]) for k,p in pred.items()}
    if any(v is None for v in scores.values()):return {"status":"HOLD_LOW_VARIANCE","pairs":n,"scores":scores}
    ranked=sorted(scores,key=lambda k:-scores[k])
    return {"status":"MATCHED_SUPPORT","pairs":n,"scores":scores,"ranking":ranked,"margin":scores[ranked[0]]-scores[ranked[1]] if len(ranked)>1 else None,"identity":"NOT_ESTABLISHED"}

def fingerprint(*,provenance,temporal=None,spectral=None,geometry=None):
    if not isinstance(provenance,dict) or not provenance:raise ValueError("missing provenance")
    r={"schema":"JANUS.CAPSULE.LIGHT_DNA.R51","provenance":provenance,"temporal":temporal,"spectral":spectral,"geometry":geometry,"physical_identity":"UNKNOWN","scientific_verdict":"HOLD"}
    r["sha256"]=digest(r);return r

def consistency(z_a,z_b,sigma_a,sigma_b,source_angles=None,covariance=None):
    """Optional source-plane angular residual and redshift residual, not proof of identity."""
    r={"redshift_chi2":None,"source_plane_chi2":None,"identity":"NOT_ESTABLISHED"}
    if all(x is not None for x in (z_a,z_b,sigma_a,sigma_b)):
        a,b,c,d=map(float,(z_a,z_b,sigma_a,sigma_b))
        if not np.isfinite([a,b,c,d]).all() or c<=0 or d<=0 or min(a,b)<=-1:raise ValueError("redshift")
        r["redshift_chi2"]=(a-b)**2/(c*c+d*d)
    if source_angles is not None or covariance is not None:
        p=np.asarray(source_angles,float);c=np.asarray(covariance,float)
        if p.shape!=(2,2) or c.shape!=(2,2) or not np.isfinite(p).all() or not np.isfinite(c).all() or not np.allclose(c,c.T) or min(np.linalg.eigvalsh(c))<=0:raise ValueError("geometry")
        v=p[0]-p[1];r["source_plane_chi2"]=float(v@np.linalg.solve(c,v))
    return r

"""R5 conditional signal histories. No unique photon path or absolute emission epoch."""
import hashlib,json,math
import numpy as np
from topa_capsule_relativistic import multi_plane
from topa_capsule_gravity import point_images,point_delay_seconds

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def spectral(wavelength_m,z_factors,tau_abs,tau_scat_out):
    """Direct beam only; tau supplied at appropriate local wavelengths, no scattering-in."""
    w=float(wavelength_m)
    a,b,c=[np.asarray(v,dtype=float) for v in (z_factors,tau_abs,tau_scat_out)]
    if a.ndim!=1 or a.shape!=b.shape or a.shape!=c.shape or not all(np.isfinite(v).all() for v in (a,b,c)) or not math.isfinite(w) or w<=0 or np.any(a<=0) or np.any(b<0) or np.any(c<0):raise ValueError("spectral domain")
    factor=float(np.prod(a));tau=float(np.sum(b+c))
    if not math.isfinite(factor) or factor<=0 or not math.isfinite(tau) or not math.isfinite(w*factor):raise ValueError("overflow")
    return {"observed_wavelength_m":w*factor,"one_plus_z":factor,"direct_beam_survival":math.exp(-tau),"tau":tau,"scope":"no scattering-in, emission, redistribution or flux-distance inference"}

def history(theta,planes,distances,provenance,spectrum=None,point_delay=None):
    if not isinstance(provenance,dict) or not isinstance(provenance.get("sha256"),str) or len(provenance["sha256"])!=64 or any(c not in "0123456789abcdef" for c in provenance["sha256"]):raise ValueError("provenance")
    t=np.asarray(theta,dtype=float)
    if t.shape!=(2,):raise ValueError("one ray angle required")
    # Reverse tracing from observer to source; forward physical order is reverse of list.
    r=multi_plane(t,planes,distances)
    path=[{"plane_index_observer_order":i,"angle_rad":a.tolist(),"deflection_rad":b.tolist(),"mass_kg":planes[i]["mass_kg"]} for i,(a,b) in enumerate(zip(r["plane_angles_rad"],r["physical_deflections_rad"]))]
    delay=None
    if point_delay is not None:
        if len(planes)!=1:raise ValueError("point-pair delay only for single lens")
        delay=point_delay_seconds(**point_delay)
    record={"schema":"JANUS.CAPSULE.PHOTON_HISTORY.R5","provenance":provenance,"geometry":{"observer_angle_rad":t.tolist(),"conditional_source_angle_rad":r["source_rad"].tolist(),"observer_to_source_planes":path,"distances_m":distances},"spectral":spectral(**spectrum) if spectrum is not None else None,"pair_delay_observer_seconds":delay,"status":"CONDITIONAL_MODEL","unique_photon_path":False,"absolute_emission_epoch":None,"scientific_verdict":"HOLD"}
    record["history_sha256"]=digest(record)
    return record

def alternatives(models,observed,sigma):
    """Finite supplied model set; independent Gaussian errors; conditional weights only."""
    y,s=np.asarray(observed,float),np.asarray(sigma,float)
    if y.ndim!=1 or y.shape!=s.shape or len(y)==0 or not np.isfinite(y).all() or not np.isfinite(s).all() or np.any(s<=0) or not models:raise ValueError("data")
    out=[];ids=set()
    for m in models:
        p=np.asarray(m["prediction"],float);prior=float(m["prior"])
        if m["id"] in ids or p.shape!=y.shape or not np.isfinite(p).all() or not math.isfinite(prior) or prior<=0:raise ValueError("model")
        ids.add(m["id"]);chi=float(np.sum(((p-y)/s)**2))
        if not math.isfinite(chi):raise ValueError("chi2 overflow")
        out.append({"id":m["id"],"chi2":chi,"log_score":math.log(prior)-chi/2})
    high=max(m["log_score"] for m in out);total=sum(math.exp(m["log_score"]-high) for m in out)
    for m in out:m["conditional_weight"]=math.exp(m["log_score"]-high)/total
    return {"models":out,"min_chi2":min(m["chi2"] for m in out),"n_observations":len(y),"singularity":"RESIDUAL_ONLY_NOT_ORIGIN_CLASSIFICATION","model_set_complete":False,"scientific_verdict":"HOLD"}

def matched_delay(groups,lag,col=7):
    """Identical epochs for lag and zero; detrend both on test, not future forecasting."""
    errors=[];count=0
    for a in groups:
        a=np.asarray(a,float);t=a[:,0]
        if len(t)<3 or np.any(np.diff(t)<=0) or not np.isfinite(a).all():raise ValueError("epochs")
        q=t-lag;k=np.clip(np.searchsorted(t,q),1,len(t)-1)
        valid=(q>=t[0])&(q<=t[-1])&((t[k]-t[k-1])<=18)
        if valid.sum()<12:continue
        x=t[valid]-t[valid].mean();design=np.c_[np.ones(len(x)),x]
        row=[]
        for b in (np.interp(q[valid],t,a[:,3]),a[valid,3]):
            d=a[valid,col]-b;res=d-design@np.linalg.lstsq(design,d,rcond=None)[0]
            row.append(float(res@res))
        errors.append(row);count+=int(valid.sum())
    if len(errors)<2:return {"status":"HOLD_LOW_SUPPORT","pairs":count}
    v=np.sum(errors,axis=0)
    return {"status":"MATCHED_SUPPORT","pairs_each":count,"seasons":len(errors),"lag_rmse_mag":float(np.sqrt(v[0]/count)),"zero_rmse_mag":float(np.sqrt(v[1]/count)),"nuisance":"both detrended on identical holdout epochs","forecast":False}

def relative_history(groups,lag):
    """B-image reference observer clock only; no absolute source time or intrinsic luminosity."""
    rows=[]
    for a in groups:
        t=a[:,0];q=t-lag;k=np.clip(np.searchsorted(t,q),1,len(t)-1)
        valid=(q>=t[0])&(q<=t[-1])&((t[k]-t[k-1])<=18)
        for tt,b,d in zip(q[valid],np.interp(q[valid],t,a[:,3]),a[valid,7]):
            rows.append({"reference_mhjd":float(tt),"B_interpolated_mag":float(b),"D_observed_mag":float(d)})
    return rows

"""R5.7: persisted research weights and calibration-only algorithm routing."""
import hashlib,json
import numpy as np
from scipy.ndimage import gaussian_filter1d,median_filter,zoom
from scipy.signal import find_peaks
import topa_capsule_hyper_retina as h
from topa_capsule_spectral import redshift
SHAPES={"w":(25,24),"b":(24,),"v":(24,4),"c":(4,)}
def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def pack(model,band,training_hashes):
    if not band or not training_hashes or any(len(x)!=64 for x in training_hashes):raise ValueError("provenance")
    d={"schema":"JANUS.RETINA.MLP.R57","band":band,"training_sha256":list(training_hashes),"weights":{k:np.asarray(model[k]).tolist() for k in SHAPES},"scope":"synthetic degradation only"}
    validate(d)
    return {"payload":d,"sha256":hashlib.sha256(canonical(d)).hexdigest()}
def validate(d):
    if d["schema"]!="JANUS.RETINA.MLP.R57" or set(d["weights"])!=set(SHAPES):raise ValueError("schema")
    m={k:np.asarray(d["weights"][k],float) for k in SHAPES}
    if any(m[k].shape!=s or not np.isfinite(m[k]).all() or np.max(abs(m[k]))>100 for k,s in SHAPES.items()):raise ValueError("weights")
    return m
def unpack(record,band):
    d=record["payload"]
    if d["band"]!=band or hashlib.sha256(canonical(d)).hexdigest()!=record["sha256"]:raise ValueError("binding")
    return validate(d)
def finite_crop(a,size=128):
    a=np.asarray(a,float)
    if a.ndim!=2 or size<32 or size%2 or min(a.shape)<size:raise ValueError("crop domain")
    # Deterministic central-first search, never fill missing pixels.
    yy=sorted(set([0,(a.shape[0]-size)//2,a.shape[0]-size]),key=lambda x:abs(x-(a.shape[0]-size)/2))
    xx=sorted(set([0,(a.shape[1]-size)//2,a.shape[1]-size]),key=lambda x:abs(x-(a.shape[1]-size)/2))
    for y in yy:
        for x in xx:
            v=a[y:y+size,x:x+size]
            if np.isfinite(v).all():return v.copy(),[int(y),int(x),size,size]
    raise ValueError("no fully observed crop")
def candidates(low,model,sigma):
    return {"bilinear":h.upsample(low,2),"bicubic":zoom(low,2,order=3,grid_mode=True,mode="reflect"),"psf_inverse":h.inverse(low,sigma),"mlp":h.predict(low,model)}
def route(calibration,max_unsupported=0):
    # calibration only; observed compute seconds retained, deterministic quality-first ordering.
    eligible=[(k,v) for k,v in calibration.items() if v["unsupported_high_peaks"]<=max_unsupported]
    if not eligible:return {"status":"HOLD","method":None}
    k,v=min(eligible,key=lambda p:(p[1]["nrmse"],p[1]["seconds"],p[0]))
    return {"status":"VISUALIZATION_ONLY","method":k,"predicted_nrmse":v["nrmse"],"calibration_seconds":v["seconds"],"scientific_authority":False}
def broad_peaks(wave,flux,ivar):
    w,f,iv=map(lambda a:np.asarray(a,float),(wave,flux,ivar))
    if w.ndim!=1 or w.shape!=f.shape or w.shape!=iv.shape or len(w)<401 or not np.isfinite(w).all() or np.any(np.diff(w)<=0):raise ValueError("grid")
    good=np.isfinite(f)&np.isfinite(iv)&(iv>0)
    if good.sum()<401:return []
    filled=np.interp(w,w[good],f[good]);res=filled-median_filter(filled,401,mode="nearest")
    # Approximate matched-filter significance; continuum uncertainty/covariance not included.
    wt=np.where(good,iv,0.);rr=np.where(good,res,0.)
    found=[]
    for s in (2.,5.,10.,20.):
        r=int(4*s+.5);x=np.arange(-r,r+1);ker=np.exp(-x*x/(2*s*s));ker/=ker.sum()
        num=np.convolve(rr*wt,ker,"same");den=np.sqrt(np.convolve(wt,ker*ker,"same"))
        score=np.divide(num,den,out=np.zeros_like(num),where=den>0)
        support=np.convolve(good.astype(float),ker,"same")
        score[support<.8]=0
        idx,_=find_peaks(score,height=5,prominence=3,distance=max(6,int(s)))
        found.extend({"wavelength_angstrom":float(w[i]),"snr_proxy":float(score[i]),"width_pixels":s} for i in idx)
    out=[]
    for p in sorted(found,key=lambda p:-p["snr_proxy"]):
        if all(abs(p["wavelength_angstrom"]/q["wavelength_angstrom"]-1)>.003 for q in out):out.append(p)
        if len(out)>=24:break
    return out

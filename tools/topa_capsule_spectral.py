"""Spectral recovery pilot and conservative spatial upsampling; never new measured resolution."""
import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks
from scipy.interpolate import RegularGridInterpolator
LINES=np.array([1215.67,1549.48,1908.73,2798.75,3727.42,4102.89,4341.68,4862.68,4960.30,5008.24,6564.61,6585.27])
def spectral_peaks(wave,flux,ivar):
    w,f,v=map(lambda a:np.asarray(a,float),(wave,flux,ivar))
    if w.ndim!=1 or w.shape!=f.shape or w.shape!=v.shape or len(w)<101 or not np.isfinite(w).all() or np.any(np.diff(w)<=0):raise ValueError("spectrum grid")
    good=np.isfinite(f)&np.isfinite(v)&(v>0)
    if good.sum()<101:return []
    filled=np.interp(w,w[good],f[good]);res=filled-median_filter(filled,size=101,mode="nearest")
    snr=res*np.sqrt(np.where(good,v,0));snr[~good]=0
    idx,_=find_peaks(snr,height=5,distance=6,prominence=3)
    ranked=sorted(idx,key=lambda i:snr[i],reverse=True)[:40]
    return [{"wavelength_angstrom":float(w[i]),"snr_proxy":float(snr[i])} for i in ranked]
def redshift(peaks):
    """Emission-line hypotheses; no template continuum, absorption, or calibrated probability."""
    w=np.array([p["wavelength_angstrom"] for p in peaks],float)
    if len(w)<3:return {"status":"HOLD_LINES","alternatives":[]}
    candidates=[]
    for z in np.unique(np.round((w[:,None]/LINES-1).ravel(),4)):
        if not 0<=z<=5:continue
        pred=LINES*(1+z)
        d=abs(w[:,None]-pred)/pred
        # one-to-one greedy match, fractional wavelength tolerance 0.002
        usedw=set();usedl=set();pairs=[]
        for k in np.argsort(d,axis=None):
            i,j=np.unravel_index(k,d.shape)
            if d[i,j]>.002:break
            if i in usedw or j in usedl:continue
            usedw.add(i);usedl.add(j);pairs.append((int(i),int(j)))
        if len(pairs)>=3:
            zz=float(np.median([w[i]/LINES[j]-1 for i,j in pairs]))
            rms=float(np.sqrt(np.mean([(w[i]/LINES[j]-1-zz)**2 for i,j in pairs])))
            candidates.append({"z":zz,"matched_lines":len(pairs),"rms_z":rms,"rest_lines_angstrom":[float(LINES[j]) for i,j in pairs]})
    ranked=[]
    for x in sorted(candidates,key=lambda r:(-r["matched_lines"],r["rms_z"])):
        if all(abs(x["z"]-q["z"])>.005 for q in ranked):ranked.append(x)
        if len(ranked)>=8:break
    return {"status":"CANDIDATE_ONLY" if ranked else "HOLD_LINES","alternatives":ranked,"confirmed":False}
def upsample(image,scale=2):
    """Bilinear interpolation of surface brightness, not deconvolution."""
    a=np.asarray(image,float)
    if a.ndim!=2 or min(a.shape)<2 or not np.isfinite(a).all() or scale not in (2,4) or a.size>1000000:raise ValueError("image")
    h,w=a.shape
    interp=RegularGridInterpolator((np.arange(h),np.arange(w)),a,bounds_error=False,fill_value=None)
    y,x=np.meshgrid(np.clip((np.arange(h*scale)+.5)/scale-.5,0,h-1),np.clip((np.arange(w*scale)+.5)/scale-.5,0,w-1),indexing="ij")
    b=interp(np.stack([y,x],axis=-1))
    return b
def audit(native,enhanced,scale):
    a,b=np.asarray(native,float),np.asarray(enhanced,float)
    if a.ndim!=2 or scale not in (2,4) or b.shape!=(a.shape[0]*scale,a.shape[1]*scale) or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError("shape")
    down=b.reshape(a.shape[0],scale,a.shape[1],scale).mean((1,3))
    norm=max(float(np.sqrt(np.mean(a*a))),1e-12)
    return {"roundtrip_nrmse":float(np.sqrt(np.mean((down-a)**2))/norm),"integrated_signal_relative_error":float(abs(down.sum()-a.sum())/max(np.abs(a).sum(),1e-12)),"authority":"CANDIDATE_VISUALIZATION_ONLY","scientific_resolution_increased":False}

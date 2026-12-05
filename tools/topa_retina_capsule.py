"""CAPSULE R1: observation-space geometry, model competition, synthetic controls.
Does not infer physical source shape or depth from a single image.
"""
import argparse
import json
import hashlib
from pathlib import Path
import numpy as np

def segmentation(frame,roi,threshold=.5):
    import cv2
    if not 0<threshold<1:raise ValueError("threshold")
    x0,y0,x1,y1=roi
    if not (0<=x0<x1<=frame.shape[1] and 0<=y0<y1<=frame.shape[0]):raise ValueError("roi")
    b,g,r=frame[y0:y1,x0:x1].astype(float).transpose(2,0,1)
    a=cv2.GaussianBlur((r+g)/2-b,(9,9),0)
    lo,hi=np.percentile(a,[10,95])
    if hi-lo<1:return {"status":"UNKNOWN_LOW_CONTRAST"}
    mask=(a>lo+(hi-lo)*threshold).astype("uint8")
    n,labels,stats,centroids=cv2.connectedComponentsWithStats(mask,8)
    if n<2:return {"status":"UNKNOWN_EMPTY"}
    i=1+np.argmax(stats[1:,4]);x,y,w,h,area=map(int,stats[i])
    cx,cy=centroids[i]
    clipped=x==0 or y==0 or x+w==x1-x0 or y+h==y1-y0
    lum=(r+g+b)/3
    core=lum[labels==i]
    # Brightest subset, not evidence of a separate physical emitter.
    yy,xx=np.where((labels==i)&(lum>=np.quantile(core,.95)))
    return {"status":"CLIPPED" if clipped else "MEASURED_IMAGE_ONLY",
        "centroid_px":[float(cx+x0),float(cy+y0)],"bounds_px":[x+x0,y+y0,w,h],
        "aspect":w/h,"fill":area/(w*h),"area_px":area,
        "bright_subset_centroid_px":[float(xx.mean()+x0),float(yy.mean()+y0)]}

def register(points,H):
    pts=np.asarray(points,dtype=float)
    H=np.asarray(H,dtype=float)
    if pts.ndim!=2 or pts.shape[1]!=2 or H.shape!=(3,3) or not np.isfinite(pts).all() or not np.isfinite(H).all():raise ValueError("invalid registration")
    if abs(np.linalg.det(H))<1e-12:raise ValueError("singular")
    q=np.c_[pts,np.ones(len(pts))]@H.T
    if np.any(abs(q[:,2])<1e-12):raise ValueError("invalid projection")
    return q[:,:2]/q[:,2,None]

def homography(image_points,reference_points):
    import cv2
    a=np.asarray(image_points,dtype=float);b=np.asarray(reference_points,dtype=float)
    if a.shape!=b.shape or a.ndim!=2 or a.shape[1]!=2 or len(a)<4:raise ValueError("need >=4 correspondences")
    H,_=cv2.findHomography(a,b,method=0)
    if H is None:raise ValueError("registration not identifiable")
    error=float(np.sqrt(np.mean(np.sum((register(a,H)-b)**2,axis=1))))
    return H,error

def compete(source,observed,split):
    """Compare registered image-plane trajectories; source coordinates must be supplied.
    Last segment is untouched until model prediction; no automatic causal verdict."""
    s=np.asarray(source,dtype=float);o=np.asarray(observed,dtype=float)
    if s.shape!=o.shape or s.ndim!=2 or s.shape[1]!=2 or split<3 or split>=len(s) or not np.isfinite(s).all() or not np.isfinite(o).all():raise ValueError("invalid tracks")
    x=s[:split];y=o[:split];dx=x-x.mean(0);dy=y-y.mean(0)
    denom=float(np.sum(dx*dx))
    if denom<1e-9:return {"status":"HOLD_NO_SOURCE_MOTION"}
    gain=float(np.sum(dx*dy)/denom)
    predictions={"fixed":np.repeat(y.mean(0)[None,:],len(s)-split,axis=0),
      "coupled":s[split:]+(y-x).mean(0),
      "gain":(s[split:]-x.mean(0))*gain+y.mean(0)}
    errors={k:float(np.sqrt(np.mean(np.sum((v-o[split:])**2,axis=1)))) for k,v in predictions.items()}
    return {"status":"IMAGE_PLANE_MODEL_COMPARISON","fitted_gain":gain,"holdout_rmse":errors,
        "best":min(errors,key=errors.get),"scientific_verdict":"HOLD","physical_depth":"UNKNOWN"}

def forward(source,psf):
    from scipy.signal import fftconvolve
    a=np.asarray(source,dtype=float);b=np.asarray(psf,dtype=float)
    if a.ndim!=2 or b.ndim!=2 or not np.isfinite(a).all() or not np.isfinite(b).all() or (a<0).any() or (b<0).any() or b.sum()<=0:raise ValueError("invalid optics")
    return fftconvolve(a,b/b.sum(),mode="same")

def ambiguity():
    # A resolved square versus a point blurred by a square PSF can give identical images.
    point=np.zeros((33,33));point[16,16]=1
    square=np.zeros((33,33));square[12:21,12:21]=1/81
    return float(np.max(np.abs(forward(point,square)-forward(square,point))))

def synthetic_exam():
    # These scenarios are generated controls, not an independent real-world exam.
    rng=np.random.default_rng(712)
    rows=[]
    for name,gain in (("fixed",0.),("coupled",1.),("gain",.35)):
        for i in range(16):
            s=rng.normal(size=(20,2))*5
            o=gain*s+np.array([10.,-3.])+rng.normal(size=s.shape)*.03
            p=compete(s,o,12)
            # fixed/coupled nested in flexible gain: compare using gain proximity and predictive error.
            label="fixed" if abs(p["fitted_gain"])<.05 else "coupled" if abs(p["fitted_gain"]-1)<.05 else "gain"
            rows.append({"truth":name,"classification":label,"pass":label==name,"holdout_rmse":p["holdout_rmse"]})
    return {"schema":"JANUS.RETINA.CAPSULE.R1.SYNTHETIC","cases":len(rows),"passed":sum(r["pass"] for r in rows),
      "ambiguity_max_abs":ambiguity(),"records":rows,"scientific_verdict":"HOLD","real_observations_used":False}

def video(path,annotations):
    import cv2
    p=Path(path);h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
    cap=cv2.VideoCapture(str(p))
    if not cap.isOpened():raise ValueError("cannot open video")
    rows=[]
    try:
        for item in annotations:
            t=float(item["time_s"])
            cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
            ok,f=cap.read()
            if not ok:rows.append({"time_s":t,"status":"UNKNOWN_DECODE"});continue
            f=cv2.resize(f,(268,480),interpolation=cv2.INTER_AREA)
            rows.append({"time_s":t,"roi":item["roi"],"thresholds":[segmentation(f,item["roi"],q) for q in (.4,.5,.6)]})
        return {"schema":"JANUS.RETINA.CAPSULE.R1.OBS","sha256":h.hexdigest(),"frame_count_reported":int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
          "fps_reported":float(cap.get(cv2.CAP_PROP_FPS)),"rows":rows,"registration":"NOT_ESTABLISHED",
          "source_track":"NOT_ESTABLISHED","physical_depth":"UNKNOWN","scientific_verdict":"HOLD"}
    finally:cap.release()

def main():
    p=argparse.ArgumentParser();p.add_argument("--video");p.add_argument("--annotations");p.add_argument("--out",required=True);a=p.parse_args()
    if bool(a.video)!=bool(a.annotations):p.error("video and annotations required together")
    r=video(a.video,json.loads(Path(a.annotations).read_text())) if a.video else synthetic_exam()
    with open(a.out,"x") as f:json.dump(r,f,indent=2,allow_nan=False)
    if not a.video:
        print(json.dumps({k:v for k,v in r.items() if k!="records"}))
        return 0 if r["passed"]==r["cases"] and r["ambiguity_max_abs"]<1e-12 else 1
    return 0

if __name__=="__main__":raise SystemExit(main())

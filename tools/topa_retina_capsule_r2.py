"""R2: motion proxies, background registration and instrument-aware geometry gates."""
import numpy as np
import topa_retina_capsule as r1

def register_background(a,b,mask=None):
    import cv2
    if a.shape!=b.shape or a.ndim!=2:raise ValueError("grayscale frames")
    pts=cv2.goodFeaturesToTrack(a,maxCorners=240,qualityLevel=.015,minDistance=8,mask=mask)
    if pts is None or len(pts)<12:return {"status":"UNKNOWN_TOO_FEW_FEATURES"}
    q,ok,_=cv2.calcOpticalFlowPyrLK(a,b,pts,None)
    if q is None:return {"status":"UNKNOWN_TRACK"}
    back,ok2,_=cv2.calcOpticalFlowPyrLK(b,a,q,None)
    if back is None:return {"status":"UNKNOWN_TRACK"}
    good=ok.ravel().astype(bool)&ok2.ravel().astype(bool)&(np.linalg.norm((back-pts).reshape(-1,2),axis=1)<1)
    x=pts.reshape(-1,2)[good];y=q.reshape(-1,2)[good]
    if len(x)<12:return {"status":"UNKNOWN_TRACK"}
    H,inliers=cv2.findHomography(x,y,cv2.RANSAC,1.5)
    if H is None:return {"status":"UNKNOWN_REGISTRATION"}
    keep=inliers.ravel().astype(bool)
    if keep.sum()<12 or keep.mean()<.7 or cv2.contourArea(cv2.convexHull(x[keep].astype("float32")))<.08*a.size:
        return {"status":"UNKNOWN_SUPPORT"}
    e=np.linalg.norm(r1.register(x[keep],H)-y[keep],axis=1)
    return {"status":"BACKGROUND_REGISTRATION_ONLY","matrix":H.tolist(),"inliers":int(keep.sum()),"median_residual_px":float(np.median(e)),"plane_identity":"UNVERIFIED"}

def proxies(frame):
    import cv2
    b,g,r=frame.astype(float).transpose(2,0,1)
    lum=(r+g+b)/3
    contrast=(r+g)/2-b
    # Intentionally not called a physical emitter: reflections can be just as bright.
    masks={"bright_neutral":(lum>240)&(np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])<35),
           "yellow_region":(contrast>30)&(lum>100)}
    result={}
    for key,mask in masks.items():
        n,l,stats,cent=cv2.connectedComponentsWithStats(mask.astype("uint8"),8)
        order=sorted(range(1,n),key=lambda i:int(stats[i,4]),reverse=True)
        result[key]=[{"xy":cent[i].tolist(),"area":int(stats[i,4])} for i in order[:3] if stats[i,4]>=4]
    return result

def motion_gain(source,observed,registration_status,source_identity):
    if registration_status!="CALIBRATED_COMMON_PLANE" or source_identity!="VERIFIED_PHYSICAL_SOURCE":
        return {"status":"HOLD_UNVERIFIED_GEOMETRY","gain":None}
    s=np.asarray(source,dtype=float);o=np.asarray(observed,dtype=float)
    if len(s)<6:return {"status":"HOLD_TOO_FEW_SAMPLES","gain":None}
    return r1.compete(s,o,max(3,int(len(s)*.6)))

def geometry_gate(*,wcs_verified=False,psf_verified=False,independent=False,medium_known=False):
    missing=[k for k,v in {"wcs":wcs_verified,"psf":psf_verified,"independent_observation":independent,"medium":medium_known}.items() if not v]
    return {"source_geometry":"UNKNOWN","field_geometry":"UNKNOWN","observation_geometry":"MEASURABLE","missing":missing,
        "status":"HOLD" if missing else "ELIGIBLE_FOR_MODEL_COMPARISON","origin_authority":False}

def forecast(track):
    a=np.asarray(track,dtype=float)
    if a.ndim!=2 or a.shape[1]!=2 or len(a)<5 or not np.isfinite(a).all():raise ValueError("track")
    return {"constant":a[-1].tolist(),"velocity":(a[-1]+np.median(np.diff(a,axis=0),axis=0)).tolist()}

def exam():
    rng=np.random.default_rng(232)
    cases=[]
    for i in range(24):
        a=rng.normal(size=(8,2)).cumsum(0)
        p=forecast(a[:-1])
        cases.append({"constant_error":float(np.linalg.norm(a[-1]-p["constant"])),"velocity_error":float(np.linalg.norm(a[-1]-p["velocity"]))})
    return {"synthetic":True,"cases":len(cases),"constant_mae":float(np.mean([x["constant_error"] for x in cases])),"velocity_mae":float(np.mean([x["velocity_error"] for x in cases])),"nonidentifiability":r1.ambiguity(),"scientific_verdict":"HOLD"}

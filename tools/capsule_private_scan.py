"""Private, local-input-only full-frame census. Never writes media or coordinates."""
import argparse, hashlib, json, subprocess
from pathlib import Path
import cv2
import numpy as np
import topa_retina_capsule_r2 as r2

def scan(path):
    cv2.setNumThreads(1)
    p=Path(path)
    with p.open("rb") as f:sha=hashlib.file_digest(f,"sha256").hexdigest()
    w,h=134,240
    proc=subprocess.Popen(["ffmpeg","-v","error","-threads","2","-i",str(p),"-map","0:v:0","-an","-vf",f"scale={w}:{h}","-fps_mode","passthrough","-pix_fmt","bgr24","-f","rawvideo","-"],stdout=subprocess.PIPE)
    n=both=0;counts=[0,0];accepted=pairs=0;prev=prevmask=None
    try:
        while True:
            raw=proc.stdout.read(w*h*3)
            if not raw:break
            if len(raw)!=w*h*3:raise ValueError("partial decoded frame")
            f=np.frombuffer(raw,np.uint8).reshape(h,w,3)
            x=r2.proxies(f);valid=[bool(x["bright_neutral"]),bool(x["yellow_region"])]
            counts[0]+=valid[0];counts[1]+=valid[1];both+=all(valid)
            if n%30==0:
                gray=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
                b,g,r=f.astype(np.int16).transpose(2,0,1);lum=(r+g+b)/3;con=(r+g)/2-b
                light=((lum>240)&(np.maximum.reduce([r,g,b])-np.minimum.reduce([r,g,b])<35))|((con>30)&(lum>100))
                mask=(1-cv2.dilate(light.astype("uint8"),np.ones((7,7),np.uint8)))*255
                if prev is not None:
                    pairs+=1
                    accepted+=r2.register_background(prev,gray,prevmask)["status"]=="BACKGROUND_REGISTRATION_ONLY"
                prev=gray;prevmask=mask
            n+=1
    finally:
        proc.stdout.close()
        rc=proc.wait()
    if rc:raise RuntimeError("decoder failed")
    return {"sha256":sha,"decoded_frames":n,"bright_neutral_proxy_frames":counts[0],"yellow_proxy_frames":counts[1],"both_proxy_frames":both,"sample_registration_pairs":pairs,"accepted_background_registration_pairs":accepted,"physical_source_identity":"UNVERIFIED","common_glass_plane":"UNVERIFIED","physical_motion_gain":None,"decoder_exit":rc}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("videos",nargs="+");p.add_argument("--out",required=True);a=p.parse_args()
    result={"schema":"JANUS.RETINA.CAPSULE.R2.PRIVATE_CENSUS","records":[scan(x) for x in a.videos],"scientific_verdict":"HOLD"}
    with open(a.out,"x") as f:json.dump(result,f,indent=2)

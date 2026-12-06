"""HYPER RETINA: bounded forward-model SR experiment. No new measured resolution."""
import numpy as np
from scipy.ndimage import gaussian_filter,zoom,maximum_filter
from numpy.lib.stride_tricks import sliding_window_view
from topa_capsule_spectral import upsample

def forward(a,sigma=.65):
    a=np.asarray(a,float)
    if a.ndim!=2 or min(a.shape)<8 or any(v%2 for v in a.shape) or not np.isfinite(a).all() or not 0<=sigma<=3:raise ValueError("forward domain")
    b=gaussian_filter(a,sigma,mode="reflect")
    return b.reshape(a.shape[0]//2,2,a.shape[1]//2,2).mean((1,3))

def inverse(low,sigma=.65,steps=12):
    if not 0<=steps<=40:raise ValueError("steps")
    a=upsample(low,2)
    for _ in range(steps):
        residual=low-forward(a,sigma)
        a+=.75*gaussian_filter(np.repeat(np.repeat(residual,2,0),2,1),sigma,mode="reflect")
    return a

def patches(low):
    a=np.asarray(low,float)
    if a.ndim!=2 or min(a.shape)<4 or not np.isfinite(a).all():raise ValueError("patches")
    med=float(np.median(a));scale=max(float(np.std(a)),1e-12)
    p=sliding_window_view(np.pad((a-med)/scale,2,mode="reflect"),(5,5)).reshape(-1,25)
    return p,med,scale

def train(pairs,seed=56,epochs=25):
    if not pairs or len(pairs)>12 or not 1<=epochs<=100:raise ValueError("budget")
    rng=np.random.default_rng(seed);xs=[];ys=[]
    for low,truth in pairs:
        x,med,scale=patches(low)
        if truth.shape!=tuple(2*v for v in low.shape):raise ValueError("shape")
        target=((truth-upsample(low,2))/scale).reshape(low.shape[0],2,low.shape[1],2).transpose(0,2,1,3).reshape(-1,4)
        idx=rng.choice(len(x),min(len(x),4096),replace=False);xs.append(x[idx]);ys.append(target[idx])
    x=np.concatenate(xs);y=np.concatenate(ys)
    w=rng.normal(0,.08,(25,24));b=np.zeros(24);v=rng.normal(0,.03,(24,4));c=np.zeros(4)
    for _ in range(epochs):
        order=rng.permutation(len(x))
        for j in range(0,len(x),256):
            xx=x[order[j:j+256]];yy=y[order[j:j+256]]
            h=np.tanh(xx@w+b);pred=h@v+c;d=np.clip(pred-yy,-4,4)/len(xx)
            dh=(d@v.T)*(1-h*h)
            v-=.015*(h.T@d);c-=.015*d.sum(0);w-=.015*(xx.T@dh);b-=.015*dh.sum(0)
    return {"w":w,"b":b,"v":v,"c":c}

def predict(low,model):
    x,med,scale=patches(low)
    r=(np.tanh(x@model["w"]+model["b"])@model["v"]+model["c"])*scale
    return upsample(low,2)+r.reshape(*low.shape,2,2).transpose(0,2,1,3).reshape(low.shape[0]*2,low.shape[1]*2)

def evaluate(truth,low,estimate,sigma=.65):
    a,b=np.asarray(truth,float),np.asarray(estimate,float)
    if a.shape!=b.shape or not np.isfinite(b).all():raise ValueError("estimate")
    norm=max(float(np.std(a)),1e-12)
    med=float(np.median(a));limit=med+5*max(float(1.4826*np.median(abs(a-med))),1e-12)
    peaks=(b==maximum_filter(b,size=5))&(b>limit)
    # Synthetic reference only: unsupported high local maxima beyond 2 native pixels.
    supported=maximum_filter(a,size=5)>limit
    return {"nrmse":float(np.sqrt(np.mean((a-b)**2))/norm),"forward_nrmse":float(np.sqrt(np.mean((forward(b,sigma)-low)**2))/max(float(np.std(low)),1e-12)),"high_peaks":int(peaks.sum()),"unsupported_high_peaks":int((peaks&~supported).sum()),"authority":"VISUALIZATION_CANDIDATE_ONLY","new_measured_resolution":False}
def benchmark(train_truths,test_truth,sigma=.65):
    pairs=[(forward(a,sigma),a) for a in train_truths];low=forward(test_truth,sigma)
    net=train(pairs)
    choices={"nearest":np.repeat(np.repeat(low,2,0),2,1),"bilinear":upsample(low,2),"bicubic":zoom(low,2,order=3,grid_mode=True,mode="reflect"),"psf_inverse":inverse(low,sigma),"mlp":predict(low,net)}
    return {k:evaluate(test_truth,low,v,sigma) for k,v in choices.items()}

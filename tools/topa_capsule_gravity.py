"""Thin-lens, small-angle geometric optics. Angles radians; distances metres."""
import math
import numpy as np
G=6.67430e-11
C=299792458.
MSUN=1.98847e30
ARCSEC=math.pi/648000

def positive(*args):
    if not all(math.isfinite(a) and a>0 for a in args):raise ValueError("positive finite inputs required")

def einstein_radius(mass_kg,dl_m,ds_m,dls_m):
    positive(mass_kg,dl_m,ds_m,dls_m)
    return math.sqrt(4*G*mass_kg/C**2*dls_m/(dl_m*ds_m))

def sis_radius(sigma_m_s,ds_m,dls_m):
    positive(sigma_m_s,ds_m,dls_m)
    if sigma_m_s>=C:raise ValueError("nonrelativistic dispersion required")
    return 4*math.pi*(sigma_m_s/C)**2*dls_m/ds_m

def point_images(beta_rad,theta_e_rad):
    positive(theta_e_rad)
    if not math.isfinite(beta_rad) or beta_rad<0:raise ValueError("nonnegative source offset")
    if beta_rad==0:return {"status":"IDEAL_RING","radius_rad":theta_e_rad,"point_magnification":None}
    u=beta_rad/theta_e_rad
    root=math.hypot(u,2)
    plus=(u+root)/2
    minus=-1/plus
    mu=(u*u+2)/(u*root)
    return {"status":"TWO_IMAGES","theta_rad":[plus*theta_e_rad,minus*theta_e_rad],
            "signed_magnification":[(1+mu)/2,(1-mu)/2]}

def map_source(theta,theta_e_rad,model="point"):
    positive(theta_e_rad)
    t=np.asarray(theta,dtype=float)
    if t.shape[-1]!=2 or not np.isfinite(t).all():raise ValueError("finite 2D angles")
    r=np.linalg.norm(t,axis=-1)
    with np.errstate(divide="ignore",invalid="ignore"):
        f=theta_e_rad**2/r**2 if model=="point" else theta_e_rad/r if model=="sis" else None
        if f is None:raise ValueError("unknown lens")
        return t*(1-f[...,None])

def jacobian_point(theta,theta_e_rad):
    positive(theta_e_rad)
    t=np.asarray(theta,dtype=float)
    if t.shape!=(2,) or not np.isfinite(t).all():raise ValueError("2D angle")
    r2=float(t@t)
    positive(r2)
    return np.eye(2)-theta_e_rad**2*(np.eye(2)/r2-2*np.outer(t,t)/r2**2)

def point_delay_seconds(beta_rad,theta_e_rad,dl_m,ds_m,dls_m,z_l=0.):
    positive(beta_rad,theta_e_rad,dl_m,ds_m,dls_m)
    if not math.isfinite(z_l) or z_l<0:raise ValueError("lens redshift")
    # Arrival time difference (negative-parity image arrives later).
    th=point_images(beta_rad,theta_e_rad)["theta_rad"]
    phi=[.5*(t-beta_rad)**2-theta_e_rad**2*math.log(abs(t)/theta_e_rad) for t in th]
    return (1+z_l)*dl_m*ds_m/(C*dls_m)*(phi[1]-phi[0])

def render(theta,theta_e_rad,source_center,source_sigma,model="point"):
    positive(source_sigma)
    b=map_source(theta,theta_e_rad,model)
    c=np.asarray(source_center,dtype=float)
    if c.shape!=(2,) or not np.isfinite(c).all():raise ValueError("source center")
    # Lensing conserves surface brightness, not integrated flux.
    return np.nan_to_num(np.exp(-np.sum((b-c)**2,axis=-1)/(2*source_sigma**2)),nan=0.)

def stellar_moments(stamp):
    """Empirical image moments only; caller must establish isolation, saturation and star identity."""
    a=np.asarray(stamp,dtype=float)
    if a.ndim!=2 or min(a.shape)<9 or not np.isfinite(a).all():raise ValueError("invalid stamp")
    edge=np.concatenate((a[0],a[-1],a[1:-1,0],a[1:-1,-1]))
    bg=float(np.median(edge));noise=float(1.4826*np.median(abs(edge-bg)))
    w=np.maximum(a-bg-3*noise,0)
    if w.sum()<=0 or a.max()-bg<=5*max(noise,1e-12):raise ValueError("insufficient contrast")
    if (w[0].sum()+w[-1].sum()+w[:,0].sum()+w[:,-1].sum())>0.02*w.sum():raise ValueError("edge contamination")
    y,x=np.indices(a.shape);cx=float((x*w).sum()/w.sum());cy=float((y*w).sum()/w.sum())
    d=np.stack([x-cx,y-cy],axis=-1)
    cov=np.einsum("ij,ijk,ijl->kl",w,d,d)/w.sum()
    ev=np.linalg.eigvalsh(cov)
    return {"centroid_px":[cx,cy],"covariance_px2":cov.tolist(),"moment_sigma_px":np.sqrt(np.maximum(ev,0)).tolist(),"status":"IMAGE_MOMENTS_ONLY"}

def evidence_gate(*,lens_mass_known=False,distances_known=False,psf_known=False,independent_images=False):
    missing=[k for k,v in locals().items() if not v]
    return {"status":"HOLD" if missing else "ELIGIBLE_FOR_LENS_MODEL_COMPARISON",
      "missing":missing,"lens_confirmed":False,"origin_authority":False,
      "domain":"thin lens geometric optics; no wave optics, strong-field ray tracing or plasma"}

def exam():
    rng=np.random.default_rng(843)
    err=[]
    for u in np.exp(rng.uniform(-3,3,96)):
        e=ARCSEC
        p=point_images(u*e,e)
        a=np.array([[t,0.] for t in p["theta_rad"]])
        b=map_source(a,e)
        err.append(float(np.max(abs(b[:,0]/e-u))))
    return {"synthetic":True,"cases":len(err),"max_lens_equation_residual_einstein_units":max(err),"scientific_verdict":"HOLD"}

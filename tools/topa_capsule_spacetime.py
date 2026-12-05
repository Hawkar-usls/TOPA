"""Schwarzschild vacuum null-ray scattering, r0 > photon sphere; asymptotic endpoints."""
import math
import numpy as np
from scipy.integrate import quad
from topa_capsule_gravity import G,C,positive

def deflection(r0_over_m):
    if not math.isfinite(r0_over_m) or not 3.0001<=r0_over_m<=1e6:raise ValueError("scattering domain 3.0001 <= r0/(GM/c^2) <= 1e6")
    q=2/r0_over_m
    def f(t):
        x=1-t*t
        return 2/math.sqrt(1+x-q*(1+x+x*x))
    integral,err=quad(f,0,1,epsabs=1e-12,epsrel=1e-12)
    return {"deflection_rad":2*integral-math.pi,"impact_over_m":r0_over_m/math.sqrt(1-q),"quadrature_error_rad":2*err}

def enclosed_mass(theta_rad,dl_m,ds_m,dls_m):
    positive(theta_rad,dl_m,ds_m,dls_m)
    return C*C/(4*G)*theta_rad**2*dl_m*ds_m/dls_m

def mass_sheet(theta,alpha,kappa,lam):
    positive(lam)
    t,a,k=map(lambda x:np.asarray(x,dtype=float),(theta,alpha,kappa))
    if t.shape!=a.shape or not np.isfinite(t).all() or not np.isfinite(a).all() or not np.isfinite(k).all():raise ValueError("invalid input")
    return {"alpha":lam*a+(1-lam)*t,"beta":lam*(t-a),"kappa":lam*k+1-lam,"delay_scale":lam,"magnification_scale":1/lam**2}

def chromatic(offset_rad,sigma_rad,psf_sigma_rad):
    a,b,c=map(lambda x:np.asarray(x,dtype=float),(offset_rad,sigma_rad,psf_sigma_rad))
    if a.ndim!=1 or a.shape!=b.shape or a.shape!=c.shape or len(a)<2 or not all(np.isfinite(v).all() for v in (a,b,c)) or np.any(b<=0) or np.any(c<0):raise ValueError("invalid uncertainty")
    w=1/(b*b+c*c);mean=float(np.sum(w*a)/w.sum())
    return {"weighted_offset_rad":mean,"chi2":float(np.sum(w*(a-mean)**2)),"dof":len(a)-1,"assumption":"independent Gaussian errors; PSF term supplied as centroid uncertainty, not PSF width","origin":"HOLD"}

def exam():
    rows=[]
    for r in (3.01,3.1,4,6,10,100,1000,10000):
        x=deflection(r);rows.append({"r0_over_m":r,**x,"weak_field_rad":4/x["impact_over_m"]})
    return {"synthetic":True,"rays":rows,"scientific_verdict":"HOLD"}

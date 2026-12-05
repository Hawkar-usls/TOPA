"""R4.1: equatorial Kerr scattering (G=M=c=1), multi-plane thin lenses, projected mass.
No generic Kerr imaging or unique dark matter identification."""
import math
import numpy as np
from scipy.integrate import quad
from topa_capsule_gravity import G,C,positive

def kerr_scatter(r0,a,sign=1):
    if not all(map(math.isfinite,(r0,a))) or not abs(a)<=.99 or sign not in (-1,1) or not 1<r0<=1e5:raise ValueError("domain")
    if r0<=1+math.sqrt(1-a*a):raise ValueError("inside horizon")
    delta=r0*r0-2*r0+a*a
    den=a+sign*math.sqrt(delta)
    if abs(den)<1e-12:raise ValueError("singular turning point")
    b=a+r0*r0/den
    B=2*(b-a)**2/r0**3
    if B>=2-1e-6:raise ValueError("not outer scattering turning point")
    def fun(t):
        x=1-t*t
        P=1-a*(b-a)*x*x/r0**2
        D=1-2*x/r0+(a*x/r0)**2
        return 2*((b-a)+a*P/D)/(r0*math.sqrt(1+x-B*x*x))
    phi,err=quad(fun,0,1,epsabs=1e-11,epsrel=1e-11)
    return {"impact_over_m":b,"signed_azimuth_rad":2*phi,"deflection_rad":abs(2*phi)-math.pi,"quadrature_error_rad":2*err}

def multi_plane(theta,planes,distances):
    """theta/centres radians; D_j and D_ij metres; physical deflections, not reduced."""
    t=np.asarray(theta,dtype=float)
    n=len(planes)
    if t.shape[-1]!=2 or not np.isfinite(t).all() or not 1<=n<=8 or len(distances)!=n+1:raise ValueError("geometry")
    angles=[];alphas=[]
    for j in range(n+1):
        dj=distances[j]["D"];positive(dj)
        d=distances[j]["from"]
        if len(d)!=j:raise ValueError("distance count")
        if any(not math.isfinite(v) or v<=0 for v in d):raise ValueError("distance")
        tj=t.copy()
        for i in range(j):tj-=d[i]/dj*alphas[i]
        angles.append(tj)
        if j==n:break
        p=planes[j];mass=p["mass_kg"]
        if not math.isfinite(mass) or mass<0:raise ValueError("mass")
        centre=np.asarray(p["centre_rad"],dtype=float)
        if centre.shape!=(2,) or not np.isfinite(centre).all():raise ValueError("centre")
        v=tj-centre;r2=np.sum(v*v,axis=-1)
        if mass==0:alphas.append(np.zeros_like(v));continue
        if np.any(r2<=0):raise ValueError("singular ray")
        alphas.append(4*G*mass/(C*C*dj)*v/r2[...,None])
    return {"source_rad":angles[-1],"plane_angles_rad":angles[:-1],"physical_deflections_rad":alphas}

def surface_mass(kappa,dl,ds,dls,baryonic=None):
    positive(dl,ds,dls)
    k=np.asarray(kappa,dtype=float)
    if not np.isfinite(k).all():raise ValueError("kappa")
    crit=C*C/(4*math.pi*G)*ds/(dl*dls)
    total=k*crit
    residual=None
    if baryonic is not None:
        b=np.asarray(baryonic,dtype=float)
        if b.shape!=k.shape or not np.isfinite(b).all() or (b<0).any():raise ValueError("baryons")
        residual=(total-b).tolist()
    return {"critical_kg_m2":crit,"projected_kg_m2":total.tolist(),"residual_kg_m2":residual,"dark_matter_identity":"HOLD","assumptions":"single plane; supplied convergence; mass-sheet and baryon uncertainty unresolved"}

def exam():
    return {"synthetic":True,"rays":[{"r0_over_m":r,"spin":a,"orientation":s,**kerr_scatter(r,a,s)} for r in (5,10,30,100) for a in (0,.5,.9) for s in (-1,1)],"scientific_verdict":"HOLD"}

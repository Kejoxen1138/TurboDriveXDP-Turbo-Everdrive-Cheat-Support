"""Tiny polygon renderer that outputs indexed pixel art (material ramps, hard shade bands, ink lines)."""
import numpy as np
from scipy.spatial import ConvexHull
def rx(a): a=np.radians(a);c,s=np.cos(a),np.sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): a=np.radians(a);c,s=np.cos(a),np.sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): a=np.radians(a);c,s=np.cos(a),np.sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
I=np.eye(3)
class Mesh:
    def __init__(s): s.t=[];s.n=0;s.M=I;s.o=np.zeros(3)
    def hull(s,pts,mat):
        pts=np.asarray(pts,float)@s.M.T+s.o
        h=ConvexHull(pts); s.n+=1
        for simp,eq in zip(h.simplices,h.equations): s.t.append((pts[simp],eq[:3],mat,s.n))
    def box(s,c,size,mat,top=(1,1),shift=(0,0),ch=1.2,R=I):
        w,h,d=[v/2 for v in size];P=[]
        for sy in(-1,1):
            kx,kz=(top if sy>0 else (1,1));dx,dz=(shift if sy>0 else(0,0))
            for sx in(-1,1):
                for sz in(-1,1):
                    X,Z=w*kx,d*kz;k=min(ch,X*.6,Z*.6,h*.6)
                    for e in((k,k,0),(k,0,k),(0,k,k)):
                        P.append((sx*(X-e[0])+dx,sy*(h-e[1]),sz*(Z-e[2])+dz))
        s.hull(np.array(P)@np.asarray(R).T+np.array(c,float),mat)
    def seg(s,p0,p1,a,b,mat,ch=1.2,up=(0,0,1)):
        """box from p0 to p1, a=(w,d) at p0, b=(w,d) at p1; d is measured along up"""
        p0,p1=np.array(p0,float),np.array(p1,float);y=p1-p0;L=np.linalg.norm(y);y/=L
        z=np.array(up,float);z-=y*(z@y);z/=np.linalg.norm(z);x=np.cross(y,z)
        R=np.stack([x,y,z],1);s.box((p0+p1)/2,(a[0],L,a[1]),mat,(b[0]/a[0],b[1]/a[1]),(0,0),ch,R)
    def cyl(s,p0,p1,r0,r1,mat,n=12):
        p0,p1=np.array(p0,float),np.array(p1,float);y=p1-p0;y/=np.linalg.norm(y)
        q=np.array([0,0,1.]) if abs(y[2])<.9 else np.array([1.,0,0]);x=np.cross(y,q);x/=np.linalg.norm(x);z=np.cross(x,y)
        a=np.arange(n)*2*np.pi/n+.2
        s.hull(np.concatenate([p+np.outer(np.cos(a)*r,x)+np.outer(np.sin(a)*r,z) for p,r in((p0,max(r0,.05)),(p1,max(r1,.05)))]),mat)
def render(m,W,H,cx,cy,ramps,scale=1,R=I,light=(-.45,.75,.55),rim=(.85,-.1,-.15),ss=4,ink=1,line=2.2,dith=0.):
    """ramps: material -> list of palette indices dark..light (emissive when 1 long). Returns uint8 index image, 0 = clear"""
    L=np.array(light)/np.linalg.norm(light);Rm=np.array(rim)/np.linalg.norm(rim);Hh=L+np.array([0,0,1.]);Hh/=np.linalg.norm(Hh)
    w,h=W*ss,H*ss;zb=np.full((h,w),-1e9);col=np.zeros((h,w),np.uint8);pid=np.zeros((h,w),int)
    for tri,n,mat,part in m.t:
        n=R@n
        if n[2]<=1e-4: continue
        p=tri@R.T*scale;X=(cx+p[:,0])*ss;Y=(cy-p[:,1])*ss;Z=p[:,2]
        x0,x1=max(int(X.min()),0),min(int(X.max())+2,w);y0,y1=max(int(Y.min()),0),min(int(Y.max())+2,h)
        if x0>=x1 or y0>=y1: continue
        gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
        d=(Y[1]-Y[2])*(X[0]-X[2])+(X[2]-X[1])*(Y[0]-Y[2])
        if abs(d)<1e-9: continue
        a=((Y[1]-Y[2])*(gx-X[2])+(X[2]-X[1])*(gy-Y[2]))/d;b=((Y[2]-Y[0])*(gx-X[2])+(X[0]-X[2])*(gy-Y[2]))/d;c=1-a-b
        z=a*Z[0]+b*Z[1]+c*Z[2];ok=(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6)&(z>zb[y0:y1,x0:x1])
        r=ramps[mat]
        if len(r)==1: ci=np.full(z.shape,r[0])
        else:
            v=.16+.72*max(n@L,0)+.45*max(n@Hh,0)**24+.55*max(n@Rm,0)**1.5
            g=v+(gy/ss-y0/ss)/max((y1-y0)/ss,1)*-.10
            ci=np.array(r)[np.clip((g*len(r)).astype(int),0,len(r)-1)]
        zb[y0:y1,x0:x1][ok]=z[ok];col[y0:y1,x0:x1][ok]=ci[ok];pid[y0:y1,x0:x1][ok]=part
    B=col.reshape(H,ss,W,ss).transpose(0,2,1,3).reshape(H,W,-1)
    cnt=np.stack([(B==i).sum(-1) for i in range(16)],-1)
    solid=cnt[...,1:].sum(-1)>=ss*ss*.45
    out=np.where(solid,cnt[...,1:].argmax(-1)+1,0).astype(np.uint8)
    if ink:
        c=ss//2;z=zb[c::ss,c::ss];p=pid[c::ss,c::ss];o=out.copy()
        for dy,dx in((0,1),(1,0),(0,-1),(-1,0)):
            z2=np.roll(z,(dy,dx),(0,1));p2=np.roll(p,(dy,dx),(0,1));o2=np.roll(out,(dy,dx),(0,1))
            o[(out>0)&(o2>0)&(p!=p2)&(z2-z>line)]=ink
        out=o
    return out

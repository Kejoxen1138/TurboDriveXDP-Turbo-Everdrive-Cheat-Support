from mesh import *
from PIL import Image,ImageDraw
# hero fighter: same 15 colours as the robot
from robot import PAL as RPAL,RAMP
def fighter():
    m=Mesh();b=m.box   # nose +x
    m.seg((-14,0,0),(14,0,0),(9,9),(8,7),'iv',2,(0,1,0));m.seg((13,0,0),(38,-1.5,0),(8,7),(1.5,1.5),'iv',1.5,(0,1,0));m.seg((20,-3,0),(34,-3,0),(6,2),(2,1.5),'red',.5,(0,1,0))
    m.seg((2,4.5,0),(16,3.5,0),(5,5),(3,1.5),'eye',1,(0,1,0));m.seg((-14,4.6,0),(3,4.8,0),(4,4),(5,5),'red',1,(0,1,0))
    for s in(-1,1):
        m.seg((-10,-1,s*8),(9,-1,s*8),(7,7),(6,6),'st',1.5,(0,1,0));m.cyl((-10,-1,s*8),(-15,-1,s*8),3.6,2.8,'dk')
        m.hull([(6,y,s*9) for y in(-1.8,0)]+[(-10,y,s*9) for y in(-1.8,0)]+[(-20,y,s*30) for y in(-1.4,-.4)]+[(-14,y,s*31) for y in(-1.4,-.4)],'iv')
        m.hull([(-10,y,s*9.5) for y in(-2,.4)]+[(-15,y,s*9.5) for y in(-2,.4)]+[(-20.5,y,s*30.5) for y in(-1.8,.2)]+[(-23,y,s*30.5) for y in(-1.8,.2)],'red')
        m.cyl((-20,-1,s*31),(0,-1,s*31),1.7,1.2,'st',8);m.cyl((9,-2,s*8),(17,-2,s*8),1.3,1.1,'dk',8)
        m.hull([(-6,3,s*5),(-15,3,s*5),(-6,3,s*6.4),(-15,3,s*6.4),(-15,14,s*10),(-19,14,s*10),(-15,14,s*11),(-19,14,s*11)],'red')
    return m
FR=6
def fighters(): 
    m=fighter();return [render(m,64,48,30,24,RAMP,R=rx(20)@ry(-14)@rx(360*i/FR),scale=.8,line=1.8) for i in range(FR)]
# enemies: green/violet biomech
EPAL=[(0,0,0),(0,0,1),(1,0,2),(2,1,4),(4,2,5),(6,4,7),(0,1,1),(0,3,2),(1,5,2),(4,7,3),(2,2,2),(4,4,4),(7,0,1),(7,3,2),(7,7,4),(7,7,7)]
ER=dict(vi=[2,3,4,4,5],gr=[1,6,7,8,9],st=[1,10,10,11],red=[12],hot=[13],yel=[14],eye=[2,12,13,14])
def drone():
    m=Mesh()   # nose -x
    m.cyl((-9,0,0),(8,0,0),7,8,'vi',10);m.cyl((-14,0,0),(-9,0,0),3,6,'gr',10);m.cyl((-15.5,0,0),(-13,0,0),1.5,2.4,'red',8)
    for a in(0,120,240):
        R=rx(a);f=lambda *p:R@np.array(p,float)
        m.hull([f(x,y,z) for x,y in((4,6),(-4,7),(-12,17),(-15,17),(6,13)) for z in(-1.6,1.6)],'gr');m.cyl(f(-15,16,0),f(-3,14,0),1.4,1.8,'st',8)
    m.cyl((8,0,0),(12,0,0),5,3.6,'st',10)
    return m
def drones(): m=drone();return [render(m,32,32,17,16,ER,R=ry(24)@rx(a),scale=.92,line=2) for a in range(0,120,20)]
def warship():
    m=Mesh();b=m.box   # bow -x, 176 long
    m.seg((78,0,0),(-10,0,0),(34,30),(34,30),'vi',5,(0,1,0));m.seg((-8,-1,0),(-84,-7,0),(32,27),(6,6),'vi',3,(0,1,0))
    m.seg((-6,-10,2),(-70,-12,2),(28,10),(8,4),'gr',2,(0,1,0));m.seg((70,-15,0),(0,-13,0),(26,8),(30,10),'gr',2,(0,1,0))
    b((40,21,0),(50,16,22),'gr',(.75,.7),(4,0),3);b((44,34,0),(24,14,14),'vi',(.7,.7),(4,0),2);b((34,35,5),(6,3,8),'yel',ch=.4);b((52,46,0),(3,16,3),'st');b((58,42,0),(16,2,2),'st')
    for x in(-34,-14,8,28,48): b((x,2,17-(max(0,-x)*.12)),(7,5,4),'dk' if 0 else 'st');b((x,2,19.4-(max(0,-x)*.12)),(4,2.4,1.4),'yel',ch=.3)
    for x,y in((-22,15),(6,17)):
        m.cyl((x,y-4,4),(x,y+3,4),9,7,'st');b((x-1,y+5,4),(15,7,13),'gr',(.8,.8))
        for z in(1,8): m.cyl((x-6,y+5,z),(x-28,y+8,z),1.7,1.7,'st',8)
    m.cyl((-60,-14,6),(-92,-16,6),4,4,'st');m.cyl((-90,-16,6),(-97,-16.4,6),5.6,5,'vi');m.cyl((-96.8,-16.4,6),(-98,-16.4,6),4,3.4,'red')
    for y,z in((8,9),(-7,9),(0,-8)): m.cyl((78,y,z),(90,y,z),7,8,'st');m.cyl((89,y,z),(91,y,z),6,6,'hot')
    m.hull([(76,14,0),(50,14,0),(88,40,-6),(74,40,-6),(76,14,3),(50,14,3),(88,40,-4),(74,40,-4)],'vi');m.hull([(76,-14,0),(40,-14,0),(90,-34,8),(76,-34,8),(76,-14,3),(40,-14,3),(90,-34,10),(76,-34,10)],'vi')
    for k in range(5): b((-20-k*11,7-k*1.6,14-k*1.6),(6,1.6,2),'red',ch=.3)
    return m
def ship(): return render(warship(),160,96,84,50,ER,R=rx(10)@ry(24),scale=.86,line=2.4)
# explosions: 1 dark smoke .. 9 white
XPAL=[(0,0,0),(1,0,1),(2,1,1),(3,1,0),(5,1,0),(7,2,0),(7,4,0),(7,6,1),(7,7,4),(7,7,7)]+[(0,0,0)]*6
def boom(S,n,seed):
    r=np.random.default_rng(seed);K=16;ang=r.uniform(0,6.28,K);dist=np.sqrt(r.uniform(0,1,K))*S*.30;rad=r.uniform(.11,.21,K)*S;dl=r.uniform(0,.22,K)
    N=r.random((64,64));yy,xx=np.mgrid[0:S,0:S]+.5-S/2;out=[]
    for f in range(n):
        t=(f+.6)/n;H=np.zeros((S,S));Z=np.full((S,S),-1.)
        if t<.2: H=np.where(np.hypot(xx,yy)<S*(.16+t*1.4),9.,0)
        for k in range(K):
            u=(t-dl[k])/(1-dl[k])
            if u<=0: continue
            g=1-(1-u)**3;x=np.cos(ang[k])*dist[k]*(.35+.95*g);y=np.sin(ang[k])*dist[k]*(.35+.95*g)-u*S*.05
            R=rad[k]*(.5+.8*g)*(1 if u<.55 else 1-(u-.55)*1.35)
            d2=(xx-x)**2+(yy-y)**2;z=np.sqrt(np.clip(R*R-d2,0,None))/max(R,.1);on=(d2<R*R)&(z+k*.02>Z)
            lit=((-(xx-x)*.45-(yy-y)*.6)/max(R,.1)+z)*.5
            H=np.where(on,np.clip(10.6-u*8.8+lit*3.4,1,9),H);Z=np.where(on,z+k*.02,Z)
        out.append(H.astype(np.uint8))
    return out
def ring(S,n):
    yy,xx=np.mgrid[0:S,0:S]+.5-S/2;d=np.hypot(xx,yy);o=[]
    return o
# ---- logo lettering: polygons on a 12 x 12 grid, y down
G={'T':[[(0,0),(12,0),(12,3.4),(7.9,3.4),(7.9,12),(4.1,12),(4.1,3.4),(0,3.4)]],
'U':[[(0,0),(3.8,0),(3.8,7.6),(4.9,8.6),(7.1,8.6),(8.2,7.6),(8.2,0),(12,0),(12,9),(9,12),(3,12),(0,9)]],
'R':[[(0,0),(9.4,0),(12,2.4),(12,6),(10.2,7.7),(12,12),(7.8,12),(6,8.2),(3.8,8.2),(3.8,12),(0,12)],[(3.8,3),(7.6,3),(8.3,3.6),(8.3,4.8),(7.6,5.4),(3.8,5.4)]],
'B':[[(0,0),(9.4,0),(11.6,2),(11.6,4.6),(10.4,5.8),(12,7.2),(12,9.8),(9.8,12),(0,12)],[(3.8,2.8),(7.4,2.8),(7.9,3.3),(7.9,4.1),(7.4,4.6),(3.8,4.6)],[(3.8,7.2),(7.6,7.2),(8.2,7.7),(8.2,8.6),(7.6,9.1),(3.8,9.1)]],
'O':[[(3,0),(9,0),(12,3),(12,9),(9,12),(3,12),(0,9),(0,3)],[(4.8,3.4),(7.2,3.4),(8.2,4.4),(8.2,7.6),(7.2,8.6),(4.8,8.6),(3.8,7.6),(3.8,4.4)]],
'E':[[(0,0),(12,0),(11,3.2),(3.8,3.2),(3.8,4.6),(10,4.6),(9.1,7.4),(3.8,7.4),(3.8,8.8),(12,8.8),(11,12),(0,12)]],
'V':[[(0,0),(4,0),(6.1,7),(8.2,0),(12,0),(8,12),(4,12)]],
'D':[[(0,0),(8.6,0),(12,3.2),(12,8.8),(8.6,12),(0,12)],[(3.8,3.4),(7,3.4),(8.2,4.6),(8.2,7.4),(7,8.6),(3.8,8.6)]],
'I':[[(0,0),(3.9,0),(3.9,12),(0,12)]],
'X':[[(0,0),(4.5,0),(6,3),(7.5,0),(12,0),(8.4,6),(12,12),(7.5,12),(6,9),(4.5,12),(0,12),(3.6,6)]],
'P':[[(0,0),(9.4,0),(12,2.4),(12,6),(9.4,8.4),(3.8,8.4),(3.8,12),(0,12)],[(3.8,3),(7.6,3),(8.3,3.6),(8.3,4.9),(7.6,5.5),(3.8,5.5)]]}
def word(txt,w,h,gap,shear,wsp=.45):
    """mask of an italic word, fits w x h"""
    n=sum((4/12 if c=='I' else wsp if c==' ' else 1) for c in txt);lw=(w-shear-gap*(len(txt)-1))/n;s=6
    im=Image.new('L',(w*s,h*s));d=ImageDraw.Draw(im);x=0
    for c in txt:
        if c!=' ':
            for k,p in enumerate(G[c]): d.polygon([((x+px*lw/12+(1-py/12)*shear)*s,py*h/12*s) for px,py in p],fill=0 if k else 255)
        x+=lw*(4/12 if c=='I' else wsp if c==' ' else 1)+gap
    return np.array(im.resize((w,h),Image.BOX))>120
if __name__=='__main__':
    from robot import draw
    def show(a,pal,bg=(10,10,50)):
        P=np.array(pal)*255//7;im=np.zeros(a.shape+(3,),np.uint8);im[:]=bg;im[a>0]=P[a[a>0]];return Image.fromarray(im)
    S=Image.new('RGB',(480,420),(10,10,50));S.paste(show(draw(),RPAL),(0,0))
    for i,f in enumerate(fighters()): S.paste(show(f,RPAL),(160+i%4*80,i//4*48))
    for i,f in enumerate(drones()): S.paste(show(f,EPAL),(160+i*36,146))
    S.paste(show(ship(),EPAL),(0,180))
    for i,f in enumerate(boom(32,8,3)): S.paste(show(f,XPAL),(170+i*34,184))
    for i,f in enumerate(boom(64,8,5)): S.paste(show(f,XPAL),(170+i%4*66,220+i//4*66))
    a=word('TURBO EVERDRIVE',244,30,1,6);S.paste((230,230,255),(4,360),Image.fromarray(a));a=word('XDP',110,34,3,8);S.paste((255,160,30),(4,284),Image.fromarray(a))
    S.resize((1440,1260),0).save('sheet.png')

"""Mock-up of the TED-XDP splash, composed the way the PC Engine draws it:
one 512x256 background with a scroll value per line, 16+16 palettes of 15 colours out of 512,
64 sprites and 16 sprite cells per line (extra cells really drop out here too)."""
import numpy as np,sys,subprocess,os
from PIL import Image
import things as T,robot as RB
SHOT=np.array(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'lettering.png')).convert('RGB')).astype(int)
LINE={'XDP by Matt Pearson':144,'github.com/Kejoxen1138':160,'Press any button':176,'Turbo EverDrive OS4 - Krikzz':192,'Original mod - Retrogamer POA':200,'by Antonio & The Nobre':208}   # the menu's own lettering, from the v28 screen
W,H=256,224;END=1800
rng=np.random.default_rng(4)
BAY=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16.
def dith(v,n):
    """scalar 0..1 -> 0..n-1 with an ordered dither"""
    h,w=v.shape;b=np.tile(BAY,(h//4+1,w//4+1))[:h,:w];return np.clip(np.floor(v*(n-1)+b),0,n-1).astype(int)
def noise(w,h,cells,seed,wrap=True):
    r=np.random.default_rng(seed);o=np.zeros((h,w));a=1.
    for k in range(4):
        n=cells*2**k;g=r.random((n+2,n*2+1));g[:,-1]=g[:,0]
        y=np.linspace(0,n,h,endpoint=False);x=np.linspace(0,n*2,w,endpoint=False);yi=y.astype(int);xi=x.astype(int);fy=(y-yi)[:,None];fx=(x-xi)[None];fy=fy*fy*(3-2*fy);fx=fx*fx*(3-2*fx)
        o+=a*((g[yi][:,xi]*(1-fx)+g[yi][:,xi+1]*fx)*(1-fy)+(g[yi+1][:,xi]*(1-fx)+g[yi+1][:,xi+1]*fx)*fy);a*=.5
    return (o-o.min())/(o.max()-o.min())
# ---- palettes (0-7 per channel)
P=np.zeros((32,16,3))
def pal(n,c): P[n,:len(c)]=c
SP=[(0,0,0),(0,0,1),(1,0,2),(2,0,4),(4,1,5)]                      # space and nebula, shared by the logo palettes
CH=[(0,0,1),(7,7,7),(4,6,7),(2,4,7),(1,2,5),(1,0,1),(5,2,0),(7,4,0),(7,6,1),(7,7,5)]
FI=[(1,0,0),(7,7,7),(7,7,3),(7,6,0),(7,4,0),(7,2,0),(5,0,0),(3,0,1),(7,7,5),(6,1,0)]
pal(0,SP+[(7,7,7),(3,3,5),(2,4,6),(5,2,5)])
pal(1,SP+CH);pal(2,SP+FI)
pal(3,[(0,0,0),(0,0,1),(0,1,2),(0,1,3),(0,2,4),(0,3,5),(1,4,6),(2,5,7),(4,6,7),(6,7,7),(7,7,7),(7,5,1),(5,3,1),(0,0,1),(3,6,7)])   # planet, city lights, text shadow, text
pal(4,T.EPAL);pal(5,[(0,0,0),(0,0,2),(0,1,4),(0,3,6),(1,5,7),(4,7,7),(7,7,7),(7,7,7)])
pal(16,RB.PAL);pal(17,T.EPAL);pal(18,T.XPAL);pal(19,[(0,0,0),(0,1,4),(0,3,7),(1,6,7),(5,7,7),(7,7,7),(7,2,0),(7,5,1),(7,7,4),(7,0,1),(7,3,4)])
P[20]=P[16]+(7-P[16])*.62;P[20,0]=0                               # ship or robot lit up by a hit
P0=P.copy()
# ---- background pages
def stars(a,y0,y1,n,seed):
    r=np.random.default_rng(seed)
    for _ in range(n): a[r.integers(y0,y1)//8*8+[2,5][r.integers(0,2)],r.integers(0,64)*8+[1,6][r.integers(0,2)]]=r.choice([5,6,6,7,8])
base=np.zeros((H,512),int)
yy,xx=np.mgrid[0:H,0:512]
n=np.tile(noise(256,H,4,14),2);n2=np.tile(noise(256,H,5,29),2);v=np.clip((n-.42)*2.6*(.3+.9*n2),0,1)*np.clip((84-yy)/44,0,1)
base[:]=dith(np.clip(v,0,1),5);base[88:]=0
stars(base,0,88,40,1);base[:88,256:]=base[:88,:256];stars(base,88,200,120,2)
# planet (page independent)
cx,cy,R=172,590,432
d=R-np.hypot(xx%256-cx,yy-cy);px=xx%256
sun=np.exp(-((px-214)/46.)**2)
lon=(px-cx)/np.maximum(np.sqrt(np.clip(d,1,None))*9,1);cl=noise(256,H,5,8);cl=np.concatenate([cl,cl],1);cl=cl[np.clip((np.sqrt(np.clip(d,0,None))*14).astype(int)%H,0,H-1),(px+((px-cx)*.2).astype(int))%256]
s=np.where(d>0,.30*np.exp(-d/26)+.62*np.exp(-d/5.)+sun*(.75*np.exp(-d/9.))+ (cl>.52)*(.18+.35*sun)*np.exp(-d/22),(.42+.5*sun)*np.exp(d/(2.2+3.5*sun)))
s=np.where((d>0),np.maximum(s,.10),s)
pi=dith(np.clip(s,0,1),11);top=(d>-14)
planet=np.where((pi>0)|(d>0),48+np.maximum(pi,1),0)
r=np.random.default_rng(5)
for _ in range(130):
    x=int(r.normal(70,42))%256;y=int(r.integers(176,198))
    if d[y,x]>9 and n[y,x+40]>.45: planet[y,x]=48+r.choice([11,12]);planet[y,x+256]=planet[y,x]
ty=(planet.reshape(H//8,8,64,8)>0).any((1,3)).repeat(8,0).repeat(8,1)
def put(bg): return np.where(ty,planet,bg)
bgA=put(base)
def logo():
    b=base.copy()
    def w(txt,W_,H_,gap,sh,x0,y0,p,grad,wsp=.45):
        m=np.zeros((H,256),bool);a=T.word(txt,W_,H_,gap,sh,wsp);m[y0:y0+H_,x0:x0+W_]=a
        out=m.copy()
        for dy,dx in((0,1),(0,-1),(1,0),(-1,0),(1,1),(2,1),(2,2),(1,2)): out|=np.roll(m,(dy,dx),(0,1))
        up=m&~np.roll(m,(1,1),(0,1));lo=m&~np.roll(m,(-1,-1),(0,1))
        t=np.array(grad)[np.clip((yy[:,:256]-y0)*len(grad)//H_,0,len(grad)-1)]
        g=np.where(up,6,np.where(lo,p[1],t));reg=b[:,256:]
        # whole tiles take the logo palette, their space colours are the same ones
        tl=out.reshape(H//8,8,32,8).any((1,3)).repeat(8,0).repeat(8,1)
        q=np.where(reg>=5,0,reg);reg[:]=np.where(m,p[0]*16+g,np.where(out,p[0]*16+5,np.where(tl,p[0]*16+q,reg)))
    w('TURBO EVERDRIVE',250,30,2,5,3,10,(1,9),[9,8,8,7,7,6,6,10,11,12,12,13,13,14])
    w('XDP',122,38,4,8,130,45,(2,11),[7,7,8,8,9,9,9,14,14,10,10,11,11])
    return put(b)
bgL=logo()
SHIP=T.ship();SHX=288;boss=np.zeros((96,512),int);boss[:,SHX:SHX+160]=np.where(SHIP>0,64+SHIP,0)     # SHX: its place on the 512-wide page
BY=66//8*8
def text(bg,s,y,c):
    m=SHOT[LINE[s]:LINE[s]+8];m=np.abs(m-m[0,0]).sum(-1)>60;m=np.concatenate([m,m],1)
    sh=np.zeros((9,512),bool);sh[1:,1:]=m[:,:-1];bg[y:y+9][sh]=48+13;bg[y:y+8][m]=48+c
# ---- sprites
ROB=RB.draw();FI_=T.fighters();TRANS=[RB.draw(t) for t in RB.STAGES];DR=T.drones();B32=T.boom(32,8,3);B48=T.boom(48,8,5);B32b=[a[:,::-1] for a in B32]
xs=np.nonzero(ROB)[1].max();MY=int(np.nonzero(ROB[:,xs-2])[0].mean());MX=int(xs)
def spr(rows): return np.array([[0 if c=='.' else int(c,16) for c in r.ljust(max(map(len,rows)),'.')] for r in rows],np.uint8)
def bolt(w,h,cs):
    a=np.zeros((h,w),np.uint8);y,x=np.mgrid[0:h,0:w];e=np.abs(y-(h-1)/2)/(h/2);u=x/(w-1);k=np.clip(1.15-e-np.clip(.5-u,0,1)*1.1-np.clip(u-.9,0,1)*5,0,1)
    n=len(cs);i=np.clip((k*(n+1)).astype(int),0,n);a[i>0]=np.array([0]+cs)[i][i>0];return a
LAS=bolt(32,5,[2,3,4,5]);GUN=bolt(48,10,[1,2,3,4,5]);RED=bolt(16,5,[9,6,7,8])[:,::-1]
def orb(rad,seed=0):
    y,x=np.mgrid[0:32,0:32]-15.5;d=np.hypot(x,y);k=np.where(d<rad,5-np.floor(d/max(rad,.1)*4.6),0)
    f=(np.abs(x*y)<rad*.5)&(d<rad*1.7);return np.maximum(k,np.where(f,3,0)).clip(0,5).astype(np.uint8)
def flame(L,w,hot):
    a=np.zeros((32,16),np.uint8)
    for y in range(min(L,32)):
        hw=w*(1-y/L)**.7
        for x in range(16):
            e=abs(x-7.5)
            if e<hw: a[y,x]=(5 if e<hw*.4 and y<L*.5 else 4 if e<hw*.6 and y<L*.7 else 3 if y<L*.8 else 2) if not hot else (8 if e<hw*.5 and y<L*.6 else 7 if y<L*.7 else 6)
    return a
ORB=[orb(q) for q in(2,4,6,8,10,12,13,14)]
def star(k):
    """impact burst, left and right halves mirrored so that they share their tiles"""
    y,x=np.mgrid[0:32,0:32]-15.5;d=np.hypot(x,y);a=np.arctan2(np.abs(x),y);R=(8,14,15.5)[k];o=np.zeros((32,32),np.uint8)
    ray=np.abs(np.cos(a*4+.35))**3;ray2=np.where((a*4/np.pi).astype(int)%2,1,.72);e=d/(R*(.42+.58*ray*ray2))
    for lim,c in((1,6),(.82,7),(.62,8),(.44,5)): o[e<lim]=c
    if k==2: o[d<7+1.5*np.cos(a*6)]=0
    return o
STAR=[star(k) for k in range(3)];EDGE=np.array([np.nonzero(q)[0].max() if q.any() else 0 for q in ROB])   # EDGE: the robot's front, per line
DOT=spr(['.3.','353','.3.'])
def band(f): return 2*(f-223) if f<235 else 24+114*ease((f-235)/95)     # scroll of the warship's lines
def hull(s):
    """the warship's front on a shot's line"""
    y=int(s[1])+2-BY;q=np.nonzero(SHIP[y])[0] if 0<=y<96 else [];return q[0] if len(q) else 999
class Frame:
    def __init__(s): s.sp=[];s.c=np.zeros(H,int);s.res=np.zeros(H,int)      # res: room kept for the ship and the robot
    def count(s,img,x,y):
        c=np.zeros(H,int)
        for a in range(0,img.shape[0],32):
            for b in range(0,img.shape[1],16):
                k=img[a:a+32,b:b+16]
                if k.any() and -16<x+b<W: c[max(int(round(y))+a,0):max(int(round(y))+a+(16 if k.shape[0]<=16 else 32),0)]+=1
        return c
    def fits(s,img,x,y,p,lim=16):
        c=s.count(img,int(round(x)),y)
        if (s.c+s.res+c)[c>0].max(initial=0)<=lim: s.add(img,x,y,p);return True
    def add(s,img,x,y,p,flip=False):
        s.c+=s.count(img,int(round(x)),y); s.sp.append((img[:,::-1] if flip else img,int(round(x)),int(round(y)),p))
ease=lambda t:1-(1-np.clip(t,0,1))**3
def back(t): t=np.clip(t,0,1)-1;return 1+2.4*t**3+1.4*t**2
ev=[]     # sounds: (frame, name)
class Boom:
    def __init__(s,f,x,y,k,vx=0): s.f,s.x,s.y,s.k,s.vx=f,x,y,k,vx
def run(frames,still=None):
    booms=[];shots=[];drones=[];red=[];hits=[];kick=[-99,-99]
    T_BOSS,T_TR,T_CH,T_BM,T_FL=235,302,396,456,528;T_ROB=T_TR+6*len(TRANS)
    page=None
    # drones: spawn frame, start y, amplitude, phase, speed
    waves=[(54+i*13,64+i*17,14,i*.9,2.1) for i in range(6)]
    waves+=[(T_FL+100+i*34,101,[7,4,9,5][i%4],i*1.3,2.5+.35*(i%3)) for i in range(26)]
    speed=np.array([1,3,2,4,1,2,5,1,3,2,1,4,2,3,1,2,1,2,4,1,2,3,1,2,1,3,2,1])*.5
    rx_,ry_=0,0;aim=64;last=-99
    RX,RY=2,36;MXs,MYs=RX+MX,RY+MY
    beamrow=MYs//8*8-8
    for f in range(END):
        fr=Frame();P=P0.copy();sh=0;bg=bgA;scr=np.zeros(H)
        off=f*speed*(1 if f>T_BOSS else 1)+np.where(f<T_BOSS,f*2.0*speed,T_BOSS*2.0*speed)
        for b in range(11,28): scr[b*8:b*8+8]=np.where(ty[b*8:b*8+8].any(),0,off[b])
        scr[ty.any(1)]=0
        # drones and shots
        for w in waves:
            if w[0]==f: drones.append([264.,w])
        for D in drones: D[0]-=D[1][4]
        dpos=[(D,D[0],D[1][1]+D[1][2]*np.sin((f-D[1][0])*.05+D[1][3])) for D in drones if D[0]>-32]
        drones=[a[0] for a in dpos]
        # the ship: flies in, takes three hits and unfolds into the robot
        fx=fy=None;fa=0;tr=None
        if 62<=f<T_ROB:
            t=(f-62)/56;fx=-140+ease(t)*144
            goal=min([(x,y) for D,x,y in dpos if x>fx+100],default=(0,80))[1]+16-T.SY if f<T_BOSS else 54+7*np.sin(f*.05)
            aim=aim+np.clip((goal-aim)*.12,-2.4,2.4);fy=aim;fa=((f-70)//5)%8 if 70<=f<110 else 0
            if f-kick[0]<8: fx-=[2,5,6,5,4,3,2,1][f-kick[0]]
            if 108<f<T_TR-6 and f%7==0: shots.append([fx+(104 if f%2 else 90),fy+(41 if f%2 else 53),8,LAS,'l']);ev.append((f,'laser'))
        if T_TR<=f<T_ROB:
            tr=(f-T_TR)//6;u=ease((f-T_TR)/(T_ROB-T_TR));rx_=(fx+T.SX-72)*(1-u)+RX*u;ry_=(fy+T.SY-84)*(1-u)+RY*u
            if (f-T_TR)%6==0: ev.append((f,'fold'))
        robot=f>=T_ROB
        if robot:
            rx_=RX;ry_=RY+[0,2,4,5,5,4,3,2,1][min(f-T_ROB,8)]*(f<T_ROB+9)
            if f>T_ROB+40: ry_=RY+(1.6*np.sin((f-T_ROB-40)*.06) if f<T_CH or f>T_FL+20 else 0)
            if T_BM<=f<T_FL: rx_=RX-4+(f%2)
            fire=f>T_FL+100 and f-last>20 and any(150<x<228 and y<125 for D,x,y in dpos)
            if fire: last=f
            if fire: shots.append([rx_+MX-6,ry_+MY-5,9,GUN,'g'])
            k=f-kick[1]
            if k<7 and f<T_BM: rx_-=[1,3,3,2,2,1,1][k]
            k=f-last
            if f>T_FL+100 and k<8: rx_=RX-[3,4,3,3,2,2,1,1][k]
        if f==T_ROB: ev.append((f,'land'))
        # hits
        for s in shots: s[0]+=s[2]
        for s in list(shots):
            if s[0]>262: shots.remove(s);continue
            for D,x,y in dpos:
                if D in drones and s[0]+s[3].shape[1]>x+8 and s[0]<x+24 and abs(s[1]+3-(y+16))<17:
                    drones.remove(D);booms.append(Boom(f,x-8,y-8,B48,-.6) if f>T_FL and f%3==0 else Boom(f,x,y,B32 if len(booms)%2 else B32b,-.6));ev.append((f,'boom'))
                    if s in shots: shots.remove(s)
            if T_BOSS+40<f<T_BM and s in shots and hull(s)<200 and s[0]+s[3].shape[1]>SHX-band(f)+hull(s)+4:
                shots.remove(s);booms.append(Boom(f-1,s[0]+s[3].shape[1]-18,s[1]-14,B32,0));ev.append((f,'hit'))
        # The warship's lines leave the starfield one row per frame. Each new row shows the same stars at its
        # new scroll value, so nothing jumps, and the ship itself is still beyond the right edge.
        if T_BOSS-12<=f<T_BOSS:
            if page is None: page=bgA.copy()
            for b in range(BY//8,BY//8+12):
                y=slice(b*8,b*8+8);k=max(b-BY//8-2,0)
                if ty[y].any() or f<T_BOSS-12+k: continue
                if f==T_BOSS-12+k:
                    q=np.roll(bgA[y],band(f)-int(np.floor(scr[b*8])),1);d=boss[b*8-BY:b*8-BY+8]
                    page[y]=np.where((d>0).reshape(8,64,8).any((0,2)).repeat(8)[None],d,q)
                scr[y]=band(f)
            bg=page.copy()
        # boss on the background, scrolled in
        if T_BOSS<=f<T_FL:
            bg=page.copy();sx=band(f);row=~ty.any(1);row[:BY]=0;row[BY+96:]=0;scr[row]=sx;bx=SHX-sx
            if f in(250,260,270): red.append([bx+30,BY+26,-5,'s',T.SY+{250:0,260:7,270:-3}[f]]);ev.append((f,'elaser'))
            if f in(362,376,390,404,418,432): red.append([bx+30,BY+26,-5,'r',{362:62,376:112,390:48,404:122,418:58,432:104}[f]]);ev.append((f,'elaser'))
            if f>T_BM+6:
                if f%5==0: booms.append(Boom(f,bx+rng.integers(0,130),BY+rng.integers(6,66),B32 if f%10 else B32b));
                if f%10==0: ev.append((f,'boom'))
                scr[row]+=rng.integers(-2,3)
            if T_BM<=f:
                on=min((f-T_BM)*26,256);x0=MXs-2;q=int(scr[beamrow+8])
                e=np.abs(np.arange(24)-11.5)/12;wv=.12*np.sin(2*np.pi*(np.arange(64)[None]/32+(f//2%4)/4)+np.arange(24)[:,None]*.2)
                bi=np.clip((np.clip((1-e[:,None])*1.25+wv,0,1)*6.2).astype(int),1,6);full=bg[beamrow:beamrow+24]
                for X in range((x0+q+7)//8*8,(min(x0+on,W+8)+q)//8*8,8): full[:,np.arange(X,X+8)%512]=80+bi[:,np.arange(X,X+8)%64]
                P[5,1:7]=np.roll(P0[5,1:7],0,0)*(1 if f%4<2 else .86)+(0 if f%4<2 else .8)
        for D,x,y in dpos:                         # every second drone fires once at the robot
            if D in drones and f>T_FL+100 and x<=236<x+D[1][4] and waves.index(D[1])%2==0: red.append([x-6,y+13,-5,'r',{0:56,1:112}[waves.index(D[1])//2%2]])
        for r_ in list(red):                       # shots meet the ship or the robot
            r_[0]+=r_[2];ship=fx is not None and r_[3]=='s';tx,ty_=(fx+98,fy+r_[4]) if r_[3]=='s' and fx is not None else (rx_+100,ry_+r_[4])
            r_[1]+=(ty_-r_[1])/max((r_[0]-tx)/5+1,1)
            row=int(np.clip(r_[1]+2-ry_,0,len(EDGE)-1))
            if ship and r_[0]<=fx+98: hits.append((f,0,98,r_[1]+2-fy))
            elif r_[3]=='r' and r_[0]<=rx_+EDGE[row]-5: hits.append((f,1,EDGE[row]-3,r_[1]+2-ry_))
            else: continue
            red.remove(r_);kick[hits[-1][1]]=f;ev.append((f,'impact'))
        red=[r_ for r_ in red if r_[0]>-20];hits=[h for h in hits if f-h[0]<20]
        if f==T_FL:
            ev.append((f,'big'));shots=[];red=[];hits=[]
            for i in range(7): booms.append(Boom(f+i*5,124+[30,78,0,56,96,20,66][i],BY+[10,34,40,-6,8,56,50][i],B48,.2))
            for i in range(6): booms.append(Boom(f+30+i*8,130+[80,10,50,96,30,66][i],BY+[50,20,60,20,44,0][i],B32,.2))
            ev.extend([(f+18,'boom'),(f+36,'boom')])
        # logo: odd and even lines slide in from opposite sides
        if f>=T_FL:
            bg=bgL_t if f>T_FL+92 else bgL;u=ease((f-T_FL-16)/46);lines=np.arange(0,88);o=256*(1-u);scr[:88]=np.where(lines%2,256-o,256+o)%512
            if f<T_FL+62: scr[:88]=np.floor(scr[:88])
        if f==T_BM: ev.append((f,'beam'))
        if f==T_CH: ev.append((f,'charge'))
        # ---- draw, front first
        ship_on=fx is not None and fx>-128 and tr is None
        if tr is not None: fr.res+=fr.count(TRANS[tr],int(round(rx_)),ry_)
        if ship_on: fr.res+=fr.count(FI_[fa],int(round(fx)),fy)
        if robot:
            fr.res+=fr.count(ROB,int(round(rx_)),ry_)
            for X,Y in((47,150),(72,136)): fr.res+=fr.count(np.ones((32,16)),int(round(rx_+X)),ry_+Y+FOOT)
        if T_BM<=f<T_FL: fr.add(ORB[5+f%3],MXs-17,MYs-16,19)
        if T_CH<=f<T_BM:
            t=(f-T_CH)/(T_BM-T_CH);fr.add(ORB[min(int(t*5.5)+f//2%2,6)],MXs-15,MYs-16,19)
            for i in range(10):
                a=i*2.399;u=((f*.035+i*.137)%1);R_=(1-u)*46+4;fr.fits(DOT,MXs+np.cos(a)*R_-1,MYs+np.sin(a)*R_-1,19,5)
        if f>T_FL+100 and f-last<5: fr.add(ORB[4-(f-last)*3//4],rx_+MX-12,ry_+MY-16,19)
        for h in hits:
            k=f-h[0];X,Y=(fx,fy) if h[1]==0 and fx is not None else (rx_,ry_);X+=h[2];Y+=h[3]
            if k<8: fr.fits(STAR[(0,1,1,1,2,2,2,2)[k]],X-16,Y-16,19)
            for i in range(4):
                if k>1 and (k<14 or f%2): fr.fits(DOT,X+(1.1+.5*i)*k,Y+(i-2.1)*1.3*k+.09*k*k,19)
            if 5<=k: fr.fits((B32 if h[0]%2 else B32b)[min(4+(k-5)//4,7)],X-18,Y-17-k*.4,18)
        if T_ROB<=f<T_ROB+18:                       # energy ring as the robot locks together
            for i in range(14): fr.fits(DOT,rx_+72+np.cos(i*.449)*(30+7*(f-T_ROB)),ry_+80+np.sin(i*.449)*(30+7*(f-T_ROB)),19,12)
        for r_ in red: fr.fits(RED,r_[0],r_[1],19)
        for s in shots: fr.fits(s[3],s[0],s[1],19)
        if ship_on:
            fr.res-=fr.count(FI_[fa],int(round(fx)),fy);fr.add(FI_[fa],fx,fy,20 if f-kick[0] in(0,1,4,5) else 16);fl=flame(14+f//2%2*6,4,False).T[:,::-1]
            if fa==0:
                for X,Y in((-16,34),(-22,42)): fr.fits(fl,fx+X-8,fy+Y-8,19)
        if tr is not None: fr.res[:]=0;fr.add(TRANS[tr],rx_,ry_,20 if f-T_TR in(0,1) else 16)
        if robot:
            fr.res[:]=0;fr.add(ROB,rx_,ry_,20 if f-kick[1] in(0,1) or f-T_ROB in(0,1,2) else 16)
            L=[16,20,24][f//2%3]+(8 if f<T_ROB+45 else 0)
            for (X,Y,w) in((47,150,4),(72,136,4)): fr.add(flame(L,w,False),rx_+X,ry_+Y+FOOT,19)
        booms=[b for b in booms if f-b.f<40]
        for b in sorted([b for b in booms if f>=b.f],key=lambda b:-b.f)[:9]:
            i=(f-b.f)//(4 if b.k is not B48 else 5)
            if 0<=i<8 and b.x>-48 and b.x<256: fr.fits(b.k[i],b.x+b.vx*(f-b.f),b.y,18)
        for D,x,y in dpos:
            if D in drones: fr.fits(DR[(f//4)%6],x,y,17)
        # palette effects
        if f<45: P*=ease(f/45)
        if T_CH<=f<T_BM: k=.35+.65*(1-ease((f-T_CH)/30));P[0]*=k;P[3]*=np.array([k*k,k,min(1,k*1.35)]);P[4]*=max(k,.6)
        if T_BM<=f<T_FL: P[3]=np.minimum(P[3]+np.array([0,.6,1.0])*(1+f%3)*.5,7);P[0]*=.4;sh=[0,1,0,-1][f%4]
        if T_FL<=f<T_FL+42: u=1-ease((f-T_FL-7)/34) if f>T_FL+7 else 1;P=P+(7-P)*np.array([u**.8,u**1.6,u**2.6]);sh=[0,2,0,-2][f%4] if f<T_FL+24 else 0
        g=(f-T_FL-66)
        if 0<=g<16 or (g>0 and g%300<14): k=1-abs((g%300)-6)/8;P[1,6:]+=(7-P[1,6:])*max(k,0)*.9;P[2,6:]+=(7-P[2,6:])*max(k,0)*.9
        if robot and f%120<4: P[16,13]=(7,7,7)
        bgx=bg
        if f>T_FL+92 and (f//200)%1==0: bgx=credit[((f-T_FL-92)//150)%len(credit)]
        if frames is None or f in frames: 
            if sh and f<T_FL: scr=scr+sh
            elif sh: scr[88:]+=sh
            yield f,bgx,np.floor(scr).astype(int)%512,fr,np.clip(np.floor(P+.5),0,7).astype(int)
FOOT=0
credit=[]
for a,b in(('Press any button','XDP by Matt Pearson'),('Press any button','Turbo EverDrive OS4 - Krikzz'),('Press any button','Original mod - Retrogamer POA'),('Press any button','by Antonio & The Nobre'),('Press any button','github.com/Kejoxen1138')):
    q=bgL.copy();text(q,a,200,10);text(q,b,212,7);credit.append(q)
bgL_t=credit[0]

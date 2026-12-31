from mesh import *
from scipy.spatial.transform import Rotation
# palette: 1 ink | ivory 2-5 | red 6-9 | steel 10-12 | visor 13,14 | gold 15
PAL=[(0,0,0),(0,0,1),(2,2,3),(4,4,5),(6,6,6),(7,7,7),(2,0,1),(4,1,0),(6,2,0),(7,4,1),(1,1,2),(2,3,4),(4,5,5),(1,6,7),(5,7,7),(7,6,2)]
RAMP=dict(iv=[2,3,4,5,5],red=[6,7,8,8,9],st=[1,10,11,11,12],dk=[1,10,10,11],eye=[13],glow=[14],gold=[8,15,15])
YAW=44
S_=np.array([[0,1,0],[0,0,-1],[-1,0,0]],float)     # lying flat: head to the right, back up
def step(t,a,b): t=np.clip((t-a)/(b-a),0,1);return t*t*(3-2*t)
def slerp(A,B,t):
    q=Rotation.from_matrix(B@A.T).as_rotvec();return Rotation.from_rotvec(q*t).as_matrix()@A
def view(t,roll=0): return slerp(rx(24)@ry(-16)@rx(roll)@S_,rx(6)@ry(YAW),step(t,.12,.88))
def robot(t=1.):
    """t: 0 the ship, 1 the robot. The same parts, folded"""
    m=Mesh();b=m.box
    Ri=ry(-YAW);A=lambda ship,rob,a,b_:np.array(ship,float)+(np.array(rob,float)-np.array(ship,float))*step(t,a,b_)
    # nose: slides into the back pack
    k=step(t,.0,.5)
    if k<1:
        y0=38-10*k;L=1-.9*k;z=-3-20*k;w=1-.45*k
        m.seg((0,y0,z),(0,y0+30*L,z+1),(26*w,19*w),(17*w,13*w),'iv',2.5);m.seg((0,y0+29*L,z+1),(0,y0+60*L,z+3),(17*w,13*w),(3,3),'iv',1.2)
        m.seg((0,y0+46*L,z+2.4),(0,y0+61*L,z+3.2),(9.4*w,7.4*w),(3.4,3.4),'red',.8)
        m.seg((0,y0+4*L,z-9*w),(0,y0+30*L,z-6*w),(12*w,9*w),(6*w,3*w),'eye',1.5);m.seg((0,y0-6,z-9*w),(0,y0+5*L,z-9.5*w),(14*w,10*w),(12*w,9*w),'red',1.5)
        for s in(-1,1): m.seg((s*11*w,y0+2,z),(s*8*w,y0+27*L,z+1),(5*w,9*w),(3*w,5*w),'st',1)
    # back: pack and boosters
    b((0,30,-19),(36,30,14),'st');
    for s in(-1,1):
        m.seg((s*15,A(4,26,.3,.8),-22-4*step(t,.3,.8)),A((s*24,-26,-46),(s*30,72,-44),.3,.85),A((7,24),(15,15),.3,.8),A((4,10),(9,9),.3,.8),'red',2);m.seg((s*15,24,-27),(s*13,14,-26),(12,12),(15,15),'st')
        if t>.75: m.seg((s*21,44,-34),(s*31,75,-46),(17,8),(12,5),'iv',1.5)
        m.seg(A((s*16,8,-12),(s*17,20,-26),.35,.9),A((s*72,-22,-10),(s*52,4,-52),.35,.9),A((4,46),(5,16),.35,.9),A((2,15),(2,6),.35,.9),'iv',1,(0,1,0))
        if t<.6: m.seg((s*68,-4,-10),(s*68,-36,-10),(4,4),(3,3),'red',.6)
    # legs
    def leg(s,hip,kn,an,toe):
        m.cyl(np.array(hip)+[-6*s,0,0],np.array(hip)+[5*s,0,0],7,7,'st')
        m.seg(hip,kn,(14,15),(16,17),'iv',2);m.seg(np.array(hip)*.35+np.array(kn)*.65,kn,(18,12),(18,14),'st')
        k=np.array(kn,float);a=np.array(an,float);d=(a-k)/np.linalg.norm(a-k)
        m.seg(k-d*3,a,(17,18),(25,27),'iv',2.5)
        f=np.cross(d,[1,0,0]);f=f if f[2]>0 else -f
        m.seg(k-d*8+f*8,k+d*9+f*9,(13,9),(9,8),'red',2)
        m.seg(k+d*12+f*9,a-d*3+f*12,(5,5),(9,6),'red',1)
        m.seg(k+d*10-f*9,a-d*1-f*13,(12,8),(16,10),'st',1)
        m.seg(a-d*2,a+d*5,(18,18),(15,15),'dk')
        t=np.array(toe,float);m.seg(a+d*7-t*9,a+d*9+t*17,(15,11),(11,6),'red',2,(0,1,0));m.seg(a+d*4+t*2,a+d*8+t*10,(13,8),(10,5),'iv',1.5,(0,1,0))
    leg(-1,A((-13,-2,-2),(-11,-6,0),.05,.5),A((-14,-20,-2),(-17,-33,14),.05,.6),A((-15,-42,-2),(-22,-66,-4),.05,.6),A((0,-1,.02),(0,-.45,.9),.4,.8))
    leg(1,A((13,-2,-2),(11,-6,0),.05,.5),A((14,-20,-2),(17,-26,26),.05,.6),A((15,-42,-2),(20,-50,-6),.05,.6),A((0,-1,.02),(0,-.75,.65),.4,.8))
    # pelvis
    b((0,0,0),(22,14,16),'dk');b((0,-5,10),(8,16,6),'red',(1.4,1))
    for s in(-1,1):
        b((s*10,-5,10),(11,17,4),'iv',(1,1),R=rx(-14));b((s*10,-9,12.4),(7,4,2),'gold',R=rx(-14))
        b((s*19,-5,-1),(5,22,19),'iv',(1,.8),R=rz(s*16));b((s*21.5,-6,-1),(3,12,10),'red',R=rz(s*16))
    # torso
    b((0,10,0),(17,12,13),'dk');b((0,13,3),(20,4,13),'st')
    b((0,28,1),(30,24,20),'iv',(1.38,1.15),ch=2.5);b((0,40,1),(38,4,20),'red')
    b((0,24,13),(13,20,9),'red',(1.5,.9),ch=2);b((0,30,18),(9,5,3),'glow',ch=.8);b((0,20,16),(6,6,4),'dk')
    for s in(-1,1):
        b((s*14,30,13.5),(10,9,3),'dk')
        for k in(0,1): b((s*14,32-k*4,14.6),(9,1.7,3),'gold',ch=.3)
    b((0,43,1),(20,5,16),'dk')
    # head
    h_=22*(1-step(t,.65,.97));m.o=np.array([0,-h_,0])
    b((0,54,4),(17,17,18),'iv',(.8,.8),ch=2.5);b((0,54,12.6),(15,4.6,4.6),'eye',ch=.6);b((0,47.5,12),(9,6.5,8),'red',(1.3,1));b((0,59.5,10),(16,4,8),'iv',(.8,.8))
    b((0,67,2),(3.4,15,17),'red',(1,.45),(0,-8))
    for s in(-1,1): m.cyl((s*7,54,2),(s*12,54,2),5,4,'st')
    m.seg((-12,54,-1),(-15,80,-10),(2.4,3),(1,1),'gold',.3)
    m.o=np.zeros(3)
    # shoulders
    for s in(-1,1):
        m.o=np.array([-s*9*(1-step(t,.3,.7)),-6*(1-step(t,.3,.7)),-2*(1-step(t,.3,.7))])
        m.cyl((s*18,35,0),(s*28,35,0),8,8,'dk')
        R=rz(s*-9);b((s*34,38,0),(24,25,28),'iv',(.72,.8),(-s*2,0),2.5,R);b((s*34,27,0),(25,4,29),'red',R=R)
        b((s*37,51,0),(13,5,18),'red',(.7,.7),R=R);b((s*34,39,14),(12,9,3),'dk',R=R);b((s*34,39,15.4),(9,2,2),'gold',R=R,ch=.3)
    m.o=np.zeros(3)
    # gun in screen space, held across the hip; under the ship it points ahead
    gr=slerp(np.array([[0,0,-1],[1,0,0],[0,-1,0]],float)@Ri.T,I,step(t,.45,.92));c0=np.array([0,6,39.])@Ri.T;m.M=gr;m.o=A((0,14,24),c0,.45,.92)-gr@c0
    gs=len(m.t)
    G=lambda p:np.array(p,float)@Ri.T
    def gb(c,s,mat,top=(1,1),ch=1.2):b(G(c),s,mat,top,(0,0),ch,Ri)
    tilt=0
    y=4;z=39
    gb((-4,y,z),(46,14,11),'st',ch=2);gb((-8,y+3,z+5.6),(30,5,2),'iv');gb((-2,y-4,z+5.6),(34,2.4,2),'red');gb((-32,y-1,z),(16,17,9),'iv',ch=2.5);gb((-41,y-1,z),(4,20,8),'red')
    gb((6,y+9.5,z),(24,4,5),'dk');gb((8,y+13,z),(16,5,6),'st');gb((16.6,y+13,z),(2,3.6,4),'glow',ch=.3)
    gb((0,y-12,z),(10,13,8),'red',(1.2,1))
    m.cyl(G((17,y+2,z)),G((66,y+2,z)),4.2,4.2,'st');m.cyl(G((28,y+2,z)),G((44,y+2,z)),6.4,6.4,'iv');m.cyl(G((66,y+2,z)),G((80,y+2,z)),6.8,6.0,'red');m.cyl(G((79,y+2,z)),G((82,y+2,z)),4.6,4.6,'dk')
    for q in(48,53,58): m.cyl(G((q,y+2,z)),G((q+2,y+2,z)),5.8,5.8,'dk')
    m.cyl(G((17,y-4.5,z)),G((50,y-4.5,z)),2.4,2.4,'dk')
    m.M=I;m.o=np.zeros(3)
    # arms: near one on the grip, far one under the barrel
    def arm(sh,el,ha):
        sh,el,ha=[np.array(v,float) for v in(sh,el,ha)];d=(ha-el)/np.linalg.norm(ha-el)
        m.seg(sh,el,(11,11),(11,11),'st');m.cyl(el+[-7,0,0],el+[7,0,0],6,6,'dk')
        m.seg(el-d*3,ha-d*3,(15,15),(18,18),'iv',2.2);m.seg(el+d*4,ha-d*6,(10,19),(11,22),'red',1.5);m.seg(ha-d*4,ha+d*6,(10,10),(9,9),'dk')
    arm(A((-25,24,-2),(-34,28,0),.3,.7),A((-27,4,2),(-44,6,6),.35,.85),A((-24,-16,4),G((-14,y-8,z+3)),.45,.92))
    arm(A((25,24,-2),(34,28,0),.3,.7),A((27,4,2),(40,6,16),.35,.85),A((24,-16,4),G((30,y-7,z-1)),.45,.92))
    # shoulder cannon, over the near shoulder
    m.o=A((14,-30,-6),(0,0,0),.4,.9);m.seg((-40,58,-26),(-40,60,6),(10,11),(9,10),'st',2,(0,1,0));m.cyl((-40,60,4),(-40,61,26),3.2,3.2,'dk');m.cyl((-40,61,24),(-40,61.4,34),4.8,4.2,'red')
    return m
def draw(t=1.,W=160,H=176,cx=72,cy=84,scale=None,roll=0):
    return render(robot(t),W,H,cx,cy,RAMP,scale=scale or .72+.18*step(t,.25,.8),R=view(t,roll))
STAGES=(.2,.33,.44,.54,.64,.74,.86)                   # the pictures of the transformation
if __name__=='__main__':
    from PIL import Image
    P=np.array(PAL)*255//7;S=Image.new('RGB',(4*176,2*184),(10,10,50))
    for i,t in enumerate((0,)+STAGES):
        a=draw(t,W=176,H=184,cx=84,cy=90);im=P[a].astype(np.uint8);im[a==0]=(10,10,50);S.paste(Image.fromarray(im),(i%4*176,i//4*184))
    S.resize((S.width*2,S.height*2),0).save('/tmp/sp/robot.png')

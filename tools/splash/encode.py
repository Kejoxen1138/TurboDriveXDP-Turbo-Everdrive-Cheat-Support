"""Turns the scene into PC Engine data: tiles, sprite cells, one packet per frame. usage: encode.py OUT.DAT

Sector 0: 'XDPSPLASH1', frames (u16), load sectors (u16), all little-endian.
Then the first screen: BAT (8 sectors to VRAM $0000), then `load - 8` sectors to VRAM $0800 on.
Then a packet per frame:
  byte 0 extra RAM sectors (0/1), 1 VRAM sectors, 2 split count, 3 sprites, 4-5 scroll of the top line,
  6 palettes, 7 BAT runs; then u16 VRAM addresses (one per VRAM sector); split lines, split lo, split hi;
  palettes (number, 32 bytes); BAT runs (u16 address, u8 words, words); sprite table entries (8 bytes each)
  followed, as further sectors, by the VRAM sectors themselves.
"""
import sys,os,struct,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import scene
BASE,TOP=0x800,0x7f00
def tile(px):                                    # 8x8 -> 16 words
    w=[0]*16
    for y in range(8):
        for x in range(8):
            v=int(px[y,x]);b=7-x
            w[y]|=(v&1)<<b|(v>>1&1)<<(b+8);w[8+y]|=(v>>2&1)<<b|(v>>3&1)<<(b+8)
    return w
def cell(px):                                    # 16x16 -> 64 words
    w=[0]*64
    for y in range(16):
        for x in range(16):
            v=int(px[y,x])
            for p in range(4): w[p*16+y]|=(v>>p&1)<<(15-x)
    return w
def pad(c,h,w):
    o=np.zeros((h,w),np.uint8);o[:c.shape[0],:c.shape[1]]=c;return o
def main(out):
    fl=528;frames=[]
    for f,bg,scr,fr,P in scene.run(None): frames.append((f,bg.copy(),scr.copy(),fr.sp,P.copy()))
    # ---- describe every frame with tile and sprite keys
    memo={};desc=[]
    for f,bg,scr,sp,P in frames:
        key=bg.tobytes()
        if key not in memo:
            m=[]
            for y in range(28):
                for x in range(64):
                    t=bg[y*8:y*8+8,x*8:x*8+8];p={int(v)//16 for v in t.ravel() if v%16};assert len(p)<2,(f,x,y,p)
                    m.append(((t%16).astype(np.uint8).tobytes(),p.pop() if p else 0))
            memo[key]=m
        S=[]
        for img,x,y,pal in sp:
            for cy in range(0,img.shape[0],32):
                for cx in range(0,img.shape[1],16):
                    c=img[cy:cy+32,cx:cx+16];X,Y=x+cx,y+cy;h=16 if c.shape[0]<=16 else 32
                    if not c.any() or X<=-16 or X>=256 or Y<=-h or Y>=224: continue
                    S.append((pad(c,h,16).tobytes(),h,X,Y,pal-16))
        assert len(S)<=64,(f,len(S));desc.append((memo[key],S))
        cnt=np.zeros(300,int)
        for k,h,X,Y,p in S: cnt[max(Y,0):Y+h]+=1
        assert cnt.max()<=16,(f,cnt.max())
    # ---- two sets of graphics: before and after the white flash
    flip=lambda k,h:np.frombuffer(k,np.uint8).reshape(h,16)[:,::-1].tobytes()
    vram=np.zeros(0x8000,int);loc={}
    def allocate(rng):
        nonlocal loc
        bgk,s16,s32={}, {}, {}
        for i in rng:
            for k,p in desc[i][0]: bgk[k]=1
            for k,h,*_ in desc[i][1]:
                d=s16 if h==16 else s32
                if k not in d and flip(k,h) not in d: d[k]=1
        want=set(bgk)|set(s16)|set(s32);loc={k:a for k,a in loc.items() if k in want};used=np.zeros(0x8000,bool);used[:BASE]=used[TOP:]=True
        size=lambda k:16 if len(k)==64 else 64
        for k,a in loc.items():
            for o in([0,128] if len(k)==512 else [0]): used[a+o:a+o+size(k)]=True
        def find(step,off,n):
            for a in range(BASE,TOP,step):
                if not any(used[a+o:a+o+n].any() for o in off): return a
            raise SystemExit('graphics do not fit: bg %d, 16x16 %d, 16x32 %d'%(len(bgk),len(s16),len(s32)))
        def place(k,step,off,n,data):
            if k in loc: return
            a=next((a+q for a in range(BASE,TOP,256) for q in(0,64) if not any(used[a+q+o:a+q+o+n].any() for o in off)),None) if len(off)>1 else find(step,off,n)
            if a is None: raise SystemExit('16x32 sprites do not fit: bg %d, 16x16 %d, 16x32 %d'%(len(bgk),len(s16),len(s32)))
            loc[k]=a
            for o,d in zip(off,data): used[a+o:a+o+n]=True;vram[a+o:a+o+n]=d
        for k in s32: c=np.frombuffer(k,np.uint8).reshape(32,16);place(k,256,[0,128],64,[cell(c[:16]),cell(c[16:])])
        for k in s16: place(k,64,[0],64,[cell(np.frombuffer(k,np.uint8).reshape(16,16))])
        for k in bgk: place(k,16,[0],16,[tile(np.frombuffer(k,np.uint8).reshape(8,8))])
        print('graphics: %d tiles, %d + %d sprite cells, %d words free'%(len(bgk),len(s16),2*len(s32),(~used).sum()))
    def bat(i):
        b=np.zeros((32,64),int)
        for n,(k,p) in enumerate(desc[i][0]): b[(n//64+30)%32,n%64]=p<<12|loc[k]>>4
        return b.ravel()
    allocate(range(fl));cur=bat(0);w=lambda a:np.asarray(a).astype('<u2').tobytes()
    vram[:2048]=cur;last=((~(vram[:TOP]==0)).nonzero()[0].max()+256)//256;load=w(vram[:last*256])
    body=[];queue=[];prev=None;stat=[]
    for i,(f,bg,scr,sp,P) in enumerate(frames):
        if i==fl:
            old=vram.copy();allocate(range(fl,len(frames)));vram[:2048]=bat(i);cur=vram[:2048].copy()
            queue=[s for s in range(0,TOP//256) if (old[s*256:s*256+256]!=vram[s*256:s*256+256]).any()];print('flash upload',len(queue),'sectors')
        runs=[];vs=[]
        if queue:                                 # the screen is white from frame fl on
            if i>fl: vs=[(s,vram[s*256:s*256+256].copy()) for s in queue[:8]];queue=queue[8:]; assert i<fl+8
        else:
            new=bat(i) if desc[i][0] is not desc[i-1][0] or i in(0,fl) else cur;d=np.nonzero(new!=cur)[0]
            if len(d)>150: vs=[(s,new[s*256:s*256+256].copy()) for s in sorted({int(x)//256 for x in d})]
            else:
                for x in d:
                    if runs and x-(runs[-1][0]+runs[-1][1])<3 and x//64==runs[-1][0]//64: runs[-1][1]=x+1-runs[-1][0]
                    else: runs.append([int(x),1])
            cur=new.copy();vram[:2048]=cur
        spl=[];last_s=scr[0]
        for y in range(1,224):
            if scr[y]!=last_s: spl.append((y-1,int(scr[y])));last_s=scr[y]
        pals=[]
        for n in range(32):
            if n in range(20) and (prev is None or (P[n]!=prev[n]).any()) and (n<(6 if i<fl else 4) or n>=16): pals.append(n)
        prev=P
        S=desc[i][1];b=bytearray([0,len(vs),len(spl),len(S)])+struct.pack('<H',int(scr[0]))+bytes([len(pals),len(runs)])
        for s,_ in vs: b+=struct.pack('<H',s*256)
        b+=bytes(l for l,_ in spl)+bytes(v&255 for _,v in spl)+bytes(v>>8 for _,v in spl)
        for n in pals: b+=bytes([n])+w([int(g)<<6|int(r)<<3|int(bl) for r,g,bl in P[n]])
        for a,n in runs: b+=struct.pack('<HB',a,n)+w(cur[a:a+n])
        for k,h,X,Y,p in S:
            fx=0
            if k not in loc: k=flip(k,h);fx=0x800
            b+=struct.pack('<4H',Y+64,X+32,loc[k]>>5,0x80|p|fx|(0x1000 if h==32 else 0))
        assert len(b)<=1024,(f,len(b));b[0]=len(b)>512;stat.append((1+b[0]+len(vs),len(b),len(spl)))
        body.append(bytes(b).ljust(512*(1+b[0]),b'\0')+b''.join(w(d) for _,d in vs))
    a=np.array(stat);print('sectors/frame mean %.2f max %d; bytes max %d; splits max %d'%(a[:,0].mean(),a[:,0].max(),a[:,1].max(),a[:,2].max()))
    head=b'XDPSPLASH1'+struct.pack('<HH',len(frames),len(load)//512);data=head.ljust(512,b'\0')+load+b''.join(body)
    open(out,'wb').write(data);print(len(data),'bytes')
if __name__=='__main__': main(sys.argv[1])

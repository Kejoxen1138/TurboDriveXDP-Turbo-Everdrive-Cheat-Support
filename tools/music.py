"""Horizon Overdrive: original space-metal song for the PC Engine PSG, all six voices, 163.6 BPM at 60 Hz.

Six bars play once, under the boot splash (its laser, beam and explosion sounds are part of them);
the main riff lands on the splash's white flash and the other 44 bars loop. The menu starts at the loop.
Channels: 0 lead, 1 second lead / echo, 2 bass, 3 power chords (root and fifth in one waveform),
4 noise drums, 5 kick and toms.

Channel stream: $00-$7f note (0 rest, else MIDI - 26) then frames; $80+i instrument i;
$c0+n lo hi: play n tokens from that address; $ff: back to the loop. The player is PLAYER below.

usage: python music.py            -> out/musica.wav (from the assembled player)
"""
import os, struct, math

PSG_CLOCK = 3579545
NOTE_BASE = 26                   # table index 1 = MIDI 27
BANK, ORG = 3, 0x8a20            # mapped at $8000 through MPR4 while it runs
BANK2, ORG2 = 9, 0x7000          # the drum channels' streams, at $6000 through MPR3
N = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}


def midi(name): return N[name[:-1]] + 12 * (int(name[-1]) + 1)
def period(m): return round(PSG_CLOCK / (32 * 440 * 2 ** ((m - 69) / 12)))
def pos(s): return (s * 11 + 1) // 2          # 5.5 frames per sixteenth


# ---------------------------------------------------------------- the notes
CH=[];LEAD=[]
def sec(ch,lead):
    a=len(CH);CH.extend(ch.split('|') if isinstance(ch,str) else ch);LEAD.extend(lead);assert len(CH)==len(LEAD),(len(CH),len(LEAD));return a,len(CH)
REST='r:16'
INTRO=sec('Dm|Dm|Bb|C|Dm|A',[REST,REST,'r:8 A4:2 D5:2 F5:4','E5:6 G5:2 C5:8','D5:4 E5:4 F5:4 G5:4','A4:1 C#5:1 E5:1 G5:1 A5:1 C#6:1 E6:1 G6:1 A6:4 r:4'])
Aa=['D5:6 F5:2 A5:6 G5:2','F5:4 G5:2 F5:2 D5:6 A#4:2','E5:6 G5:2 C6:4 A#5:2 G5:2','A5:10 r:2 A5:1 A#5:1 C6:1 C#6:1',
 'D6:6 C6:2 A5:6 F5:2','G5:3 F5:3 D5:2 F5:4 A#5:4','A5:3 G5:3 E5:2 G5:4 C6:4','C#6:6 E6:2 A5:6 r:2']
Ab=Aa[:4]+['D6:6 E6:2 F6:4 E6:2 D6:2','D6:3 C6:3 A#5:2 A#5:4 D6:4','C6:3 D6:3 E6:2 G6:6 E6:2','C#6:4 A5:2 C#6:2 E6:4 G6:4']
A1=sec('Dm|Bb|C|Am|Dm|Bb|C|A',Aa);A2=sec('Dm|Bb|C|Am|Dm|Bb|C|A',Ab)
Bm=['A5:3 C6:3 F6:6 E6:2 C6:2','G5:3 C6:3 E6:6 D6:2 C6:2','D6:3 A#5:3 G5:2 A#5:2 D6:2 G6:4','F6:4 E6:2 D6:2 A5:8',
 'D6:1 C6:1 A#5:1 A5:1 A#5:1 C6:1 D6:1 F6:1 D6:1 C6:1 A#5:1 F5:1 A#5:2 D6:2','E6:1 D6:1 C6:1 A#5:1 C6:1 D6:1 E6:1 G6:1 E6:1 D6:1 C6:1 G5:1 C6:2 E6:2',
 'C#6:3 E6:3 G6:2 A6:8','G6:1 F6:1 E6:1 D6:1 C#6:1 A#5:1 A5:1 G5:1 F5:1 E5:1 C#5:1 E5:1 A5:4']
B1=sec('F|C|Gm|Dm|Bb|C|A|A',Bm)
def sweep(ns,pat): return ' '.join('%s:1'%ns[i] for i in pat)
P1=[0,1,2,3,4,3,2,1,0,1,2,3,4,5,4,3];P2=[5,4,3,4,3,2,3,2,1,2,1,0,1,2,3,4]
SOLO=[sweep(['D5','F5','A5','D6','F6','A6'],P1),sweep(['C#5','E5','G5','A5','C#6','E6'],P2),sweep(['F5','A5','D6','F6','A6','D7'],P1),sweep(['G5','A#5','D6','G6','A#6','D7'],P2),
 'A#6:3 A6:3 F6:2 D6:3 F6:3 A#5:2','G6:3 E6:3 C6:2 G5:3 C6:3 E6:2',sweep(['E5','G5','A#5','C#6','E6','G6'],P1),'A6:6 G6:2 E6:2 C#6:2 A5:4']
S1=sec('Dm|A|Dm|Gm|Bb|C|A|A',SOLO)
D1=sec('Dm|Dm|Bb|A',['D5:2 r:1 D5:1 F5:2 D5:2 r:8','D5:2 r:1 D5:1 G5:2 F5:2 r:8','D5:2 r:1 F5:1 A#5:2 A5:2 r:8','A5:1 A#5:1 A5:1 G5:1 E5:1 G5:1 A5:1 C#6:1 E6:8'])
B2=sec('F|C|Gm|Dm|Bb|C|A|A',Bm[:6]+['C#6:3 E6:3 G6:2 A6:4 G6:2 E6:2','F6:2 E6:2 C#6:2 E6:2 A5:4 r:4'])
BARS=len(CH);END=pos(BARS*16);LOOP=pos(INTRO[1]*16)
ROOT=dict(Dm=38,Bb=34,C=36,Am=33,A=33,F=41-12,Gm=31);TRI=dict(Dm=(2,5,9),Bb=(10,2,5),C=(0,4,7),Am=(9,0,4),A=(9,1,4),F=(5,9,0),Gm=(7,10,2))
def ins(b,s): return s[0]<=b<s[1]
MIX=(2,4,2,3,3,0)                # each channel's level, in 1.5 dB steps down
EV=[[] for _ in range(6)]        # (start, end, note, instrument)
def note(c,a,b,m,env,w,vib=0,bend=0,drop=0.,gate=0):
    """env: volume per frame, the last one holds. drop: semitones per frame, kept as the player's shift"""
    a=int(a);b=min(int(b),END)
    if b>a: EV[c].append((a,b,m,(w,tuple(max(v-MIX[c],0) for v in env),{0.:0,4.2:2,2:3,1.1:4}[drop],bool(vib and c<2),bool(bend),())))
def tune(b,text):
    p=b*16
    for tok in text.split():
        n,l=tok.split(':');l=int(l)
        if n!='r': yield p,l,midi(n)
        p+=l
    assert p==(b+1)*16,(b,text)
LE=[29,30,30,29,29,28,28,28,28,27];LS=[29,29,28,27,26]
SC=[2,4,5,7,9,10,0]
def third(m,ch):
    """nearest chord note at least three semitones under the tune"""
    return next(m-i for i in range(3,10) if (m-i)%12 in TRI[ch])
for b in range(BARS):
    ev=list(tune(b,LEAD[b]));ch=CH[b]
    twin=ins(b,A2) or ins(b,S1) or ins(b,B2) or b in(B1[0]+6,B1[0]+7,INTRO[1]-1,INTRO[1]-2)
    for s,l,m in ev:
        note(0,pos(s),pos(s+l)-(1 if l>1 else 0),m,LE if l>1 else LS,0,.22 if l>=4 else 0,1 if l>=3 else 0)
        if twin: note(1,pos(s),pos(s+l)-(1 if l>1 else 0),third(m,ch),[v-3 for v in(LE if l>1 else LS)],0,.2 if l>=4 else 0,1 if l>=3 else 0)
        else:                                  # echo, three sixteenths late
            if pos(s+3)<END: note(1,pos(s+3),min(pos(s+3+l)-1,END),m,[22,22,21,20],1)
# intro shimmer: high broken chords that swell
for b in range(0,4):
    o=[74,69,65,69,77,69,65,69] if b<2 else [74,70,65,70,77,70,65,70] if b==2 else [76,72,67,72,79,72,67,72]
    for i in range(16):
        c=1 if b>=2 else 0
        note(c,pos(b*16+i),pos(b*16+i+1),o[i%8]+(12 if b==1 and i%4==0 else 0),[15+(b*16+i)//8*2,14+(b*16+i)//8*2,12+(b*16+i)//8*2,10+(b*16+i)//8*2] if b<2 else [24,23,21,19],1)
        if b<2 and b*16+i>=3: note(1,pos(b*16+i),pos(b*16+i+1),o[(i-3)%8],[11+(b*16+i)//8*2,9+(b*16+i)//8*2],1)
# rhythm section
GAL=[0,2,3,4,6,7,8,10,11,12,14,15]
for b in range(BARS):
    r=ROOT[CH[b]];S=b*16
    chug=[29,29,27,25,22,18,12];ring=[30,30,29,29,28,28,27,27,26,26,25]
    def g(s,l,up=0,long=False): 
        note(3,pos(S+s),pos(S+s+l)-(0 if long else 1),r+(12 if r<33 else 0)+up-0,ring if long else chug,3)
        note(2,pos(S+s),pos(S+s+l)-(0 if long else 1),r+(12 if r<33 else 0),[30,30,29,28,27] if long else [30,29,27,24],2)
    if b<2:
        note(2,pos(S),pos(S+16),r,[17+b*6],2,.1)
    elif b==2 or b==3:
        for s in range(0,16,2): g(s,2)
    elif b==4:
        for s in GAL: g(s,1 if s%4 else 2)
    elif b==5:
        for i in range(8): g(i,1)
        g(8,4,0,True)
    elif ins(b,D1):
        for s,l in((0,2),(3,1),(4,2),(6,2)): g(s,l)
        g(8,8,0,True)
    elif ins(b,B1) or ins(b,B2):
        g(0,3,0,True);g(3,3,0,True)
        for s in(6,8,10,11,12,14,15): g(s,1 if s in(10,11,14,15) else 2)
    else:
        for s in GAL: g(s,1 if s%4 else 2)
        if b%2: g(12,2,0,True);g(14,2,2 if b%4==1 else 0,True)
# drums
def nz(s,n,env,half=0):
    a=pos(s)+half;b=min(a+len(env),END)
    if b>a: EV[4].append((a,b,60,(1,tuple(max(v-MIX[4],0) for v in env),0,False,False,tuple(n[min(k,len(n)-1)] for k in range(len(env))))))
def kick(s): note(5,pos(s),pos(s)+7,57,[31,31,30,28,25,20,12],4,drop=4.2)
def tom(s,m): note(5,pos(s),pos(s)+9,m,[31,31,30,29,27,25,22,18,12],4,drop=1.1)
def snare(s): nz(s,[24,20,26],[30,30,28,26,24,22,19,16,12]);note(5,pos(s),pos(s)+5,62,[30,29,26,20,12],4,drop=2)
def hat(s,o=0): nz(s,[31],[22,18,12] if not o else [23,22,21,20,19,17,15,12])
def crash(s): nz(s,[29,30],[31,31,30]+[29-k//4 for k in range(40)])
DR='k.hkS.hkk.hkS.hk';DB='k.hkS.k.k.kkS.hk';FILL='k.hkS.hkSS1122SS';BRK='k..kk.k.S.......'
for b in range(BARS):
    pat={0:'................',1:'............1122',2:'k...k...k...k...',3:'k...k...k...k.SS',4:'k.k.S.k.k.k.S.SS',5:'SSSSSSSSk.......'}.get(b) or (BRK if ins(b,D1) else DB if ins(b,B1) or ins(b,B2) else DR)
    if ins(b,D1) and b==D1[1]-1: pat='1.2.3.1122SSSSSS'
    elif b>5 and (b-6)%4==3 and not ins(b,D1): pat=FILL
    if b in(A1[0],A2[0],B1[0],S1[0],D1[0],B2[0],B1[0]+4,2,4): crash(b*16);hold=8
    else: hold=0
    for i,c in enumerate(pat):
        s=b*16+i
        if c=='k': kick(s);  hold<=i and nz(s,[6],[24,20,12])
        if c=='S': snare(s)
        if c=='h' and i>=hold: hat(s,i==14)
        if c in'123': tom(s,{'1':57,'2':52,'3':47}[c]);nz(s,[10],[22,18])
# ---------------------------------------------------------------- the splash's sounds, over the opening bars
# frames of each sound in tools/splash/scene.py
FX={'laser':(112,119,126,133,140,147,154,161,168,175,182,189,196,203,210,217,224,231,238,245,252,259,266,273,280,287,294),
    'elaser':(250,260,270,362,376,390,404,418,432),'boom':(117,130,147,161,470,490,510),
    'impact':(279,285,291,377,383,405,420,432,439),'fold':tuple(range(302,344,6)),'land':(344,)}
def fx(c,f,n,m,env,w,shift=0,nzl=()): EV[c].append((f,f+n,m,(w,tuple(env),shift,False,False,tuple(nzl))))
for f in FX['laser'][::2]: fx(1,f,7,94,(25,24,23,22,20,17,12),1,3)
for f in FX['elaser']: fx(1,f,9,76,(26,26,25,24,23,21,19,16,12),3,3)
BOOM=(29,29,28,28,27,27,26,25,24,23,22,21,20,19,18,17,16,15,14,13,12,10)
for f in FX['boom']: fx(4,f,22,60,BOOM,1,0,(24,20,16,12,9,7)+(5,)*16)
for f in FX['impact']: fx(4,f,12,60,(31,31,30,29,27,25,23,21,18,15,12,9),1,0,(28,14,24,10,18,8,6)+(5,)*5);fx(5,f,7,45,(31,31,30,28,25,20,12),4,2)
for i,f in enumerate(FX['fold']):                # the ship unfolds: a rising servo with a clank at each step
    fx(1,f,6,60+3*i,(25,26,27,26,24,20),3);fx(4,f,5,60,(27,24,19,13,8),1,0,(29,31,27,30,26))
for f in FX['land']: fx(4,f,20,60,BOOM[:20],1,0,(18,12,8)+(4,)*17);fx(5,f,12,40,(31,31,31,30,29,28,26,24,21,18,14,9),4,2)
for k in range(15): fx(1,396+k*4,4,54+k*12//5,(22+k//3,20+k//3,18+k//3,14+k//3),3)
fx(5,456,72,40,(29,27),3)
fx(4,456,72,60,(26,25,26,24),1,0,(30,29,30,28))


# ---------------------------------------------------------------- packing
def timeline(evs):
    """Later events win; the gaps become rests. -> [(frames, note, instrument or None)]"""
    slot=[None]*END
    for i,(a,b,m,_) in enumerate(evs):
        for f in range(a,b): slot[f]=i if slot[f] is None or evs[slot[f]][0]<=a or evs[slot[f]][0]>=b else slot[f]
        for f in range(b,END):          # an interrupted note does not come back
            if slot[f] is None or evs[slot[f]][0]>=a or slot[f]==i: break
            slot[f]=None
    out=[];f=0
    while f<END:
        g=f+1
        while g<END and slot[g]==slot[f] and g!=LOOP and g-f<250: g+=1
        e=evs[slot[f]] if slot[f] is not None else None
        out.append((g-f,e[2] if e and (e[0]==f or f==LOOP) else (e[2] if e else 0),e[3] if e else None));f=g
    return out

def gated(tl):
    """A one-frame rest after a note becomes part of the note's instrument."""
    out=[]
    for n,m,i in tl:
        if i is None and n==1 and out and out[-1][2] is not None and not out[-1][2][-1] and out[-1][0]<249:
            p=out[-1];out[-1]=(p[0]+1,p[1],p[2][:-1]+(True,))
        else: out.append((n,m,i+(False,) if i is not None else None))
    return out

def trim(e):
    """Instruments that sound the same for the notes that use them are one instrument."""
    n,m,i=e
    if i is None: return e
    w,env,sh,vib,bend,nzl,gate=i
    return (n,m,(w,env,sh,vib and n>17,bend,nzl,gate))

def channels(): return [[trim(e) for e in gated(timeline(c))] for c in EV]

def merge(ev): return ev

def pack():
    """-> (instruments, per channel (tokens before the loop, tokens of the loop))"""
    insts=[];chans=[]
    for ch in channels():
        parts=([],[]);f=0;cur=None
        for n,m,i in ch:
            if f==LOOP: cur=None
            t=parts[f>=LOOP]
            if i is not None:
                if i not in insts: insts.append(i)
                k=insts.index(i)
                if k!=cur: t.append(bytes([0x80+k]));cur=k
                t.append(bytes([m-NOTE_BASE,n]))
            else: t.append(bytes([0,n]))
            f+=n
        chans.append(parts)
    assert len(insts)<=63,len(insts)
    return insts,chans

def compress(chans,base):
    """Repeated runs of tokens become calls to where they were first written out. -> (bytes, starts, loops)"""
    out=bytearray();lits=[];starts=[];loops=[]           # lits: runs of (address, token)
    index={}
    for parts in chans:
        for which,toks in enumerate(parts):
            (loops if which else starts).append(base+len(out));run=[];lits.append(run);i=0
            while i<len(toks):
                best=(0,None)
                for r,k in index.get(tuple(toks[i:i+2]),()):
                    L=0
                    while L<62 and i+L<len(toks) and k+L<len(lits[r]) and lits[r][k+L][1]==toks[i+L]: L+=1
                    if sum(map(len,toks[i:i+L]))>best[0]: best=(sum(map(len,toks[i:i+L])),(r,k,L))
                if best[0]>3:
                    r,k,L=best[1];a=lits[r][k][0];out+=bytes([0xc0+L,a&255,a>>8]);i+=L;run=[];lits.append(run);continue
                run.append((base+len(out),toks[i]));out+=toks[i]
                if len(run)>1: index.setdefault((run[-2][1],run[-1][1]),[]).append((len(lits)-1,len(run)-2))
                i+=1
        out.append(0xff)
    return bytes(out),starts,loops


# ---------------------------------------------------------------- waveforms, 32 steps of 0..31
def norm(f):
    w=[f(i/32) for i in range(32)];lo,hi=min(w),max(w);return [round((v-lo)/(hi-lo)*31) for v in w]
S=lambda x,p=0:math.sin(2*math.pi*x+p)
SAW=lambda x:2*(x%1)-1
WAVES=[norm(lambda t:math.tanh(2.2*(S(t)+.6*S(2*t,.3)+.45*S(3*t,.5)+.25*S(5*t)))),      # lead guitar
       norm(lambda t:(.8 if t<.25 else -.8)+.3*S(t)),                                      # echo, sparkle, lasers
       norm(lambda t:math.tanh(1.8*(S(t)+.5*S(2*t)+.4*SAW(t)))),                           # bass
       norm(lambda t:math.tanh(1.5*(SAW(2*t+.01)+.8*SAW(3*t+.13)))),                       # power chord
       norm(S)]                                                                          # drums
PAN=(0xff,0xfd,0xff,0xdf,0xff,0xff)            # left, right level

PLAYER = r"""
MUS = $2ca0             ; 6 channels each; not part of what the flash routines use
M_TIM = MUS             ; frames left of the event
M_PL = MUS+6            ; next token
M_PH = MUS+12
M_RL = MUS+18           ; where a call returns to
M_RH = MUS+24
M_CNT = MUS+30          ; tokens left of the call
M_FLG = MUS+36          ; instrument: 0-2 slide shift, 3 vibrato, 4 bend, 5 gate, 7 noise
M_IL = MUS+42           ; instrument's envelope
M_IH = MUS+48
M_EL = MUS+54           ; envelope position
M_EH = MUS+60
M_VOL = MUS+66
M_FL = MUS+72           ; period
M_FH = MUS+78
M_AGE = MUS+84
M_WAV = MUS+90          ; waveform loaded
M_T0 = MUS+96
M_T1 = MUS+97
M_OL = MUS+98
M_OH = MUS+99
MUS_END = MUS+100
PSG_SEL = $0800
PSG_MAIN = $0801
PSG_FLO = $0802
PSG_FHI = $0803
PSG_CTL = $0804
PSG_BAL = $0805
PSG_WAVE = $0806
PSG_NOISE = $0807

    jmp tick
    jmp far

far:                    ; Y = 0 play from the main riff, 1 stop, 2 play from the first bar
    php
    sei
    phy
    rmb4 <$f5
    ldx #5
st_ch:
    stx PSG_SEL
    stz PSG_CTL
    stz PSG_NOISE
    dex
    bpl st_ch
    ply
    dey
    beq far_x
    iny
    lda #$ff
    sta PSG_MAIN
    ldx #5
sta_ch:
    stx PSG_SEL
    lda pan,x
    sta PSG_BAL
    cpy #0
    beq sta_loop
    lda start_lo,x
    sta M_PL,x
    lda start_hi,x
    bra sta_set
sta_loop:
    lda loop_lo,x
    sta M_PL,x
    lda loop_hi,x
sta_set:
    sta M_PH,x
    stz M_CNT,x
    stz M_VOL,x
    stz M_FLG,x
    lda #1
    sta M_TIM,x
    lda #$ff
    sta M_WAV,x
    dex
    bpl sta_ch
    lda #lo(MUS_IRQ)
    sta $2208
    lda #hi(MUS_IRQ)
    sta $2209
    smb4 <$f5
far_x:
    plp
    rts

tick:                   ; once per frame, from the vsync interrupt
    tma #$08
    pha
    lda #SONG2_BANK
    tam #$08
    lda <$3e
    pha
    lda <$3f
    pha
    clx
tk_ch:
    stx PSG_SEL
    dec M_TIM,x
    beq tk_get
    jmp tk_env

tk_get:                 ; next token
    lda M_PL,x
    sta <$3e
    lda M_PH,x
    sta <$3f
tk_tok:
    lda M_CNT,x         ; inside a call: is it over?
    beq tk_read
    dec a
    sta M_CNT,x
    bne tk_read         ; the counter runs one ahead: 1 -> 0 means return
    lda M_RL,x
    sta <$3e
    lda M_RH,x
    sta <$3f
tk_read:
    jsr next
    cmp #$80
    bcc tk_note
    cmp #$ff
    beq tk_loop
    cmp #$c0
    bcc tk_inst
    and #$3f            ; call
    inc a
    sta M_CNT,x
    jsr next
    sta M_T0
    jsr next
    sta M_T1
    lda <$3e
    sta M_RL,x
    lda <$3f
    sta M_RH,x
    lda M_T0
    sta <$3e
    lda M_T1
    sta <$3f
    bra tk_tok
tk_loop:
    lda loop_lo,x
    sta <$3e
    lda loop_hi,x
    sta <$3f
    bra tk_read
tk_inst:
    and #$3f
    tay
    lda in_flag,y
    sta M_FLG,x
    lda in_lo,y
    sta M_IL,x
    lda in_hi,y
    sta M_IH,x
    lda in_wave,y
    cmp M_WAV,x
    beq tk_tok
    sta M_WAV,x
    asl a               ; load the waveform: channel off, write index back to 0
    asl a
    asl a
    asl a
    asl a
    tay
    lda #$40
    sta PSG_CTL
    stz PSG_CTL
    lda #32
    sta M_T0
tk_wl:
    lda waves,y
    sta PSG_WAVE
    iny
    dec M_T0
    bne tk_wl
    jmp tk_tok
tk_note:
    sta M_T0
    jsr next
    sta M_TIM,x
    lda <$3e
    sta M_PL,x
    lda <$3f
    sta M_PH,x
    lda M_T0
    beq tk_rest
    tay
    lda per_lo-1,y
    sta M_FL,x
    lda per_hi-1,y
    sta M_FH,x
    lda M_IL,x
    sta M_EL,x
    lda M_IH,x
    sta M_EH,x
    stz M_AGE,x
    lda #1
    sta M_VOL,x
    bra tk_env
tk_rest:
    stz M_VOL,x
    stz PSG_CTL
    jmp tk_next

tk_env:
    lda M_VOL,x
    bne tk_live
    jmp tk_next
tk_live:
    lda M_EL,x          ; envelope: volume (and noise), $ff = hold
    sta <$3e
    lda M_EH,x
    sta <$3f
    lda [$3e]
    cmp #$ff
    beq tk_held
    ora #$80
    sta M_VOL,x
    jsr next
    lda M_FLG,x
    bpl tk_ep
    jsr next
    ora #$80
    sta PSG_NOISE
tk_ep:
    lda <$3e
    sta M_EL,x
    lda <$3f
    sta M_EH,x
tk_held:
    lda M_FLG,x
    jmi tk_vol          ; noise has no pitch
    lda M_FL,x
    sta M_OL
    lda M_FH,x
    sta M_OH
    ldy M_AGE,x
    beq tk_noslide
    lda M_FLG,x         ; slide: the period grows by a fraction of itself
    and #$07
    beq tk_noslide
    tay
    jsr part
    clc
    lda M_FL,x
    adc M_T0
    sta M_FL,x
    sta M_OL
    lda M_FH,x
    adc M_T1
    cmp #$10
    bcc tk_sl
    lda #$0f
tk_sl:
    sta M_FH,x
    sta M_OH
    bra tk_pitch
tk_noslide:
    lda M_FLG,x
    and #$10
    beq tk_novb
    ldy M_AGE,x         ; bend up into the note over three frames
    cpy #3
    bcs tk_novb
    iny
    iny
    iny
    iny
    jsr part
    bra tk_plus
tk_novb:
    lda M_FLG,x
    and #$08
    beq tk_pitch
    ldy M_AGE,x         ; vibrato, once the note has settled
    cpy #16
    bcc tk_pitch
    lda vib-16,y
    beq tk_pitch
    pha
    ldy #7
    jsr part
    pla
    bmi tk_plus
    sec
    lda M_OL
    sbc M_T0
    sta M_OL
    lda M_OH
    sbc M_T1
    sta M_OH
    bra tk_pitch
tk_plus:
    clc
    lda M_OL
    adc M_T0
    sta M_OL
    lda M_OH
    adc M_T1
    sta M_OH
tk_pitch:
    lda M_OL
    sta PSG_FLO
    lda M_OH
    sta PSG_FHI
    inc M_AGE,x
    lda M_AGE,x
    cmp #16+72          ; eight vibrato turns, then again
    bcc tk_vol
    lda #16
    sta M_AGE,x
tk_vol:
    lda M_FLG,x
    and #$20
    beq tk_out
    lda M_TIM,x         ; gate: silent on the last frame
    dec a
    bne tk_out
    stz PSG_CTL
    bra tk_next
tk_out:
    lda M_VOL,x
    sta PSG_CTL
tk_next:
    inx
    cpx #6
    beq tk_x
    jmp tk_ch
tk_x:
    pla
    sta <$3f
    pla
    sta <$3e
    pla
    tam #$08
    rts

next:
    lda [$3e]
    inc <$3e
    bne nx_x
    inc <$3f
nx_x:
    rts

part:                   ; M_T1:M_T0 = period >> Y
    lda M_FH,x
    sta M_T1
    lda M_FL,x
    sta M_T0
pt_l:
    lsr M_T1
    ror M_T0
    dey
    bne pt_l
    rts
"""


def source():
    """-> (assembler source for BANK at ORG, bytes for BANK2 at ORG2)"""
    from asm import assemble
    db=lambda label,xs:'\n%s: .db %s'%(label,','.join(str(x) for x in xs))
    insts,chans=pack()
    t=PLAYER+db('per_lo',(period(NOTE_BASE+i)&255 for i in range(1,76)))+db('per_hi',(period(NOTE_BASE+i)>>8 for i in range(1,76)))
    t+=db('waves',(v for w in WAVES for v in w))+db('pan',PAN)+db('vib',[0,255,255,255,0,1,1,1,0]*8)
    t+=db('in_wave',(i[0] for i in insts))
    t+=db('in_flag',(i[2]|i[3]<<3|i[4]<<4|i[6]<<5|(0x80 if i[5] else 0) for i in insts))
    envs=[];refs=[]
    for i in insts:
        e=[x for p in zip(i[1],i[5]) for x in p] if i[5] else list(i[1])
        if not i[5]:
            while len(e)>1 and e[-1]==e[-2]: e.pop()
        e=tuple(e)+(255,)
        if e not in envs: envs.append(e)
        refs.append('env%d'%envs.index(e))
    t+='\nin_lo: .db '+','.join('lo(%s)'%r for r in refs)+'\nin_hi: .db '+','.join('hi(%s)'%r for r in refs)
    for n,e in enumerate(envs): t+=db('env%d'%n,e)
    head='\nstart_lo: .db %s\nstart_hi: .db %s\nloop_lo: .db %s\nloop_hi: .db %s'
    zero=','.join('0'*6)
    code,_=assemble(t+head%((zero,)*4),ORG,{'MUS_IRQ':0xff63,'SONG2_BANK':BANK2})
    data,starts,loops=compress(chans[:4],ORG+len(code));data2,st2,lp2=compress(chans[4:],ORG2);starts+=st2;loops+=lp2
    assert ORG2+len(data2)<=0x8000
    j=lambda f,xs:','.join(str(f(x)) for x in xs)
    t+=head%(j(lambda v:v&255,starts),j(lambda v:v>>8,starts),j(lambda v:v&255,loops),j(lambda v:v>>8,loops))
    return t+db('song',data),data2


# ---------------------------------------------------------------- preview: PSG register log -> WAV
def render(log, path, seconds, cpu_hz=455 * 263 * 60, rate=32000):
    """log: [(cpu cycle, register 0-9, value)] as recorded by machine.Machine.psg_log."""
    import random
    rnd = random.Random(1)
    sel, main = 0, 0xff
    ch = [dict(per=0, ctl=0, bal=0xff, wave=[0] * 32, wi=0, pos=0.0, nz=0, nzv=0.0, nzpos=0.0) for _ in range(6)]
    t0 = log[0][0] if log else 0
    n = int(seconds * rate)
    out = bytearray()
    li = 0
    att = lambda steps15: 10 ** (-steps15 * 3 / 20)          # 3 dB per step of a 4-bit level
    for s in range(n):
        cyc = t0 + s * cpu_hz / rate
        while li < len(log) and log[li][0] <= cyc:
            _, r, v = log[li]; li += 1
            c = ch[sel]
            if r == 0: sel = v & 7 if v & 7 < 6 else sel
            elif r == 1: main = v
            elif r == 2: c['per'] = (c['per'] & 0xf00) | v
            elif r == 3: c['per'] = (c['per'] & 0xff) | (v & 15) << 8
            elif r == 4:
                if v & 0x40: c['wi'] = 0                       # DDA bit resets the wave write index
                c['ctl'] = v
            elif r == 5: c['bal'] = v
            elif r == 6:
                if not c['ctl'] & 0x80: c['wave'][c['wi']] = v & 31; c['wi'] = (c['wi'] + 1) & 31
            elif r == 7: c['nz'] = v
        acc = 0.0
        for i, c in enumerate(ch):
            vol = c['ctl'] & 31
            if not c['ctl'] & 0x80 or vol == 0: continue
            g = 10 ** (-(31 - vol) * 1.5 / 20) * att(15 - (main >> 4)) * att(15 - (c['bal'] >> 4))
            if i >= 4 and c['nz'] & 0x80:
                f = PSG_CLOCK / 64 / max(1, 32 - (c['nz'] & 31))
                c['nzpos'] += f / rate
                if c['nzpos'] >= 1: c['nzpos'] %= 1; c['nzv'] = rnd.choice((-1.0, 1.0))
                acc += c['nzv'] * g
            elif c['per']:
                c['pos'] = (c['pos'] + 32 * PSG_CLOCK / (32 * c['per']) / rate) % 32
                acc += (c['wave'][int(c['pos'])] - 15.5) / 15.5 * g
        out.append(max(0, min(255, int(128 + acc * 60))))
    with open(path, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(out)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, rate, rate, 1, 8)
                + b'data' + struct.pack('<I', len(out)) + bytes(out))


def player_preview(rom_path, output_path, first=2):
    """Call the actual assembled player once per video frame, then synthesize its PSG log."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from machine import Machine, CYC_LINE, LINES
    machine = Machine(open(rom_path, 'rb').read())
    machine.mpr[4] = BANK
    machine.cpu.irq_pending = None
    machine.psg_log = []
    frame_cycles = CYC_LINE * LINES
    def call(address):
        cpu = machine.cpu
        sentinel = 0x7ff0
        cpu.push(((sentinel-1) >> 8) & 255)
        cpu.push((sentinel-1) & 255)
        cpu.pc = address
        for _ in range(10000):
            if cpu.pc == sentinel: return
            cpu.step()
        raise RuntimeError("PSG player did not return")
    machine.cpu.y = first; call(ORG+3)
    frames = END if first else END - LOOP
    for frame in range(frames):
        machine.cpu.cycles = (frame+1)*frame_cycles
        call(ORG)
    seconds = (frames+1)/60
    render(machine.psg_log, output_path, seconds)
    print("%d actual PSG writes -> %s (%.1f s)" %
          (len(machine.psg_log), output_path, seconds))


if __name__ == '__main__':
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rom = sys.argv[1] if len(sys.argv)>1 else os.path.join(root, 'out', 'TOS.PCE')
    out = sys.argv[2] if len(sys.argv)>2 else os.path.join(root, 'out', 'musica.wav')
    player_preview(rom, out)

"""Animated boot splash player (bank 2, mapped at $6000 through MPR3; bank 13 stays at $c000).

Plays SPLASH.DAT from the card (XDP folder, or the root on cards without one): the first screen is
loaded into VRAM, then one packet per frame is streamed from the card. See tools/splash/encode.py for
the format. Any new button press ends it at any point, also while the first screen is loading.
Returns C=1, with nothing changed on the screen, if the file is missing, damaged or fragmented: the
caller then shows the still splash. RAM $3100-$38ff belongs to the browser's file list, which is
empty at boot; it is zeroed again before returning.
"""
BANK = 2
ORG = 0x6d00
END = 0x8000

SRC = r"""
BUF = $3100             ; one packet, up to 1 KB
SPLN = $3500            ; scroll splits: line, low and high byte, two sets of 96
SPLO = $35c0
SPHI = $3680
SAVE = $3740            ; BG palettes 0-5
STUB = $3800            ; tia src,dst,len / rts
V = $3810
NFR = V                 ; frames left (2)
NLD = V+2               ; sectors in the first screen
SPN = V+4               ; end of the split set on screen
SPI = V+5               ; next split
LASTV = V+6
PADS = V+7
MUSON = V+8
PREVN = V+9             ; sprites in the previous frame
NV = V+10               ; VRAM sectors of this packet
VI = V+11
FRM = V+12              ; frames shown (2)
CL = V+14               ; cluster being followed (4)
FSEC = V+18             ; FAT sector in BUF, relative (4)
FLBA = V+22             ; first FAT sector (4)
LEFT = V+26             ; bytes left (4)
STARTL = V+30           ; first sector of the file (4)
OLDF3 = V+34
BASE = V+35             ; the split set being prepared: 0 or 96
NEXTN = V+36            ; its end
CRAM_N = 96
INTRO_FRAMES = 528      ; the song's opening bars: skipping them jumps to the main riff

    jmp play

; ---------------------------------------------------------------- card
open_at:                ; start a multi-block read at LBA. C=1 on error
    jsr stop_stream
    jsr set_arg_lba
    lda #$52
    jsr sd_cmd
    cmp #$00
    bne oa_err
    jsr cs_low
    clc
    rts
oa_err:
    sec
    rts

token:                  ; wait for the next block and switch to auto-read. C=1 on error
    cly
    clx
tk_l:
    lda #$ff
    sta SD_DATA
    lda SD_DATA
    cmp #$fe
    beq tk_go
    dey
    bne tk_l
    dex
    bne tk_l
    sec
    rts
tk_go:
    lda SD_CTRL
    ora #$04
    sta SD_CTRL
    lda SD_DATA
    clc
    rts

block_end:              ; skip the CRC, leave auto-read
    lda SD_DATA
    lda SD_CTRL
    and #$03
    sta SD_CTRL
    clc
    rts

to_ram:                 ; next block -> BUF + A * 256. C=1 on error
    clc
    adc #hi(BUF)
    sta <$39
    stz <$38
    jsr token
    bcs tr_x
    cly
tr_1:
    lda SD_DATA
    sta [$38],y
    iny
    bne tr_1
    inc <$39
tr_2:
    lda SD_DATA
    sta [$38],y
    iny
    bne tr_2
    bra block_end
tr_x:
    rts

to_vram:                ; next block -> VRAM at the current MAWR
    jsr token
    bcs tr_x
    clx
tv_l:
    lda SD_DATA
    sta $0002
    lda SD_DATA
    sta $0003
    dex
    bne tv_l
    bra block_end

read_one:               ; one sector at LBA -> BUF
    jsr open_at
    bcs tr_x
    cla
    bra to_ram

; ---------------------------------------------------------------- the file
find:                   ; C=0: LBA = first sector, and the file is in one piece
    lda #$10
    sta WANT
    jsr di_rootcl
    bcs fd_x
    jsr di_scan
    bcc fd_dir          ; T = the XDP folder
    jsr di_rootcl
    bcs fd_x
fd_dir:
    jsr clus2lba
    lda #ROOT_SECTORS
    sta VI
fd_sec:
    jsr read_one
    bcs fd_x
    stz <$38
    lda #hi(BUF)
    sta <$39
fd_ent:
    lda [$38]
    beq fd_none         ; end of the folder
    cly
fd_nm:
    lda [$38],y
    cmp name,y
    bne fd_next
    iny
    cpy #11
    bne fd_nm
    lda [$38],y
    and #$18
    beq fd_hit
fd_next:
    clc
    lda <$38
    adc #32
    sta <$38
    bcc fd_ent
    inc <$39
    lda <$39
    cmp #hi(BUF)+2
    bne fd_ent
    jsr lba_inc
    dec VI
    bne fd_sec
fd_none:
    sec
fd_x:
    rts
fd_hit:
    ldy #28             ; size
    clx
fd_sz:
    lda [$38],y
    sta LEFT,x
    iny
    inx
    cpx #4
    bne fd_sz
    ldy #26
    lda [$38],y
    sta CL
    iny
    lda [$38],y
    sta CL+1
    ldy #20
    lda [$38],y
    sta CL+2
    iny
    lda [$38],y
    sta CL+3
    ldx #3              ; T is also our pointer: load it last
fd_cp:
    lda CL,x
    sta T,x
    dex
    bpl fd_cp
    jsr clus2lba
    ldx #3
fd_st:
    lda LBA,x
    sta STARTL,x
    lda FS_PART,x
    sta LBA,x
    dex
    bpl fd_st
    jsr read_one        ; boot sector: reserved sectors before the FAT
    bcs fd_x
    clc
    lda FS_PART
    adc BUF+14
    sta FLBA
    lda FS_PART+1
    adc BUF+15
    sta FLBA+1
    lda FS_PART+2
    adc #0
    sta FLBA+2
    lda FS_PART+3
    adc #0
    sta FLBA+3
    lda #$ff            ; no FAT sector in BUF yet
    sta FSEC+3
fc_loop:                ; one more cluster accounted for
    sec
    lda LEFT
    sbc FS_BPC
    sta LEFT
    lda LEFT+1
    sbc FS_BPC+1
    sta LEFT+1
    lda LEFT+2
    sbc FS_BPC+2
    sta LEFT+2
    lda LEFT+3
    sbc #0
    sta LEFT+3
    bcc fc_ok
    lda LEFT
    ora LEFT+1
    ora LEFT+2
    ora LEFT+3
    beq fc_ok
    jsr fat_next        ; must be followed by the next cluster number
    bcs fc_x
    inc CL
    bne fc_c
    inc CL+1
    bne fc_c
    inc CL+2
    bne fc_c
    inc CL+3
fc_c:
    cly
    clx
fc_cmp:
    lda [$38],y
    cpx #3
    bne fc_c3
    and #$0f
fc_c3:
    cmp CL,x
    bne fc_bad
    iny
    inx
    cpx #4
    bne fc_cmp
    bra fc_loop
fc_bad:
    sec
fc_x:
    rts
fc_ok:
    ldx #3
fc_l:
    lda STARTL,x
    sta LBA,x
    dex
    bpl fc_l
    clc
    rts

fat_next:               ; $38 = address of cluster CL's FAT entry in BUF
    lda CL              ; sector = cluster / 128
    asl a
    lda CL+1
    rol a
    sta T
    lda CL+2
    rol a
    sta T+1
    lda CL+3
    rol a
    sta T+2
    stz T+3
    ldx #3
fn_c:
    lda T,x
    cmp FSEC,x
    bne fn_read
    dex
    bpl fn_c
    bra fn_have
fn_read:
    clc
    lda T
    sta FSEC
    adc FLBA
    sta LBA
    lda T+1
    sta FSEC+1
    adc FLBA+1
    sta LBA+1
    lda T+2
    sta FSEC+2
    adc FLBA+2
    sta LBA+2
    lda T+3
    sta FSEC+3
    adc FLBA+3
    sta LBA+3
    jsr read_one
    bcs fn_x
fn_have:
    lda CL
    and #$7f
    stz <$39
    asl a
    asl a
    rol <$39
    sta <$38
    lda <$39
    adc #hi(BUF)
    sta <$39
    clc
fn_x:
    rts

; ---------------------------------------------------------------- playback
play:                   ; interrupts are off here
    jsr find
    bcs pl_no
    jsr open_at
    bcs pl_no
    cla
    jsr to_ram
    bcs pl_no
    ldx #9
pl_mg:
    lda BUF,x
    cmp magic,x
    bne pl_no
    dex
    bpl pl_mg
    ldx #3
pl_hd:
    lda BUF+10,x
    sta NFR,x
    dex
    bpl pl_hd
    bra pl_go
pl_no:
    jsr wipe
    sec
    rts
pl_go:
    lda <$f3
    sta OLDF3
    lda <$f5            ; is the music on?
    and #$10
    sta MUSON
    beq pl_quiet
    lda #1
    jsr mus_call        ; quiet while loading
pl_quiet:
    stz VCE_A           ; keep the text palettes for later
    stz VCE_AH
    clx
pl_sv:
    lda VCE_D
    sta SAVE,x
    lda VCE_DH
    sta SAVE+CRAM_N,x
    inx
    cpx #CRAM_N
    bne pl_sv
    jsr dark
    jsr no_sprites
    lda $2228           ; buttons already down do not count
    sta PADS
    ; screen and graphics: 8 sectors for the map, the rest from $0800
    ldx #$00
    cla
    jsr vram_w
    lda #8
    sta VI
pl_l1:
    jsr to_vram
    jcs pl_end
    dec VI
    bne pl_l1
    ldx #$00
    lda #$08
    jsr vram_w
    lda #$02            ; from here the interrupt handler restores this VDC register
    sta <$f7
    cli
    lda NLD
    sec
    sbc #8
    sta VI
pl_l2:
    jsr to_vram
    jcs pl_end
    jsr pressed
    jne pl_end
    dec VI
    bne pl_l2
    sei
    lda #lo(irq)
    sta $2202
    lda #hi(irq)
    sta $2203
    smb1 <$f5           ; our own VDC interrupt, which hands the vertical blank on to the OS
    smb2 <$f3           ; line interrupts on, at the next vertical blank
    lda $2241
    sta LASTV
    lda MUSON
    beq pl_nomus
    lda #2              ; the song from its first bar
    jsr mus_call
pl_nomus:
    cli

frame:
    cla
    jsr to_ram
    jcs pl_end
    lda BUF
    beq fr_v
    lda #2
    jsr to_ram
    jcs pl_end
fr_v:
    lda BUF+1           ; whole sectors for VRAM
    sta NV
    stz VI
fr_vl:
    lda VI
    cmp NV
    bcs fr_ready
    asl a
    tay
    ldx BUF+8,y
    lda BUF+9,y
    sei
    jsr vram_w
    cli
    jsr to_vram
    jcs pl_end
    inc VI
    bra fr_vl
fr_ready:
    jsr prepare
fr_wait:                ; the next vertical blank; no wait when we are late, so we catch up
    lda $2241
    cmp LASTV
    beq fr_wait
    inc LASTV
    jsr apply
    inc FRM
    bne fr_f
    inc FRM+1
fr_f:
    jsr pressed
    jne pl_end
    lda NFR
    bne fr_d
    dec NFR+1
fr_d:
    dec NFR
    lda NFR
    ora NFR+1
    bne frame

pl_end:                 ; put everything back as the OS left it
    sei
    rmb1 <$f5
    lda OLDF3
    sta <$f3
    st0 #$05
    sta $0002
    st0 #$06
    st1 #$00
    st2 #$00
    stz $220c
    stz $220d
    st0 #$07
    st1 #$00
    st2 #$00
    jsr dark
    jsr no_sprites
    lda MUSON           ; skipped during the opening bars: straight to the main riff
    beq pe_nomus
    lda FRM+1
    cmp #hi(INTRO_FRAMES)
    bcc pe_riff
    bne pe_nomus
    lda FRM
    cmp #lo(INTRO_FRAMES)
    bcs pe_nomus
pe_riff:
    cla
    jsr mus_call
pe_nomus:
    jsr font
    ldx #$00            ; blank text screen
    cla
    jsr vram_w
    ldx #$08
    cly
pe_bl:
    st1 #$80
    st2 #$00
    iny
    bne pe_bl
    dex
    bne pe_bl
    stz VCE_A
    stz VCE_AH
    clx
pe_pal:
    lda SAVE,x
    sta VCE_D
    lda SAVE+CRAM_N,x
    sta VCE_DH
    inx
    cpx #CRAM_N
    bne pe_pal
    jsr wipe
    clc
    rts

pressed:                ; Z=0 if a button went down since the last call
    lda $2228
    tax
    eor PADS
    stx PADS
    and PADS
    rts

wipe:                   ; the file list's RAM, zero as at boot
    stz BUF
    tii BUF,BUF+1,$7ff
    rts

dark:                   ; every palette the splash uses to black
    stz VCE_A
    stz VCE_AH
    ldx #CRAM_N
    jsr dk_l
    stz VCE_A
    lda #$01
    sta VCE_AH
    ldx #64
dk_l:
    stz VCE_D
    stz VCE_DH
    dex
    bne dk_l
    rts

no_sprites:
    ldx #$00
    lda #$7f
    jsr vram_w
    clx
ns_l:
    st1 #$00
    st2 #$00
    inx
    bne ns_l
    rts

font:                   ; the 128 text characters, as the OS draws them
    ldx #$00
    lda #$08
    jsr vram_w
    stz <$38
    lda #$c0
    sta <$39
    ldx #128
ft_c:
    cly
ft_r:
    lda [$38],y
    sta $0002
    eor #$ff
    sta $0003
    iny
    cpy #8
    bne ft_r
ft_z:
    st1 #$00
    st2 #$00
    dey
    bne ft_z
    clc
    lda <$38
    adc #8
    sta <$38
    bcc ft_n
    inc <$39
ft_n:
    dex
    bne ft_c
    rts

ptr_add:                ; $38 += A
    clc
    adc <$38
    sta <$38
    bcc pa_x
    inc <$39
pa_x:
    rts

prepare:                ; copy the splits and leave $38 at the palettes, before the vertical blank
    lda #lo(BUF+8)
    sta <$38
    lda #hi(BUF)
    sta <$39
    lda BUF+1
    asl a
    jsr ptr_add
    lda #lo(SPLN)
    ldx #hi(SPLN)
    jsr pr_copy
    lda #lo(SPLO)
    ldx #hi(SPLO)
    jsr pr_copy
    lda #lo(SPHI)
    ldx #hi(SPHI)
    jsr pr_copy
    lda BASE
    clc
    adc BUF+2
    sta NEXTN
    rts
pr_copy:                ; BUF+2 bytes from $38 to X:A + BASE
    clc
    adc BASE
    sta <$3a
    txa
    adc #0
    sta <$3b
    ldy BUF+2
    beq pr_x
pr_l:
    dey
    lda [$38],y
    sta [$3a],y
    cpy #0
    bne pr_l
    lda BUF+2
    jmp ptr_add
pr_x:
    rts

apply:                  ; the packet in BUF, during the vertical blank
    sei
    st0 #$07            ; scroll of the top line
    lda BUF+4
    sta $0002
    sta $220c
    lda BUF+5
    sta $0003
    sta $220d
    st0 #$06
    st1 #$00
    st2 #$00
    st0 #$02
    ldx BASE            ; the prepared splits
    stx SPI
    lda NEXTN
    sta SPN
    txa
    eor #96
    sta BASE
    cpx SPN
    beq ap_nospl
    lda SPLN,x
    tax
    jsr set_line
ap_nospl:
    lda #$e3            ; tia ... / rts in RAM: its source and length change
    sta STUB
    lda #$60
    sta STUB+7
    lda BUF+6
    beq ap_nopal
    sta VI
    lda #lo(VCE_D)
    sta STUB+3
    lda #hi(VCE_D)
    sta STUB+4
    lda #32
    sta STUB+5
    stz STUB+6
ap_pal:
    lda [$38]           ; palette number * 16
    stz TMP
    asl a
    asl a
    asl a
    asl a
    rol TMP
    sta VCE_A
    lda TMP
    sta VCE_AH
    lda #1
    jsr ptr_add
    jsr go_tia
    lda #32
    jsr ptr_add
    dec VI
    bne ap_pal
ap_nopal:
    lda #$02
    sta STUB+3
    stz STUB+4
    lda BUF+7
    beq ap_nobat
    sta VI
ap_bat:
    lda [$38]
    tax
    ldy #1
    lda [$38],y
    jsr vram_w
    iny
    lda [$38],y
    asl a
    sta STUB+5
    stz STUB+6
    lda #3
    jsr ptr_add
    jsr go_tia
    lda STUB+5
    jsr ptr_add
    dec VI
    bne ap_bat
ap_nobat:
    ldx #$00
    lda #$7f
    jsr vram_w
    lda BUF+3
    beq ap_nospr
    stz STUB+6
    asl a
    asl a
    asl a
    rol STUB+6
    sta STUB+5
    jsr go_tia
ap_nospr:
    lda PREVN           ; blank what the last frame used and this one does not
    sec
    sbc BUF+3
    beq ap_done
    bcc ap_done
    asl a
    asl a
    tax
ap_z:
    st1 #$00
    st2 #$00
    dex
    bne ap_z
ap_done:
    lda BUF+3
    sta PREVN
    cli
    rts

go_tia:                 ; copy from $38
    lda <$38
    sta STUB+1
    lda <$39
    sta STUB+2
    jmp STUB

set_line:               ; X = line: ask for an interrupt there
    st0 #$06
    txa
    clc
    adc #64
    sta $0002
    cla
    adc #0
    sta $0003
    st0 #$02
    rts

irq:
    pha
    phx
    phy
    lda $0000
    sta <$f6
    bbr2 <$f6,iq_noline
    ldx SPI
    st0 #$07
    lda SPLO,x
    sta $0002
    lda SPHI,x
    sta $0003
    inx
    stx SPI
    cpx SPN
    bcs iq_last
    lda SPLN,x
    tax
    jsr set_line
    bra iq_noline
iq_last:
    st0 #$06
    st1 #$00
    st2 #$00
iq_noline:
    bbs5 <$f6,iq_vbl
    lda <$f7
    sta $0000
    ply
    plx
    pla
    rti
iq_vbl:                 ; the OS's own handler, past its status read
    rmb2 <$f6
    jmp $e222

name:  .db "SPLASH  DAT"
magic: .db "XDPSPLASH1"
"""

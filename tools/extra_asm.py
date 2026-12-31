"""Extra code in bank 12 (mapped at $8000 by the OS; free from $8200 to $8fff).

Entry points (fixed, a jump table at ORG): see ENTRY.

game_nav: on the game screen, LEFT/RIGHT move to the previous/next game in the folder.
The browser's own variables (index, row, page start) are updated so "Carregar" loads the
new game and "Voltar" leaves the cursor on it.

The menu music lives in bank 3 (tools/music.py).
"""

ORG = 0x8200
END = 0x9000            # the default splash's last tiles start here
ENTRY = {'GAME_NAV': ORG, 'GO_PATH': ORG + 3, 'BACK_ARM': ORG + 6}

SRC = r'''
NIDX = $2057            ; target index (free while the game screen is up)
NKEY = $2046

    jmp game_nav
    jmp go_path
    jmp back_arm

; ---------------------------------------------------------------- folder path for favourites, recents and search
; The OS keeps the clusters of the open folders at $3b92 (64 x u32, entry 0 = root), the cursor of
; each one at $3c92 (u16) and the depth at $3d12. Rebuild it from the '..' entries of GDIR.
OSPATH = $3b92
OSCURS = $3c92
OSDEPTH = $3d12
OSROOT = $30ad          ; cluster of the root folder

go_path:                ; GDIR -> path; A = depth * 4 (the browser's path local, for hb_go)
    sei
    ldx #$03
gp_c:
    lda GDIR,x
    sta DCL,x
    dex
    bpl gp_c
    ldx #$fc            ; collected from the end of the table, deepest folder first
gp_l:
    lda DCL
    sta OSPATH,x
    sta T
    lda DCL+1
    sta OSPATH+1,x
    sta T+1
    lda DCL+2
    sta OSPATH+2,x
    sta T+2
    lda DCL+3
    sta OSPATH+3,x
    sta T+3
    phx
    jsr clus2lba
    jsr read_scr
    plx
    bcs gp_one
    phx
    ldx #$10            ; second directory entry (byte 32)
    lda #hi(SCR)
    jsr vram_r
    clx
gp_rd:
    lda $0002
    sta LINE,x
    inx
    lda $0003
    sta LINE,x
    inx
    cpx #$20
    bne gp_rd
    plx
    lda LINE            ; no '..': this is the root
    cmp #$2e
    bne gp_done
    lda LINE+1
    cmp #$2e
    bne gp_done
    lda LINE+26
    sta DCL
    lda LINE+27
    sta DCL+1
    lda LINE+20
    sta DCL+2
    lda LINE+21
    and #$0f
    sta DCL+3
    ora DCL+2
    ora DCL+1
    ora DCL
    beq gp_done         ; 0 = the root
    ldy #$03
gp_r:
    lda DCL,y
    cmp OSROOT,y
    bne gp_up
    dey
    bpl gp_r
    bra gp_done
gp_up:
    dex
    dex
    dex
    dex
    cpx #$c0            ; at most 15 levels
    jne gp_l
gp_one:                 ; unreadable or too deep: only the game's folder, so I leads to the root
    ldx #$fc
gp_done:
    ldy #$04
gp_m:
    lda OSPATH,x
    sta OSPATH,y
    iny
    inx
    bne gp_m
    tya
    sec
    sbc #$04
    pha
    lsr a
    lsr a
    sta BACKN
    dec a               ; the OS adds the last level itself
    sta OSDEPTH
    stz OSDEPTH+1
    ldx #$1f            ; cursors unknown: first item, then back_arm finds the folder
gp_z:
    stz OSCURS,x
    dex
    bpl gp_z
    lda #$02            ; start from the root
    sta CURDIR
    stz CURDIR+1
    stz CURDIR+2
    stz CURDIR+3
    lda #$01
    sta GSTATE
    lda <$f7
    sta $0000
    cli
    pla
    rts

back_arm:               ; I in the browser: after a jump, look for this folder in its parent
    lda OSDEPTH
    beq ba_ret
    cmp BACKN
    beq ba_go
    bcs ba_ret
ba_go:
    ldx #$03
ba_c:
    lda CURDIR,x
    sta GFILE,x
    dex
    bpl ba_c
    lda #$03
    sta GSTATE
ba_ret:
    rts

game_nav:               ; A = $80 LEFT / $20 RIGHT -> C=0 if another game was opened
    sta NKEY
    ldy #$0e            ; browser local: index of the selected entry
    lda [$00],y
    tax
    lda $3a63           ; entries in the folder (the OS shows at most 224)
    bne gn_max
    lda $3a62
    cmp #224
    bcc gn_cnt
gn_max:
    lda #224
gn_cnt:
    sta TMP
    lda NKEY
    and #$20
    beq gn_left
    inx
    cpx TMP
    bcs gn_no
    bra gn_try
gn_left:
    txa
    beq gn_no
    dex
gn_try:
    stx NIDX
    cla
    jsr os_open
    lda $3b68           ; folders have size 0: games never sit between folders, so stop there
    ora $3b69
    ora $3b6a
    ora $3b6b
    bne gn_file
    ldy #$0e            ; put the OS's "current file" back
    lda [$00],y
    tax
    cla
    jsr os_open
gn_no:
    sec
    rts
gn_file:
    lda NIDX            ; browser locals: index, row, page start
    ldy #$0e
    sta [$00],y
    iny
    cla
    sta [$00],y
    lda NIDX
    jsr div22
    ldy #$09
    sta [$00],y
    sta TMP
    lda NIDX
    sec
    sbc TMP
    ldy #$0b
    sta [$00],y
    ldx #$03
gn_fc:
    lda $3b64,x
    sta FILECL,x
    dex
    bpl gn_fc
    stz AART
    stz AFAV
    stz MSG+1
    lda FLAGS
    and #$02
    beq gn_ok
    sei
    jsr name_hash       ; cover and favourite state for the new game
    ldx #$03
gn_h:
    lda H,x
    sta SEL,x
    dex
    bpl gn_h
    jsr art_load
    bcs gn_noart
    inc AART
gn_noart:
    jsr fav_scan
    bcs gn_nofav
    lda FND_S
    cmp #$ff
    beq gn_nofav
    inc AFAV
gn_nofav:
    lda <$f7
    sta $0000
    cli
gn_ok:
    clc
    rts

name_hash:              ; H = hash of NAMEBUF, same rules as the bottom-bar hash and artpack.py
    stz H
    stz H+1
    stz H+2
    stz H+3
    clx
nh_l:
    lda NAMEBUF,x
    beq nh_done
    cpx #60
    bcs nh_done
    cmp #$21
    bcc nh_n
    cmp #$7f
    bcs nh_n
    cmp #$2e
    beq nh_n
    cmp #$61
    bcc nh_a
    cmp #$7b
    bcs nh_a
    sbc #$1f            ; carry clear: -$20
nh_a:
    clc
    adc H
    sta H
    lda H+1
    adc #$00
    sta H+1
    clc
    lda H+2
    adc H
    sta H+2
    lda H+3
    adc H+1
    sta H+3
nh_n:
    inx
    bra nh_l
nh_done:
    rts

'''

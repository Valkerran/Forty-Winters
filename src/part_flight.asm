; The flight: a landscape of columns, 160 x 84 cells, front to back in NSL depth steps.
; For every depth the REU holds the land already scaled for that distance, so one screen
; column is one byte: P, how far the land rises on the screen, and at half the resolution C,
; its colour pair with moonlight and haze in it. In the vertical blank the rows that the
; camera needs are fetched; the CPU then works out what is visible and draws it.
;
; Parameters each frame: +0 list address (3), +3 sleigh column, +4 row, +5 its picture
; (255 = none), +6/+7 aurora phases, +8 moon column, +9 moon row.
; The list has for every depth: address of P (3), address of C (3), K, 0;
; the land's row on the screen is K - P.
        .include "defs.inc"
        .include "../build/reumap.inc"
* = PART
        jmp start
        jmp start

NSL     = 40
GAP     = 200
CLEARB  = $ee                   ; the see-through byte in sprites
SPW     = 64                    ; sleigh: columns
SPH     = 55                    ; not 56: $3fff, which the VIC shows, has to stay 0
MOW     = 22                    ; moon
MOH     = 24

p       = $10
s       = $12
buf     = $14
yn      = $15
sl      = $16
cnt     = $18
have    = $19
w1      = $1a
w2      = $1b
t0      = $1c

; where the rows of a depth live
PAD     = (DATA + range(25)*160) .. (XCODE + range(12)*160) .. (PHIGH + range(NSL-37)*160)
PHIGH   = $e780
CROWS   = PHIGH+(NSL-37)*160           ; NSL * 80
LIST    = CROWS+NSL*80
YT      = LIST+NSL*8            ; first row already drawn, per column
SKYT    = $ff00-256             ; colours of the sky from the top down, with room to slide
        .cerror YT+160 > SKYT, "no room"

start   lda #0
        sta disp
        jsr e_vsync
        jsr e_clear
        #reuget SKYT, FLY_SKY, 248
        lda #$ff
        sta have
        ; the moon waits in the columns behind the sleigh
        lda #<FLY_MOON
        sta $df04
        lda #>FLY_MOON
        sta $df05
        lda #`FLY_MOON
        sta REUBANK
        sta $df06
        ldx #(>FB)+SPW
-       lda #GAP
        sta $df02
        stx $df03
        lda #MOH
        sta $df07
        lda #0
        sta $df08
        lda #$91
        sta $df01
        inx
        cpx #(>FB)+SPW+MOW
        bne -
        ldx #NSL-1              ; nothing is there yet: no row is in the REU's last bank
        lda #$ff
-       sta lpb,x
        sta lcbk,x
        dex
        bpl -
        lda #84
        sta buf
        lda #1
        jsr e_setmode
        lda #1
        sta disp

loop    jsr e_vsync
        lda buf
        eor #84
        sta buf
        beq +
        lda #1
        bne setb
+       lda #2
setb    jsr e_setmode
        jsr e_over
        bcc +
        rts
+       jsr e_patches
        jsr fetch
        jsr sprite
        jsr getsnow
        jsr waves
        jsr land
        jsr sky
        jsr stars
        lda PARBUF+8
        cmp #160
        bcs +
        jsr moon
+       lda PARBUF+5
        bmi +
        jsr sleigh
+       jsr flakes
        jmp loop

; --- the rows for this frame ---
fetch   lda PARBUF
        sta $df04
        lda PARBUF+1
        sta $df05
        lda PARBUF+2
        sta REUBANK
        sta $df06
        lda #0
        sta $df0a
        lda #<LIST
        sta $df02
        lda #>LIST
        sta $df03
        lda #<(NSL*8)
        sta $df07
        lda #>(NSL*8)
        sta $df08
        lda #$91
        sta $df01
        lda #0
        sta $df08
        ; only rows that are not there yet are copied (every write to a REU register takes
        ; as long as 63 other cycles)
        ldx #0
        ldy #0
fa      lda LIST+0,x
        cmp lpl,y
        bne newp
fb_     lda LIST+1,x
        cmp lph,y
        bne newp
fc      lda LIST+2,x
        cmp lpb,y
        beq nop_
newp
fd      lda LIST+0,x
        sta lpl,y
        sta $df04
fe      lda LIST+1,x
        sta lph,y
        sta $df05
ff      lda LIST+2,x
        sta lpb,y
        sta REUBANK
        sta $df06
        lda plo,y
        sta $df02
        lda phi,y
        sta $df03
        lda #160
        sta $df07
        lda #$91
        sta $df01
nop_
fg      lda LIST+3,x
        cmp lcl,y
        bne newc
fh      lda LIST+4,x
        cmp lch,y
        bne newc
fi      lda LIST+5,x
        cmp lcbk,y
        beq noc
newc
fj      lda LIST+3,x
        sta lcl,y
        sta $df04
fk      lda LIST+4,x
        sta lch,y
        sta $df05
fl      lda LIST+5,x
        sta lcbk,y
        sta REUBANK
        sta $df06
        lda clo,y
        sta $df02
        lda chi,y
        sta $df03
        lda #80
        sta $df07
        lda #$91
        sta $df01
noc     txa
        clc
        adc #8
        tax
        bne +
        lda #>(LIST+256)        ; second page of the list
        jsr setpage
+       iny
        cpy #NSL
        beq +
        jmp fa
+       lda #>LIST
setpage
        .for q in (fa, fb_, fc, fd, fe, ff, fg, fh, fi, fj, fk, fl)
        sta q+2
        .endfor
        rts
        .cerror (LIST & 255) > 248, "list crosses a page inside an entry"

plo     .byte <PAD
phi     .byte >PAD
clo     .byte <(CROWS + range(NSL)*80)
chi     .byte >(CROWS + range(NSL)*80)

; --- sleigh picture number PARBUF+5: 64 columns of 56 bytes in the free rows. One half (the
; team) comes in this frame, the other half (the sleigh) in the next: that is quick enough.
sprite  lda half
        bne _second
        lda PARBUF+5
        bmi _no
        cmp have
        beq _no
        sta have
        ldx #>FB
        lda #0
        beq _get
_second ldx #(>FB)+SPW/2
        lda #>(SPW/2*55)
_get    sta w1                  ; the half's place in the picture, high byte
        lda have                ; pictures are 4096 apart
        asl a
        asl a
        asl a
        asl a
        ora w1
        clc
        adc #>FLY_SLEIGH
        sta $df05
        lda #`FLY_SLEIGH        ; eight pictures: only the carry can change the bank
        adc #0
        sta REUBANK
        sta $df06
        lda #<FLY_SLEIGH + <(SPW/2*55)
        cpx #>FB
        bne +
        lda #<FLY_SLEIGH
+       sta $df04
        lda #0
        sta $df08
        ldy #$91
        lda #SPW/2
        sta w2
-       lda #GAP
        sta $df02
        stx $df03
        lda #SPH
        sta $df07
        sty $df01
        inx
        dec w2
        bne -
        lda half
        eor #1
        sta half
_no     rts
half    .byte 0
        .cerror <FLY_SLEIGH, "sleigh pictures must start on a page"
        .cerror SPH != 55, "see above"

; --- what the northern lights do to each column of the sky ---
waves   lda PARBUF+6
        sta w1
        lda PARBUF+7
        sta w2
        ldx #159
-       ldy w1
        lda SINE,y
        ldy w2
        clc
        adc SINE,y
        lsr a
        sta WAVE,x
        inc w1
        inc w1
        lda w2
        clc
        adc #5
        sta w2
        dex
        cpx #$ff
        bne -
        rts

; --- front to back ---
land    ldx #159
        lda #84
-       sta YT,x
        dex
        cpx #$ff
        bne -
        lda buf
        sta p
        lda #0
        sta sl
nexts   ldy sl
        lda plo,y
        sec
        sbc #96
        sta lp1+1
        lda phi,y
        sbc #0
        sta lp1+2
        sta lp1b+2
        lda lp1+1
        sta lp1b+1
        lda clo,y
        sec
        sbc #48
        sta lc+1
        lda chi,y
        sbc #0
        sta lc+2
        sta lcb+2
        lda lc+1
        sta lcb+1
        tya                     ; K
        asl a
        asl a
        asl a
        tax
        bcs +
        lda LIST+6,x
        jmp kset
+       lda LIST+262,x
kset    sta lk+1
        sta lkb+1
        sec
        ldx #96
lp                              ; carry is set here; two columns a round
lk      lda #0
lp1     sbc $ffff,x
        bcc lneg
lcm     cmp YT-96,x
        bcc lvis
next1   inx
lkb     lda #0
lp1b    sbc $ffff,x
        bcc lnegb
lcmb    cmp YT-96,x
        bcc lvisb
        inx
        bne lp
        jmp ldone
lneg    lda #0
        beq lcm                 ; always
lnegb   lda #0
        beq lcmb                ; always
lvis    sta yn                  ; carry is clear here: rows to fill, less one
        lda YT-96,x
        sbc yn
        tay
        lda entry,y
        sta lj+1
        txa                     ; carry is set
        adc #((>FB)-97) & 255
        sta p+1
        txa
        lsr a
        tay
lc      lda $ffff,y
        ldy YT-96,x
lj      jmp FILLA
filleda tya
        sta YT-96,x
        sec
        jmp next1
lvisb   sta yn
        lda YT-96,x
        sbc yn
        tay
        lda entry,y
        sta ljb+1
        txa
        adc #((>FB)-97) & 255
        sta p+1
        txa
        lsr a
        tay
lcb     lda $ffff,y
        ldy YT-96,x
ljb     jmp FILLB
filledb tya
        sta YT-96,x
        sec
        inx
        beq ldone
        jmp lp
ldone   inc sl
        lda sl
        cmp #NSL
        beq +
        jmp nexts
+       rts

; --- the sky above it ---
sky     ldx #159
_c      ldy YT,x
        beq _n
        txa
        clc
        adc #>FB
        sta p+1
        lda WAVE,x
        sta _t+1
        dey
_t      lda SKYT,y
        sta (p),y
        dey
        bpl _t
_n      dex
        cpx #$ff
        bne _c
        rts

stars   ldx #NSTAR-1
_s      ldy starc,x
        lda starr,x
        cmp YT,y
        bcs _n
        tya
        clc
        adc #>FB
        sta p+1
        ldy starr,x
        lda starb,x
        sta (p),y
_n      dex
        bpl _s
        rts

; --- snow that comes towards us: 55 flakes on paths that repeat after 128 frames.
; For each frame the REU has 64 bytes of columns and 64 of rows (255 = not there, bit 7 = near)
NFL     = 55
FCOL    = FB+$5a00+GAP          ; free rows of two pages
FROW    = FB+$5b00+GAP
getsnow lda #0
        sta $df08
        lda #<FCOL
        sta $df02
        lda #>FCOL
        sta $df03
        lda frame
        and #$7f
        lsr a
        tay
        lda #0
        ror a                   ; frame * 128
        sta $df04
        tya
        clc
        adc #>FLY_SNOW
        sta $df05
        lda #`FLY_SNOW
        sta REUBANK
        sta $df06
        ldx #NFL
        stx $df07
        lda #$91
        sta $df01
        lda #<FROW
        sta $df02
        lda #>FROW
        sta $df03
        lda $df04
        ora #64
        and #$c0
        sta $df04
        stx $df07
        lda #$91
        sta $df01
        rts

flakes  ldx #NFL-1
_f      lda FCOL,x
        cmp #160
        bcs _n
        adc #>FB
        sta p+1
        lda FROW,x
        bmi _big
        tay
        lda (p),y
        and #$f0
        ora #6
        sta (p),y
_n      dex
        bpl _f
        rts
_big    and #$7f
        tay
        lda #$66
        sta (p),y
        dex
        bpl _f
        rts

; --- sprites: free rows of page A+column -> picture, behind the land (moon) or in front ---
moon    clc
        adc #>FB
        sta _d+2
        lda #(>FB)+SPW
        sta _s+2
        lda buf
        clc
        adc PARBUF+9
        sta _d+1
        ldx PARBUF+8
_col    lda YT,x                ; rows of the moon that the land leaves free
        sec
        sbc PARBUF+9
        beq _skip
        bcc _skip
        cmp #MOH
        bcc +
        lda #MOH
+       tay
        dey
_s      lda FB+GAP,y
        cmp #CLEARB
        beq +
_d      sta FB,y
+       dey
        bpl _s
_skip   inc _s+2
        inc _d+2
        inx
        cpx #160
        bcs +
        lda _s+2
        cmp #(>FB)+SPW+MOW
        bne _col
+       rts

sleigh  lda PARBUF+3
        clc
        adc #>FB
        sta _d+2
        lda #>FB
        sta _s+2
        lda buf
        clc
        adc PARBUF+4
        sta _d+1
_col    ldy #SPH-1
_s      lda FB+GAP,y
        cmp #CLEARB
        beq +
_d      sta FB,y
+       dey
        bpl _s
        inc _d+2
        inc _s+2
        lda _s+2
        cmp #(>FB)+SPW
        bne _col
        rts

WAVE    .fill 160
        .include "../build/stars.inc"
        .cerror * > PHIGH, "flight code too long"

; --- behind the lists: what is in the slots now, and a column fill without a loop ---
* = YT+160
lpl     .fill NSL, 0
lph     .fill NSL, 0
lpb     .fill NSL, 255
lcl     .fill NSL, 0
lch     .fill NSL, 0
lcbk    .fill NSL, 255
entry   .byte (83 - range(84)) * 3
        .cerror * > FILLA, "no room"
FILLA   = $fa00
FILLB   = $fb00
* = FILLA
        .rept 84
        dey
        sta (p),y
        .endrept
        jmp filleda
* = FILLB
        .rept 84
        dey
        sta (p),y
        .endrept
        jmp filledb
        .cerror * > $fc00
* = $fc00
SINE    .byte 24 + 23.5 * sin(range(256) * 3.14159265 / 128)
        .cerror * > SKYT, "no room"

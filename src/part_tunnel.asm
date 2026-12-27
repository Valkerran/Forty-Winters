; A textured tunnel in 160 x 84 cells at 50 frames a second. The picture is symmetric in
; both directions, so the map of angles and depths covers a quarter of it; the map comes
; from the REU and may be another one every frame: the tunnel changes its shape.
; Each cell is two texture steps: angle and depth -> colour pair -> the same, darker with depth.
;
; Parameters each frame: +0 rotation, +1 depth offset, +2 map number, +3 bit 7: new texture.
; REU: TUN_TEX 32 pages texture (depth 0-31, angle 0-255), TUN_FOG 4 pages of darker
; colour pairs, TUN_FTAB 256 bytes depth -> 0-3, TUN_MAP maps of 160 * 42 bytes.
        .include "defs.inc"
        .include "../build/reumap.inc"
* = PART
        jmp start
        jmp start

GAP     = 200                   ; free rows of the frame buffer pages: the map
FOG     = XCODE                 ; 4 pages
FTAB    = XCODE+$400            ; depth -> fog page
VPAGE   = XCODE+$500            ; depth -> texture page, this frame
VBASE   = XCODE+$600            ; depth step -> texture page, two rounds
TEX0    = DATA                  ; 16 pages
TEX1    = $e800                 ; 16 pages

p       = $10
f       = $12
rot     = $14
roth    = $15
buf     = $16                   ; 0 or 84: the buffer being drawn
col     = $17
arg     = $18
u       = $19
rows    = $1a
src     = $1b                   ; 3 bytes

start   sta arg
        lda #0
        sta disp
        sta p
        sta f
        jsr e_vsync
        jsr e_clear
        #reuget TEX0, TUN_TEX, $1000
        #reuget TEX1, TUN_TEX+$1000, $1000
        #reuget FOG, TUN_FOG, $400
        #reuget FTAB, TUN_FTAB, $100
        ldx #0
-       lda FTAB,x              ; fog level -> page
        clc
        adc #>FOG
        sta FTAB,x
        txa
        and #$1f
        cmp #$10
        bcs +
        adc #(>TEX0)
        jmp _s
+       adc #(>TEX1)-$11
_s      sta VBASE,x
        inx
        bne -
        lda #84
        sta buf
        lda #1                  ; show A, draw B
        jsr e_setmode
        lda #1
        sta disp

loop    jsr e_vsync
        ; show what was drawn, draw into the other
        lda buf
        beq _wasa
        lda #0
        sta buf
        lda #2
        bne _set
_wasa   lda #84
        sta buf
        lda #1
_set    jsr e_setmode
        jsr e_over
        bcc +
        rts
+       jsr e_patches
        jsr getmap
        ; this frame's depth -> page table
        lda PARBUF+1
        sta _o+1
        ldx #0
-       txa
        lsr a
        clc
_o      adc #0
        tay
        lda VBASE,y
        sta VPAGE,x
        inx
        bne -
        lda PARBUF
        sta rot
        clc
        adc #128
        sta roth
        jsr draw
        jmp loop

; map number PARBUF+2: 160 columns of 42 bytes into the free rows
getmap  lda PARBUF+2
        cmp have
        bne +
        rts
+       sta have
        ; TUN_MAP + number * 8192 (maps are 6720 bytes, spaced 8 KB)
        lda #0
        sta $df0a
        sta src
        lda have
        sta src+1
        lda #0
        sta src+2
        .rept 5
        asl src+1
        rol src+2
        .endrept
        clc
        lda src+1
        adc #>TUN_MAP
        sta $df05
        lda src+2
        adc #`TUN_MAP
        sta REUBANK
        sta $df06
        lda #0
        sta $df08
        lda #42
        sta $df07
        lda #GAP
        sta $df02
        ; every write to a REU register takes as long as 63 other cycles, so this lets the
        ; "autoload" bring back length and row, and sets the rest only when it changes
        .cerror <TUN_MAP, "maps must start on a page"
        lda src+1
        adc #>TUN_MAP           ; carry is clear: the last addition gave a bank below 256
        sta src+1
        lda #0
        ldx #>FB
        ldy #$b1
-       sta $df04
        stx $df03
        sty $df01
        inx
        cpx #(>FB)+160
        beq +
        clc
        adc #42
        bcc -
        inc src+1
        pha
        lda src+1
        sta $df05
        pla
        jmp -
+       rts
have    .byte $ff

draw    lda #0
        sta col
dcol    ; self-modified addresses of this column pair
        lda col
        clc
        adc #>FB
        sta mu1+2
        sta mu2+2
        sta mu3+2
        sta mu4+2
        sta s1+2
        sta s3+2
        lda #(>FB)+159
        sec
        sbc col
        sta mv+2
        sta s2+2
        sta s4+2
        ; upper rows count up, lower rows down: store addresses
        lda buf
        sta s1+1
        sta s2+1
        sta s3+1
        sta s4+1
        ldx #41
dcell
mv      ldy FB+GAP,x            ; depth
        lda VPAGE,y
        sta p+1
        lda FTAB,y
        sta f+1
        clc
mu1     lda FB+GAP,x            ; angle, four times
        adc rot
        tay
        lda (p),y
        tay
        lda (f),y
s1      sta FB,x
        sec
        lda rot
mu2     sbc FB+GAP,x
        tay
        lda (p),y
        tay
        lda (f),y
        ldy mirror,x            ; the lower ones go to row 83 - x
s3      sta FB,y
        clc
mu3     lda FB+GAP,x
        adc roth
        tay
        lda (p),y
        tay
        lda (f),y
        ldy mirror,x
s4      sta FB,y
        sec
        lda roth
mu4     sbc FB+GAP,x
        tay
        lda (p),y
        tay
        lda (f),y
s2      sta FB,x
        dex
        bpl dcell
        inc col
        lda col
        cmp #80
        beq +
        jmp dcol
+
        rts
        .align 256
mirror  .byte 83 - range(42)
        .cerror * > TEX1, "tunnel code too long"

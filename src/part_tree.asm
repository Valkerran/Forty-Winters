; The finale: a still picture with a turning tree of 1024 lights over it, and fireworks.
; Every light is a point on a cone, given by angle, radius, row and colours. The CPU turns
; it, projects it, plots it, and keeps the pixel that was there, to put it back next frame.
;
; REU: TREE_PTS 5 blocks of 1024 bytes: angles, radius table pages, radius table offsets,
; rows, colours (low nibble in front, high nibble at the back).
; Parameters each frame: +0 turn, +1 axis (pixel), +2 banks of 256 lights shown (0-4),
; +3/4/5 and +7/8/9 addresses of this frame's two lists of sparks: count, then column, row, colour,
; +6 first row of the tree that is lit (it grows from the ground).
        .include "defs.inc"
        .include "../build/reumap.inc"
* = PART
        jmp start
        jmp start

par     = $10                   ; scene block: picture address
p       = $20
turn    = $22
t       = $23
grown   = $24
bankn   = $25
axis    = $26
ang     = $27
xp      = $28
bk      = $29
q       = $2a

dma     .macro c64, len         ; from where the last transfer ended
        lda #<(\c64)
        sta $df02
        lda #>(\c64)
        sta $df03
        lda #<(\len)
        sta $df07
        lda #>(\len)
        sta $df08
        lda #$91
        sta $df01
        .endm

ANG     = DATA                  ; four pages each
RHI     = DATA+$400
RLO     = DATA+$800
ROWP    = DATA+$c00
COLP    = XCODE
SAVB    = XCODE+$400            ; the byte that was there
SAVC    = $f000                 ; its page, 0 = nothing plotted
SAVR    = $f800                 ; its row
SAVB2   = $e400                 ; and the byte in the row under it
SPS0    = $fc00                 ; sparks: what was under them
SPS1    = $f500
SPK0    = $fd00                 ; sparks of this frame
SPK1    = $fe00

loop    jsr e_vsync
        #unspark SPS1
        #unspark SPS0
        jsr untree
        jsr e_over
        bcc +
        rts
+       jsr e_patches
        lda PARBUF+3
        sta $df04
        lda PARBUF+4
        sta $df05
        lda PARBUF+5
        sta REUBANK
        sta $df06
        #dma SPK0, 256
        lda PARBUF+7
        sta $df04
        lda PARBUF+8
        sta $df05
        lda PARBUF+9
        sta REUBANK
        sta $df06
        #dma SPK1, 256
        jsr tree
        #sparks SPK0, SPS0
        #sparks SPK1, SPS1
        jmp loop


; --- the tree ---
tree    lda PARBUF+2
        bne +
        rts
+       sta bankn
        lda PARBUF
        sta turn
        lda PARBUF+6
        sta grown
        lda PARBUF+1
        sta axis
        lda #0
        sta bk
bank    lda bk                  ; the pages of this bank
        clc
        adc #>ANG
        sta ta+2
        adc #4
        sta th+2
        sta th2+2
        adc #4
        sta to+2
        sta to2+2
        adc #4
        sta tw+2
        lda bk
        adc #>COLP
        sta tc+2
        adc #4
        sta ts+2
        lda bk
        adc #>SAVC
        sta tv+2
        sta tv2+2
        adc #8
        sta tr+2
        lda bk
        clc
        adc #>SAVB2
        sta ts3+2
        sta ts4+2
        ldx #0
tw      lda ROWP,x
        cmp grown
        bcs +
        jmp toff
+       sta p
ta      lda ANG,x
        clc
        adc turn
        sta ang
        tay
        ; sideways: sin(angle) * radius from a table
to      lda RLO,x
        ora FOLD,y
        sta xl+1
th      lda RHI,x
        sta xl+2
xl      lda XT
        cpy #128
        bcs +
        adc axis
        jmp _x
+       eor #$ff
        sec
        adc axis
_x      sta xp
        ; towards us: cos(angle) * radius / 4 moves it down the screen, or up
        tya
        clc
        adc #64
        tay
to2     lda RLO,x
        ora FOLD,y
        sta yl+1
th2     lda RHI,x
        sta yl+2
yl      lda XT
        lsr a
        lsr a
        cpy #128
        bcs tback
        adc p
        sta p
tc      lda COLP,x
        and #$0f
        jmp tput
tback   eor #$ff
        adc p                   ; carry is set
        sta p
        lda tc+2
        sta _tb+2
_tb     lda COLP,x
        lsr a
        lsr a
        lsr a
        lsr a
tput    sta t
        lda p
tr      sta SAVR,x
        lda xp
        lsr a
        bcs todd
        adc #>FB
tv      sta SAVC,x
        sta p+1
        ldy #0
        lda (p),y
ts      sta SAVB,x
        and #$f0
        ora t
        sta (p),y
        iny
        lda (p),y
ts3     sta SAVB2,x
        and #$f0
        ora t
        sta (p),y
        inx
        beq +
        jmp tw
+       jmp tnext
todd    adc #(>FB)-1
        sta p+1
tv2     sta SAVC,x
        lda ts+2
        sta _s2+2
        ldy #0
        lda (p),y
_s2     sta SAVB,x
        ldy t
        and #$0f
        ora SHL4,y
        ldy #0
        sta (p),y
        iny
        lda (p),y
ts4     sta SAVB2,x
        ldy t
        and #$0f
        ora SHL4,y
        ldy #1
        sta (p),y
        inx
        beq tnext
        jmp tw
tnext   inc bk
        dec bankn
        beq +
        jmp bank
+       rts
toff    inx
        beq tnext
        jmp tw

; put back what was behind the lights, last one first
untree
        .bfor b in 3, 2, 1, 0
        ldx #255
        ldy #0
_l      lda SAVC+b*256,x
        beq _n
        sta p+1
        lda SAVR+b*256,x
        sta p
        iny
        lda SAVB2+b*256,x
        sta (p),y
        dey
        lda SAVB+b*256,x
        sta (p),y
        tya
        sta SAVC+b*256,x
_n      dex
        cpx #255
        bne _l
        .endfor
        rts

; --- fireworks ---
sparks  .macro list, save
        lda \list
        sta \save
        beq _r
        sta t
        ldx #1
        ldy #0
_l      lda \list,x             ; column
        clc
        adc #>FB
        sta p+1
        sta \save,x
        lda \list+1,x           ; row
        sta p
        sta \save+1,x
        lda (p),y
        sta \save+2,x
        sta q
        lda \list+2,x           ; a nibble alone is one pixel
        cmp #$10
        bcc _left
        and #$0f
        beq _right
        lda \list+2,x
        bne _put
_left   sta xp
        lda q
        and #$f0
        ora xp
        jmp _put
_right  lda q
        and #$0f
        ora \list+2,x
_put    sta (p),y
        inx
        inx
        inx
        dec t
        bne _l
_r
        .endm

unspark .macro save
        lda \save
        beq _r
        sta t
        asl a
        clc
        adc \save
        tax                     ; 1 + (n-1)*3 is the last one
        dex
        dex
        ldy #0
_l      lda \save,x
        sta p+1
        lda \save+1,x
        sta p
        lda \save+2,x
        sta (p),y
        dex
        dex
        dex
        dec t
        bne _l
        sty \save
_r
        .endm

SHL4    .byte range(16) << 4
        .cerror * > SAVB2, "tree code too long"
* = $e800
; 32 radii of 3 pixels each step, a quarter turn in 64 steps
XT      .for r in range(32)
        .byte floor(r*3 * sin((range(64) + 0.5) * 3.14159265 / 128) + 0.5)
        .endfor
* = $f400
FOLD    .byte range(64), 63 - range(64), range(64), 63 - range(64)
* = $f600                       ; between the tables: what runs only once
start   sta par                 ; the picture: scene block number A
        lda #0
        sta par+1
        ldx #6
-       asl par
        rol par+1
        dex
        bne -
        clc
        lda par
        adc #<REU_SCENES
        sta $df04
        lda par+1
        adc #>REU_SCENES
        sta $df05
        lda #`REU_SCENES
        adc #0
        sta REUBANK
        sta $df06
        lda #0
        sta $df0a
        #dma par, 16
        lda #0
        sta disp
        jsr e_vsync
        lda par
        ldx par+1
        ldy par+2
        jsr e_loadpic
        #reuget DATA, TREE_PTS, $1000
        #dma COLP, $400
        ldx #0
        txa
-       sta SAVC,x
        sta SAVC+$100,x
        sta SAVC+$200,x
        sta SAVC+$300,x
        inx
        bne -
        sta SPS0
        sta SPS1
        jsr e_setmode
        lda #1
        sta disp

        jmp loop
        .cerror * > SAVR

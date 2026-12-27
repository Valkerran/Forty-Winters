; A still picture with up to 512 particles (snow, dust, sparks) over it, and patches.
; Everything about the scene comes from a 64-byte block at REU_SCENES + argument * 64:
;   +0 picture (3), +3 particle block (3), +6 banks of 256 particles (0-2),
;   +7 wind table (3): 256 signed 8.8 values, +10 display on after n frames
        .include "defs.inc"
        .include "../build/reumap.inc"
* = PART
        jmp scene
        jmp scene

par     = $10                   ; the parameter block's first 16 bytes
ptr     = $20
cnt     = $22
wl      = $23
wh      = $24
t       = $25
bank0   = DATA                  ; two banks of ten pages
bank1   = DATA+$a00             ; six pages here, the rest in XCODE

; page addresses of a bank's arrays
arr     .sfunction b, n, ((b == 0) ? (DATA + n*256) : ((n < 6) ? (DATA + $a00 + n*256) : (XCODE + (n-6)*256)))

scene   sta par
        lda #0                  ; REU_SCENES + A * 64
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
        lda #<par
        sta $df02
        lda #0
        sta $df03
        sta $df08
        sta $df0a
        lda #16
        sta $df07
        lda #$91
        sta $df01
        ; load everything behind a dark screen
        lda #0
        sta disp
        jsr e_vsync
        lda par
        ldx par+1
        ldy par+2
        jsr e_loadpic
        lda par+6
        beq _nopart
        lda par+3
        sta $df04
        lda par+4
        sta $df05
        lda par+5
        sta REUBANK
        sta $df06
        #reucont arr(0,0), $a00
        #reucont arr(1,0), $600
        #reucont arr(1,6), $400
_nopart lda par+7
        sta $df04
        lda par+8
        sta $df05
        lda par+9
        sta REUBANK
        sta $df06
        #reucont wind, 512
        lda #0
        jsr e_setmode
        lda #0
        sta drawn
        lda #1
        sta disp
loop    jsr e_vsync
        jsr erase
        jsr e_over
        bcs done
        jsr e_patches
        ldx frame               ; this frame's wind
        lda wind,x
        sta wl
        lda wind+256,x
        sta wh
        lda par+6
        beq loop
        jsr move0
        lda par+6
        cmp #2
        bcc +
        jsr move1
+       lda #1
        sta drawn
        jmp loop
done    rts
drawn   .byte 0

reucont .macro c64, len         ; goes on from the REU address of the last transfer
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

; arrays: 0 xl, 1 xh (byte column), 2 yl, 3 yh, 4 vxl, 5 vxh, 6 vyl, 7 vyh,
;         8 colour (both nibbles; bit 7..4 = 0 for a particle one pixel big), 9 saved byte
; A big particle is 2 x 2 pixels, which is a whole byte in two rows; it saves only one
; row because the row under it is saved in the same way in `save2`.
mover   .macro b
        ldy #0                  ; y = particle
_p      clc
        lda arr(\b,0),y
        adc arr(\b,4),y
        sta t
        lda arr(\b,1),y
        adc arr(\b,5),y
        tax
        clc
        lda t
        adc wl
        sta arr(\b,0),y
        txa
        adc wh
        cmp #160
        bcc _xok
        cmp #208
        bcs _left
        sbc #159                ; carry is clear: - 160
        jmp _xok
_left   adc #159                ; carry is set: + 160
_xok    sta arr(\b,1),y
        clc
        adc #>FB
        sta ptr+1
        clc
        lda arr(\b,2),y
        adc arr(\b,6),y
        sta arr(\b,2),y
        lda arr(\b,3),y
        adc arr(\b,7),y
        cmp #SUBROW-1
        bcc _yok
        cmp #212
        lda #0
        bcc _yok
        lda #SUBROW-2
_yok    sta arr(\b,3),y
        sta ptr
        ldx #0
        lda (ptr,x)
        sta arr(\b,9),y
        lda arr(\b,8),y
        cmp #$10
        bcs _big
        ; one pixel: left (low nibble) or right by the top bit of the fraction
        sta t
        lda arr(\b,0),y
        bmi _right
        lda (ptr,x)
        and #$f0
        ora t
        sta (ptr,x)
        iny
        bne _p
        rts
_right  ldx t
        lda shl4,x
        sta t
        ldx #0
        lda (ptr,x)
        and #$0f
        ora t
        sta (ptr,x)
        iny
        bne _pj
        rts
_big    sta (ptr,x)
        iny
        beq _end
_pj     jmp _p
_end    rts
        .endm

eraser  .macro b
        ldy #255
        ldx #0
-       lda arr(\b,1),y
        clc
        adc #>FB
        sta ptr+1
        lda arr(\b,3),y
        sta ptr
        lda arr(\b,9),y
        sta (ptr,x)
        dey
        cpy #255
        bne -
        .endm

move0   #mover 0
move1   #mover 1
erase   lda drawn
        beq _r
        lda par+6
        cmp #2
        bcc +
        #eraser 1
+       #eraser 0
_r      rts
shl4    .byte range(16) << 4
        .align 256
wind    .fill 512
        .cerror * > $ff00

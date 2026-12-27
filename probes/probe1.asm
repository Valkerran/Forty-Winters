; Hardware probe: results at $C000. Run on a C64 Ultimate with the demo settings.
        .cpu "6502"
* = $0801
        .word (+), 10
        .byte $9e
        .text "2061", 0
+       .word 0
RES = $c000
start   sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35
        sta $01
        lda #0
        ldx #0
-       sta RES,x
        sta RES+$100,x
        sta RES+$200,x
        inx
        bne -
        lda #$0f
        sta $d031
; wait until turbo arrives: count loop passes over 8 raster lines
        ldx #0
        stx $fb
wturbo  lda #$40
-       cmp $d012
        bne -
        ldx #0
        ldy #0
_c      inx
        bne +
        iny
+       lda $d012
        cmp #$48
        bne _c
        sty RES+0
        stx RES+1
        cpy #4
        bcs fast
        inc $fb
        bne wturbo
        inc $fc
        lda $fc
        cmp #3
        bne wturbo
fast    lda $d031
        sta RES+2
        lda $d030
        sta RES+3
        lda $df21
        sta RES+4               ; sampler version
        lda $df20
        sta RES+5
        lda $df1d
        sta RES+6               ; UCI id
        lda $df1c
        sta RES+7
; screen off for timing tests
        lda #0
        sta $d011
        jsr vwait
        jsr vwait
; --- timing loops: 256 passes of 16 unrolled ops, phi2 count in result words at +$10
opt     .bfor op in range(8)
        jsr vwait
        jsr tstart
        ldx #0
lp      .rept 16
        .switch op
        .case 0
        sta $c800
        .case 1
        sta $d021
        .case 2
        sta $d020
        .case 3
        sta $d400
        .case 4
        lda $d012
        .case 5
        lda $dd04
        .case 6
        sta $d000
        .case 7
        sta $d200
        .endswitch
        .endrept
        inx
        beq +
        jmp lp
+       jsr tstop
        sta RES+$10+op*2
        sty RES+$11+op*2
        .endfor
; --- REU: 4096 bytes C64->REU ->C64
        lda #0
        sta $df0a
        sta $df02
        sta $df04
        sta $df05
        sta $df07
        lda #$fe
        sta $df06
        lda #$20
        sta $df03
        lda #$10
        sta $df08
        jsr vwait
        jsr tstart
        lda #$90
        sta $df01
        jsr tstop
        sta RES+$30
        sty RES+$31
        lda #0
        sta $df02
        sta $df04
        sta $df05
        sta $df07
        lda #$20
        sta $df03
        lda #$10
        sta $df08
        jsr vwait
        jsr tstart
        lda #$91
        sta $df01
        jsr tstop
        sta RES+$32
        sty RES+$33
; one byte transfer overhead
        lda #0
        sta $df02
        sta $df04
        sta $df05
        lda #1
        sta $df07
        lda #0
        sta $df08
        lda #$20
        sta $df03
        jsr tstart
        lda #$91
        sta $df01
        jsr tstop
        sta RES+$34
        sty RES+$35
; --- UCI: control target identify
        ldx #0
        ldy #cmd_id_e-cmd_id
        jsr uci
        .fill 0
        ldx #0
-       lda resp,x
        sta RES+$40,x
        lda stat,x
        sta RES+$60,x
        inx
        cpx #$20
        bne -
; get palette
        ldx #cmd_gp-cmds
        ldy #2
        jsr uci
        ldx #0
-       lda resp,x
        sta RES+$80,x
        inx
        cpx #48
        bne -
        ldx #0
-       lda stat,x
        sta RES+$b0,x
        inx
        cpx #$10
        bne -
; set palette colour, timed
        ldx #cmd_pc-cmds
        ldy #6
        jsr vwait
        jsr tstart
        ldx #cmd_pc-cmds
        ldy #6
        jsr uci
        jsr tstop
        sta RES+$c0
        sty RES+$c1
        ldx #0
-       lda stat,x
        sta RES+$d0,x
        inx
        cpx #$10
        bne -
; set whole palette (same as read), timed over 16 calls
        jsr tstart32
        lda #16
        sta $f9
_sp     ldx #cmd_sp-cmds
        ldy #50
        jsr uci
        dec $f9
        bne _sp
        jsr tstop
        sta RES+$c2
        sty RES+$c3
        lda t32
        sta RES+$c4
        ldx #cmd_rp-cmds
        ldy #2
        jsr uci
; --- LED window: write & read back
        lda #$40
        sta $d2fe
        ldx #0
-       txa
        sta $d203,x
        inx
        cpx #8
        bne -
        ldx #0
-       lda $d203,x
        sta RES+$e0,x
        lda $d003,x
        sta RES+$e8,x
        inx
        cpx #8
        bne -
        lda #$5a
        sta RES+$ff
        lda #$1b
        sta $d011
        lda #6
        sta $d021
        lda #14
        sta $d020
halt    jmp halt

vwait   lda #250
-       cmp $d012
        bne -
        lda #251
-       cmp $d012
        bne -
        rts
tstart  php
        lda #$ff
        sta $dd04
        sta $dd05
        sta t32
        lda #$11
        sta $dd0e
        plp
        rts
tstart32
        lda #$ff
        sta $dd04
        sta $dd05
        sta $dd06
        sta $dd07
        lda #$51                ; B counts A underflows
        sta $dd0f
        lda #$11
        sta $dd0e
        rts
tstop   lda #0
        sta $dd0e               ; stop
        lda $dd06
        eor #$ff
        sta t32
        lda $dd05
        eor #$ff
        tay
        lda $dd04
        eor #$ff
        rts
t32     .byte 0

; X = offset in cmds, Y = length
uci     sty $f8
-       lda $df1c
        and #$30
        bne -
-       lda cmds,x
        sta $df1d
        inx
        dec $f8
        bne -
        lda #1
        sta $df1c
-       lda $df1c
        and #$30
        cmp #$10
        beq -
        ldx #0
_d      bit $df1c
        bpl _ds
        lda $df1e
        sta resp,x
        inx
        bne _d
_ds     ldx #0
_s      bit $df1c
        bvc _se
        lda $df1f
        sta stat,x
        inx
        bne _s
_se     lda #0
        sta stat,x
        lda #2
        sta $df1c
-       lda $df1c
        and #$32
        bne -
        rts
cmds
cmd_id  .byte 4, 1
cmd_id_e
cmd_gp  .byte 4, $51
cmd_pc  .byte 4, $53, 6, $10, $20, $80
cmd_rp  .byte 4, $54
cmd_sp  .byte 4, $52
        .for i in range(48)
        .byte i*5
        .endfor
        .align 256
resp    .fill 256
stat    .fill 256

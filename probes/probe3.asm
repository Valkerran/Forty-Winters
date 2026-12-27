; made by hand from a list of snippets; see NAMES in tools/costs.py
; Probe 3: what does each kind of instruction really cost at 64 MHz?
; Every test runs its snippet 64 x 64 times; the result is phi2 cycles, 16 bit, from $c000.
        .cpu "6502i"
* = $0801
        .word (+), 10
        .byte $9e
        .text "2061", 0
+       .word 0
RES = $c000
P1 = $fb
P2 = $fd
N1 = $02
start   sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35
        sta $01
        lda #$0f
        sta $d031
        ldx #250
-       lda #200
_a      cmp $d012
        bne _a
_b      cmp $d012
        beq _b
        dex
        bne -
        lda #$0b
        sta $d011
        lda #<$c900
        sta P1
        lda #>$c900
        sta P1+1
        lda #<$a000
        sta P2
        lda #>$a000
        sta P2+1
        lda #0
        sta $df0a
        sta $df04
        sta $df05
        sta $df06
        sta $df08
        lda #<$c900
        sta $df02
        lda #>$c900
        sta $df03
        ldx #0
        ldy #0
        jsr begin
t0
        .for q in range(64)
        nop
        .endfor
        dec cnt
        beq x0
        jmp t0
x0     ldx #0
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t1
        .for q in range(64)
        lda #0
        .endfor
        dec cnt
        beq x1
        jmp t1
x1     ldx #2
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t2
        .for q in range(64)
        lda $c900
        .endfor
        dec cnt
        beq x2
        jmp t2
x2     ldx #4
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t3
        .for q in range(64)
        lda $c900,x
        .endfor
        dec cnt
        beq x3
        jmp t3
x3     ldx #6
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t4
        .for q in range(64)
        lda $a000,x
        .endfor
        dec cnt
        beq x4
        jmp t4
x4     ldx #8
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t5
        .for q in range(64)
        sta $c900
        .endfor
        dec cnt
        beq x5
        jmp t5
x5     ldx #10
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t6
        .for q in range(64)
        sta $c900,x
        .endfor
        dec cnt
        beq x6
        jmp t6
x6     ldx #12
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t7
        .for q in range(64)
        sta $a000,x
        .endfor
        dec cnt
        beq x7
        jmp t7
x7     ldx #14
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t8
        .for q in range(64)
        sta (P1),y
        .endfor
        dec cnt
        beq x8
        jmp t8
x8     ldx #16
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t9
        .for q in range(64)
        sta (P2),y
        .endfor
        dec cnt
        beq x9
        jmp t9
x9     ldx #18
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t10
        .for q in range(64)
        lda (P1),y
        .endfor
        dec cnt
        beq x10
        jmp t10
x10     ldx #20
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t11
        .for q in range(64)
        inc $c900
        .endfor
        dec cnt
        beq x11
        jmp t11
x11     ldx #22
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t12
        .for q in range(64)
        inc N1
        .endfor
        dec cnt
        beq x12
        jmp t12
x12     ldx #24
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t13
        .for q in range(64)
        lda N1
        .endfor
        dec cnt
        beq x13
        jmp t13
x13     ldx #26
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t14
        .for q in range(64)
        sta N1
        .endfor
        dec cnt
        beq x14
        jmp t14
x14     ldx #28
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t15
        .for q in range(64)
        pha
        pla
        .endfor
        dec cnt
        beq x15
        jmp t15
x15     ldx #30
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t16
        .for q in range(64)
        jsr back
        .endfor
        dec cnt
        beq x16
        jmp t16
x16     ldx #32
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t17
        .for q in range(64)
        beq +
+
        .endfor
        dec cnt
        beq x17
        jmp t17
x17     ldx #34
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t18
        .for q in range(64)
        sta $d021
        .endfor
        dec cnt
        beq x18
        jmp t18
x18     ldx #36
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t19
        .for q in range(64)
        sta $df02
        .endfor
        dec cnt
        beq x19
        jmp t19
x19     ldx #38
        jsr finish
        lda #<$c900
        sta $df02
        ldx #0
        ldy #0
        jsr begin
t20
        .for q in range(64)
        lda $d012
        .endfor
        dec cnt
        beq x20
        jmp t20
x20     ldx #40
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t21
        .for q in range(64)
        inx
        .endfor
        dec cnt
        beq x21
        jmp t21
x21     ldx #42
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t22
        .for q in range(64)
        sbc $a000,x
        bcc +
+
        cmp $c900,x
        bcc +
+
        inx
        .endfor
        dec cnt
        beq x22
        jmp t22
x22     ldx #44
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t23
        .for q in range(64)
        dey
        sta (P2),y
        cpy N1
        bne +
+
        .endfor
        dec cnt
        beq x23
        jmp t23
x23     ldx #46
        jsr finish
        lda #1
        sta $df07
        ldx #0
        ldy #0
        jsr begin
t24
        .for q in range(8)
        jsr dma1
        .endfor
        dec cnt
        beq x24
        jmp t24
x24     ldx #48
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t25
        .for q in range(8)
        jsr dma80
        .endfor
        dec cnt
        beq x25
        jmp t25
x25     ldx #50
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t26
        .for q in range(8)
        jsr dma160
        .endfor
        dec cnt
        beq x26
        jmp t26
x26     ldx #52
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t27
        .for q in range(64)
        sta $d418
        .endfor
        dec cnt
        beq x27
        jmp t27
x27     ldx #54
        jsr finish
        ldx #0
        ldy #0
        jsr begin
t28
        .for q in range(8)
        lda $dd06
        .endfor
        dec cnt
        beq x28
        jmp t28
x28     ldx #56
        jsr finish
        lda #$5a
        sta RES+255
        lda #$1b
        sta $d011
-       inc $d020
        jmp -
back    rts
dma1    lda #1
        .byte $2c
dma80   lda #80
        .byte $2c
dma160  lda #160
        sta $df07
        lda #$b1                ; with autoload: address and length come back
        sta $df01
        rts
cnt     .byte 0
begin   lda #64
        sta cnt
        lda #$ff
        sta $dd04
        sta $dd05
        lda #$11
        sta $dd0e
        lda #0
        rts
finish  lda #0
        sta $dd0e
        sec
        lda #$ff
        sbc $dd04
        sta RES,x
        lda #$ff
        sbc $dd05
        sta RES+1,x
        rts

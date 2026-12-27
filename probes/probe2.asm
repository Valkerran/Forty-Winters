; Probe 2: is the raster IRQ + CIA read jitter free, and where does each sub-cycle land?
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
        ldx #0
        txa
-       sta RES,x
        inx
        bne -
        ; wait 5 seconds for turbo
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
        lda #$ff                ; timer A free running over exactly 63 cycles: = position in the line
        lda #62
        sta $dd04
        lda #0
        sta $dd05
        lda #$11
        sta $dd0e
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<rtin
        sta $fffa
        lda #>rtin
        sta $fffb
        lda #100
        sta $d012
        lda #$1b
        sta $d011
        lda #1
        sta $d01a
        sta $d019
        cli
; main: instructions of every length, some I/O, so latency varies
main    inc $c700
        lda ($fb),y
        sta $c701
        asl $c702,x
        lda $dd06
        nop
        lda $d41b
        jmp main
irq     pha
        lda $dd04               ; syncs to phi2; value = where in the line
        tax
        inc $c100,x             ; histogram of line position at the sync
        bne +
        inc $c140,x
+
; now sample $d012 at increasing delays: exact CPU cycle at which the line number changes
        ldx ph
        lda $dd04               ; resync
        ; wait X cycles exactly: table jump into nops not needed, use branch slide
        jmp (vec)
rtin    rti
        .align 256
slide   .fill 254,$ea
done    lda $d012
        cmp #100
        beq +
        ldx ph
        inc $c200,x             ; count of 'already the next line'
+       ldx ph
        inc $c300,x
        inx
        stx ph
        bne +
        inc passes
+       txa
        eor #$ff
        clc
        adc #0
        cmp #254
        bcc +
        lda #253
+       sta vec
        asl $d019
        lda passes
        cmp #8
        bne +
        lda #$5a
        sta RES+$ff
+       pla
        rti
ph      .byte 0
passes  .byte 0
        .align 2
vec     .word slide+253

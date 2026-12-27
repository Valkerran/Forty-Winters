; FORTY WINTERS - the engine: display kernel, frame sequencer, sound, palette, lights.
;
; The VIC never fetches anything: the display enable bit is off in raster line 48, so
; there are no bad lines in the whole frame, and it is on in line 51, so the window
; opens. Inside the window the VIC then shows its idle state, which is plain $D021.
; A timer interrupt once a line writes $D021 for every hires pixel: at 64 MHz a load
; and a store take 8 CPU cycles, and so does a pixel. Every pixel has any of the 16
; colours, and the main program gets the time left: about 690,000 cycles a frame.
        .include "defs.inc"
        .include "../build/reumap.inc"

* = ENGINE
        jmp init                ; +0
        jmp vsync               ; +3
        jmp loadpic             ; +6  A/X/Y = REU address (low, high, bank) of a 160 x 200 picture
        jmp clear               ; +9  picture to colour 0
        jmp runshow             ; +12
        jmp over                ; +15 carry set when the part is over
        jmp patches             ; +18 copies this frame's picture patches from the REU
        jmp setmode             ; +21 A = 0 picture, 1/2 double-height rows, buffer A/B
        jmp clearpic            ; +24 picture rows only to colour 0

; ---------------------------------------------------------------------------
; One display line. The timer interrupt comes in the same phi2 cycle of every line;
; reading the CIA acknowledges it and waits for phi2, so from there on the CPU is in
; step with the pixels to the cycle, whatever it was doing before.
lineirq
        sta irqa
        stx irqx
        sty irqy
        lda $dc0d
        ldx line
rowsel  ldy ROWH,x              ; high byte: the buffer shown
        lda edge                ; wait for the left edge of the window: 5 cycles a round
        sec
-       sbc #1
        bne -
        txa
        lsr a
oddsel  bcs shift               ; bcs in double-height mode, clc-equivalent otherwise
        inc line                ; 5
        nop                     ; fine adjustment of the left edge
        nop
        nop
        nop
        nop
        jmp KERNEL
shift   inc line                ; odd lines of the double-height mode sit one pixel to
        nop                     ; the right: a byte's two colours then form a checkerboard
        nop
        nop
        nop
        nop
        nop
        nop
        nop
        bit irqa
        jmp KERNEL              ; +9 cycles against the other path, less 1 for the branch: 8

kernend
        lda #0
        sta $d021
        lda line
        cmp IDXBUF+14           ; 200, or 168 when there is no caption
        bcs lastline
        lda irqa
        ldx irqx
        ldy irqy
        rti
lastline
        lda #$7f                ; no more line interrupts in this frame
        sta $dc0d
        lda #<rasterirq         ; the next interrupt is raster line 251
        sta $fffe
        lda #>rasterirq
        sta $ffff
        lda irqa
        ldx irqx
        ldy irqy
        rti

; ---------------------------------------------------------------------------
; All interrupts come here. Line interrupts are the hurry, so they are tested by
; switching the vector instead: rasters and lines never overlap.
rasterirq
        sta irqa
        stx irqx
        sty irqy
        lda #1
        sta $d019
        lda phase               ; which of the two this is; the line may be long gone
        bne vblank
; raster line 49: open the window, start the line interrupts
        inc phase
        lda disp
        beq _off
        lda $d012               ; held up (a long transfer, or a look from the network):
        cmp #49                 ; rather no picture this time than a wrong one
        bne _off
        lda #$1b
        sta $d011
        lda #0
        sta line
        lda #<lineirq
        sta $fffe
        lda #>lineirq
        sta $ffff
        lda #50                 ; into line 50, past this line's timer interrupt
-       cmp $d012
        bne -
        lda $dc0d               ; twice: waits for phi2, and drops the pending one
        ldx #20                 ; past the interrupt position in line 50
-       lda $dc0d
        dex
        bne -
        lda #$81
        sta $dc0d
        jmp armvb
_off    lda #$0b
        sta $d011
armvb   lda #251
        sta $d012
        jmp irqout

vblank  lda #0
        sta phase
        lda #$7f
        sta $dc0d
        lda $dc0d
        lda #$0b                ; display enable off before line 48
        sta $d011
        lda #49
        sta $d012
        lda #<rasterirq
        sta $fffe
        lda #>rasterirq
        sta $ffff
        lda $dc01               ; keyboard row 7. RUN/STOP (bit 7) with Q (bit 6) or RESTORE: enough
        bmi _stay
        and #$40
        beq _quit
        lda restore
        beq _stay
_quit   jmp quit
_stay   lda #0
        sta restore
        ldx #8                  ; the main program may be half way into setting up a transfer
-       lda $df02,x
        sta REUSAVE,x
        dex
        bpl -
        cld
        jsr tick
        lda REUBANK             ; the bank register gives back only its lowest three bits
        eor REUSAVE+4
        and #$f8
        eor REUSAVE+4
        sta REUSAVE+4
        ldx #8
-       lda REUSAVE,x
        sta $df02,x
        dex
        bpl -
irqout  lda irqa
        ldx irqx
        ldy irqy
        rti
nmi     inc restore             ; the RESTORE key; looked at in the next vertical blank
        rti

; ---------------------------------------------------------------------------
; Once a frame: fetch the frame's 16-byte index record, then its sound events, its
; palette and its lights. Record: +0 events (3 bytes), +3 palette, +6 lights,
; +9 what is new: bit 0 palette, bit 1 lights, bit 7 the show is over; +14 lines to show.
tick    inc vbcount
        lda running
        bne +
        rts
+       lda #0
        sta $df0a
        ; index record: REU_IDX + frame * 16
        lda frame+1
        sta vtmp+1
        lda frame
        ldx #0
        stx vtmp+2
        .rept 4
        asl a
        rol vtmp+1
        rol vtmp+2
        .endrept
        clc
        adc #<REU_IDX
        sta $df04
        lda vtmp+1
        adc #>REU_IDX
        sta $df05
        lda vtmp+2
        adc #`REU_IDX
        sta $df06
        lda #<IDXBUF
        sta $df02
        lda #>IDXBUF
        sta $df03
        lda #16
        sta $df07
        lda #0
        sta $df08
        lda #$91
        sta $df01
        ; the part's parameters: 16 bytes at the same place, 8 banks further on
        lda #0
        sta $df08
        lda #16
        sta $df07
        lda #<PARBUF
        sta $df02
        lda #>PARBUF
        sta $df03
        lda frame
        .rept 4
        asl a
        .endrept
        clc
        adc #<REU_IDX
        sta $df04
        lda vtmp+1
        adc #>REU_IDX
        sta $df05
        lda vtmp+2
        adc #`(REU_IDX + $80000)
        sta $df06
        lda #$91
        sta $df01
        ; sound
        ldx #2
-       lda IDXBUF,x
        sta $df04,x
        dex
        bpl -
        lda #<MUSBUF
        sta $df02
        lda #>MUSBUF
        sta $df03
        lda #0
        sta $df07
        lda #1
        sta $df08
        lda #$91
        sta $df01
        jsr sound
        lda IDXBUF+9
        lsr a
        bcc _nopal
        ldx #2
-       lda IDXBUF+3,x
        sta $df04,x
        dex
        bpl -
        lda #<PALBUF
        sta $df02
        lda #>PALBUF
        sta $df03
        lda #48
        sta $df07
        lda #0
        sta $df08
        lda #$91
        sta $df01
        inc newpal
_nopal  jsr sendpal
        lda IDXBUF+9
        and #2
        beq _noled
        ldx #2
-       lda IDXBUF+6,x
        sta $df04,x
        dex
        bpl -
        lda #<MUSBUF
        sta $df02
        lda #>MUSBUF
        sta $df03
        lda #252
        sta $df07
        lda #0
        sta $df08
        lda #$91
        sta $df01
        jsr lights
_noled  bit IDXBUF+9
        bmi _over
        inc frame
        bne +
        inc frame+1
+       rts
_over   inc finished
        lda #0
        sta running
        rts

; The palette goes through the Ultimate's command interface. A command takes the
; firmware about 0.3 ms; its answer is collected a frame later, so nobody waits.
sendpal lda newpal
        beq _ret
        lda $df1c
        and #$30
        beq _idle
        cmp #$10
        beq _ret                ; still busy: try again next frame, with the newer palette
        lda #2                  ; accept the last answer
        sta $df1c
        ldx #0
-       lda $df1c
        and #$32
        beq _idle
        dex
        bne -
        rts
_idle   lda #4                  ; control target, SET_PALETTE
        sta $df1d
        lda #$52
        sta $df1d
        ldx #0
-       lda PALBUF,x
        sta $df1d
        inx
        cpx #48
        bne -
        lda #1
        sta $df1c
        lda #0
        sta newpal
_ret    rts

; 84 lights in three rows. $D037 maps them over $D200; everything else in
; $D200-$D3FF would hit the VIC's mirrors, so it is set back at once.
lights  lda #$11
        sta $d037
        ldx #0
-       lda MUSBUF,x
        sta $d200,x
        inx
        cpx #252
        bne -
        lda #0
        sta $d2fd
        lda ledmax
        sta $d2fe
        sta $d2ff
        lda #0
        sta $d037
        rts

; Sound events: a count, then (register, value) pairs. Register bits 0-4 are the SID's
; register, bits 5 and 7 address lines A5 and A7, bit 6 A8: eight chips.
; Registers $1b-$1f drive the sampler channel of the same number instead.
sound   lda MUSBUF
        beq _done
        sta vtmp
        ldx #1
_next   lda MUSBUF,x
        tay
        and #$1f
        cmp #$1b
        bcs _sampler
        cpy #$40
        tya
        and #$40
        bne _high
        lda MUSBUF+1,x
        sta $d400,y
        jmp _adv
_high   lda MUSBUF+1,x
        sta $d4c0,y             ; + $40 in y: the $d500 page
_adv    inx
        inx
        dec vtmp
        bne _next
_done   rts
_sampler
        sta vtmp+3
        stx vtmp+4
        ; channel number: bits 7,6,5 -> register block $df20 + n * $20
        tya
        and #$e0
        clc
        adc #$20
        sta vtmp+1
        lda #$df
        sta vtmp+2
        lda MUSBUF+1,x
        ldx vtmp+3
        cpx #$1f
        beq _trigger
        ldy smpreg-$1b,x        ; volume, stop, rate high, rate low
        sta (vtmp+1),y
        ldx vtmp+4
        jmp _adv
_trigger
        ; record A of the sample table in the REU: 24 bytes, copied to the channel, control last
        sta vtmp+3
        ldy #0
        tya
        sta (vtmp+1),y          ; gate off
        sta $df08
        lda vtmp+3
        lsr a
        lsr a
        lsr a
        clc
        adc #>REU_SMP
        sta $df05
        lda vtmp+3
        asl a
        asl a
        asl a
        asl a
        asl a
        sta $df04
        lda #`REU_SMP
        sta $df06
        lda #<SMPBUF
        sta $df02
        lda #>SMPBUF
        sta $df03
        ldy #24
        sty $df07
        dey
        lda #$91
        sta $df01
-       lda SMPBUF,y
        sta (vtmp+1),y
        dey
        bpl -
        ldx vtmp+4
        jmp _adv
smpreg  .byte $0f, $0e, 0, 1    ; $1b rate low, $1c rate high, $1d control, $1e volume

; ---------------------------------------------------------------------------
; Main program services.

vsync   lda vbcount
-       cmp vbcount
        beq -
        rts

; A/X/Y: REU address. Fills all 160 columns; call it right after vsync, or with the
; palette black.
loadpic sta $df04
        stx $df05
        sty REUBANK
        sty $df06
        lda #0
        sta $df02
        sta $df08
        sta $df0a
        ldx #>FB
-       stx $df03
        lda #0
        sta $df02
        lda #LINES
        sta $df07
        lda #0
        sta $df08
        lda #$91
        sta $df01
        inx
        cpx #>(FB+160*256)
        bne -
        rts

clear   ldx #>FB
        stx _c+2
        ldy #160
        lda #0
        tax
_c      sta FB,x
        inx
        bne _c
        inc _c+2
        dey
        bne _c
        rts

; Patches: rectangles of the picture (captions, flames, typing, ...), all decided by the
; build tools. Every frame has a list of them; the lists of frames that a slow part missed
; are caught up with, so a caption is never lost. A list entry is column, row, columns,
; rows, REU address (3), 0. Needs $f8-$ff.
patches lda lastp
        cmp frame
        bne _go
        lda lastp+1
        cmp frame+1
        bne _go
        rts
_go     lda IDXBUF+10           ; only the last frame is due and it has none: nothing to look up
        bne _look
        ldx lastp
        inx
        cpx frame
        bne _look
        stx lastp
        lda frame+1
        sta lastp+1
        rts
_look   lda lastp+1             ; REU_IDX + lastp * 16 + 10: how many, address (3)
        sta $f9
        lda #0
        sta $fa
        sta $df0a
        sta $df08
        sta $df03
        lda lastp
        .rept 4
        asl a
        rol $f9
        rol $fa
        .endrept
        clc
        adc #<(REU_IDX+10)
        sta $df04
        lda $f9
        adc #>(REU_IDX+10)
        sta $df05
        lda $fa
        adc #`(REU_IDX+10)
        sta REUBANK
        sta $df06
        lda #$fc
        sta $df02
        lda #4
        sta $df07
        lda #$91
        sta $df01
        inc lastp
        bne +
        inc lastp+1
+       lda $fc
        beq patches
        sta $f8
        asl a
        asl a
        asl a
        sta $df07
        lda #0
        sta $df08
        lda $ff
        sta REUBANK
        ldx #2
-       lda $fd,x
        sta $df04,x
        dex
        bpl -
        lda #<PATBUF
        sta $df02
        lda #>PATBUF
        sta $df03
        lda #$91
        sta $df01
        ldx #0
_one    lda PATBUF+4,x
        sta $df04
        lda PATBUF+5,x
        sta $df05
        lda PATBUF+6,x
        sta REUBANK
        sta $df06
        lda PATBUF+0,x
        clc
        adc #>FB
        tay
        lda PATBUF+2,x
        sta $f9
        lda PATBUF+1,x
        sta $fa
        lda PATBUF+3,x
        sta $fb
-       lda $fa
        sta $df02
        sty $df03
        lda $fb                 ; $df08 is still 0
        sta $df07
        lda #$91
        sta $df01
        iny
        dec $f9
        bne -
        txa
        clc
        adc #8
        tax
        dec $f8
        bne _one
        jmp patches

clearpic
        ldx #>FB
        stx _c2+2
        ldy #160
        lda #0
_col    ldx #SUBROW-1
_c2     sta FB,x
        dex
        cpx #$ff
        bne _c2
        inc _c2+2
        dey
        bne _col
        rts

; Display modes: A = 0 picture; 1/2 double-height rows, buffer A/B, over a normal strip
setmode .proc
        tax
        lda _hi,x
        sta rowsel+2
        lda _op,x
        sta oddsel
        rts
_hi     .byte >ROWH, >ROWA, >ROWB
_op     .byte $24, $b0, $b0     ; bit zp (3 cycles, never jumps) or bcs
        .pend

; ---------------------------------------------------------------------------
init    sei
        cld
        ldx #$ff
        txs
        lda #$35
        sta $01
        lda #$7f
        sta $dc0d
        sta $dd0d
        sta $dc00               ; keyboard row 7 stays selected
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d01a
        sta $d015
        sta $d020
        sta $d021
        sta $d418
        sta disp
        sta running
        sta finished
        sta newpal
        sta vbcount
        sta frame
        sta frame+1
        lda #$0b
        sta $d011
        lda #$c8
        sta $d016
        lda #$0f
        sta $d031
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        jsr quiet
        jsr calibrate
        lda #<rasterirq
        sta $fffe
        lda #>rasterirq
        sta $ffff
        lda #251
        sta $d012
        lda #1
        sta $d019
        sta $d01a
        cli
        jmp runshow

; all eight SIDs and seven sampler channels silent
quiet   lda #0
        tax
-       sta $d400,x
        sta $d500,x
        inx
        cpx #$c0
        bne -
        sta $df20
        sta $df40
        sta $df60
        sta $df80
        sta $dfa0
        sta $dfc0
        sta $dfe0
        rts

; Leaves the show for good, from inside the vertical blank interrupt: silence, the palette from
; before the show, a plain white on the case, and then what the C64 does when it is switched on.
; RESTORE may well be pressed again meanwhile, and until the KERNAL's vectors are there that would
; be a crash. So its line is held down: CIA 2's timer asks for an NMI, which is not acknowledged.
quit    lda #0
        sta $d01a
        lda #$81
        sta $dd0d
        jsr quiet
        ldx #$e0                ; a sampler channel that is stopped still holds its last value:
-       lda #0                  ; volume 0 too
        sta $df01,x
        txa
        sec
        sbc #$20
        tax
        bne -
        ldx #47
-       lda PALSAVE,x
        sta PALBUF,x
        dex
        bpl -
        stx newpal
-       jsr sendpal             ; not before the last palette's command is done
        lda newpal
        bne -
-       lda $df1c
        and #$30
        cmp #$10
        beq -
        lda #2                  ; accept the answer: the command interface is free again
        sta $df1c
        lda #$50
        ldx #0
-       sta MUSBUF,x
        inx
        bne -
        jsr lights
        lda #$37
        sta $01
        ldx #$ff
        txs
        jsr $ff84               ; IOINIT
        jsr $ff87               ; RAMTAS, in no time at 64 MHz
        ldx #0
        lda #$20                ; the first half of the engine is where the text screen will be
-       sta $0400,x
        sta $0500,x
        sta $0600,x
        sta $0700,x
        inx
        bne -
        jsr $ff8a               ; RESTOR: now the RESTORE key may come
        lda $dd0d
        lda #0
        sta $d031               ; 1 MHz
        jsr $ff81               ; CINT
        cli
        jmp ($a000)             ; BASIC
        .cerror quit < $0800, "quit overwrites itself"

; ---------------------------------------------------------------------------
; Puts the line interrupt at phi2 cycle LINECYC of the raster line. CIA 2 timer A runs
; with the line's period as a position clock; CIA 1 timer A is started again and again,
; one phi2 later each time, until its interrupt is seen in the right cycle.
LINECYC = 15
calibrate
        lda #62
        sta $dd04
        sta $dc04
        lda #0
        sta $dd05
        sta $dc05
        lda #$11
        sta $dd0e
        ; position clock value one phi2 after a line starts
        lda #100
-       cmp $d012
        bne -
        lda #101
-       cmp $d012
        bne -
        lda $dd04               ; waits for phi2: value in cycle 1
        sta CALSAVE
        ; the value the interrupt has to see: LINECYC + 1 further on
        sec
        sbc #LINECYC
        bcs +
        adc #63
+       sta CALSAVE+1
        lda #<calirq
        sta $fffe
        lda #>calirq
        sta $ffff
        lda #0
        sta CALSAVE+3
_try    lda #0
        sta $dc0e               ; stop
        lda $dc0d
        inc CALSAVE+3
        ldx CALSAVE+3           ; a different start each time
-       lda $dd04
        dex
        bne -
        lda #$11
        sta $dc0e
        lda #0
        sta CALSAVE+2
        lda #$81
        sta $dc0d
        cli
-       lda CALSAVE+2
        beq -
        sei
        lda CALSAVE+4
        cmp CALSAVE+1
        bne _try
        rts
calirq  pha
        lda $dc0d
        lda $dd04
        sta CALSAVE+4
        lda #$7f
        sta $dc0d
        inc CALSAVE+2
        pla
        rti

; ---------------------------------------------------------------------------
; The show: a list of parts, each a piece of code in the REU that runs until its frame.
runshow lda startfr
        sta frame
        lda startfr+1
        sta frame+1
        lda startpt
        sta partno
        lda #1
        sta running
_part   lda partno
        asl a
        asl a
        asl a
        tax
        lda #0                  ; a part's patches start where the part before ended
        tay
        cpx #0
        beq +
        lda PARTTAB-8,x
        ldy PARTTAB-7,x
+       sta lastp
        sty lastp+1
        lda PARTTAB+0,x         ; end frame
        sta stopfr
        lda PARTTAB+1,x
        sta stopfr+1
        ora stopfr
        beq _end
        lda PARTTAB+2,x
        sta $df04
        lda PARTTAB+3,x
        sta $df05
        lda PARTTAB+4,x
        sta REUBANK
        sta $df06
        lda #0
        sta $df0a
        sta $df02
        sta $df07
        lda #>PART
        sta $df03
        lda #$1f                ; $e000-$feff
        sta $df08
        lda PARTTAB+5,x
        pha
        lda #$91
        sta $df01
        pla                     ; the part's argument
        jsr PART
        inc partno
        jmp _part
_end    lda #0                  ; the show starts again
        sta running
        sta disp
        sta startfr
        sta startfr+1
        sta startpt
        jsr quiet
        jmp runshow

; carry set when the part is over
over    lda frame
        cmp stopfr
        lda frame+1
        sbc stopfr+1
        rts

running .byte 0
finished .byte 0
newpal  .byte 0
restore .byte 0                 ; RESTORE was pressed
vbcount .byte 0
partno  .byte 0
phase   .byte 1                 ; 0 = raster line 49 comes next, 1 = line 251
lastp   .word 0                 ; the frame whose patches are next
ledmax  .byte $30
edge    .byte 11                ; +1 moves the picture 5/8 pixel to the right (325 wide: 2-3 hidden at each side)
startfr .word 0                 ; for development: where to start
startpt .byte 0

PARTTAB .include "../build/parts.inc"
SMPBUF  .fill 24
        .cerror * > ROWH, "engine too long"

* = ROWH
        .byte range(LINES)
        .fill 56, 0
* = ROWA
        .byte range(SUBROW) >> 1, range(SUBROW, LINES)
        .fill 56, 0
* = ROWB
        .byte (range(SUBROW) >> 1) + 84, range(SUBROW, LINES)
        .fill 56, 0
* = HITAB
        .byte range(256) >> 4
* = KERNEL
        .for c in range(160)
        ldx FB+c*256,y
        stx $d021
        lda HITAB,x
        sta $d021
        .endfor
        jmp kernend
        .cerror * > $2000

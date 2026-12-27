; Checks: PAL, REU, turbo, command interface, show data. Says what is missing.
CHROUT  = $ffd2
        jsr intro
        ; --- PAL? only then are there raster lines beyond 271; two pictures' time to see one,
        ; at 64 MHz too
        lda #4
        sta tries
        ldx #0
        ldy #0
_pal    lda $d011
        bpl +
        lda $d012
        cmp #$10
        bcc +
        cmp #$38
        bcc ispal
+       inx
        bne _pal
        iny
        bne _pal
        dec tries
        bne _pal
        lda #<m_pal
        ldy #>m_pal
        jmp fail
ispal
        ; --- REU there?
        lda #$55
        sta $df02
        cmp $df02
        bne nor
        lda #$aa
        sta $df02
        cmp $df02
        beq +
nor     jmp noreu
+
        ; all 16 MB of it? In a smaller one the top is the same memory as 8 MB further down.
        ; (The show's data ends below the top.)
        lda #0
        sta $df0a
        #reuget buffer, $7ffff0, 1
        lda buffer
        eor #$ff
        sta buffer+1
        #reuget buffer+1, $fffff0, 1, $90
        #reuget buffer+2, $fffff0, 1
        #reuget buffer+3, $7ffff0, 1
        lda buffer+2
        cmp buffer+1
        bne noreu
        lda buffer+3
        cmp buffer
        beq +
noreu   lda #<m_reu
        ldy #>m_reu
        jmp fail
+       ; --- command interface?
        lda $df1d
        and #$7f
        cmp #$49
        beq +
        lda #<m_uci
        ldy #>m_uci
        jmp fail
+       ; --- the palette in use, to put it back on quitting. The show's own colours, left behind by a
        ; reset in the middle of it, are told by their greys, which are never in order (tools/build.py
        ; checks that); then it is the factory's palette
        jsr getpal
        ldx #3
-       ldy greys,x
        lda palette,y
        ldy greys+1,x
        cmp palette,y
        bcs _left
        dex
        bpl -
        bmi _own
_left   ldy #$54                ; RESET_PALETTE
        jsr control
        jsr getpal
_own
        ; --- show data in the REU? if not, load it from the folder this file came from
        jsr checkdata
        beq havedata
        lda #<m_load
        ldy #>m_load
        jsr print
        jsr loaddata
        jsr checkdata
        beq havedata
        lda #<m_data
        ldy #>m_data
        jmp fail
havedata
        ; --- turbo: arrives about four seconds after a reset
        lda #<m_wait
        ldy #>m_wait
        jsr print
        sei
        lda #$0f
        sta $d031
        lda #<500
        sta tries
        lda #>500
        sta tries+1
_try    lda #$3f
-       cmp $d012
        bne -
        lda #$40
-       cmp $d012
        bne -
        ldx #0
        ldy #0
_count  inx
        bne +
        iny
+       lda $d012
        cmp #$48
        bne _count
        cpy #6                  ; 8 lines at 64 MHz are about 1900 passes, at 48 MHz 1450
        bcs fast
        lda tries
        bne +
        dec tries+1
        bmi _slow
+       dec tries
        jmp _try
_slow   lda #0
        sta $d031
        cli
        lda #<m_turbo
        ldy #>m_turbo
        jmp fail
fast    lda #<norest            ; RESTORE does nothing until the engine is there to look at it
        sta $fffa
        lda #>norest
        sta $fffb
        lda #$fb                ; the engine goes where the text screen is, and switching the
-       cmp $d012               ; screen off counts from the next picture on: so do it all
        bne -                   ; in the lower border, where nobody sees it
        lda #0
        sta $d011
        lda #$35
        sta $01
        ; the engine: $0400-$1fff
        #reuget ENGINE, REU_ENGINE, $1c00
        lda #0
        sta $df0a
        ldx #47
-       lda palette,x
        sta PALSAVE,x
        dex
        bpl -
        jmp ENGINE

norest  rti

; asks the command interface for the 16 colours
getpal  ldy #$51                ; GET_PALETTE
        jsr control
        ldx #47
-       lda ucidata,x
        sta palette,x
        dex
        bpl -
        rts
control jsr waitidle            ; command Y to its control target
        lda #4
        sta $df1d
        sty $df1d
        jmp push
greys   .byte 0*3+1, 11*3+1, 12*3+1, 15*3+1, 1*3+1      ; black, the greys, white: the green part

; Z set when the REU holds this version's data
checkdata
        lda #0
        sta $df0a
        #reuget buffer, 0, 16
        jsr cmpmagic
        bne +
        #reuget buffer, REU_END, 16     ; the same again behind the last byte: all there?
cmpmagic
        ldx #15
-       lda buffer,x
        cmp magic,x
        bne +
        dex
        bpl -
        lda #0
+       rts

fail    jsr print
        lda #<m_help
        ldy #>m_help
        jsr print
-       jmp -

intro   lda #0
        sta $d020
        sta $d021
        lda #<m_title
        ldy #>m_title
print   sta $fb
        sty $fc
        ldy #0
-       lda ($fb),y
        beq +
        jsr CHROUT
        iny
        bne -
        inc $fc
        bne -
+       rts

; --- the data file, through the Ultimate's own DOS (command interface target 1). The firmware
; cannot tell a program which folder it was started from, so the likely places are tried: every
; drive's top folder, then a folder "forty-winters" on it.
loaddata
        lda #0
        sta place
_next   ldx place
        lda places,x
        bmi _none
        jsr waitidle
        lda #1                  ; DOS, open file, for reading
        sta $df1d
        lda #2
        sta $df1d
        lda #1
        sta $df1d
        ldx place
        ldy places,x
        jsr putname
        ldx place
        ldy places+1,x
        jsr putname
        jsr push
        lda ucistat             ; "00,OK"?
        cmp #"0"
        bne _miss
        lda ucistat+1
        cmp #"0"
        beq _found
_miss   inc place
        inc place
        bne _next
_none   rts
_found  jsr waitidle
        ldx #0
-       lda c_load,x
        sta $df1d
        inx
        cpx #10
        bne -
        jsr push
        jsr waitidle
        lda #1
        sta $df1d
        lda #3                  ; close
        sta $df1d
        jmp push

putname lda names,y
        beq +
        sta $df1d
        iny
        bne putname
+       rts

waitidle
-       lda $df1c
        and #$30
        bne -
        rts

push    lda #1
        sta $df1c
-       lda $df1c
        and #$30
        cmp #$10
        beq -
        ldx #0
-       bit $df1c               ; the answer
        bpl +
        lda $df1e
        cpx #48
        bcs -
        sta ucidata,x
        inx
        bne -
+       ldx #0
-       bit $df1c               ; the status text
        bvc +
        lda $df1f
        cpx #31
        bcs -
        sta ucistat,x
        inx
        bne -
+       lda #0
        sta ucistat,x
        lda #2
        sta $df1c
-       lda $df1c
        and #$32
        bne -
        rts
c_load  .byte 1, $21                    ; LOAD_REU: address, length
        .dword 0
        .dword $ffffff
names
n_usb0  .text "/Usb0", 0
n_usb1  .text "/Usb1", 0
n_usb2  .text "/Usb2", 0
n_sd    .text "/SD", 0
n_temp  .text "/Temp", 0
n_flash .text "/Flash", 0
n_top   .text "/forty-winters.reu", 0
n_dir   .text "/forty-winters/forty-winters.reu", 0
        .cerror * - names > 255
place   .byte 0
places
        .for d in (n_usb0, n_usb1, n_usb2, n_sd, n_temp, n_flash)
        .byte d-names, n_top-names, d-names, n_dir-names
        .endfor
        .byte $ff

        .enc "petscii"
        .cdef " @", $20
        .cdef "az", $41
        .cdef "AZ", $c1
m_title .byte $93, $05, $0e, $0d
        .text "  FORTY WINTERS", $0d, $0d, $9b
        .text "  A Christmas story", $0d
        .text "  for the Commodore 64 Ultimate", $0d, $0d, $0d, 0
m_wait  .text "  Winding up to 64 MHz...", $0d, $0d
        .text "  RUN/STOP + RESTORE ends the show.", $0d, 0
m_load  .text "  Unpacking the snow...", $0d, 0
m_pal   .text "  This show needs a PAL machine.", $0d, 0
m_reu   .text "  No 16 MB RAM expansion found.", $0d, 0
m_uci   .text "  The command interface is off.", $0d, 0
m_data  .text "  forty-winters.reu was not found.", $0d, 0
m_turbo .text "  Still at 1 MHz: turbo control is off.", $0d, 0
m_help  .byte $0d
        .text "  Put the folder forty-winters into", $0d
        .text "  the top folder of a USB stick or", $0d
        .text "  the SD card and run the .prg there.", $0d, $0d
        .text "  Or do by hand, in this order:", $0d, $0d
        .text "    .cfg   Load Settings", $0d
        .text "    .reu   Load into REU", $0d
        .text "    .prg   Run", $0d, $0d
        .text "  readme.txt has the details.", $0d, 0
        .enc "none"
magic   .text "FORTY WINTERS v2"
tries   .word 0
buffer  .fill 16
ucistat .fill 33
ucidata .fill 48
palette .fill 48

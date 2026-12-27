; FORTY WINTERS - shared definitions
        .cpu "6502"

; --- zero page: engine (interrupt side) ---
irqa    = $02
irqx    = $03
irqy    = $04
line    = $05                   ; display line being drawn, 0-199
frame   = $06                   ; 16 bit: frames since the start of the show
stopfr  = $08                   ; 16 bit: the current part ends at this frame
disp    = $0a                   ; 0 = display off, else on (taken over in the vertical blank)
vtmp    = $0b                   ; 5 bytes for the vertical blank
; --- zero page: parts own $10-$ff ---

; --- memory ---
MUSBUF  = $0200                 ; this frame's sound events
PALBUF  = $0300                 ; this frame's palette
IDXBUF  = $0330                 ; this frame's index record
REUSAVE = $0340
REUBANK = $034e                 ; what was last written to $df06, which cannot be read back
CALSAVE = $0350                 ; raster calibration results
PARBUF  = $03f0                 ; this frame's 16 parameter bytes for the part
PATBUF  = $0350+$10                 ; this frame's patch list (up to 18)
ENGINE  = $0400
ROWH    = $0c00                 ; line -> row: picture
ROWA    = $0d00                 ; line -> row: double-height rows, buffer A
ROWB    = $0e00                 ; the same, buffer B
PALSAVE = ROWB+LINES            ; the palette from before the show, for quitting: 48 bytes
HITAB   = $0f00                 ; byte >> 4
XCODE   = $1000                 ; 2 KB free for a part
KERNEL  = $1800
FB      = $2000                 ; 160 pages, one per byte column (two pixels: low nibble left)
DATA    = $c000                 ; 4 KB free for a part
PART    = $e000                 ; the part's code, to $ff00

; engine services
e_vsync   = ENGINE+3
e_loadpic = ENGINE+6
e_clear   = ENGINE+9
e_over    = ENGINE+15
e_patches = ENGINE+18
e_setmode = ENGINE+21
e_clearpic = ENGINE+24

LINES   = 200
SUBROW  = 168                   ; first row of the caption strip

; --- REU DMA from constant addresses. Clobbers A. ---
; A transfer, or a row of transfers from one address, must not cross a 512 KB boundary: the
; REU only counts in the lower 19 bits. tools/show.py places everything so.
reuget  .macro c64, reu, len, cmd=$91
        lda #<(\c64)
        sta $df02
        lda #>(\c64)
        sta $df03
        lda #<(\reu)
        sta $df04
        lda #>(\reu)
        sta $df05
        lda #`(\reu)
        sta REUBANK
        sta $df06
        lda #<(\len)
        sta $df07
        lda #>(\len)
        sta $df08
        lda #(\cmd)
        sta $df01
        .endm

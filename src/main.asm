; FORTY WINTERS - the file that is run: checks the machine, fetches the engine from the REU.
        .include "defs.inc"
        .include "../build/reumap.inc"
        .include "../build/reuend.inc"
BOOT    = $c000                 ; checks and start-up, clear of BASIC's memory
* = $0801
        .word (+), 2026
        .byte $9e
        .text "2061", 0
+       .word 0
        .cerror * != 2061
start   ldx #0
-
        .for p in range((bootend-bootcode+255)/256)
        lda bootimg+p*256,x
        sta BOOT+p*256,x
        .endfor
        inx
        bne -
        jmp BOOT
bootimg .logical BOOT
bootcode
        .include "boot.asm"
bootend
        .here

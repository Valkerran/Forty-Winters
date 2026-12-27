Christmas Eve, 1986. A child cannot sleep. In the morning there is a box under the tree, and inside the box a whole universe. Children grow; the box goes up to the attic. Forty winters later, somebody opens the door.

FORTY WINTERS is a seven-minute Christmas demo with music, made for the Commodore 64 Ultimate to celebrate Christmas 2026.

⚠️ Contains bright, quickly changing colours (the tunnel, the running-colours scene and the fireworks).

CHAPTERS
0:00 Prologue
0:17 Christmas Eve, 1986
0:52 A box under the tree
1:30 READY.
1:43 Into the machine
2:21 Years fall like snow
3:02 The attic
3:32 The dream flight
4:32 Christmas Eve, 2026
5:07 Does it still work?
5:31 Joy to the World
6:09 We Wish You a Merry Christmas

WHAT THE HARDWARE IS DOING
• Picture: 320 x 200, and every pixel can be any of 16 colours. The processor, running at 64 MHz, changes the background colour for every pixel as the screen is drawn.
• Palette: the 16 colours are themselves redefined up to 50 times a second. That makes the fades, firelight, northern lights and changing seasons.
• Sound: eight SIDs (24 voices) plus seven sampler channels. Every instrument was calculated; nothing was recorded.
• Memory: nearly 16 MB of pictures, music and tables, streamed from a 16 MB RAM expansion.
• The tunnel and the flight over the mountains are drawn live by the C64's processor.
• The lights in the case are programmed to follow the story.

HOW IT WAS MADE
I supplied the idea, the direction and the feedback from the real machine. Claude, Anthropic's AI, wrote the story, arranged the music, made the pictures and wrote the code.

The scenes were modelled and rendered in Blender, then reduced to 16 carefully chosen colours each. The show itself is 6502 assembly, with Python tools that prepare the data. A purpose-built emulator helped with testing, and the demo was checked on a real C64 Ultimate by recording its HDMI output and comparing it with the emulator. That is how we found a few stubborn glitches, including a single frame of random characters at start-up.

This video was recorded from a real Commodore 64 Ultimate over HDMI, picture and sound, in one take. It has only been trimmed and enlarged to 4K, with the sound kept in sync.

MUSIC
New arrangements of public-domain carols, with original music in between:
• Silent Night (Franz Xaver Gruber)
• Deck the Halls (traditional Welsh)
• Jingle Bells (James Lord Pierpont)
• Auld Lang Syne (traditional Scottish)
• Carol of the Bells (Mykola Leontovych)
• Joy to the World (arr. Lowell Mason)
• We Wish You a Merry Christmas (traditional English)

CREDITS
Idea, direction and hardware testing: Valkerran
Story, music, pictures and code: made with Claude (Anthropic)
Further reading on 16 colours for every pixel: https://retrogamecoders.com/c64-ultimate-16-colours-every-pixel/

To everyone who ever typed RUN: a very merry Christmas. Keep something in the attic.

#Commodore64 #C64Ultimate #Demoscene #Christmas #RetroComputing

# NOTE:

To quit the demo at any time, hold **RUN/STOP** and press **RESTORE** (RUN/STOP + Q does the same). The music stops, your own palette comes back and you are returned to BASIC.

Quit the demo before you open the C64 Ultimate's menu. The menu is drawn in the same 16 colours as the demo, so the palette swapping can make it unreadable. If you are already in the menu, leave it, quit the demo and open it again.

                            FORTY WINTERS
          A Christmas story for the Commodore 64 Ultimate
                           Christmas 2026


Christmas Eve, 1986. A child cannot sleep. In the morning there is a
box under the tree, and inside the box a whole universe. Children
grow; the box goes up to the attic. Forty winters later somebody
opens the door.

7 minutes and 2 seconds, all of it with music;
then it starts again. Best with the lights off and the sound up.


RUNNING IT FROM A USB STICK OR SD CARD
----------------------------------------------------------------------

  1. Copy the folder "forty-winters" into the TOP FOLDER of a USB
     stick or SD card. These four files belong together:

       forty-winters.prg    the program
       forty-winters.cfg    the settings it needs
       forty-winters.reu    pictures, music and paths (16 MB)
       readme.txt           this text

  2. On the C64 Ultimate open the menu, go into the folder, put the
     cursor on forty-winters.prg, press RETURN and choose "Run".

  3. "Unpacking the snow..." appears while the data is read, then the
     show starts by itself.

The machine loads forty-winters.cfg by itself, because it has the
same name as the program. You need not set anything by hand.


QUITTING, AND USING THE MENU
----------------------------------------------------------------------

Hold RUN/STOP and press RESTORE, at any time. RUN/STOP and Q do the
same. The music stops, the colours are again what they were before the
show, and BASIC is back.

Do this before you open the Ultimate's menu. The menu is drawn in the
same 16 colours as the show, and most scenes make it unreadable. If
you are in it already: leave the menu, quit the show, open it again.

To see the show again, run forty-winters.prg again.


IF IT DOES NOT START
----------------------------------------------------------------------

The program checks the machine and says what is missing.

  "forty-winters.reu was not found"
      It looks on every USB stick and on the SD card, in the top
      folder and in a folder called "forty-winters", nowhere deeper.
      Move the folder there, or load the file by hand: put the cursor
      on forty-winters.reu, choose "Load into REU", then run the
      program.

  "This show needs a PAL machine"
  "No 16 MB RAM expansion found"
  "The command interface is off"
  "Still at 1 MHz: turbo control is off"
      The settings were not loaded. Put the cursor on
      forty-winters.cfg, choose "Load Settings", then run the program
      again.

If it runs but does not look or sound right:

  The dark scenes are nearly black.
      Your screen expects the narrower range of brightness that
      television uses. Look for "HDMI black level" or "RGB range" in
      the screen's own menu and choose "Full" or "Normal/High".

  The picture jumps now and then.
      Something is talking to the machine over the network (a remote
      screen, a file transfer). That stops its processor for a moment.

  There is a thump where the music changes.
      The settings of an older copy are loaded. Load forty-winters.cfg
      from this folder: it sets "UltiSID Digis Level" to Off.

  Not in step, or a black picture with sound.
      The show is made for PAL (50 pictures a second). The .cfg
      switches the machine to PAL; your screen must accept 50 Hz.


WHAT IT CHANGES ON YOUR MACHINE
----------------------------------------------------------------------

Loading the .cfg changes the settings listed in that file: PAL, turbo
registers, a 16 MB REU, the sampler, the command interface, where the
SIDs are and how loud, and the case lights. Everything else stays as
it is. Nothing is written to flash memory: switch the machine off and
on and your own settings are back. If the menu asks whether to save
the changed settings, answer No.

Quitting the show puts the colours back, but not the settings. The
lights on the case stay a plain white until you switch the machine
off and on.

The lights under the keys are left alone on purpose.

The tunnel, the fireworks and one scene of running colours have
bright, quickly changing colours. Please take care if you or somebody
watching is sensitive to flashing pictures.


WHAT THE HARDWARE IS DOING
----------------------------------------------------------------------

  Picture    The VIC draws nothing at all. The 6510 at 64 MHz writes
             the background colour register once for every pixel, so
             every pixel has any of 16 colours: 320 x 200 without a
             single attribute clash.

  Palette    The 16 colours themselves are redefined up to 50 times a
             second through the Ultimate's command interface. All
             fades, the firelight, the northern lights and the change
             of seasons are done that way.

  Sound      Eight SIDs (24 voices) and seven channels of the Ultimate
             Audio sampler play together. When the old computer is
             on its own, one SID plays alone, as it did in 1986.
             All instruments are calculated; nothing was recorded.

  Memory     Nearly all 16 MB of the RAM expansion, fetched by DMA.

  Tunnel     Every point looked up from tables, 160 x 84 of them,
             50 times a second.

  Flight     A landscape of heights, 160 columns in 40 depths, worked
             out and drawn front to back, 50 times a second.

  Case       The lights on the case follow the story.


THE MUSIC
----------------------------------------------------------------------

Old carols, all in the public domain, in new arrangements, with new
music in between:

  Silent Night                  Franz Xaver Gruber, 1818
  Deck the Halls                Welsh, 16th century
  Jingle Bells                  James Lord Pierpont, 1857
  Auld Lang Syne                Scottish, traditional
  Carol of the Bells            Mykola Leontovych, 1916
  Joy to the World              arranged by Lowell Mason, 1839
  We Wish You a Merry Christmas English, traditional


HOW IT WAS MADE
----------------------------------------------------------------------

Pictures were modelled and rendered in Blender and turned into 16
colours by a program that searches the best palette for each one. The
lettering of the BASIC screens was drawn for this demo. Story, words,
music, pictures and code were made with Claude (Anthropic) in December
2026.

It was tested on a C64 Ultimate with firmware 1.2.1, and compared
picture by picture with a recording of its HDMI output.

If you pass it on, keep the four files together.


                          Merry Christmas.
                   Keep something in the attic.

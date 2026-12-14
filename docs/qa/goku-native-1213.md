# Goku music on MMC5

Goku now uses the supplied Dragon Power score. Arthur keeps his previous
music. Music Test row 45 selects Goku. Its nine sound effects are the common
set shared with Pit. The preview menu is separate from gameplay.

| Room | Source requests |
| --- | --- |
| Ground | 4, 5, 6 |
| Water | 13, 14, 15 |
| Underground | 24, 25, 26 |
| Castle | 36, 37, 38 |
| Sky bonus | 7, 8 |

Pipe intro and Star share the startup theme. Death and Game Over share
a cue, as do the clear events. Hurry overlays the current music. Gameplay
pause follows the common mixer mute. The sky cue has 16,384 matched driver
ticks but its full loop length is unknown.

The 46-byte Final Fantasy dispatch now precedes the Goku driver in bank 47.
The linked driver occupies $C800 through $DEB8 inclusive, followed by the
host bridge. The older 5,445-byte estimate in the storage review predates
the new frame handler. Bank 50 dispatches raw ID 24 through the fixed
mapper return. The alternate bit distinguishes Goku during gameplay, and
the menu checks the selected row. Both paths restore the original bank.

The five room starts use controller input and the existing room fixtures.
The 1-1 checks also cover Arthur, Quick Man and all four Final Fantasy
classes. Playback checks measure driver calls and audio register writes.
They do not constitute a listening review of every full track.

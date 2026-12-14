# Donkey Kong music

Music Test row 46 and gameplay use the original Donkey Kong music engine
and all eight music requests from the supplied cartridge. The area cues
repeat on completion. The short event cues use crossover assignments.
Death uses a music cue because the original death effect is outside this
music driver. Donkey Kong Jr. still has his previous music.

| Role | Source mask (hex) |
| --- | --- |
| Ground, pipe intro | 01 |
| Water, stage clear | 02 |
| Underground | 80 |
| Castle, castle clear | 04 |
| Sky, death | 08 |
| Star, Game Over and alternate Game Over | 10 |
| Victory | 20 |
| Hurry | 40 |

The [component test](dk-component-1213.json) checks the eight complete
cues, masked requests and transitions. The [native checks](dk-delivery-1213.json)
cover distinct audio in five room starts, then 14 Music Test selections
and opening playback for Donkey Kong, Donkey Kong Jr., Goku, Mario and
Quick Man directly from Downloads. They measure pitch writes and driver
requests. The low-time return is coded but has no timed gameplay replay.

The driver takes 1,198 bytes in bank 99 at $AEC0. This uses some of the
room in the compact menu prototype. Future repacks must preserve live
music code and recheck capacity before extending the directory.

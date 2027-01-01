# What was measured

Numbers that decisions in Slate Studio rest on, how they were taken, and what they do not say. Add yours with the date, the machine and the way it was measured, also when something did not work.

## Smaller graphics cards (1 January 2027)

The question of [#368](https://github.com/Resinder/slate-studio/issues/368): what works with less than 16 GB on the card, and how long does it take?

**How.** An RTX 5070 Ti with 16 GB (PCIe 4, driver 621.47), 32 GB of system memory, a Ryzen 9 5950X, Windows 11, the models on an NVMe disk. A ComfyUI of its own was started with `--vram-headroom`, which keeps a part of the card free: 4 GB for “12 GB”, 8 for “8 GB”, and so on. Slate Studio's own functions did the work. Each step ran once (the video with 6 GB twice), and the seconds include loading the model. In brackets is the peak of the whole card in GB. The desktop took 1.3 to 2.1 GB of it.

| Seconds (peak) | 16 GB | 12 GB | 8 GB | 6 GB | 4 GB |
|---|---|---|---|---|---|
| Picture, FLUX.2 klein, 1024×576 | 11 | 8 (11.3) | 9 (7.3) | 11 (5.2) | 12 (3.2) |
| Picture, Z-Image Turbo | 15 | 15 (11.2) | 17 (7.3) | 22 (5.8) | 20 (6.6) |
| Scene of 5 seconds, Wan 2.2, 832×480 | 134 (about 15) | 134 (10.9) | 146 (8.2) | 138 (6.9), 141 (7.1) | 140 (6.7) |
| Moving lips, LTX-2, 832×480, 3.5 seconds of speech | 67 (15.1) | 71 (12.8) | 87 (7.6) | 92 (6.8) | – |
| Quick video, LTX-2, 81 pictures | 63 (15.1) | 75 (12.9) | 91 (8.9) | 102 (6.8) | – |
| Fine detail, SeedVR2 | 166 (12.3) | 161 (10.8) | 165 (9.3) | 165 (9.2) | – |
| Music, ACE-Step, 30 seconds | 11 (15.1) | – | 12 (7.2) | 59 (5.1) | – |
| Sound effect, 10 seconds | 5 (11.7) | – | 6 (7.1) | 8 (5.1) | – |

**With 16 GB of system memory.** The “8 GB” card once more, while another program held so much memory that about 10 GB were free for the work:

| | Seconds | Peak in GB | Free system memory at the end |
|---|---|---|---|
| Picture, FLUX.2 klein | 14 | 7.2 | 6.8 GB |
| Scene of 5 seconds, Wan 2.2 | 144 | 8.2 | 1.3 GB |
| Moving lips, LTX-2 | 106 | 8.8 | 3.4 GB |
| Quick video, LTX-2 | 143 | 7.6 | 1.9 GB |
| Fine detail, SeedVR2 | 173 | 14.7 | 5.7 GB |
| Music, 30 seconds | 16 | 7.5 | 5.7 GB |
| Sound effect, 10 seconds | 6 | 7.0 | 4.9 GB |

**What follows.**

- The size of the files says too little. What does not fit on the card stays in system memory and is brought over when it is needed, and with these models that costs little next to the drawing. The LTX-2 set has 25 GB and worked on 6.
- 12 and 8 GB did every step they were given. Stills of the clips, one for each second, showed no difference in quality.
- 6 GB is the limit. The video took about 5 GB for itself, so the desktop and other programs may hold less than 1 GB.
- 4 GB is **not** shown to work. The limit that was set is a wish and not a wall: some steps took more than 4 GB for themselves.
- The same goes for fine detail. It took more than it was given, so its row proves nothing for cards below 12 GB.

`TRIED` in `backend/models.py` holds what came out of this, and the Setup and Models pages advise by it. The other model sets are still judged by the size of their files.

**Not measured:** a real smaller card, an older one, or one in a slower slot (expect longer times); cards that are not from NVIDIA; models on a hard disk; 6 GB together with 16 GB of system memory; HD scenes (“Best”); changing a video with words (Bernini-R) and following a movement (SCAIL-2); the speech engines and the writer on a small card; a whole film in one go.

## A writer that sorts what is different about a look ([#371](https://github.com/Resinder/slate-studio/pull/371))

You say what is different about somebody, and the writer files it under clothes, hair, health, build and so on. 20 texts for people, places and things went through gemma4:12b three times each.

- 59 of the 60 answers could be used. The other one fell back to the words of the user. Nothing was invented that the text did not speak of.
- Translating and sorting in one call went wrong too often with Turkish. Two calls work: into English first, then sort.
- The translator has to be told which languages are possible. Without that, a single “hasta” (ill) was taken for Spanish.
- Only illness, weight and age are turned into signs that can be drawn (“pale skin, dark circles under the eyes”).
- Still goes wrong: “full length” now and then lands under the build, “yırtık kol” (torn sleeve) becomes a torn arm, and “kukuleta” (hood) is translated wrongly, while “kapüşon” works.

## Somebody from every side ([#370](https://github.com/Resinder/slate-studio/pull/370))

FLUX.2 klein draws the sides of a person from the picture from the front, and scenes are then drawn from the side they show.

- Scenes “from behind”, wide, medium and close: with the side 9 of 9 showed the back. Without it 3 of 3 close shots showed the face.
- From above and from below the scenes look about the same with and without the side. The gain is from behind and in profile.
- A face or a beard in the words is drawn on the back of the head. For somebody seen from behind those words are left out (`sides.unseen`).
- The whole back view makes a close shot wider, and what is on the head gets lost. Its upper half keeps both (`sides.near`).
- The face check says something only about three quarters, from below and close (`sides.MEASURED`). On the other sides it sees too little of the face.

**Sides that agree (1 January 2027).** Eleven people whose picture ends above the feet, looked at by eye, on an RTX 5070 Ti.

- Each side by itself made up its own shoes, bag and hair at the back. With a side that is there already as a second reference, they agree.
- The whole second picture helps only the back. Three quarters became a profile, a close-up became wide, and “from below” lost its view. The legs alone do not do that (`sides.rest`).
- “The hair behind the head” in the words drew long hair on men with short hair. “The same hair” did not.
- The right side, drawn by itself with the legs of the left one, faced left. With the legs in a mirror 11 of 12 faced right.
- Without a word about shoes 2 of 11 were barefoot.
- “Three quarters” turned the head too far: with “half way between front and profile” all of 6 people came out close to a profile. “About 40 degrees, both eyes can be seen” was better, but one of 3 was still nearly a profile. “Almost facing the camera, turned only slightly, about 20 degrees” draws what people call three quarters: both eyes in 8 of 8 drawings of 4 people, and then with each of 18 others.

**The other side of a place (1 January 2027).** Ten places, looked at by eye. The writer looks at the picture and invents what stands behind the camera, and the picture model draws that.

- Asked for a “plain” other side in at most 25 words, it gave bare walls with a bench and a few crates, lit by day although the place was dark. Beside the first picture it looked like another film.
- Asked for the largest thing, then five or six more with their material and colour, and then for the light, in 40 to 60 words, 8 of 10 have the life and the light of the first picture. A roof terrace got a stone ruin, and a metro platform lost its rails.

## A new song from a song (1 January 2027)

Somebody gave a song to start from, with new lyrics, and mostly got the old song back. The composer starts from the sound of the given song, and `change` says how much of the way it goes again. How much stays?

**How.** ACE-Step 1.5 XL on an RTX 5070 Ti, songs of 60 seconds with the words of another song. “Words” is the share of the new words that whisper hears (`sung.share`). “Melody” compares the notes over time with the given song: the same song is 1, songs that have nothing to do with each other come to about .1. For “sound”, three very different songs (metal, lo-fi, dance) were given three times each, with a description that says nothing of the style, and the result had to be nearest to its own song in timbre. By chance that is 3 of 9.

Two sung ballads:

| `change` | Melody | New words |
|---|---|---|
| no song | .07 to .12 | .11 to .87 |
| .3 | .88 to .94 | 0 to .12 |
| .5 | .72 to .84 | 0 to .25 |
| .7 | .23 to .35 | 0 to .73 |
| .8 | .10 to .29 | .15 to .70 |
| .85 | .09 to .22 | .15 to .85 |
| .9 | .02 to .16 | .42 to .86 |

Three styles:

| `change` | Right sound, of 9 | New words, mean | Melody, mean |
|---|---|---|---|
| no song, only its tempo | 2 | – | – |
| .7 | 7 | .69 | .50 |
| .8 | 7 | .84 | .40 |
| .8, another tempo than the song | 7 | .82 | .39 |
| .85 | 5 | .87 | .32 |

**What follows.**

- Up to .5 it is the same song, and the new lyrics are not sung. The page now says so.
- .8 keeps the sound and sings the new words. It is what you get when you choose nothing.
- Single takes differ a lot, so `sung.compose` listens and tries again, up to four times.
- The tempo of the given song need not be found first.
- ComfyUI's `ReferenceTimbreAudio` is no help: over the whole way 0 to .09 of the words were heard. The model's own plan (`generate_audio_codes`) together with a song brought nothing either.

**Not measured:** how it sounds to an ear, songs without singing, whole songs of some minutes, and the smaller and the older model.

# The library: one character, many looks, many episodes

A design. "Order of building" says what is built. It began like this: a film made its people, and they stayed in it unless somebody pressed "Save to the library"; an entry had one picture and one voice. Whoever makes a series needs it the other way round: a character is made once, with its voice, and every scene of every episode shows that same person, whatever they wear and however they are.

## What somebody can do then

1. Make a character in the library, with a face and a voice, before there is any film.
2. Give it looks: a coat, short hair, ill, ten years older. The face stays.
3. Say in a scene which look it shows. The writer proposes it from the story.
4. Start the next episode with the same people, places, voices and style, and with what has happened so far.
5. Change a character later without changing an episode that is finished.

## Decisions, and why

**Looks are a list inside the entry, not entries of their own.** Ayşe with short hair is not a second Ayşe. As entries of their own they would stand side by side in the library, each with a voice that drifts apart, and a film could not tell that they are one person. The price is that one entry holds more files; with a small picture for the lists that costs nothing on the page.

**What stays and what changes are two groups of fields.** Today `look` is one text: "a woman of 34, long dark hair, green coat". With a look "short hair" the picture model would get both. So:

| Stays (identity) | Changes (look) |
|---|---|
| age, face, eyes, skin, height, marks; way of speaking and story in `about`, as today | hair, build, clothes, state (ill, tired, hurt), years older or younger |

A look states only what is different; everything else comes from the usual look. An old entry keeps its one text as it is. "Sort this into fields" has the writer do it once, and the user sees the result before it is kept.

**A look is always drawn from the base picture, never from another look.** Copies of copies drift: after three steps the face is somebody else's. "Ill and with short hair" is therefore a look with both words. The user's own photo can be the picture of a look too.

**A new base picture makes the looks old, it does not delete them.** They are marked "Drawn from an earlier picture", with one button that draws them all again. A film that made an entry changes its base picture while nobody else uses it (`keeper.py`), so this happens in daily work.

**The face is checked with what is there (`faces.py`), against the base.** `SAME` (0.363) and above: kept. Below: drawn again, at most twice more, and the likest one is kept. Under `STRANGER` (0.2) it is marked "Looks like somebody else" and no scene takes it by itself. Between the two it says "Close. Have a look yourself". For "older" or "much heavier" a lower number is normal, so a mark never forbids anything: the user may say "This is them".

In a scene the face is compared with the picture of the look that is worn, because that is what the viewer saw before.

**Sides are apart from looks.** A look is other clothes or other hair; a side is the same person from the left, the right, behind, above, below, three quarters, the face near and the face in profile. Every look has its own sides, because the back of a coat is not the back of a shirt. They are drawn from the picture of that look, or are the user's own photos, which count as agreed. The right side is the left one in a mirror: drawn by itself it came out as somebody else. The picture from the front often shows neither the shoes nor the hair at the back, so each side used to make them up anew. Now the left one is drawn first and the others take them from it (`sides.rest`): the back sees all of it, three quarters and above only the legs, because a whole second person turned them round. Only the sides that show the face are compared with it.

**A scene takes the side it shows** (`sides.chosen`): from the stage when people stand there, else from the angle, else from the words, and from words only with one person in the scene. The side takes the place of the front as a reference. Sides are read from the library when the picture is drawn, a film holds no copies of them: one that is added later helps the next picture, and a scene that is drawn already has to be drawn again to get it. They are used only while the film shows the person exactly as the library does.

**From behind, nothing is said about the face.** Trial on a real card (1 January 2027, FLUX.2 klein, an old man with a beard and a hood, a woman with a sign on her back): with the back as the reference and the usual words, a beard or a face came out on the back of the head; with front and back together a person could stand in a wide picture twice. With the back alone and no words about their looks, 9 of 9 scenes were right, wide, medium and close. A closer shot gets the upper half of the back, or the hood gets lost. Drawn from the front, as before, 3 of 3 close shots “from behind” showed the face.

**A child is an entry of its own.** A face at 8 and at 40 cannot be compared by the model, and voice and height differ too. The two are tied together ("Ayşe as a child"): one is made from the other, they stand side by side in the library, and the writer takes the right one in a flashback. Whether they look like one person is for the user to judge.

**A film keeps its copies.** That is so today, and it is what a series needs: a finished episode never changes by itself. The copy remembers which files it came from. When the library has others now, the film says so and offers three things: compare, take it over (with the number of scenes that are drawn again and the time that takes), or leave this episode as it is. Only another picture, voice or look counts as newer; a new name or tag does not.

**A series is a project with a cast.** No new kind of thing beside projects: "Make this a series" on a project. It keeps who is in it and which look each one has now, the places and things, a preset (look, format, narrator, music style), theme music, and what has happened so far. A project of today is only a name that goes with its last film; a series stays, also without an episode.

**The state goes along.** Hair that is cut in episode 2 is short in episode 3. A new episode starts with the look that each person wore in the last scene of the one before, says so in one line per person, and lets the user change it.

**What has happened so far is a text that the user owns.** After an episode the writer adds two or three sentences. The user can change every word, and what they changed is never written over. The writer gets at most about 400 words of it; older episodes are pulled together, not cut off.

**Places have views and light, things have views.** Both use the same list as looks.
- Light (day, evening, night, rain, snow) is drawn from the base picture: same walls, other light.
- Another side of a room is made up: nobody has seen it. It is made once and then kept, so that it is the same wall every time. The page says so.
- Views of a thing come from its 3D model when TRELLIS.2 is installed (`solid.py`): then the back is the same in every picture. Without it they are drawn, like the sides of a place.
- A place has one sound of its own (ambience) that runs on under all scenes there.

**Sounds and music are entries too.** They have a sound and no picture, as "voice" does now. A theme is a music entry.

**The voice stays, how it is said changes.** An entry has one base voice. A look may say how it speaks ("weak, hoarse"), and that goes into the way of speaking that a line has already. Older by twenty years may have a sample of its own. Recordings in several moods are samples of the same voice, not other voices. Making and comparing voices is a page of its own, the voice studio (`#/voice/…`).

## What is said, not promised

These stand in the app, in the place where they matter:

- **Several people in one picture**: at most four references go into a picture. From three people on, faces and clothes get mixed up more often. Two at a time work best.
- **Small faces**: a face narrower than about 28 pixels cannot be checked or mended. In a wide shot a person is known by hair and clothes, so a look should differ clearly there.
- **Moving video**: the face is checked in the first picture, not in every frame. It can change when somebody turns around.
- **Large changes**: much heavier, thinner or older changes the face as well. The likeness is a measurement, not a proof: the eye decides.
- **Voices**: a voice stays recognisable when it whispers or is ill, but less so when it screams.

The trial on a real card (26 December 2026, FLUX.2 klein 4B, six drawn people with six looks each, one try, 6 seconds a picture): 34 of 36 reached 0.363 and one stayed under 0.2. What it changed:

- **Hair and clothes work**, with the same person every time.
- **Heavier and thinner came back unchanged**, and so with the highest numbers (0.886 to 0.954; what did change had 0.946 at most, and nearly always under 0.83). So a very high number is no success: from 0.88 on (`looks.STILL`) a look that is not only clothes counts as "Hardly changed" and is drawn again with stronger words and without the close-up of the face, which holds the weight too.
- **"20 years older" made everybody 70.** Older is asked by the age itself, from the age in the facts. Low numbers are normal here.
- **A "red nose" became a clown's.** Illness is described by skin, eyes and hair.

Not measured: whether the stronger words are enough, several tries, a face from the side.

## How it is kept

One folder per entry, as now. `entry.json` gets fields; none is renamed or taken away:

```
facts     {age, face, eyes, skin, height, build, hair, marks, clothes, rest}   short texts, all optional; others for places and things (library.FACTS)
said      the look that the facts make
looks     [{id, name, words, changes: {hair, build, clothes, state, age, ...}, file, of, after, made, alike, agreed, still, sorted, how}]     still: hardly changed; of: the picture it was drawn from; after: the side of a place it is the light of; made: a side that Slate made up
pictures  [{id, role, look, file, of, alike, agreed}]     the sides of a person: role is one of library.SIDES; look: the id of the look, "" for the usual one; of: the picture it was drawn from, "" for the user's own
samples   [{id, mood, wav, name, sec}]  the same voice in other moods; gone when `sample` becomes another recording
asks      {gender, age, pitch, timbre, energy, mood, accent, own}   how the voice was described when it was made
sorted    {of, facts}      only without facts: the look in fields, as the writer sorted it before a look was drawn; of: the text it was made from
sight     {of, inside, light, far, seen, opposite}      only of a place: what the writer saw in its picture
young     {of, as, pic, drawn}      only of a child or a youth: of: the entry of the grown one; as: child, youth; pic: the picture of theirs it was drawn from; drawn: what came out. An entry that is gone ties nobody
tags      [text]      liked  true/false      from  {fid, title, cid}   only when a film made it by itself; gone once the user changes it. cid: who it is in that film
```

`image`, `look` and `sample` stay what they are: the base. The facts make the `look`, so films need to know nothing about them. When a film or an older Slate writes another look, that one counts and the fields are empty again. A look whose `of` is not the present `image` was drawn from an earlier picture. An entry without the new fields is a character with one look.

In the words of a look, what is different takes the place of the usual. That needs fields, so a look without facts is sorted by the writer when a look is drawn, and kept in `sorted`; the look itself stays as it is, and counts again as soon as it is another text. A look drawn before that (without `sorted`) keeps its words until it is drawn again, so that no scene grows old by itself.

**A look says only what was said.** The writer turns the words of the user into fields, and it likes to add: "seen from behind" came back with another hair colour and a vest. So the words are put into English first, and then each field has to name the ones it comes from (`planner.look_change`); both at once goes wrong too often, above all with single words. A field that names none, or only those that name the side, is dropped, and so is what the entry says already. What is left stands in the opened look under "What is different", where every field can be changed or emptied.

A `sample` that Slate made has `said`, the words in it: the natural voice needs them to copy it. `speed` is the pace, and goes into a film with the voice.

The sound of a place is its `sample`, with `air`: true, so that it is never taken for a voice. In a film, a cast member gets `looks`: copies `{id, name, look, how, of, file}`, with the words already put together and `of`, the file it was copied from. A scene gets `wears`: `{cast id: look id}`, for people, places and things alike; nothing there means the base.

`DATA/series.json` holds, by the name of the project: the cast (`{id, look, after}`), whom the user took out, the preset, the theme and the order of the episodes. Whoever is in an episode belongs to it without being written there. A look that the user chose counts until a later episode than `after` shows something else. The story so far is `story`, `{episode: {title, text, by, of}}`: `by` says who wrote it last, and `of` what the writer had read, so that a changed episode is told again. `older` keeps the first episodes pulled together, as soon as all of them are more than 400 words. `notes` are the maker's own: `truths`, `[{text, shown, ep, knows: [{id, ep}]}]`, and `threads`. `ep` is the episode from which the viewers may learn it, 0 when nobody has said; `shown` is what is seen until then.

`GET /library/uses` says what each project uses, `{name: [ids]}`, read from its films and, for a series, its cast. Nothing about it is written down.

Three things to mind in the code of today:
- `library.put` deletes every file in the folder that it does not know. It knows the new ones now (`library.extras`); a new list with files goes there.
- `backup.py` checks every entry that it brings back. New fields and files need a place there (`library.one`), or a backup loses them without a word.
- An older Slate that opens the same data and saves an entry would delete the pictures of its looks. So these files are in `more/` inside the entry, which the old code cannot delete (it only unlinks files).

## With one entry and with five hundred

- Empty: a starter cast to add, or "Make a character".
- The lists show small pictures (about 320 px), made when a list first asks for it, so that old entries have one too.
- Search in name, words, tags and looks; a filter for the kind, for tags and for favourites. 60 at a time, then "Show more".
- What came from films by itself is folded behind "From your films", so that it never buries what somebody made.

## Order of building

1. **The shape**: new fields, files, backup, small pictures. Nothing new on the page yet. All the others need it.
2. **Looks** in the library, and the scene says which one (done).
3. **Kept by themselves**: what a film makes goes to the library (done).
4. **Places and things**: light, views, ambience (done).
5. **Series**: cast and state story so far, and "newer in the library" (done).
6. **Voices** (done), and the **starter cast**: both can run beside 2 to 5 once 1 is there. More ways in and out (many files, a folder, a video, some entries as one file): done.

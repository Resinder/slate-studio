# Help

One text for the guides on the pages and for “Ask Slate”; `backend/help.py` reads it. A heading starts a part, and the comment under it
holds its id and address; the one after it has words people use for this part that are not in its text, also in Turkish, so that a question finds it.
Each part holds at most 3000 characters: the writer gets only the parts that fit the question. A numbered line is a step of the guide on that page; the comment at its end says which element it points at.

## Home
<!-- home #/ -->
<!-- words: night overnight tonight queue batch gece sıra kuyruk toplu start begin first anasayfa ana sayfa başla nereden arama bul -->
The first page. Your latest work stands first, with what each film waits for. Below it are the rooms: every kind of thing Slate Studio makes has one.

1. **Choose what to make.** Each door opens a room: a film, an ad, your own clips on a timeline, a video, a picture, a logo, a poster, a 3D model, music, a voice, a video in another language, or what your own ComfyUI workflow makes. <!-- #doors -->
2. **Or begin with a file.** Pick a picture, a video or a sound, and Slate Studio offers what can be made of it. You can also drop the file on this page. <!-- [data-act=start] -->
3. **Go on where you stopped.** Your latest work appears here, and each film says what comes next, for example “4 of 22 scenes to decide”. Everything else is under Your work. <!-- #latest -->

Film, Ad and Edit always stand in the menu. “Single tools” opens the others, and the menu stays as you leave it. On a phone, “Make” at the bottom has every room, and “More” has Brands, Models and Setup.

After long work, for example over night, “While you were away” says what was made, what was made again and why, and which scenes need a look. A click opens the scene. “I have read it” puts the report away.

**Several films over night.** Choose “Render tonight” in the three dots of a film, or choose several under Your work. The episodes of a series go in their order. The list then stands on this page: change the order, say before which hour nothing may begin, and press “Start”. Leave the computer on: it does not go to sleep by itself meanwhile. When you use it again, the film under work stops, what is finished of it is kept, and it goes on after 10 minutes without mouse and keyboard. A film that fails does not hold up the others. After a crash or a restart the list goes on as soon as Slate Studio runs again.

**Search all** in the menu, or Ctrl+K on any page, finds your work, projects, the library, brands, presets, workflows, pages, settings and help. In an open film it also finds scenes. You can type a question too.

## Film
<!-- film #/make/film -->
<!-- words: movie story idea create hikaye senaryo öykü film yap fikir sahne sayısı yatay dikey -->
An idea becomes a storyboard: scenes with pictures, words and sounds that you can change. Nothing is rendered until you press the render button.

1. **Say what it is about.** A few sentences are enough, in any language. The writer turns them into scenes. <!-- #synopsis -->
2. **Choose look and shape.** A look gives all scenes the same style. The shape decides where the film fits: 9:16 for phones, others under “More”. <!-- .setup -->
3. **Set scenes and language.** Say how many scenes there are, which language is spoken, and whether the people in the film talk. <!-- .bar -->
4. **Begin with what you have.** “From your files”: up to 8 pictures or videos, and every file becomes one scene. “From your library”: people, places and things that the film is about. “Finished script”: paste it, or open a PDF, Word, Final Draft or text file. Every word stays as you wrote it, you see at once which scenes it makes (“Split here” and “Join with scene” change that), and a long one becomes more films. A preset brings the settings of an earlier film. <!-- .kind -->
5. **Write the storyboard.** The writer loads first, so this can take a minute. “Start blank” gives you an empty storyboard without the writer. <!-- .go .primary -->

## Ad
<!-- ad #/make/ad -->
<!-- words: advert commercial promo spot product customer reklam tanıtım ürün satış müşteri -->
A short spot for a product. It works like a film, with a call to action and an end card.

1. **Describe the product.** What it is, who it is for, and the feeling it should leave. <!-- #synopsis -->
2. **Say what people should do.** The call to action, for example “Order yours today”. <!-- [data-d=cta] -->
3. **Show the product.** Choose it from your library, or give the address of its web page: Slate Studio takes its name, description and picture. With several products you can have one ad for each, all in the same style. With your own files, every file becomes one scene. If the client has already approved the text, choose “Finished script”: not a word is changed. <!-- .kind -->
4. **Write the storyboard.** You can change every scene before anything is rendered. Your logo and the end card are among the settings of the film, under Text. <!-- .go .primary -->

Some models may not be used for ads or other paid work, or only below a yearly revenue. The Models page says which.

## Edit
<!-- edit #/make/edit -->
<!-- words: cut montage join kurgu montaj birleştir kes klip kendi videolarım -->
Your own videos, photos and music on a timeline. No model is needed.

1. **Drop your files here.** Videos, photos and music. They come in order on a timeline, which opens. <!-- [data-act=startedit] -->
2. **Or start empty.** You can add files later, and things you made in the other rooms too. <!-- [data-act=blank] -->

## The open film
<!-- storyboard #/make/film -->
<!-- words: undo redo scene take character cast consistent same geri al sahne çekim karakter oyuncu kadro aynı görün tutarlı açılış yeniden çiz kendiliğinden kaydet -->
The storyboard and the timeline of a film or an ad. Changes are saved by themselves; Ctrl+Z takes them back.

1. **Four steps.** Story holds the words and the cast, Storyboard the pictures, Shoot shows how far the scenes are, Edit is the timeline. Each says how far it is, and you can go to any at any time. <!-- #steps -->
2. **Choose a scene.** Click its card, or its clip on the timeline. Drag it to move it; on the timeline, pull its edges to trim it. On a phone it opens in a sheet, with the rest under More. <!-- .board,#strip -->
3. **Change it.** With a scene chosen, its picture, movement, sound and text are here. You see its text while you type it. Without one: look, voice, music, text and finish of the whole film. <!-- #side -->
4. **Press the yellow button.** It always names what comes next, and how long that takes: “Draw the pictures”, then “All fine, shoot”, and “Export” at the end. “Render film”, beside it, makes everything at once. <!-- #acts -->

A changed scene is marked “Edited”, and “Update film” renders only what changed. You can stop at any time: what is finished is kept, and “Continue” goes on from there.

When a scene goes on from the one before without a cut, you can still make either of them again alone: the new take starts where the scene before ends, and ends where the scene after starts. Scenes in which lips move or that follow your video cannot do this; then “Make the shot again from here” makes the scenes after it again too.

Every render of a scene is kept as a take, and you choose which one is in the film. The writer can change one scene, add a scene, or go through the whole script: say what should be different, for example “make it night”.

Under Voice, “Use your own voice” sounds most natural. Or say how the film is told, and Slate Studio makes a narrator for it. “Who tells the film” gives the narration to somebody of the cast, in the voice of their own lines. How a character sounds, for example “male, elderly, deep and hoarse”, stands under Cast: change the words, and their lines get another voice.

“Try other openings”, in the step Story, suggests three other first scenes. Each you choose becomes a film of its own beside this one, and only its first scene is made new. Show them to different people, and keep the one they stay for.

The cast holds people, places and things that come back. Slate Studio draws each one once and builds the scenes from that picture, so they stay the same; the time of day and the weather are those of the scene. This needs the model FLUX.2 klein.

“Do they look the same?”, in the step Story under Cast, shows every person, thing and place that is seen in several scenes, side by side, and says where one looks different: another coat, another colour, a boy instead of a girl. Slate Studio checks this after each render. “Make scene 4 match” puts the right look into the cast and marks the scene; update the film to make it again. What comes from the library has “match the library” there: its picture counts. If the difference is meant, open the scene and press “It is fine like this”.

## What happened stays
<!-- stays #/make/film -->
<!-- words: wound cut blood bruise sweat dirt torn broken heal continuity stays next scene yara kesik kan morluk ter kir yırtık kırık iyileşme devamlılık kalıcı sonraki sahne -->
A cut above the eye, sweat, a torn shirt or a broken cup shows in every scene after it, until it changes or is over. For a new film the writer notes these by itself; for a film you have already, press “Let the writer find what stays” under Cast. Each card of the storyboard says what holds there, and “new” where it begins or changes.

To set one yourself, open the scene in which it happens and press “Something happens here that stays”: choose a ready one or write your own, then say from which scene it looks different and from which it is over.

For a memory, switch on “Before it happened to …” in that scene. In a series, what has not healed goes on into the next episode. Scenes that change by this are marked “Edited”.

## Check a film before it is animated
<!-- check #/make/film -->
<!-- words: approve approval check preview picture fine redo before animate onay onayla kontrol önizle resim beğen yeniden canlandır -->
Drawing a picture takes seconds, animating it takes minutes. “Draw the pictures”, above a new film, draws the first picture of every scene and records the lines; you see them on the storyboard. If you want the film in one click, press “Render film” instead.

1. Look at a scene. “Large”, over the storyboard, shows the pictures big, plays the lines, and says what the checker thinks of each picture.
2. Press “Fine” or “New picture” on its card. On a large card you can also press “Change” and say what should be different, for example “make it night”. Changing needs the model FLUX.2 klein.
3. “Make 2 pictures again” does what you asked for. The old picture stays until the new one is there.
4. “Only what is fine” makes those scenes and leaves the others. “All fine, shoot” takes the rest as fine too, makes every scene that is missing and finishes the film. Both say about how long that takes.

A scene that goes on from the one before has no picture of its own: it starts with the last picture of that scene, and can be animated once that scene is fine. A picture that you called fine stays, also when its clip has to be made again. If you change a scene afterwards, look at it once more.

On the large cards, by keyboard: the arrows go from scene to scene, Space is “Fine”, R “New picture”, C “Change”, and P plays the line. With more than six scenes you can list only those to decide or the weak ones, and “All are fine” takes all that are left. You can go on choosing while Slate Studio works.

## The storyboard of a film
<!-- cards #/make/film -->
<!-- words: storyboard card move order reorder several select print pdf course tension mood thread arc gerilim gidişat hava ip merak kart taşı sırala sıra seç yazdır storyboard'u -->
The storyboard shows every scene as a card. Click a card and the scene opens in the panel beside it; the board stays where it is.

Name somebody or something from the cast in a scene’s words, also with a Turkish ending (Kaya’nın), and it is in the scene a moment later. Whoever you take off a scene stays off. Words under Sound that begin with a name, like “Kaya: Come on!”, offer “Kaya says this”.

A card says who is in the scene and where it is, how the camera moves, how long it lasts, whether it is rendered, and how many notes and pictures it has. “Small” shows only the pictures, so that more fit on the screen; “Large” is for looking closely.

To move a scene, drag its card; on a phone, hold it first. With the keyboard, Alt and an arrow moves it, and the arrows alone go from card to card. “Move to…”, beside the scene's name, puts it at a place far away. Ctrl or Shift and a click chooses several, which move together. A picture or video dropped on a card is for that scene; beside the cards it becomes a new one.

**The course of the story.** “Course”, over the cards, shows the whole story at once: the tension of each scene as a line, the moods of the music, who appears where, and the threads, which are what the story has begun and the viewer waits for. “Let the writer guess” reads the scenes and fills it in. Drag a point up or down, or use the arrow keys on it; type a thread, and say in which scene it opens and closes. What you set yourself stays when the writer guesses again. A number at the top opens its scene. Nothing here has to be rendered again, and pictures and music do not follow it by themselves.

“Print or PDF”, over the cards, puts the storyboard on paper: every scene with its picture, its words and its length, the cast, and a line to sign. In the print window, choose “Save as PDF” to send it to somebody who has to approve it.

## An open edit
<!-- timeline #/make/edit -->
<!-- words: split trim freeze speed clip photo zaman çizelge böl kırp dondur hızlandır yavaşlat klip kısalt noise hum echo loud dark shaky better gürültü uğultu yankı karanlık titrek iyileştir -->
The timeline of the Edit room.

1. **Arrange your clips.** Drag to move, pull the edges to trim. Slide a clip a little over the one beside it, and the two blend. <!-- #time -->
2. **Cut at the play head.** Split, freeze the picture, duplicate, delete, put words on a clip. “?” lists the keys. On a phone, the rest is under Tools. <!-- #tools -->
3. **Set each clip.** With a clip chosen: speed, loudness, text, and how it fits the frame. Without one: format, music, voice, captions and title. <!-- #side -->
4. **Finish the film.** This makes one video file. After that you can export it. <!-- #acts -->

Another format, such as upright instead of wide, leaves the length of your clips and all your cuts as they are. The clips are fitted when you finish the film.

“Take out breaths and pauses”, on a clip with speech, listens and shows what it found: breaths, long pauses, filler words, words said twice. Listen to each, choose, and cut them all at once. A long pause gets as short as the speaker’s usual one. Filler words and repeats need the model Dubbing. “Closer” sets how near a clip is seen.

“Improve sound and picture” measures a clip of yours: background noise, hum, echo, a voice too quiet or uneven, too dark, pale, a wrong colour, a shaky camera, grain. It ticks what is worth mending; you choose what and how much. Your own file never changes, and “Take back” returns to it. New details for a small picture take long and need SeedVR2; they are never ticked for you.

“Captions”, on a clip in which somebody speaks, writes down what is said, in any of the 12 languages; for all your clips at once it is under Text, when no clip is chosen. “Correct the captions” shows the lines, to listen to and to correct by hand: the times stay with the words. It needs the model Dubbing.

The + adds a scene from one sentence, a file, a title or a black moment.

Pull the end of a sound to make it longer than its file: music goes on in time, wind without a gap, and a voice speaks slower. Its line sets how loud it is, its two dots fade it; so do its settings. Sounds move with their clips, unless you turn that off beside “T” or under Tools.

A right click on a clip or a sound opens its menu. “Another file in its place”, there and in the settings, puts a better version of a file where the old one was: place, length, words, transition, speed and loudness stay. If the new one is shorter, you see its end, or a shorter clip. The old video stays as a take. Drop files on the timeline at any time; over a clip with Alt held, the file takes its place. A photo stands still, or the camera glides over it. “Turn, mirror, choose the part” in its settings shows all of a photo or clip of yours: turn it, mirror it, and drag the bright part to what the film should show. The model Bernini-R can change a finished clip.

## Video
<!-- video #/make/video -->
<!-- words: clip animate camera canlandır hareketlendir kamera video yap fotoğrafı -->
One clip from words, from a picture that starts to move, or from a video of your own.

1. **Say what you want to see.** Who does what, and where. <!-- [name=topic] -->
2. **Direct the camera.** Shot, angle, lens, light and movement, each chosen from an example. You can leave all of them open. <!-- .choices4 -->
3. **Start from your own file.** A picture is brought to life. A video stays as it is and gets a voice, music or effects. <!-- .dropzone -->
4. **Make it.** You can order several versions at once. The result appears on this page. <!-- .send -->

“Change your video” keeps the movement and the camera and changes the look, the light or who is in it (model Bernini-R). A person's lips follow the words when you start from a picture with a clear face and write what is said (model LTX-2).

## Picture
<!-- picture #/make/picture -->
<!-- words: image photo background transparent brush paint over remove object repair hand retouch inpaint boya fırça sil kaldır düzelt el draw resim görsel fotoğraf arka plan şeffaf saydam çiz -->
Draw a picture, or change one you have.

1. **Say what you want to see.** Or say what should be different when you bring a picture of your own. <!-- [name=topic] -->
2. **Add your pictures.** Up to 4. Name them in your words: “the woman from image 1 holds the bottle from image 2”. <!-- .dropzone -->
3. **Make it.** Order up to 4 versions and keep the best one. <!-- .send -->

For a picture without a background, switch on the transparent background. With a picture of your own and no words, only its background is taken away. The result is a PNG.

“Paint over a part” changes only what you paint over: repair a hand, take something out, or add something. Paint a little over its edge, then say what should be there and choose “Draw it”, or choose “Take it out”. You see the result first, and can have another version; “Use it” makes a new picture of it here, and the one before stays. Everything you did not paint over stays exactly as it is. The same button is at the picture of a scene, of somebody in the cast, of a poster and of an entry in the library. This needs the model FLUX.2 klein. A picture without a background cannot be painted over: do that first, then take the background away.

## Logo
<!-- logo #/make/logo -->
<!-- words: icon mark symbol svg logo amblem simge işaret -->
A mark and a name that stay sharp at any size.

1. **Write the name.** A second line is possible. <!-- [name=name] -->
2. **Describe the mark.** Say what it should show, or leave it empty for a logo of letters only. You can also bring a sketch. <!-- [name=topic] -->
3. **Make it, then change it.** Words, font, layout and colours change at once, without waiting. <!-- .send -->

The download is a zip with SVG and PNG, in colour, white and black. A film can take the logo. Slate Studio does not check trademarks: look for similar logos before you use one.

## Poster
<!-- poster #/make/poster -->
<!-- words: flyer social post carousel print size afiş boyut baskı poster broşür gönderi kaydırmalı sosyal medya instagram -->
Posters and pictures for social media: words, picture and layout as one design in every size you need.

1. **Say what it is for.** The writer finds the words and the picture. Or write the words yourself. <!-- [name=topic] -->
2. **One picture or several.** A post to swipe through has up to ten: a cover, and one thought on each picture after it. <!-- [name=pages] -->
3. **Make it.** The same design comes in six sizes, from a square post to A4, and in others if you like. <!-- .send -->
4. **Change what you like.** Words, colours, font, layout and the place of the picture: you see every size at once. One size can also be put right by itself. <!-- #edit -->

Under the open poster, “Add a picture to swipe to” makes a post of any poster. Each picture has its own words, layout and, if you like, its own photo or drawing; colours, font and logo are shared. Earlier and Later change the order.

**The same design again.** “Another like this”, under the open poster or in its three dots, makes the next one of a series: say what it is for, and the writer fills the same fields. Layout, colours, font, logo and the number of pictures stay. A new picture is drawn, or you bring your own; in a post, all pictures then show yours. Without the writer the fields are empty and wait for you. The first poster stays as it is. When you choose a brand in the form, “Your look” offers the last poster of this brand, or the newest one you marked as a favourite.

When you have replaced or painted over a picture, “Bring back the picture before” gets the old one again. Press it once more to return to the new one.

**A QR code.** Put a web address, or any text up to 300 characters, into “QR code to” and every size carries a code that a phone reads, dark on a light plate. It is made on your computer and leads straight to what you wrote, with no link service in between. Letters like ş or ğ and emoji take more room than plain ones, so a text with many of them has to be shorter; Slate Studio says so when it is too long.

Downloads are a PNG for each size, a PDF for printing, or all chosen sizes as a zip. In the zip of a post to swipe through, the square, portrait and story sizes and your own in pixels are folders with the pictures in their order. LinkedIn takes such a post as one PDF: “PDF for LinkedIn”.

## The sizes of a poster
<!-- postersizes #/make/poster -->
<!-- words: poster size sizes only one different bleed cut marks print shop business card a3 a5 banner afiş boyut tek yalnız matbaa baskı kartvizit el ilanı taşma payı kesim -->

**More sizes.** The poster begins with six. “More sizes”, at the end of their row, has more for the screen (YouTube cover, page header) and for print (A3, A4 lying, A5 flyer, business card, 2 × 1 m banner), and takes a size of your own in pixels or mm. A side has 250 to 8000 pixels or 40 to 3000 mm, and the longer one is at most three times the shorter one, because the words would not fit otherwise. A poster has up to 12 sizes, and you can take out those you do not need. A brand can have its own sizes too: choose them on its page, and its new posters come in them.

**One size by itself.** What looks right in the story can spoil the square. Click the size that needs something else and choose “Only this size” under the row: its layout, where the words stand, and the place and size of the picture then change only there, and it is marked “By itself”. Words, colours, font and logo stay the same in all sizes. “As the others” takes it back. In a post to swipe through, this is for each picture. When you draw or bring another picture, it is placed anew in every size.

**For a print shop.** “PDF to print” has the real size in mm: that of the size on show, or else the first one for print. Up to A3 it has 300 dots per inch; larger ones have fewer, because they are seen from further away. “3 mm bleed and cut marks” lets the picture go on 3 mm over each edge, as in a mirror, and shows where to cut. The colours are RGB, not CMYK: ask the print shop whether it takes that.

## 3D
<!-- object #/make/object -->
<!-- words: 3d model glb blender turntable print label üç boyutlu nesne döndür etiket -->
An object you can turn around, from a description or from a photo of it.

1. **Say what the object is.** One single thing: a chair, a bottle, a toy. Slate Studio draws it first. <!-- [name=topic] -->
2. **Or bring a photo.** Choose one that shows the whole object, a little from the side. Its background is taken away. <!-- .dropzone -->
3. **Say if there is print on it.** For a bottle, a box or a can, tick “It has a label or print”. The sides that the photo does not show then come out clean. <!-- [name=label] -->
4. **Make it.** Then drag it to turn it, and scroll to come closer. <!-- .send -->

The download is a GLB file with its colours, for Blender, game engines, PowerPoint, web pages and shops. “Save this view” gives a PNG without a background from
the side you see. The same view goes on into a picture, a video, a poster or the library. “Turntable video” films it while it
turns round once: choose the shape, the length, and a colour or your own picture behind it.

The side in the photo looks as in the photo, print and all. The other sides are made up. When the model came out in another shape than the photo, as leaves and other fine
things do, print on it is garbled. A flat drawing stays flat. This needs the model TRELLIS.2.

## Music
<!-- music #/make/music -->
<!-- words: song lyrics tempo background instrument müzi şarkı beste söz enstrüman melodi -->
A song or a background for a film, from 5 to 240 seconds.

1. **Say what it should sound like.** A style, instruments, a mood, in any language. One clear idea sounds best. <!-- [name=topic] -->
2. **Set the length, and how it ends.** Tempo, key and time are optional. <!-- [name=musicseconds] -->
3. **Add lyrics if someone should sing.** Leave them empty for music without singing. <!-- [name=lyrics] -->
4. **Make it.** Order several versions and compare them. <!-- .send -->

“How it ends” has three choices. “It comes to an end” makes a whole piece. When the model does not come to an end in time, Slate Studio tries again, up to three times, and else lets the piece fade out on a bar line. “A loop” is made of whole bars, and its end goes over into its beginning. “Part of a longer piece” stops on a bar line and dies away. So the piece can be some seconds shorter or longer than you asked for; its real length stands below it. A piece made from a song of yours always fades out, for the model does not write it an end.

With the models for Dubbing, Slate Studio listens to every song: it composes up to four times and keeps the one in which most of your words are heard. So a song can take up to four times as long. Below the song you read how many. Singing is hard to write down, so take the number as a hint and trust your ear. Few words heard? Take fewer lines or more seconds.

Start from a song of yours, and say what you want from it. “A new song that sounds like it” is the one for your own lyrics. “A new song with some of its tune” stays nearer, and fewer of your words are sung. “The same song” keeps its own words, and your lyrics are not sung.

The writer turns your words into a description for the composer, with a tempo, a key and an order of sections. What you set yourself always counts. Below the music, “What the composer is told” shows it; “Change these words” puts it into the form, where it is then used as it is. Without the writer, Slate Studio sorts your words out by simple rules.

## Voice
<!-- voice #/make/voice -->
<!-- words: speak speech read aloud record clone pronounce ses seslendir konuş oku kayıt kaydet telaffuz söyleniş klon -->
A text, spoken in a voice you describe or keep in your library.

1. **Write what should be said.** <!-- [name=topic] -->
2. **Choose who says it.** Take a voice from your library, or describe one: “a tired old sailor, hoarse”. “Voice studio” is where you make one and compare; “Use your own voice” records yours, or takes a recording. <!-- [name=voice] -->
3. **Say how.** Whispering, excited, afraid: a few words are enough. <!-- [name=how] -->
4. **Make it.** Listen, and make another version if it is not right yet. <!-- .send -->

To copy a voice from a recording, add it to the Library first. Use only voices you have permission for.

Is a name read wrongly? Open “How names are said” and write it the way it sounds, for example Slate as “Sleyt” for a Turkish voice. The list counts for every film, voice and dub. Subtitles keep the name as you wrote it.

## Voice studio
<!-- voicestudio #/voice/new -->
<!-- words: compare candidates timbre husky warm accent pitch age pace mood whisper sad shout narrator character customize ses tonu tınısı stüdyo karakter sesi anlatıcı özelleştir kalın ince yaş aksan karşılaştır fısılda bağır -->
The page where a voice is made, compared, changed and kept. It opens from the library, from Voice and Cast in a film, from Sound in a scene, and from the Voice room.

1. **Write what they say.** Every voice says the same words, so that you can compare. Two or three sentences are best; in a film you can take one of its lines. <!-- #voiceform -->
2. **Say how it sounds.** Woman or man, age, deep or high, energy, warm or husky, mood, or your own words in any language. What you leave at “Any” is left to chance. <!-- #traits -->
3. **Make 4 voices.** Each time you get four other people. Listen and choose one, or ask for more. <!-- [data-act=fourvoices] -->
4. **Or copy a real voice.** Record 10 to 30 seconds, or choose a recording, and say whose voice it is. Use only your own, or one whose owner agreed. <!-- #ownvoice -->

To change one thing, choose a voice, move a slider and press “Change”. The person stays, and you hear before and after. On a phone both buttons stay at the bottom, and the voices come above the sliders. Another sex or accent is another person: make new voices for that. The pace is heard at once.

“Keep this voice” puts it into your library: with the person it belongs to, or under a name of its own. Opened from a film, it is used there too. Other films keep their copy and offer the new one under Cast.

Below a kept voice you hear it sad, whispering, shouting and in other moods. In a film, each line says under Sound how it is spoken. Slate Studio chooses the voice engine by itself; Details names it.

## Dubbing
<!-- dub #/make/dub -->
<!-- words: translate language dubbing foreign dublaj çevir çeviri yabancı dil almanca ingilizce türkçe -->
A video or a recording in another language, in the voices of the people who speak in it: a film, a podcast, a radio spot.

1. **Choose the file.** It needs speech that can be understood. Music and sounds behind the voices stay. <!-- #dubform .dropzone -->
2. **Choose the new languages.** One or several: Slate Studio listens once, and each language becomes a dub of its own with a line of its own in the queue. One that fails does not stop the others. <!-- #dubform .tongues -->
3. **Confirm the voices.** Dub only voices you may use. <!-- [name=sure] -->
4. **Listen and translate.** Slate Studio writes down who says what and translates it. Then you can correct every line. <!-- #dubform .submit -->

Singing counts as a voice and is lost under the new lines. The lips do not follow the new language. Dubbing needs the model sets Dubbing and VoxCPM2 from the Models page.

## An open dub
<!-- lines #/make/dub -->
<!-- words: translation correct line speaker dublaj satır düzelt çeviri yanlış konuşmacı -->
The lines of one video or recording, with their translation.

1. **Read the lines.** Correct the translation where it is wrong. An empty translation keeps the original voice. <!-- #dublines -->
2. **Put the lines right.** Split a line where the cursor is, join it with the next, or take it out. Choose Somebody else when Slate Studio mixed two people up. <!-- #dublines .shapers -->
3. **Add what was not heard.** Stop the player there and press Add a line here. <!-- [data-act=dubadd] -->
4. **Make it.** Only then the new voices are put in. You can correct lines afterwards and make it again. <!-- #dubnow -->

“Also in” leads to the same video in its other languages, and “More languages” adds some without listening again. When you correct an original line, Slate Studio offers to translate it again in the others; what you corrected there by hand stays.

Under Subtitles you get what is said as an SRT file, in both languages. When a name is read wrongly, open “How names are said”.

## Workflow
<!-- flow #/make/flow -->
<!-- words: comfyui workflow node json iş akışı akış düğüm -->
A workflow that you built or found for ComfyUI becomes a simple form here, and what it makes lands in Your work.

1. **Bring the file.** In ComfyUI choose File → Export Workflow (API), and drop that .json file here. A PNG that ComfyUI made with the workflow works too. <!-- #flowadd .dropzone -->
2. **Make a form of it.** Slate Studio reads which settings the workflow has. The file itself is not changed. <!-- #flowadd .submit -->
3. **Open it again.** Every workflow you bring stays in this list. <!-- #flowlist -->

“For ComfyUI users” on this page says how to bring a model that Slate Studio does not know. A workflow may use all nodes that come with ComfyUI. Add-ons (custom nodes) and nodes of paid services do not run in Slate Studio, and it has to save a picture, a video, a sound or a 3D model. A file that was saved with Save instead of Export Workflow (API) cannot be read.

## An open workflow
<!-- form #/make/flow -->
<!-- words: workflow settings seed run iş akışı ayar form çalıştır tohum -->
The settings of one workflow, and what it made.

1. **Fill in the form.** What matters most stands first: words, pictures, models, sizes. “All settings” has the rest. When a model of the workflow is not on this computer, choose another one or get it on the Models page. <!-- #flowform -->
2. **Run it.** The seed is a new one each time, so every run looks different; type a number to get the same result again. <!-- #flowform .send -->
3. **Go on with the result.** Download it, or choose “Go on with it” to take it into another room or a film. The pen gives it a name. “Reuse settings” puts its settings back into the form. <!-- #result -->
4. **Use it as a model.** Say whether the workflow draws pictures or animates a picture. Slate Studio finds the fields for the words, the pictures, the size and the length; correct what is wrong. “Try it” makes one picture or a clip of about two seconds and shows what came out. Only what worked is kept. <!-- #flowrig -->

From then on it stands under “Your workflows” wherever a picture or video model is chosen: for a film (Look), for one scene (Picture, Movement), and under Picture and Video. Slate Studio never picks one by itself. A long scene is made in parts, each from the last picture of the one before. When the workflow makes sound, the scene has it, and Sound can mute it. A workflow that draws and has a place for a style add-on (LoRA) can also take those of a film: say what its model is, and the film offers the add-ons made for it. The one inside the workflow stays. In a scene with another picture model that the add-on does not go with, it is left out, and the scene says so. If a model file or a node is missing, the film says so by name before it draws anything.

The licence of the model in it is yours to read before you use the result for paid work. A workflow with a field that leads to a folder outside ComfyUI's own does not run.

## Your work
<!-- work #/work -->
<!-- words: delete deleted restore trash bin recover project favourite folder sil çöp geri getir kurtar proje klasör sırala ara bul favori yaptıklarım işlerim -->
Everything you made, in one place.

1. **Find something.** This field searches only your work: in the names, and in what you asked for or what a film is about. <!-- #seek -->
2. **Show one kind.** Films, videos, pictures, music and so on. Click something to open it. The three dots on it hold its menu: rename, download, favourite, project, delete, and for a film, a logo or a poster also “Make a copy”; a poster has “Another like this” too. <!-- #all -->
3. **Put them in order.** Newest first, oldest first or by name. You can also show only one project or one brand. <!-- .selects -->

A project keeps together what belongs together, like the film, poster and music of one client. Put things in from their three dots. Open the project here to rename it, download it, or “Make something for it”: until you press Stop, all you make goes in.

To do one thing with many, click the round mark at the top left of a tile, then the others. Hold Shift to choose everything in between. The bar at the bottom works on all of them. Esc ends it.

What you delete can be brought back for 30 days: press Undo at once, or open “Recently deleted” here. Until then it takes space on your disk; “Delete all for good” frees it. The same holds for the library, brands, presets, fonts and workflows.

## Series
<!-- series #/work -->
<!-- words: series episode previously recap opening intro credits teaser secret spoiler notes truth reveal thread önceki açılış jenerik fragman dizi bölüm sır gizli gerçek not ipucu -->
Films that go on from each other. Open a project and press “Make this a series”. It keeps who is in it, how each one looks now, the places and things, a preset and theme music. Whoever an episode shows comes in by itself, and into your library. “Episode 2” begins with all of that: hair that was cut in the last scene is still short. “What has happened so far” holds a few sentences for each episode. The writer adds them and reads them before the next one. What you write there yourself is never written over. “The course of the series” shows the tension of every episode in a row and which threads are open. A new episode begins with the open ones, and its writer knows them. A film keeps its own copies: when somebody is newer in the library, Cast in the film says so, and you compare, take it over or leave it.

**How an episode begins and ends.** Open an episode, then its three dots and “Start and end”. The + at the beginning and at the end of the timeline has it too. <!-- #ends -->

- **Previously**: choose scenes of earlier episodes. Write what the narrator says over each one, or let the writer propose the lines. Without a line you hear the scene as it was. To find a scene again later, open it and press “Recall later”: it then waits here with a star.
- **Opening** and **End credits** are kept with the series, and every new episode gets them. Keep scenes of this film as one of them, or write words on black or add your own video on the page of the series. `{series}`, `{episode}`, `{title}` and `{cast}` in the words are filled in for each episode.
- **Next time**: scenes of the episode after this one, or one line on black when it is not made yet.

All of it goes into the film as ordinary scenes: move, cut or change them. Open “Start and end” again to choose others. If you change the opening of the series, an episode that has it stays as it is until you choose “Take it from the series again”.

**What only you know.** “Your own notes”, on the page of a series, holds its secrets: what is really true, the episode in which it may come out, what the viewers see until then, and who knows it since when. Before that episode the writer is not told the secret, so it cannot give it away. It hears what is seen for now, and that somebody keeps something back. From that episode on it hears everything, also when you let it change a scene. Without an episode it never hears it. “Open threads” are the questions the story still has to answer; the writer reads them every time. The writer also reads what you type for an episode, what you write under “What has happened so far” and what is true about somebody in your library: keep the secret out of those. A finished script that you paste stays as you wrote it.

## Library
<!-- library #/library -->
<!-- words: sides angle profile behind above yan arka profil açı poz fotoğraf import export folder several video aktar klasör toplu taşı character person people place room night rain light side view back ambience clothes hair older younger child youth flashback memory ill look reuse series karakter kişi insan mekan yer oda gece yağmur ışık arka taraf ortam sesi eşya kıyafet elbise saç yaşlı çocuk çocukluk genç gençlik anı hasta görünüm kütüphane tekrar kullan dizi -->
People, places, things and voices to use again, in any film.

1. **Add someone or something.** A photo and a description; for a voice, a recording. You can record up to 29 seconds here. “Voice studio” makes a voice up, or changes the one that is there. From a video Slate Studio takes the face, and the voice too. For many at once, drop the files or a folder on this page: each picture becomes an entry, and a recording with the same name is its voice. <!-- [data-act=entry] -->
2. **Use it again.** Open an entry to change it. “Sort this into fields” lets you change only the hair. “Another look” draws the same person with short hair, in a coat, ill or older; a place at night, in the rain or from the other side; the back of a thing. Each scene says which, under Picture. “What is different” in an opened look shows what scenes are told about it; change it or empty it. “From every side” keeps somebody from the left, from behind, from above and up close: let Slate Studio draw them, or use your own photos. A scene that shows that side is drawn from it. “As a child” and “As a youth” make the same person years ago, with a voice of their own; you judge whether it is them, and the writer uses them when a scene is a memory. Tags help to find it, and “All projects” above the list shows only what one project or series uses. Choose “From your library” when you start a film or an ad. In an open film, choose “Add from your library” under Cast. The three dots rename, copy, delete or mark it, or choose several. “Save as a file” takes one or all that you chose to another computer: drop the file on any page there. <!-- #kept -->

**From your films.** Everybody and everything a film draws comes here by itself, with the voice that was made up for them. They stand apart from your own, and each says which film it is from. Save a change, or mark one as a favourite, and it is your own. When the library has the name already, the film asks under Cast: “Is this your Ayşe?” Say yes and it takes the one from the library; say no and both are kept. A new picture in the film also goes to the library, but the film asks first when the entry is your own or something else uses it. Deleting a film keeps its people here, and deleting them here keeps the film. “Keep the cast of your films here”, below the list, turns this off.

A place can have a sound of its own, under “Sound of this place”: it runs on under every scene there. “Made up by Slate” marks a side that no picture shows; it is made once and then stays.

One large, clear face works best. For a recorded voice you confirm that you have permission. Films get a copy, so a change here does not change films you already made.

## Brands
<!-- brands #/brands -->
<!-- words: brand company colours corporate font website marka şirket firma renk kurumsal yazı tipi -->
A brand keeps logos, colours, fonts, a line, a voice and a kind of music together, so that all your films, ads and posters match.

1. **Make a brand.** Give it a name, then add the logo. Slate Studio takes the colours from the logo, and you can change them. <!-- [data-act=brandnew] -->
2. **Or take it from your website.** Choose “From your website” and give the address. Slate Studio reads the name and what the page says about you, and shows what could be the logo; you choose. <!-- [data-act=brandsite] -->
3. **Say what the writer should know.** Open the brand and write down what you sell and to whom, what is true about it, how you talk and which words you never use. The scripts, posters and posts of this brand follow it. <!-- [data-r=about] -->

Give it a voice too: choose one from your library, and it becomes the narrator of every film and ad in this brand. “Music in words” says what their music should sound like.

**Several logos.** A brand has up to four: a wide and a square one, each for a light and for a dark ground. Slate Studio sees which shape it is and guesses the ground; “For a dark ground” corrects it. The one that fits is taken by itself: the wide one on posters and in wide films, the square one on the end card of an upright film. Only when none can be seen on its ground is one recoloured. A new logo takes the place of the one of its kind.

**More colours, and a second font.** Besides ground, words and accent a brand can keep five more colours, which stand ready in every colour field. “Font of the headlines” is for titles and headlines, “Font of the smaller words” for the lines under them; without a choice Slate Studio finds one that goes with the first.

Open a brand to change it. You see at once how an end card and a poster look in it, and everything is saved by itself. “Undo” at the top takes back one change after another, also a logo or a voice that you replaced, as long as the page of the brand is open. A logo from the Logo room becomes a brand with “Make a brand of it”.

To use a brand, choose it when you start a film, an ad or a poster. In an open film the brands are under Text, in an open poster above the layout. The film gets a logo, the colours and the fonts of its titles, the line on its end card, the narrator’s voice and the kind of music, and its writer knows the brand. A voice you choose for a new film yourself comes first. Films and posters get copies: when you change or delete a brand, they stay as they are until you choose the brand again.

Every colour field in Slate Studio opens the same small panel: in a brand, a logo, a poster, the texts of a film and the turntable video. It has the colours of the brand worn here, those of your other brands, the last eight you used, a place for a code such as #2f7d4f, and “Another colour” for any other. When words would be hard to read on the colour behind them, it says so.

## Models
<!-- models #/models -->
<!-- words: download checkpoint lora civitai hugging disk space wan model indir yer aç yükle hesap anahtar -->
Models are the files that draw, film, speak and compose. They stay on your disk and work without the internet.

1. **Get what suits your computer.** This button downloads the models that fit your graphics card. <!-- #rig -->
2. **See what is there, and what else fits.** Installed shows the models you have, and newer versions of them. Find more shows what is popular on Civitai and Hugging Face, fits your card and works with Slate Studio. Search, sort, or hide what you have. <!-- .tabs -->
3. **Files that need an account.** Civitai gives most files only to people with a free account. Make a key there and paste it here once: everything that waits for it starts. Your accounts are under Setup. <!-- #unlock -->
4. **Free up space.** Choose what you do not need and delete it. Files that another model needs stay. Before anything goes, you see how many files and gigabytes it is, and which films and presets use them. <!-- [data-act=freeup] -->

Slate Studio picks the version and file of a model that suit your card. “Paid on Civitai” means that its maker sells it there. “Not for ads”: its licence does not allow paid work. A video model you add must be a Wan 2.2 model that starts from a picture (I2V-A14B): two files, high and low, and Slate Studio downloads both. Choose it in a film under Look, or in the video room. LTX-2 video stands there too once installed: less than half the time, less true to the picture.

For some work there is a second model set, for example ACE-Step 1.5 XL or ACE Music V1 Flash for the music, or another speed-up for Wan 2.2. It is never downloaded by itself. Once it is here, “Use it in place of …” on its card gives it the work, and switching that off brings the usual one back. ACE Music V1 Flash needs ComfyUI 0.49 or newer. It cannot change a song of your own: ACE-Step 1.5 goes on doing that.

Newer versions are looked for once a day, or when you press “Look for newer versions now”. They come beside the old ones. The recommended sets get theirs with an update of Slate Studio.

A file that is longer or shorter than it should be is damaged, and gives broken pictures. Slate Studio does not use it: it stands at the top of Installed, where you download it again or delete it.

Deleted models are gone for good. They do not go to “Recently deleted”: the files are so large that keeping them would free no space. “Deleted lately” at the end of Installed shows the names and dates of the last ones, with a link where Slate Studio knows the page they came from, so that you can download them again.

Some models fit your card, and Slate Studio still cannot use them. They stand together at the end of Installed, and each group says why. Where it can work, “Use it through a workflow” leads to the page Workflow, which says how. Find more does not list them: it shows only what Slate Studio can use, and says how many results it left out. Paste the web address of a model there to see why it is not listed.

A download goes on after a restart.

## Setup
<!-- setup #/setup -->
<!-- words: install begin language dil türkçe backup phone mobile network laptop computer desktop shortcut disk move key api connect kur kurulum yedek telefon cep ağ bilgisayar masaüstü kısayol taşı bağla hesap -->
What Slate Studio needs to work: the picture engine (ComfyUI), models, and the writer (Ollama).

1. **Choose what to download.** “For your first film” is about 72 GB, “Everything” that suits your card up to 215 GB. <!-- #start -->
2. **Go from top to bottom.** Each line says whether it is ready. Only Ollama you install yourself, from ollama.com; then Slate Studio gets its model. A film from sentences needs it. <!-- #sheet -->
3. **Connect your accounts.** Paste the free keys of Civitai and Hugging Face here once. The page says whether they work, and then looks for more models that fit your card. Everything else works without them. <!-- #accounts -->
4. **Use another disk.** Move your films to it here. Below you can say where programs and models are. <!-- #filmsat -->
5. **Have your films copied.** Choose a folder on another disk or a shared one, for example on a NAS. Films, takes and pictures are copied there by themselves while nothing is being made, and come back from there, also on a new computer. <!-- #copies -->
6. **Save a backup.** Your library, brands, presets, fonts, series, names and workflows as one file. Bring it back here, or drop it on any page: it only adds what is missing. <!-- #backup -->
7. **Use other devices.** Scan the code with a phone, or type it on another computer, and these pages open there. Off until you switch it on. Only your own devices can delete. Never open it to the internet: from elsewhere, use a VPN. <!-- #phones -->
8. **Connect other tools.** Claude, Cursor, n8n, Make or your own scripts can order videos and films. <!-- #connect -->

The language of the pages is that of your browser, if Slate Studio speaks it. Choose another one at the top; it counts for this browser only.

“Put Slate Studio on the desktop” makes a shortcut there and in the Start menu. Press it again after you have moved the folder of Slate Studio.

If Windows lacks something that the engines need, such as Microsoft’s C++ runtime or a newer driver for the graphics card, Setup says so at the top and leads you to it.

## Copies of your films
<!-- copies #/setup -->
<!-- words: copy backup restore disk broke lost films nas share external usb drive another computer yedek yedekle kopya geri getir disk bozuldu kayıp film harici paylaşılan bilgisayar -->
Setup, “Copies of your films”: choose a folder on another disk, or a shared folder of a NAS or another computer. Slate Studio copies everything you made there, a few minutes after it has changed and only while nothing is being made. What is there already is not copied again.

Setup says when the last copy was made. It warns when the folder is not there, and when nothing was copied for more than three days. Connect the disk again, and the copying goes on by itself.

Nothing is ever deleted in that folder: a film you delete here stays there, until you delete its files there yourself. All files of a film begin with the same twelve letters and digits.

“Bring films back” lists what the folder holds. Bring back one film, or all that is missing here; what is on this computer stays as it is. On a new computer, choose the folder that already holds your copies, then do the same. Your library, brands and presets are not in it: save them with “Backup” on the same page.

## Updating Slate Studio
<!-- renew #/setup -->
<!-- words: update version new upgrade güncelle sürüm yeni versiyon yükselt news back downgrade previous release number geri dön önceki eski numara -->
Open Setup. When there is a new version, a yellow frame at the top says what has changed: press “Update Slate Studio”. It gets the new version from GitHub and starts again. Films, files, models and settings stay as they are. While something renders, it waits: update when it is done.

Slate Studio asks GitHub once a day whether there is a new version, and a line at the top tells you. “Not now” hides it for a week. Under “New versions of Slate Studio” in Setup you can have them installed whenever Slate Studio starts, or have it look only when you open Setup.

After an update, the first page and Setup tell what is new until you press “Got it”. “What is new in each version” in Setup keeps all of it.

Something worked better before? Press “Go back to the version before” in Setup: Slate Studio starts again as it was before the last update, and what you made stays. The button is there after an update from Setup, for one step back. You can update again at any time.

If a line says “Slate Studio was updated. It has to start again”, press “Start again”.

## How long it takes, and waiting
<!-- waiting #/work -->
<!-- words: slow long time takes queue wait faster hurry notify yavaş uzun sür bekle süre hızlı kaç dakika sıra bildir haber -->
The graphics card does one job at a time. You can order several things: they run one after another. The menu shows on every page what is being made; click it to see what waits, or to stop it. It says what was ordered on another device, and asks before you stop that. Slate Studio itself must keep running.

“Tell me” beside a running job lets Slate Studio tell you when a long job is done, also when you are in another program. A page of Slate Studio must stay open. You can turn it off again: click the engine lights (at the bottom of the menu; on a phone and in an open film at the top).

A film takes much longer than a picture. A shorter film, a smaller format and fewer pictures per second make it faster. The open film shows how long the rest takes. Slate Studio learns that from your own renders and remembers it. Until it has animated something on your graphics card, it says “not measured on this computer yet”: the time is then that of another card and can be far off. Enlarging the film to 1080p or 4K comes at the end.

When you start a film, Quality shows how long each choice takes on your computer. “Quick look” is small and has no sound effects: good for trying a story. “Good” is 1080p, with fine detail and sound effects when their models are there. “Best” also animates in HD; it needs 32 GB of memory and a graphics card with 16 GB. With a preset, its own settings count until you choose another quality. You can change each setting later, under Finish.

## The engines and their lights
<!-- engines -->
<!-- words: light lights stop close quit exit shut gpu ışık kapat durdur motor çıkış ekran kartı -->
The lights Picture, Voice and Writer show the three engines. Click them to see their state, to stop them when another program needs the memory of the graphics card, or to update ComfyUI. A stopped engine starts again with the next job that needs it.

“Shut down Slate Studio” in the same window ends the program, its engines and the window they run in. It is the same as closing that window. Everything is saved, and downloads go on the next time.

Picture is ComfyUI, which makes pictures, videos, music and effects. Voice speaks. Writer is Ollama: it writes storyboards, checks pictures and answers questions here. When the writer is not running, start Ollama. Without it you can still start with a blank storyboard, but pictures are not checked.

## When something goes wrong
<!-- trouble #/setup -->
<!-- words: error crash problem broken fail wrong memory bug hata sorun çalışmıyor çöktü bozuk bellek dondu olmuyor kötü rapor -->
“The writer (Ollama) is not running”: start Ollama, or install it from ollama.com. Then this message goes away by itself.

“Slate Studio has stopped”: start it again with `start-slate.bat` or its shortcut. The page connects again and saves what you typed. The window that opens with it belongs to Slate Studio: closing it ends the program.

“Another program already uses the address”, in that window: Stable Diffusion WebUI and similar programs want the same port, 7860. Close the other one, or give Slate Studio another port to use both: on Windows press Windows+R, enter `setx SLATE_PORT 7980`, close the window of Slate Studio and start it again. On Linux and Mac start it with `SLATE_PORT=7980 ./start-slate.sh`. Phones and other tools then need the new address, which Setup shows.

“Low on memory: making room, then going on”: Slate Studio empties the memory of its picture and video models and starts the step it was at once more. You do not have to do anything.

“ComfyUI lost the graphics card”: this can happen after sleep or when the driver of the card starts again. Slate Studio has already started ComfyUI again and tried once more. Try again; if it stays, stop the engines with a click on the engine lights, then restart the computer.

“This computer was almost out of memory”: making room did not help. The message names the programs that use the most memory. Close them, or choose a smaller format or shorter scenes, and render again. What is finished is kept.

“The render was interrupted at scene 4 of 9”: Slate Studio or the computer stopped in the middle of the work, by a crash, a power cut or an update of Windows. What was finished is kept, and nothing starts by itself, except the list for the night: open the film and press “Go on”, and only what is missing is made.

A note such as “needs FLUX.2 klein” means that a model is missing. Get it on the Models page.

If nothing here helps, make a report: click the engine lights (at the bottom of the menu; on a phone and in an open film at the top), then “Make a report”. It holds the state of the engines and the last lines of their logs. Read it, copy it, and give it to somebody who helps you, or write to the makers on GitHub. Slate Studio sends it nowhere by itself.

A weak scene: change its description and render it again, or choose an earlier take. Slate Studio checks every scene by itself and redoes weak ones; under Finish you can change that.

## What Slate Studio checks by itself
<!-- checked #/make/film -->
<!-- words: checked check quality weak black frozen cut silent wrong word listen kontrol denetim kalite zayıf siyah donuk kesik sessiz yanlış kelime dinle -->
Slate Studio looks at every scene and makes a weak one again; under Finish you can change that. A scene that turns black or stops moving counts as weak too.

It also listens to every line it speaks. Is it silent, cut off or noisy, does it sound like another person, does the voice fit sex and age? With the Dubbing models installed it also compares the words with yours. A weak line is said again by itself. What stays weak is named on the scene and on its block in the timeline, with a button that says it again. Lines from films made before this are not judged.

When the film is put together, Slate Studio looks at it once more: is it as long as planned, is a part black, does the sound end early or distort? The panel of the film says what was looked at and how much was made again; what was not looked at is not counted. Your own videos and photos are left alone.

Music or effects that cover a line are made quieter under it. If that is not enough, the scene says so. The scene also says when lips and voice are clearly apart. A style add-on is tried once with your picture model, with and without it; when both pictures look alike, the panel of the film and Look say so.

## Position, pose and movement of people
<!-- stage #/make/film -->
<!-- words: head neck chin nod tilt baş boyun kafa çene pose stand position arm place gesture poz duruş konum yerleştir kol bacak dur oturt ayakta hareket moment blow punch hit dodge fight an vuruş yumruk kaçış dövüş camera crane zoom out kamera uzaklaş -->
Open a film and choose a scene. Under Picture, the button “Position and pose” opens the stage: what the camera sees, and a plan from above. Up to four people and things can stand on it.

To place somebody, drag them on the plan. “Turned” and “Looks” set where the body and the eyes point. To choose a pose, click the picture of the pose and search, for example for “phone”, “jab” or “yumruk”. For a fight there are punches, slips, a guard, being hit and going down. “Orthodox” boxes with the left foot in front, “southpaw” with the right one. A jab and a cross are there twice: as they land, with the arm still bent, and at full reach. To move one arm, one leg, the head or the upper body, drag its dot in the picture; “Nearer” and “Farther” move it toward the camera or away from it. The three sliders “Head turned to their left”, “Head tilted to their left” and “Head down” set the head on its own, as far as a neck goes; below zero it goes the other way. Then “Looks” moves only the eyes. “Take the pose from a photo” reads how somebody in a photo holds their body. This needs the pose reader from the Models page, a small download.

For a movement, choose something under “What happens until the end”, or place everyone a second time under “At the end”. The scene then moves from the first position to the last.

“What moves”, under Movement, says what happens in a scene.

When the camera goes up or down, pulls back (“zoom out”) or flies (“aerial”), Slate Studio draws a last picture from the first one, and the video goes from one to the other. You see both under Movement. This needs FLUX.2 klein and the video model on Automatic. A last picture of your own, or people placed for the end, go before it.

To show the movement yourself, open Movement in the scene and choose a video under “Movement from a video”. Film yourself or somebody else, up to 30 seconds, with the whole body in the picture. The people in the scene then move the same way. With several people, the one on the left follows the one on the left. Lips do not follow the voice in such a scene. This needs SCAIL-2 from the Models page.

## Sketch the picture yourself
<!-- sketch #/make/film -->
<!-- words: sketch draw drawing composition layout comic panel manga photo reference frame çiz çizim taslak eskiz kompozisyon düzen çizgi roman kare fotoğraf kadraj -->
A rough drawing says best what stands where. Open a film, choose a scene, and press “Your sketch” under Picture. Stick figures are enough. Every person of the scene has their own colour, and the place and the things are grey. On a keyboard the arrows move the pen, Space makes a dot, and Shift with an arrow draws a line.

You can also lay a photo or a comic panel under it, or drop or paste one there. Slate Studio keeps only its lines: how it is composed, not its colours or its style. The photo itself is not kept. With the pose reader from the Models page it finds up to four people, and you say who is who. Rub out speech balloons with the eraser.

“Use it and place the people” opens “Position and pose” with a proposal: everybody stands about where you drew them, and takes the pose they have in the photo. Change what you like, then press “Use this”. “Only the sketch” leaves “Position and pose” empty: Slate Studio then places the people as you drew them for this picture only, and does so anew when you change the sketch. When the scene has a camera angle, the angle counts: from high up, who is farther away stands higher in the picture.

“Move the frame”, in “Position and pose”, shifts what the camera sees without moving anybody, for example to put one person at the edge.

This needs FLUX.2 klein. A scene that goes on from the one before, or shows your own picture, has no sketch.
## Time inside a scene
<!-- time #/make/film -->
<!-- words: slow motion speed ramp freeze hold still moment fast punch hit ağır çekim yavaşlat hızlandır dondur an zaman yumruk vuruş -->
A hit lands in slow motion, a look holds for a second, a run speeds up. This works in every scene that has a video: one that Slate Studio made, and one of your own.

Choose the scene, then “Slow motion, hold, speed up” under Movement. Pull the line under the picture to the moment, for example to where the hit lands, and say what happens there: “Slow motion here”, “Hold it here” or “Faster from here”. Each puts points on the line. Choose a point to change when it is, how fast time runs there, and how long it stands still. Between two points the speed changes evenly.

The play button shows it at once, without sound. “Make it” makes a new take.

“The sound slows down with it” is for the sound of the video and the effects: they get deeper where it is slow, and are silent while a moment stands still. Off, they go on as they were. Voice and music never change.

The take from before stays, and “Run evenly again” goes back to it. A take that is made new later begins at normal speed. In a scene whose lips follow the voice, time cannot change; and a scene cannot get shorter than what is said in it. The slow part is smoothest with the model Wan 2.2, which draws the pictures in between.
For what happens in between, press the plus between “At the start” and “At the end”: that is a key moment. Choose its second, then place everybody as they are then, or press “A blow at this moment” and choose who strikes whom, with what, where it goes, and whether the other one is hit, blocks or gets out of the way. Under the picture you read when something does not work, for example when a blow comes too soon. “Play” shows the whole movement with mannequins.

Key moments need SCAIL-2 (Models page) to be followed exactly; without it the video model only reads them as words. The lips of somebody who speaks do not follow the voice in such a scene. When you change one moment, only that part of the video is made again, as long as the camera stands still.

## Correct one moment of a finished video
<!-- mend #/make/film -->
<!-- words: correct fix moment arm hand foot leg pose drag again seconds düzelt yanlış an kol el ayak bacak sürükle saniye yeniden elle -->
To correct a finished video by hand, stop it at the moment you want to correct and press “Correct a moment”. A mannequin lies over each person in the picture. Drag a dot to where the hand, the elbow, the foot or the head belongs; the dot at the hips moves the whole body, and “Nearer” and “Farther” move a joint toward the camera or away from it. “Made again from” and “Made again to” say which seconds change. The people go on moving as before, with your correction in it; everything before and after stays, and so does the take you had. Several moments are corrected one after the other.

This needs SCAIL-2 from the Models page and, unless the people were placed with key moments, the pose reader. Somebody who is small, covered or only partly in the picture may not be found: choose another moment. Only people can be moved, not things. In the corrected seconds the lips do not follow the voice, and a camera that moves may stand still.

## What the model gets
<!-- told #/make/film -->
<!-- words: prompt exact words model told sent text rewrite istem komut modele giden metin ne söyleniyor -->
Slate Studio puts the words for a scene together from what you chose: what we see, the pose, the camera, the light and how everybody looks. To read them, open a scene and then “What the model gets”, at the bottom of Picture for the picture and of Movement for the video.

Click a name to go to where that part comes from. The pen says a part in your own words, and the cross leaves it out. This counts for this scene alone and changes nothing else in it. “Take it back” brings back the words of Slate Studio. When what you replaced changes later, your words stay and the list says so.

You can write in any language. Picture models follow English best, so the writer puts the words for a picture into English before it is drawn, and the list shows both. Names and words you said with the pen stay exactly as they are.

What stands on Automatic is not said at all: there the model decides. A picture or video model on Automatic says on its button which one it takes, and why.

## Text, captions, title and end card
<!-- text #/make/film -->
<!-- words: subtitle caption title logo end card credits altyazı alt yazı başlık yazı kapanış jenerik -->
Open a film, choose no scene, and open Text among the settings. There are captions in several styles and languages, an opening title, your logo and an end card. For subtitles as files (SRT), press Export.

An end card can carry a QR code: write a web address or other text into “QR code to”. It stands at the bottom of the card.

With the model Dubbing, Slate Studio listens to the narrator, the characters and your own videos, so that Pop and Sing-along follow every spoken word. Without it, it guesses from how long the words are.

In an upright film, “Buttons of the apps” shows about where TikTok, Reels and Shorts put theirs. Captions stay out of all three, and what you see there is never drawn into the film.

Words on one scene are set in the scene itself, under Text. “Rolls up” lets them move from the bottom to the top, as end credits do.

## Your own fonts
<!-- fonts #/brands -->
<!-- words: font typeface lettering google fonts ttf otf zip letters weight licence yazı tipi font harf kalınlık lisans -->
Wherever a font is chosen (a poster, a logo, a brand, the title and end card, the words on a scene, the captions) your own fonts come first, and “Add a font” brings more. Give it TTF or OTF files, several at once, or the ZIP that Google Fonts gives. You can also drop TTF and OTF files on a page. The fonts stay on your computer. Check that the licence of a font covers what you use it for.

A font with several weights is one tile; choose it, and the weights appear below. Of a file that holds many weights in one, only its usual weight is used: for the others, add the ZIP. The three dots rename a font or delete it.

Not every font has every letter. Slate Studio says which ones are missing, for Turkish and for the language of your film, and a sample that it cannot draw shows the name instead.

Captions keep the font of their style until you choose another one under “Font of the captions”.

When a font is deleted, everything that used it still opens and is drawn in Modern, and says so. Bring the font back, or choose another one. The backup in Setup has your fonts. A film saved as a file takes its font along when the maker of the font allows it; otherwise the film names the font, so that you can add it on the other computer.

## The look of the whole film
<!-- finish #/make/film -->
<!-- words: look tone colour color grade vintage cinematic black white görünüm renk ton sinematik siyah beyaz -->
Look of the whole film, under Finish, gives all scenes one tone: natural, warm, cool, vintage, or black and white. You see it at once, and no scene is rendered again.

## Change one thing from a scene on
<!-- onward #/make/film -->
<!-- words: coat clothes place voice later scenes all scenes from here swap replace somebody else wear hair palto kıyafet mekan ses sonraki sahneler bütün sahneler buradan sonra değiştir yerine başkası giy saç -->
From one scene on, somebody wears a red coat, the story moves to another place, or the narrator has another voice. You change it once, not scene by scene.

1. **Open the scene where it begins.** Under Picture, press “Change from here on”; for a voice, the same button is under Sound. <!-- [data-act=onward] -->
2. **Choose who or what changes, and what it becomes.** A look, the light of a place, somebody or something else, or a voice, from this film or your library. Or say a new look in your own words, and Slate Studio draws it and keeps it in your library. <!-- .onpicks -->
3. **Choose where.** From this scene on, or in all scenes. <!-- [data-act=onrange] -->
4. **Read the list.** It says what would be made again in each scene, and how long that takes. Nothing has changed until you press “Change”, and then you can still undo it. “Update film” makes the scenes again. <!-- .onplan -->

Scenes with a picture, a video or a recording of your own stay as they are, and the list says so. When the scene goes on from the one before without a cut, it begins with a cut then: nobody changes a coat in the middle of a shot.

When somebody takes the place of somebody else, their name takes the place of the old one in what the pictures are made from, and they also speak the lines there. What is said aloud keeps its words. “The writer also goes over the words” is for descriptions such as “in his grey coat”.

A scene that you add later does not know of the change: choose the look in it, or do it once more. The next episode of a series begins with the look of the last scene, but with the voice that is in the library.
## Now, memories and dreams
<!-- levels #/make/film -->
<!-- words: level reality memory flashback dream imagined shadow ghost double katman gerçeklik anı hatıra rüya hayal gölge hayalet eş geçmiş -->
A film can move between what happens now, what somebody remembers and what they only imagine. Each of these is a level, with a tone, a sound and, if you like, a style of its own.

1. **Set the levels.** With no scene chosen, open Look: under “Levels of reality” are Memory and Imagined to begin with. Change them, copy them, remove them, or add your own. <!-- [data-act=leveladd] -->
2. **Say which scene is which.** Choose a scene; under Picture, “Level of reality” has them all. Without one, a scene is now. Its card on the storyboard shows the name of its level. <!-- [data-act=level] -->

Another tone or sound changes every scene of that level when you update the film, and nothing is drawn or spoken again. Only another style draws its scenes again. The tone is seen at once; “Hear it” plays the sound, which comes into the film when it is rendered, not into the quick preview. It is laid on who speaks in the scene, on the effects and on the place. Who only tells the film stands outside of it: a line without a speaker stays clear, also when somebody of the cast tells the film. Music stays as it is.

A new episode of a series begins with the levels of the last one.

A living shadow, a ghost or a reflection is a double: open the person under Cast and press “Make a double”. It is drawn from their picture and speaks with their voice, unless you give it another one, and it can stand beside them in a scene. Say in its description how it is drawn. When their picture changes, the double is drawn again too.

## One style turns into another
<!-- styles #/make/film -->
<!-- words: style turn change slowly real photo anime cartoon drawing mix blend transition stil tarz dönüş dönüşüm geçiş yavaş gerçek fotoğraf çizim karışım -->
A scene is drawn in the style of its level, or of the film. It can also have a style of its own, and it can turn into another one: any style into any other, for example from a photo into anime.

1. **Choose the scenes.** On the storyboard, choose all scenes the turn should last for. The more there are, the slower it is. <!-- .board,#strip -->
2. **Say which style it becomes.** Under Picture, open “Style of this scene” and choose the other style, or write it in your own words. Slate Studio spreads the way evenly: the first scene is still in the first style, the last one wholly in the other. <!-- [data-turn=to] -->
3. **Change a step by hand.** Each scene says how much of the other style there is at its beginning and at its end, and whether the place or the people turn first. <!-- [data-turn=from] -->

A step in between is drawn in the first style, and then once more from that picture, wholly in the other one. The second is laid into the first as far as the share says, so every step is as large as the one before, and place and people stay the same. The storyboard shows on each card how far a scene has turned.

With one scene chosen, it turns while you watch. The video model goes from the first picture to a last one in the other style, and mostly turns near the end. When the people follow a video of yours, the scene is filmed once in each style and turns evenly from beginning to end. A scene with moving lips stays in the style it begins in.

This needs FLUX.2 klein from the Models page, and SCAIL-2 when the place or the people should turn first. A style of the scene's own does not.

## Voices and moving lips in a film
<!-- lips #/make/film -->
<!-- words: narrator dialogue speak talk lip mouth emotion pronounce own voice dudak ağız anlatıcı diyalog konuş replik duygu telaffuz ses -->
A scene is spoken by the narrator or by someone from the cast. Under Voice you choose the narrator and the language, in the step Story, under Cast, the voice of every person, and in the scene, under Sound, the words and how they are said. In a film with dialogue the writer sets this from the story: who is ill, eats, runs or cries sounds like it, and a narrator stays steady. Click a word to change it, and press play below the words to hear an example. You can also use your own recording. With Drama 3 from the Models page they really sob, gasp, cough, shout and laugh; every recording is a little different, so record a line again if you do not like it. With ZONOS3-Mini, the narrator and every line without such a word sound clearer. If a voice sample in another language sounds slow or unclear, choose a word for how the line is said: then the other voice model speaks it.

When people talk to each other in one scene, press Add an answer under the first line. Every line has its own speaker, words and way of being said, and only a line you change is recorded again. A scene holds up to eight lines. Lips do not move yet in such a scene; for moving lips, give every speaker a scene of their own.

When a brand or a person is read wrongly, choose “How names are said” under Voice and write the name the way it sounds in the language of the film. Only the lines it stands in are spoken again with the next render.

The lips of a person follow the words when the model LTX-2 is installed. The person must be large enough in the picture. The camera stands almost still in such a scene.

## Make one sound again
<!-- sound #/make/film -->
<!-- words: again redo only one block layer track channel narrator character voice line effect version mute solo tekrar yeniden sadece yalnız katman kanal anlatıcı konuşma karakter efekt müzik sürüm sustur -->
Every kind of sound has its own channel on the timeline: Narrator, Characters, Effects, Your sounds and Music. Click a block and press “Another version”: only this line, these effects or the music is made again. The picture and all other sounds stay. The versions from before are listed under it; “Use” puts one back into the film, and nothing is made for that. A right click on a block offers the same.

One recording of effects can run on under several scenes. It is one block, and another version changes it in all of them. “Changed” on a block means that its words are different now, “Not made yet” that the next update of the film makes it. When the lips move with a line, another version may not match them until you make a new take.

M mutes a channel and S lets you hear only that one. Both are for listening and change nothing in the film. The button beside them sets the volume in the film. With the arrow keys you go from block to block and from channel to channel. On a phone you choose the channel by its name.

## Music and sound effects in a film
<!-- score #/make/film -->
<!-- words: soundtrack effect volume loud quiet noise mute müzi efekt ses düzey gürültü kıs sustur fon -->
Under Music, Slate Studio composes music that fits the scenes, or you upload your own. When the mood changes from scene to scene, the music follows in that order with one theme, and it leaves room for the voices. “What the composer is told” shows the words it was made from; you can change them there. For sound effects, open a scene, choose Sound and say what is heard. When a scene continues the shot before it, its sound goes on too, and “Another version” changes it in all of these scenes. A place from the library can have a sound that runs on under all its scenes. At a cut to another place the sound changes with the picture. Set how loud voices, music and effects are under Finish.

## Exporting and downloading
<!-- export #/work -->
<!-- words: download save send share upload youtube tiktok reels instagram square short subtitle srt cover premiere resolve copy format dışa aktar indir paylaş gönder kare dikey kısa kapak altyazı kopya sürüm -->
Open a finished film and press Export. Download the film as it is, or make versions for TikTok, Reels, Shorts, Instagram, a square or YouTube, several at once. Everything else is a line below that opens, such as the zip for DaVinci Resolve and Premiere Pro. A film with changes must be updated first. Its versions show the film before the change, so they go then. Export remembers which they were, and “Make them again” makes all of them, each as it was.

“Shorter versions” makes the film fit into 6, 15, 30 or 60 seconds. The writer chooses the scenes that matter and shortens the words; you see each version before it is made. Each one you choose becomes a film of its own beside this one, with the takes it already has. A scene in which lips move, or which you spoke yourself, keeps its words.

Under Subtitles you get what is said as a file (SRT) for YouTube or a player. Choose more languages and the writer translates it; the film itself stays as it is.

“Title, text and tags”, under For the post, has the writer write what stands beside the film on YouTube, TikTok or Instagram, in the language of the film; change it and copy it. “Cover picture” takes a picture out of the film: stop where it looks best, then save it, or make a poster with words of it. The text and the cover stay with the film. “Poster” makes one for you: choose a scene, and it gets the words from your script and the logo, font and brand of the film; the poster opens in the Poster room, where you can change it. Slate Studio does not upload anything for you.

“Everything in one zip” is for a client or your archive: the film, its versions for the platforms, the subtitles, the text for the post, the cover and the posters, in folders. Shorter versions, other openings and languages of the film can go in too, each in its own folder. A version with changes must be updated first.

Everything else has a download button under its result, and it is also under Your work.

The three dots beside the film's title have “Copy or save”. “Make a copy” gives a second film with the same scenes, takes, voices and music, for example for another format; the first one stays as it is. Choose one or several languages there: each becomes a film of its own, and the writer translates what is said and what is written on the picture. The films know each other: “Also in” above the settings leads from one to the next, and when you change a line in the first film, it offers to translate that line again in the others, but none you corrected by hand. Read the lines of the copy, then press “Update film”: only the voices and the words are made again, and a scene is animated again only when its new line is longer than its take, or when lips move in it. Lines you recorded yourself stay in the old language. “Save the file” puts the whole film in one .slate file, as a backup or for another computer. To open such a file, drop it on any page or choose “Start from a file” on the first page. The models are not in it.

## The film as another file
<!-- asfile #/work -->
<!-- words: whatsapp email e-mail mail small smaller size megabyte mb compress too big mp3 wav sound only podcast radio gif animated television tv broadcast lufs loudness level küçült boyut sıkıştır e-posta gönder ses podcast radyo televizyon yayın hareketli -->
Open a finished film, press Export and open “As another file”. Nothing is rendered again, each file is made from the finished film.

- “Small to send” keeps the film under 16, 25 or 100 MB. Slate Studio works out how large the picture can stay and says so before it starts, also when it would look bad or the film is too long.
- “Only the sound” gives an MP3 for a podcast or a page, or a WAV for a radio station or another program.
- “GIF” takes up to 6 seconds. Choose where they start and how long they are; you see them at once. A GIF has no sound and is at most 480 points wide or high.
- “For television” sets the sound to −23 LUFS (Europe) or −24 LUFS (USA), the level broadcasters ask for. The picture stays as it is.

The files stand at the top of Export and go into “Everything in one zip”. When you change the film they go, and “Make them again” makes them anew.

## The film in another shape
<!-- shapes #/work -->
<!-- words: crop crops cut off shape upright vertical square 9:16 4:5 reframe move picture faces kırp kadraj dikey kare biçim kaydır yüz kesiliyor -->
A version for another platform often has another shape than the film. “Fill the frame” cuts off what does not fit and keeps faces in view; “Whole picture” shows all of it before a blurred copy.

“See it, and move the picture” in Export shows every scene in that shape before the version is made, with its title, captions and logo. Drag the bright part to what should be seen, or use the arrow keys. The row below shows all scenes; a yellow dot marks those you moved. Scenes of one shot move together, and the picture stands still in the frame for the whole shot. “Place it by itself again” gives it back to Slate Studio. The same view opens from the settings of a scene.

The film itself stays as it is. When a version was made before you moved the picture, Export says so, and “Make them again” makes it anew.

## Saying that AI made it
<!-- madeby #/work -->
<!-- words: ai label mark metadata made with ai generated disclose iptc xmp yapay zeka etiket işaret belirt -->
Every picture, video and sound says inside the file that AI made it, or a part of it, and with which models. You do not see it; programs and platforms can read it. It holds nothing about you: no name, no title, and the place that a phone wrote into a video is taken out. Some places remove such notes when you upload, and a screenshot does not have them. To say it in the picture too, open Text among the settings of the film and choose under “Made with AI” whether it stands there all the time or at the beginning and the end.

YouTube, TikTok and Instagram have a switch for it where you upload. The text for the post tells you when your film has people who look real, or a voice copied from a recording.

## Which models made it
<!-- madewith #/work -->
<!-- words: made with credit credits which model ai licence attribution künye neyle yapıldı hangi model yapay zeka lisans atıf -->
Open a finished film, press Export and open “Made with”. It lists the models that wrote, drew, animated, spoke and composed the film, each with its licence and a warning where that limits paid work. It is what was used when the film was made, also when you choose other models later. Your own files are called your own.

The same line is under every picture, video, song, voice, logo, poster and 3D model you make. “Copy a credit text” gives you a text for the place where you publish, with the words a licence asks for. What was made before Slate Studio kept this is called not recorded.

## Room on the disk
<!-- space #/work -->
<!-- words: disk full space free takes delete clean old storage gigabyte yer aç doldu dolu sil temizle eski çekim depolama -->
Before a render, Slate Studio looks whether the disk has room for it, and says how much it needs instead of stopping half-way.

“Free up space” under the three dots beside a film's title deletes the takes that this film does not show, the scenes you took out, and larger copies of clips that it does not need. You see first how much that frees. The film stays as it is, but these takes are gone for good, and what you changed before cannot be undone any more.

Whole films that you deleted take space for 30 days, until you empty “Recently deleted” under Your work. Models are the largest files: “Free up space” on the Models page deletes those you do not need.

## Client notes and approval
<!-- review #/work -->
<!-- words: client customer approve feedback comment note müşteri onay yorum geri bildirim not -->
Open a finished film, choose no scene, and open Notes. “Make the page” gives one file with the film in it. Your client opens it in a browser, writes notes at the right second, approves or asks for changes, and sends you the answer as text. “Paste an answer” puts every note on its scene; a message with times in it works too. Tick what is done.

## Privacy, licences and costs
<!-- private #/models -->
<!-- words: privacy private data internet cloud cost price free licence commercial sell paid paying gizli internet bulut veri ücret bedava lisans ticari para satabil yüklen -->
Slate Studio works on your computer. Your films, pictures, voices and questions are not sent to a server, unless you set up a writer that runs somewhere else. The internet is used to download models and programs, to search for models, and to look for new versions.

Slate Studio is free (MIT licence). The models have licences of their own. LTX-2 is free below 10 million US dollars of yearly revenue, and Stable Audio 3 (sound effects) below 1 million. The Models page shows the licence of each model.

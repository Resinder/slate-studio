"use strict";
// The voice studio: the one page where a voice is made, compared, changed and kept. #/voice/<entry of the library, or new>, and where it was opened from:
// /<film>/<cast id, or narrator>, or /<room>. What is kept goes into the library, and from there into that film.
const VOICE_WORDS={female:tr("Female"),male:tr("Male"),child:tr("Child"),teenager:tr("Teenager"),"young adult":tr("Young adult"),"middle-aged":tr("Middle-aged"),elderly:tr("Elderly"),
  "very low pitch":tr("Very deep"),"low pitch":tr("Deep"),"moderate pitch":tr("Medium height"),"high pitch":tr("High"),"very high pitch":tr("Very high"),
  "very calm, low energy":tr("Very calm"),calm:tr("Calm"),lively:tr("Lively"),"very lively, high energy":tr("Full of energy"),
  "warm timbre":tr("Warm"),"clear timbre":tr("Clear"),"husky timbre":tr("Husky"),"breathy timbre":tr("Breathy"),"velvety timbre":tr("Velvety"),"nasal timbre":tr("Nasal"),"rough timbre":tr("Rough"),
  "friendly tone":tr("Friendly"),"serious tone":tr("Serious"),"cheerful tone":tr("Cheerful"),"gentle tone":tr("Gentle"),"confident tone":tr("Confident"),"mysterious tone":tr("Mysterious"),
  sad:tr("Sad"),whispering:tr("Whispering"),shouting:tr("Shouting"),excited:tr("Excited"),laughing:tr("Laughing"),angry:tr("Angry"),afraid:tr("Afraid"),
  ill:tr("Ill"),eating:tr("Eating"),"out of breath":tr("Out of breath"),crying:tr("Crying"),sleepy:tr("Sleepy"),freezing:tr("Freezing"),"in pain":tr("In pain"),drunk:tr("Drunk")};
const TRAITS=["gender","age","pitch","timbre","energy","mood","accent"], SAME_TRAITS=TRAITS.filter(k=>k!=="gender"&&k!=="accent"), VOICES_AT_ONCE=4, VOICES_KEPT=12;  // another gender or accent is another person
const voiceWord=w=>VOICE_WORDS[w]||plain(w), described=a=>[...TRAITS.map(k=>a[k]).filter(Boolean).map(voiceWord),(a.own||"").trim()].filter(Boolean).join(", ");
const asVoice=words=>words.length?`a ${words.join(", ")} voice`:"";  // "a" and "voice" tell the server that these words are English
const inTurkish=t=>/[ığşĞŞİ]/.test(t);
let V=null;  // the open studio: {key, entry: its id or "", fid, member, room, who, film, lines, text, own: whether the user wrote the text, asks, pace, tries, pick, name, busy, left, gone, from, whose, by}

let voiceScene=null;  // the scene in whose settings the studio was opened

const voiceEntry=()=>kept.find(e=>e.id===V.entry), voicePick=()=>V.tries.find(t=>t.n===V.pick), voiceBase=()=>voicePick()?.rec?null:voicePick()||(voiceEntry()?.sample?{file:"lib:"+V.entry,asks:voiceEntry().asks}:null);
const voiceDiffers=base=>[...SAME_TRAITS,"own"].filter(k=>(V.asks[k]||"").trim()&&(V.asks[k]||"").trim()!==(base.asks[k]||""));  // what the changed voice should have and the one before has not
const voiceUrl=()=>`#/voice/${[V.entry||"new",...V.fid?[V.fid,V.member||"narrator"]:V.room?[V.room]:[]].join("/")}`;
const studioHere=mine=>V===mine&&page==="voicestudio";
async function voiceStudio(path){
  const [id,from="",who=""]=path.split("/"), film=/^[0-9a-f]{12}$/.test(from); page="voicestudio"; document.title=tr("Voice studio")+" · Slate Studio"; app.innerHTML=`<div class="page">${onItsWay()}</div>`;
  if(V?.key!==path) voiceForget(), V={key:path,entry:id==="new"?"":id,fid:film?from:"",member:film&&who!=="narrator"?who:"",room:film?"":from,who:"",film:"",lines:[],text:"",own:false,asks:{},pace:1,tries:[],count:0,pick:0,name:"",busy:"",left:0,rec:null,whose:"",by:"",fresh:true};
  const mine=V;
  try{
    await loadKept(); let lang="";
    if(mine.fid){const v=await api("/film/"+mine.fid), c=v.cast.find(c=>c.id===mine.member); if(mine.member&&!c) throw new Error(tr("This person is not in the film any more."));
      Object.assign(mine,{film:v.title,who:c?nameless(c):"",lines:[...new Set(v.scenes.flatMap(linesOf).filter(x=>x.speaker===mine.member).map(x=>x.narration.trim()))]}); lang=v.settings.lang; if(!voiceEntry()) mine.entry="";
      if(mine.fresh&&!voiceEntry()?.sample){const had=(c?.fits||"").split(", "); mine.asks={...Object.fromEntries(["gender","age"].map(k=>[k,O.voice_design[k].find(w=>had.includes(w))||""])),own:(c?c.manner:v.settings.manner)||""}; if(c) mine.pace=c.speed;}}
    if(!studioHere(mine)) return;
    const e=voiceEntry(); if(mine.entry&&!e) throw new Error(tr("This voice is not in your library any more."));
    if(mine.fresh){mine.fresh=false; if(e?.sample) Object.assign(mine,{asks:{...e.asks},pace:e.speed}); mine.text=mine.lines.find(l=>l.length>=40)||voiceSentence(lang||(inTurkish((e?.name||"")+(e?.look||""))?"tr":SPEAKS.lang));}
  }catch(e){return studioHere(mine)&&failed(app.firstElementChild,e,["#/library",tr("To the library")]);}
  player.defaultPlaybackRate=mine.pace; paintStudio();
}
const voiceSentence=lang=>O.voice_text[lang]||O.voice_text.en;
function voiceForget(){for(const t of V?.tries||[]) if(t.file.startsWith("blob:")) URL.revokeObjectURL(t.file);}
function voiceLeave(){stopTaking(true); if(playing) hear(playing); player.defaultPlaybackRate=player.playbackRate=1;}  // the pace is only for listening here

// ---- painting ----
const PACES=()=>V.pace<.85?tr("Slow"):V.pace>1.15?tr("Fast"):tr("Normal pace");
const voiceSlide=(k,label)=>{const list=O.voice_design[k], n=list.indexOf(V.asks[k])+1, id="v"+k, now=n?voiceWord(list[n-1]):tr("Any"); return `<div class="slide"><label for="${id}">${label}</label><output for="${id}">${now}</output><input type="range" id="${id}" data-v="${k}" min="0" max="${list.length}" step="1" value="${n}" aria-valuetext="${now}"></div>`;};
const voiceChips=(k,label)=>`<div class="field"><span class="lab">${label}</span><div class="chips" role="group" aria-label="${label}">${["",...O.voice_design[k]].map(w=>`<button type="button" class="chip" data-act="trait" data-f="${k}" data-v="${w}" data-k="t${k}${w}" aria-pressed="${(V.asks[k]||"")===w}">${w?voiceWord(w):tr("Any")}</button>`).join("")}</div></div>`;
function paintStudio(){
  const back=V.fid?["#/film/"+V.fid,esc(V.film)||tr("Back to the film")]:V.room?["#/make/"+V.room,tr("Back to the room")]:["#/library",tr("Library")], e=voiceEntry(), who=V.who||e?.name;
  app.innerHTML=`<div class="page"><a class="btn quiet back" href="${back[0]}">${icon("left")}${back[1]}</a><div class="mhead"><h1 id="voicehead">${who?tr("The voice of {name}",{name:esc(who)}):V.fid?tr("The narrator’s voice"):tr("A new voice")}</h1></div>
    <p class="dust lead">${tr("Say how somebody sounds, compare four voices with the same words, and keep one. It stays the voice of this person in every film.")}</p>
    <div class="voicing"><section id="voiceform" aria-label="${tr("How it sounds")}">
      ${field(tr("What they say, to compare"),`<textarea data-v="say" rows="3" maxlength="500">${esc(V.text)}</textarea>`)}${V.lines.length?field(tr("Or a line from the film"),`<select data-v="line">${opt("",tr("Choose a line"),"")}${V.lines.map(l=>opt(l,l.length>70?l.slice(0,70)+"…":l,"")).join("")}</select>`):""}
      <div id="traits"></div>
      ${field(tr("Or in your own words"),`<input type="text" data-v="own" maxlength="200" value="${esc(V.asks.own||"")}" placeholder="${tr("An old sailor, tired and hoarse")}">`)}
      <div class="slide"><label for="vpace">${tr("Pace")}</label><output for="vpace">${PACES()}</output><input type="range" id="vpace" data-v="pace" min="0.5" max="1.5" step="0.05" value="${V.pace}" aria-valuetext="${PACES()}"></div>
      <p class="dust small">${tr("You hear the pace at once, in every voice here.")}</p>
      <div id="ownvoice"></div></section><div id="voices"></div></div></div>`;
  paintTraits(); paintOwn(); paintVoices();
}
const paintTraits=()=>put($("#traits"),voiceChips("gender",tr("Who speaks"))+voiceSlide("age",tr("Age"))+voiceSlide("pitch",tr("Deep or high"))+voiceSlide("energy",tr("Energy"))+voiceChips("timbre",tr("Sound of the voice"))+voiceChips("mood",tr("Mood"))
  +(inTurkish(V.text)?"":field(tr("Accent, for English"),`<select data-v="accent">${opt("",tr("Any"),V.asks.accent||"")}${O.voice_design.accent.map(w=>opt(w,voiceWord(w),V.asks.accent)).join("")}</select>`)));
function paintOwn(){
  const lang=inTurkish(V.text)?"tr":SPEAKS.lang;
  put($("#ownvoice"),`<h2>${tr("Or copy a real voice")}</h2>`+(taking?recordingNow(READ[lang]||READ.en):`<p class="dust small">${tr("10 to 30 seconds are best: one person, a quiet room, the mouth a hand’s width from the microphone, spoken the way the film should sound.")}</p>
    <div class="tools"><button type="button" data-act="voicerec" data-k="rec">${icon("voice")}${tr("Record now")}</button><button type="button" data-act="voicefile" data-k="voicefile">${icon("upload")}${tr("Use a recording")}</button><input type="file" name="voicefile" accept="${ACCEPT.voice}" aria-label="${tr("Use a recording")}" hidden></div>`));
}
function voiceCard(t){
  const on=t.n===V.pick;
  return `<li class="${on?"on":""}"><b>${esc(t.title)}</b><p class="dust small">${esc(t.about)||tr("Any voice")}</p>${t.was?`<div class="btnrow"><span class="small">${listen(t.was,tr("Hear it before"))}${tr("Before")}</span><span class="small">${listen(t.file,tr("Hear it after"))}${tr("After")}</span></div>`:`<div class="btnrow">${listen(t.file,tr("Hear {name}",{name:esc(t.title)}))}</div>`}
    <button type="button" data-act="pickvoicetry" data-n="${t.n}" data-k="p${t.n}" aria-pressed="${on}">${on?icon("check")+tr("Chosen"):tr("Choose")}</button></li>`;
}
function paintVoices(){ // apart from the form: somebody may be typing there when a voice arrives
  const e=voiceEntry(), t=voicePick(), base=voiceBase(), off=V.busy?" disabled":"", mute=!can("speech"), differs=base?voiceDiffers(base):[], paced=e?.sample&&!t&&Math.abs(V.pace-e.speed)>.001, needsName=!e&&!V.member;
  const now=e?.sample?`<section><h2>${tr("The voice now")}</h2><div class="mine">${listen(e.sample.wav,tr("Hear the voice"))}<span>${esc(described(e.asks)||e.sample.name)}</span><button type="button" class="quiet" data-act="voicesay" data-k="voicesay"${off||(mute?" disabled":"")}>${V.busy==="say"?tr("Speaking…"):tr("Hear your sentence")}</button></div>${V.said?`<div class="mine">${listen(V.said,tr("Hear your sentence"))}<span>${tr("Your sentence in this voice")}</span></div>`:""}${paced?`<button type="button" class="primary" data-act="voicepace" data-k="voicepace"${off}>${tr("Keep this pace")}</button>`:""}</section>`:"";
  const make=`<section id="voicemake"><h2>${tr("Make and compare")}</h2>${mute?needs("Speech","VoxCPM2"):""}<div class="btnrow"><button type="button" class="${t||paced?"":"primary"}" data-act="fourvoices" data-k="four"${off||(mute?" disabled":"")}>${icon("spark")}${V.busy==="make"?tr("Speaking, {n} to go…",{n:V.left}):V.tries.some(x=>x.made)?tr("4 more voices"):tr("Make 4 voices")}</button>
    ${base?`<button type="button" data-act="changevoice" data-k="change"${off||(mute||!differs.length?" disabled":"")}>${icon("mix")}${V.busy==="change"?tr("Changing it…"):t?tr("Change {name}",{name:esc(t.title)}):tr("Change the voice")}</button>`:""}</div>
    <p class="dust small" role="status">${base?differs.length?tr("“Change” keeps the person and makes: {what}. “Make 4 voices” gives new people.",{what:esc(differs.map(k=>k==="own"?V.asks.own.trim():voiceWord(V.asks[k])).join(", "))}):tr("To change only one thing, move a slider and press “Change”. You then hear before and after."):t?tr("Keep your recording first. Then you can change it."):tr("The same words give a different voice every time. Listen, choose one, or ask for more.")}</p>
    ${V.tries.length?`<ul class="voicecards" aria-label="${tr("Voices to compare")}">${V.tries.map(voiceCard).join("")}</ul>`:""}</section>`;
  const sure=t?.rec?`${field(tr("Whose voice is it?"),`<select data-v="whose" data-k="whose" required>${opt("",tr("Please choose"),V.whose)}${opt("me",tr("Yours"),V.whose)}${opt("other",tr("Somebody else’s, and they agreed"),V.whose)}</select>`)}<p class="dust small">${tr("Copying a voice without permission can be against the law.")}</p>${V.whose==="other"?field(tr("Who agreed?"),`<input type="text" data-v="by" maxlength="60" required value="${esc(V.by)}">`):""}${t.short?`<p class="note warn small">${tr("This recording is shorter than 10 seconds. The copy gets better with more.")}</p>`:""}`:"";
  const keepIt=t?`<form id="keepvoice" class="keepvoice"><h2>${tr("Keep “{name}”",{name:esc(t.title)})}</h2>${needsName?field(tr("Name"),`<input type="text" data-v="name" maxlength="60" required value="${esc(V.name)}" placeholder="${tr("Narrator, late evening")}">`):""}${sure}<button class="primary" data-k="keep"${off}>${V.busy==="keep"?tr("Saving…"):V.fid?tr("Keep it and use it in the film"):tr("Keep this voice")}</button><p class="dust small">${e?.sample?tr("It takes the place of the voice from before. Films that are finished keep theirs until you take over the new one."):tr("It is in your library then, for every film.")}</p></form>`:"";
  const moods=e?.sample&&!t?`<section><h2>${tr("The same voice, in other moods")}</h2><p class="dust small">${tr("So you hear whether it still sounds like the same person. In a film, each line says for itself how it is spoken.")}</p>${e.samples.map(s=>`<div class="mine">${listen(s.wav,tr("Hear it: {mood}",{mood:voiceWord(s.mood)}))}<span>${voiceWord(s.mood)}</span></div>`).join("")}
    <div class="chips">${[["sad","whispering","shouting"],[...O.voice_how.mood,...O.voice_how.body].filter(m=>!["sad","whispering","shouting"].includes(m))].flat().map(m=>`<button type="button" class="chip" data-act="voicemood" data-v="${m}" data-k="m${m}"${off||(mute?" disabled":"")}>${V.busy===m?tr("Speaking…"):voiceWord(m)}</button>`).join("")}</div></section>`:"";
  const engine=can("natural")?"FireRedTTS3":can("steady")?"ZONOS3-Mini":"VoxCPM2";
  $(".voicing").classList.toggle("some",!!(e?.sample||V.tries.length||V.busy)); const row=$(".voicecards")?.scrollLeft||0;
  put($("#voices"),now+make+keepIt+moods+`<details><summary>${tr("Details")}</summary><p class="dust small">${tr("New and changed voices are made by VoxCPM2. Calm lines are spoken by {calm}, acted ones by {acted}. Slate Studio chooses by itself.",{calm:engine,acted:can("acting")?"Drama 3":"VoxCPM2"})}</p></details>`); if(row) $(".voicecards").scrollLeft=row;
}

// In one column the voices are above the form, on a phone in one row: the page goes there when some are made, and the row to the one that has come
const seesVoices=()=>{const y=$("#voicemake").getBoundingClientRect().top; return y>=0&&y<=innerHeight/2;}, toVoices=()=>seesVoices()||$("#voicemake").scrollIntoView();
const toVoice=t=>{const li=$(`#voices [data-k="p${t.n}"]`).closest("li"); li.parentNode.scrollLeft=li.offsetLeft-li.parentNode.offsetLeft;};

// ---- making ----
async function voiceWork(what,fn){ // one thing at a time; the page may have been left when it is done
  if(V.busy) return; const mine=V, at=document.activeElement?.dataset.k; mine.busy=what; paintVoices();
  try{return await fn(mine);}catch(e){oops(e);}finally{mine.busy=""; if(studioHere(mine)){paintVoices(); if(at) for(const k of [at,"p"+mine.pick,"voicesay"]) if(document.activeElement===document.body) $(`#voices [data-k="${k}"]`)?.focus({preventScroll:true});}}  // its button was off, or is gone
}
function voiceArrives(mine,t){
  const x={n:++mine.count,title:t.rec?tr("Your recording"):tr("Voice {n}",{n:mine.count}),...t}; mine.tries.push(x);
  while(mine.tries.length>VOICES_KEPT){const i=mine.tries.findIndex(y=>y.n!==mine.pick); const [old]=mine.tries.splice(i,1); if(old.file.startsWith("blob:")) URL.revokeObjectURL(old.file);} return x;  // the server keeps the last 24
}
const speakable=()=>V.text.trim().length>=25||(toast(tr("Write a longer sentence: a voice is copied from it, and one word has no melody.")),$("#voiceform textarea").focus(),false);
const fourVoices=()=>speakable()&&!V.busy&&(V.left=VOICES_AT_ONCE,voiceWork("make",async mine=>{
  const asks={...mine.asks}, text=mine.text.trim(), about=described(asks); toVoices();
  while(mine.left&&(mine.left===VOICES_AT_ONCE||studioHere(mine))){
    const file=await jobDone(await api("/voice/try",{text,instruct:asVoice(TRAITS.map(k=>asks[k]).filter(Boolean)),own:asks.own||"",steady:!mine.fid||!!mine.member})), first=mine.left===VOICES_AT_ONCE; mine.left--;
    const t=voiceArrives(mine,{file,asks,about,text,made:true}); if(studioHere(mine)){const looks=seesVoices(); paintVoices(); if(looks) toVoices(); if(first){toVoice(t); if(!playing) hear(file);}}  // the browser holds what is under a new row in its place, and moves the row out of sight
  }
}));
const changeVoice=()=>speakable()&&voiceWork("change",async mine=>{ // always from the voice it began with: a copy of a copy drifts away
  const base=voiceBase(), root=base.root||base, words=voiceDiffers(root), text=mine.text.trim(), asks={...root.asks,...Object.fromEntries(words.map(k=>[k,mine.asks[k]]))}; toVoices();
  const file=await jobDone(await api("/voice/try",{text,voice:root.file,change:true,instruct:asVoice(words.filter(k=>k!=="own").map(k=>mine.asks[k])),own:words.includes("own")?mine.asks.own:""}));
  const was=base.file.startsWith("lib:")?kept.find(e=>"lib:"+e.id===base.file).sample.wav:base.file, t=voiceArrives(mine,{file,asks,about:described(asks),text,root:{file:root.file,asks:root.asks},was}); mine.pick=t.n; if(studioHere(mine)){paintVoices(); toVoice(t); if(playing) hear(playing); hear(file);}
});
const keepVoice=()=>voiceWork("keep",async mine=>{
  const t=voicePick(), f=new FormData(); let id=mine.entry;
  if(!id&&mine.member){const v=await api(`/film/${mine.fid}/keep`,{member:mine.member}); id=v.cast.find(c=>c.id===mine.member).saved;}  // the person goes there with the voice
  if(!id) f.append("called",mine.name); f.append("speed",mine.pace); f.append("asks",JSON.stringify(t.asks));
  if(t.rec){f.append("recording",t.rec,t.called); f.append("name",mine.whose==="me"?tr("My own voice"):tr("{name}, with permission",{name:mine.by.trim()}));} else{f.append("file",t.file); f.append("said",t.text); f.append("name",described(t.asks)||tr("Made in the voice studio"));}
  const e=await api(`/library/${id||"new"}/voice`,f); mine.entry=e.id; if(t.rec) mine.asks={}; await loadKept(); mine.pick=0; mine.said=""; for(const x of mine.tries) if(x.root?.file.startsWith("lib:")){delete x.root; delete x.was;}  // that was the voice from before
  if(studioHere(mine)){if(playing) hear(playing); mine.key=voiceUrl().slice(8); history.replaceState(history.state,"",voiceUrl()); if(t.rec) paintStudio();}
  await voiceToFilm(mine,e); if(studioHere(mine)) $("#voicehead").textContent=tr("The voice of {name}",{name:mine.who||e.name});
});
async function voiceToFilm(mine,e){ // where the studio was opened from
  if(mine.fid){await api(`/film/${mine.fid}/bring`,{entry:e.id,member:mine.member,voice:true}); return toast(tr("{name} speaks like this in the film now.",{name:mine.who||tr("The narrator")}));}
  if(mine.room) LEFT[mine.room]={...LEFT[mine.room],voice:"lib:"+e.id};
  toast(tr("The voice is in your library."));
}
function voiceTyped(k,v,el){
  if(k==="say"){const was=inTurkish(V.text); V.text=v; V.own=true; if(was!==inTurkish(v)) paintTraits(); return;}
  if(k==="line"){if(v){V.text=v; V.own=true; $("#voiceform textarea").value=v; el.value="";} return;}
  if(k==="name"||k==="by"){V[k]=v; return;} if(k==="whose"){V.whose=v; return paintVoices();}
  if(k==="pace"){V.pace=v; player.defaultPlaybackRate=player.playbackRate=v; el.previousElementSibling.textContent=PACES(); el.setAttribute("aria-valuetext",PACES()); return paintVoices();}
  if(k==="own"&&!V.own&&!V.lines.length&&inTurkish(v)&&V.text!==voiceSentence("tr")){V.text=voiceSentence("tr"); $("#voiceform textarea").value=V.text; paintTraits();}  // who writes Turkish hears Turkish
  if(el.type==="range"){V.asks[k]=v?O.voice_design[k][v-1]:""; const now=v?voiceWord(V.asks[k]):tr("Any"); el.previousElementSibling.textContent=now; el.setAttribute("aria-valuetext",now);} else V.asks[k]=v;
  paintVoices();
}
document.addEventListener("change",e=>{const file=e.target.name==="voicefile"&&e.target.files[0]; if(!file) return; e.target.value=""; const url=URL.createObjectURL(file), a=new Audio(url); voiceRecorded(V,{file,name:file.name,url}); a.onloadedmetadata=()=>{const t=V?.tries.find(t=>t.file===url); if(t&&a.duration<10){t.short=true; if(page==="voicestudio") paintVoices();}};});
function voiceRecorded(mine,{file,name,url,sec=99}){const t=voiceArrives(mine,{file:url,rec:file,called:name,asks:{},about:name,text:"",short:sec<10}); mine.pick=t.n; paintOwn(); paintVoices(); $("#keepvoice")?.scrollIntoView({block:"nearest"});}
const voiceActs={
  voice:b=>{const id=b.dataset.id||"", c=F.cast.find(c=>c.id===id); voiceScene=sel; go(`#/voice/${(c?c.saved:F.narrator_saved)||"new"}/${F.fid}/${id||"narrator"}`);},
  voiceroom:()=>go(`#/voice/new/${Q.kind}`), voicenew:()=>go("#/voice/new"),
  trait:b=>{V.asks[b.dataset.f]=b.dataset.v; paintTraits(); paintVoices();}, fourvoices:()=>fourVoices(), changevoice:()=>changeVoice(),
  pickvoicetry:b=>{const n=+b.dataset.n; V.pick=V.pick===n?0:n; paintVoices(); if(V.pick) $("#keepvoice").scrollIntoView({block:"nearest"});},
  voicesay:()=>speakable()&&voiceWork("say",async mine=>{mine.said=await jobDone(await api("/voice/try",{text:mine.text.trim(),voice:"lib:"+mine.entry})); if(studioHere(mine)){if(playing) hear(playing); hear(mine.said);}}),
  voicepace:()=>voiceWork("pace",async mine=>{const f=new FormData(); f.append("speed",mine.pace); const e=await api(`/library/${mine.entry}/voice`,f); await loadKept(); await voiceToFilm(mine,e);}),
  voicemood:b=>{const m=b.dataset.v; speakable()&&voiceWork(m,async mine=>{const e=await jobDone(await api(`/library/${mine.entry}/mood`,{mood:m,text:mine.text.trim()})); await loadKept(); if(studioHere(mine)){const s=e.samples.find(s=>s.mood===m); if(playing) hear(playing); hear(s.wav);}});},
  voicefile:()=>$("#ownvoice [name=voicefile]").click(),
  voicerec:()=>{const mine=V; take({here:()=>studioHere(mine),paint:paintOwn,done:r=>voiceRecorded(mine,r)});},
};

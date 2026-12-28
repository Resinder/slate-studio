"use strict";
// Series (series.py): a project whose episodes have the same cast. Its part of "Your work", and a new episode on the page where films begin.
let serials=[], SER=null, serAll=false, serTyped={}, serTelling="", serNote=null, serUnsaved=null, serEdits=0;   // the names of all; the one that is open, as GET /series/one says it; are all its people shown?; words about an episode that are not saved yet; how far the writer is; the notes as they stand on the page, and what of them is not saved yet; how often they were changed
const isSerial=name=>serials.includes(name), keptOf=id=>kept.find(e=>e.id===id);
const serCast=()=>SER.cast.map(c=>({...c,e:keptOf(c.id)})).filter(c=>c.e);
const looksOf=(e,cur)=>opt("","The usual look",cur)+e.looks.filter(l=>l.file).map(l=>opt(l.id,l.name||l.words,cur)).join("");
async function loadSerials(){serials=(await api("/series")).names;}
async function openSerial(){ // what the open project is as a series; painted when it is here
  const name=inProject; if(!isSerial(name)){SER=null; return;} if(SER?.name!==name){SER=null; serAll=false; serTyped={}; serNote=serUnsaved=null;}
  const edits=serEdits;  // an answer that was asked for before the last change is older than the page
  try{const [s,p]=await Promise.all([api("/series/one?name="+encodeURIComponent(name)),api("/presets"),loadKept()]); if(page==="work"&&inProject===name){SER=s; if(!serUnsaved&&serEdits===edits) serNote=null; presets=p.items; paintAll();}}catch(e){oops(e);}
}
function serialPart(){
  if(!isSerial(inProject)) return ""; if(SER?.name!==inProject) return `<p class="dust" role="status">Opening the series…</p>`;
  const all=serCast(), people=all.filter(c=>c.e.kind==="person"), rest=all.filter(c=>c.e.kind!=="person"), some=l=>serAll?l:l.slice(0,12), hidden=all.length-some(people).length-some(rest).length;
  const row=({e,look})=>{const l=e.looks.find(l=>l.id===look), name=esc(e.name); return `<li>${keptPic(l?.small?{...e,image:l.file,small:l.small}:e)}<button type="button" class="quiet who" data-act="entry" data-id="${e.id}" data-k="who${e.id}"><b>${name}</b><span class="dust small">${keptLine(e)}</span></button>${e.sample?listen(e.sample.wav,"Hear "+name):""}
    ${e.kind==="person"&&e.looks.some(l=>l.file)?`<select data-now="${e.id}" data-k="now${e.id}" aria-label="How ${name} looks now">${looksOf(e,look)}</select>`:""}<button type="button" class="quiet icon" data-act="serout" data-id="${e.id}" data-k="out${e.id}" title="Remove from the series" aria-label="Remove ${name} from the series">${icon("x")}</button></li>`;};
  const t=SER.theme, extra=(pic,name,line,tools)=>`<li><span class="pic">${icon(pic)}</span><span class="who"><b>${name}</b><span class="dust small">${line}</span></span>${tools}</li>`;
  return `${SER.newer.length?`<p class="note warn"><b>Newer in the library than in episode ${SER.told.findIndex(x=>x.fid===SER.episodes.at(-1))+1}:</b> ${esc(SER.newer.join(", "))}. <a href="#/film/${SER.episodes.at(-1)}">Open the episode</a> and choose under Cast. The next one begins with what the library has.</p>`:""}<div class="serial"><section><h3>Who is in it</h3><p class="dust small">How each one looks now. The next episode begins with it.</p>${people.length?`<ul class="castrows">${some(people).map(row).join("")}</ul>`:`<p class="dust">Nobody yet. Whoever is in an episode comes here by itself.</p>`}
      <button type="button" data-act="seradd" data-k="seradd" aria-haspopup="dialog">${icon("plus")}Add from your library</button></section>
    <section><h3>What stays the same</h3><p class="dust small">Every new episode begins with it.</p><ul class="castrows">${some(rest).map(row).join("")}
      ${extra("music",t?esc(t.name):"No theme music",t?`Theme music, ${clock(t.sec)}`:"Then each episode gets music of its own",(t?listen("/series/theme/"+t.wav,"Hear the theme"):"")+`<button type="button" class="quiet" data-act="sertheme" data-k="sertheme">${t?"Change":"Choose a file"}</button>`+(t?`<button type="button" class="quiet icon" data-act="sernotheme" title="No theme music" aria-label="No theme music">${icon("x")}</button>`:""))}
      ${extra("look","Preset","Look, format, narrator, music style",`<select data-serpreset data-k="serpreset" aria-label="Preset of the series">${opt("","None",SER.preset)}${presets.map(p=>opt(p.id,p.name,SER.preset)).join("")}</select>`)}</ul></section></div>
    ${hidden>0?`<button type="button" class="quiet" data-act="serall" data-k="serall">Show all ${all.length}</button>`:""}${endsPart()}${storyPart()}${coursePart()}${notesPart()}<h3 class="serworks">Episodes and everything else in it</h3>`;
}
function storyPart(){
  const all=SER.told, from=serAll?0:Math.max(0,all.length-4), late=all.some(x=>!x.fresh); if(!all.length) return "";
  return `<section class="sofar"><h3>What has happened so far</h3><p class="dust small">The writer reads this before each new episode. Change what you like: your words are never written over.</p>
    ${from?`<button type="button" class="quiet" data-act="serall" data-k="serearlier">Show the first ${from} too</button>`:""}
    <div class="tellings">${all.slice(from).map((x,i)=>`<div class="field"><label for="told${x.fid}">Episode ${from+i+1}${x.title?`, ${esc(x.title)}`:""}</label><textarea id="told${x.fid}" data-told="${x.fid}" data-k="told${x.fid}" maxlength="1500" placeholder="Nobody has told it yet">${esc(serTyped[x.fid]??x.text)}</textarea><p class="dust small">${x.by==="user"?"Your words. Empty it, and the writer tells it again.":!x.fresh?x.text?"The episode has changed since. The writer tells it again before the next one.":"The writer tells it before the next episode.":x.text?"Told by the writer.":"There is nothing in this episode yet."}${x.here?"":" The film is not here any more."}</p></div>`).join("")}</div>
    ${late||serTelling?`<button type="button" data-act="sertell" data-k="sertell"${serTelling?" disabled":""}>${icon("spark")}${serTelling?esc(serTelling):"Let the writer tell it now"}</button>`:""}</section>`;
}
// ---- what only the maker knows (series.py, notes) ----
const noted=()=>serNote??=structuredClone(SER.notes), hintOf=ep=>ep?tr("Until then the writer is not told it.")+" "+tr("Whoever knows it before keeps something back."):tr("Without an episode the writer is never told it.");
function notesPart(){
  const {truths,threads}=noted(), people=serCast().filter(c=>c.e.kind==="person").map(c=>c.e), long=`maxlength="1500"`;
  const knower=(t,i)=>(k,j)=>{const e=keptOf(k.id), free=people.filter(p=>p.id===k.id||!t.knows.some(x=>x.id===p.id)); return `<li><select data-knows="${i}" data-j="${j}" data-k="kn${i}-${j}" aria-label="${tr("Who knows it")}">${free.some(p=>p.id===k.id)?"":opt(k.id,e?.name||tr("Not in the library any more"),k.id)}${free.map(p=>opt(p.id,p.name,k.id)).join("")}</select><label><span>${tr("from episode")}</span><input type="number" min="1" max="999" data-since="${i}" data-j="${j}" data-k="ks${i}-${j}" value="${k.ep}"></label><button type="button" class="quiet icon" data-act="serunknow" data-i="${i}" data-j="${j}" data-k="kx${i}-${j}" title="${tr("Remove")}" aria-label="${tr("Remove {name} from those who know it",{name:esc(e?.name||"")})}">${icon("x")}</button></li>`;};
  return `<section class="sofar ownnotes"><h3>${tr("Your own notes")}</h3><p class="dust small">${tr("What only you know. The writer keeps to it in every episode, and hears a secret only from the episode in which it may come out.")}</p>
    ${truths.length?`<div class="tellings">${truths.map((t,i)=>`<fieldset><legend class="sr">${tr("Secret {n}",{n:i+1})}</legend>
      <div class="field"><label for="nt${i}">${tr("What is really true")}</label><textarea id="nt${i}" data-note="text" data-i="${i}" data-k="nt${i}" ${long}>${esc(t.text)}</textarea></div>
      <div class="field since"><label for="ne${i}">${tr("It may come out in episode")}</label><input type="number" min="1" max="999" id="ne${i}" data-note="ep" data-i="${i}" data-k="ne${i}" aria-describedby="nh${i}" value="${t.ep||""}"><p class="dust small" id="nh${i}">${hintOf(t.ep)}</p></div>
      <div class="field"><label for="ns${i}">${tr("What the viewers see until then")}</label><textarea id="ns${i}" data-note="shown" data-i="${i}" data-k="ns${i}" ${long}>${esc(t.shown)}</textarea></div>
      ${t.knows.length?`<p class="lab">${tr("Who knows it")}</p><ul class="knows">${t.knows.map(knower(t,i)).join("")}</ul>`:""}
      <div class="btnrow">${people.some(p=>!t.knows.some(k=>k.id===p.id))?`<button type="button" class="quiet" data-act="serknow" data-i="${i}" data-k="ka${i}">${icon("plus")}${t.knows.length?tr("Somebody else knows it"):tr("Somebody knows it")}</button>`:""}<button type="button" class="quiet" data-act="sernodrop" data-i="${i}" data-k="nd${i}" aria-label="${tr("Delete secret {n}",{n:i+1})}">${icon("trash")}${tr("Delete")}</button></div></fieldset>`).join("")}</div>`:""}
    <button type="button" data-act="sernote" data-k="sernote">${icon("plus")}${tr("Add a secret")}</button>
    <div class="field threads"><label for="threads">${tr("Open threads")}</label><textarea id="threads" data-note="threads" data-k="threads" aria-describedby="threadsays" ${long}>${esc(threads)}</textarea><p class="dust small" id="threadsays">${tr("Questions the story still has to answer. The writer reads them before every episode, so write the question here and its answer as a secret.")}</p></div></section>`;
}
let serQueue=Promise.resolve(), serGone=null;  // one after the other, so that the last one stays
function saveNotes(){
  serEdits++; const name=SER.name, body=serUnsaved={name,...structuredClone(noted())};
  serQueue=serQueue.then(async()=>{try{const s=await api("/series/notes",body); if(SER?.name===name) SER.notes=s.notes; if(serUnsaved===body) serUnsaved=null;}catch(e){oops(e);}});
}
function typedNote(el){ // into the notes, without a repaint: that would take the button away that is just being pressed
  const d=el.dataset; if(!(d.note||d.since||d.knows)) return false; const all=noted(), n=low=>Math.max(low,Math.min(999,Math.trunc(+el.value)||0));
  if(d.note==="threads") all.threads=el.value; else if(d.note==="ep"){all.truths[d.i].ep=n(0); $("#nh"+d.i).textContent=hintOf(n(0));} else if(d.note) all.truths[d.i][d.note]=el.value;
  else if(d.since) all.truths[d.since].knows[d.j].ep=n(1); else all.truths[d.knows].knows[d.j].id=el.value;
  serEdits++; serUnsaved??={}; return true;
}
const serialHead=()=>isSerial(inProject)?`<button type="button" class="primary" data-act="newepisode" data-k="newepisode"${SER?.name===inProject?"":" disabled"}>${icon("plus")}Episode ${(SER?.name===inProject?SER.told.length:0)+1}</button>`
  :`<button type="button" data-act="toseries" data-k="toseries" title="Every new film in it begins with the same people, places, voices and settings">${icon("copy")}Make this a series</button>`;
async function serSay(more){const name=SER.name; try{const s=await api("/series/change",{name,...more}); if(SER?.name===name) SER=s;}catch(e){oops(e);} if(page==="work") paintAll();}
async function serTold(fid,text){const name=SER.name; try{const s=await api("/series/story",{name,fid,text}); if(serTyped[fid]===text) delete serTyped[fid]; if(SER?.name===name) SER=s;}catch(e){oops(e);} if(page==="work") paintAll();}
document.addEventListener("input",e=>{if(typedNote(e.target)) return; if(e.target.dataset.told) serTyped[e.target.dataset.told]=e.target.value;});
document.addEventListener("change",e=>{const d=e.target.dataset; if(typedNote(e.target)){saveNotes(); if(d.knows) paintAll(); return;} if(d.told) return serTold(d.told,e.target.value); if(d.now) serSay({looks:{[d.now]:e.target.value}}); else if("serpreset" in d) serSay({preset:e.target.value}); else if(d.starts){DRAFT.looks={...DRAFT.looks,[d.starts]:e.target.value};}});
async function serTheme(file){
  const fd=new FormData(); fd.set("name",SER.name); if(file) fd.set("file",file); if(file) lasting(`Reading “${file.name}”…`);
  try{SER=await api("/series/theme",fd); toast(file?"Every new episode begins with this music.":"No theme music any more. The episodes that have it keep it.");}catch(e){oops(e);} if(page==="work") paintAll();
}

// ---- on the page where a film begins ----
function serialBrief(){ // which series the new film belongs to, and how its people look at the beginning
  if(!DRAFT.series||DRAFT.mode!=="film") return "";
  const who=stars().filter(e=>e.kind==="person"&&e.looks.some(l=>l.file));
  return `<div class="ofserial"><p><b>Episode ${DRAFT.episode} of “${esc(DRAFT.series)}”</b><button type="button" class="quiet" data-act="noserial"${writing?" disabled":""}>Not an episode</button></p>${who.length?`<div class="startas">${who.map(e=>`<label><span>${esc(e.name)} begins as</span><select data-starts="${e.id}"${writing?" disabled":""}>${looksOf(e,DRAFT.looks[e.id]||"")}</select></label>`).join("")}</div>`:""}</div>`;
}
function noSerial(){Object.assign(DRAFT,{series:"",episode:0,looks:{}});}
function newEpisode(){
  const all=serCast(), last=all.filter(c=>SER.last.includes(c.id)), p=presets.find(p=>p.id===SER.preset), cast=[...last,...all.filter(c=>!last.includes(c))].slice(0,CAST_MAX);
  Object.assign(DRAFT,{mode:"film",scenes:4,synopsis:"",cta:"",exact:false,each:false,brand:"",series:SER.name,episode:SER.told.length+1,cast:cast.map(c=>c.id),looks:Object.fromEntries(all.map(c=>[c.id,c.look]))}); brief(p); Object.assign(DRAFT.settings,SER.speaks);
  go("#/make/film"); if(all.length>cast.length) toast(`${cast.length} of ${all.length} are chosen. “From your library” changes who is in it.`);
}
Object.assign(worksActs,{
  toseries:async()=>{const name=inProject; try{lasting("Making it a series…"); SER=await api("/series",{name}); await loadSerials(); toast(`“${name}” is a series now. What its people look and sound like is in your library.`); await openSerial(); if(document.activeElement===document.body) intoPage();}catch(e){oops(e);}},
  newer:b=>newerDialog(b.dataset.id), neweryes:b=>newerDo(b.dataset.id,true), newerno:b=>newerDo(b.dataset.id,false),
  isthem:b=>keptSay(b.dataset.id,"",b.dataset.v), keptsay:b=>keptSay(b.dataset.id,b.dataset.v),
  newepisode:newEpisode, serall:()=>{serAll=true; paintAll();}, noserial:()=>{noSerial(); paintBrief(); $("#synopsis").focus();},
  serout:async b=>{const {id}=b.dataset, e=keptOf(id); await serSay({out:[id]}); toast(`${e.name} is not in the series any more. The episodes and the library keep them.`,"serback","Undo"); serBack=id;},
  sertell:async()=>{const {name}=SER; serTelling="The writer reads…"; paintAll(); try{await jobDone(await api("/series/tell",{name}),j=>{if(j.step&&j.step!==serTelling){serTelling=j.step; if(page==="work") paintAll();}});}catch(e){oops(e);} serTelling=""; if(page==="work"&&inProject===name) await openSerial(); if(page==="work") paintAll();},
  serback:()=>{$("#toast").hidden=true; if(SER) serSay({add:[serBack]});},
  sertheme:()=>{const f=document.createElement("input"); Object.assign(f,{type:"file",accept:"audio/*,video/*",onchange:()=>serTheme(f.files[0])}); f.click();}, sernotheme:()=>serTheme(null),
  sernote:()=>{const {truths}=noted(); truths.push({text:"",shown:"",ep:0,knows:[]}); serEdits++; serUnsaved??={}; paintAll(); $("#nt"+(truths.length-1)).focus();},
  sernodrop:b=>{const i=+b.dataset.i; serGone={name:SER.name,i,t:noted().truths.splice(i,1)[0]}; saveNotes(); paintAll(); $("[data-k=sernote]").focus(); toast(tr("The secret is deleted."),"sernoback",tr("Undo"));},
  sernoback:()=>{$("#toast").hidden=true; if(SER?.name!==serGone.name) return; noted().truths.splice(serGone.i,0,serGone.t); saveNotes(); if(page==="work") paintAll();},
  serknow:b=>{const {i}=b.dataset, t=noted().truths[i], p=serCast().find(c=>c.e.kind==="person"&&!t.knows.some(k=>k.id===c.id)); t.knows.push({id:p.id,ep:1}); saveNotes(); paintAll(); $(`[data-k="kn${i}-${t.knows.length-1}"]`).focus();},
  serunknow:b=>{const {i,j}=b.dataset; noted().truths[i].knows.splice(j,1); saveNotes(); paintAll(); $(`[data-k="ka${i}"]`).focus();},
  seradd:()=>{
    const here=new Set(SER.cast.map(c=>c.id)), list=ownFirst(inTurn(kept.filter(e=>e.kind!=="voice"&&!here.has(e.id)),ORDERS,"kept")), d=$("#dialog"); sifts.seradd=""; d.className="choices"; d.onclose=()=>{d.innerHTML=""; $("[data-act=seradd]")?.focus();};
    d.innerHTML=`<div class="shead"><h2>Who and what belongs to the series?</h2>${siftBox("seradd",list.length,"your library",".grid>.tile")}<form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div>`
      +(list.length?`<div class="grid kept">${list.map(e=>`<div class="tile"><button type="button" class="open" data-act="serin" data-id="${e.id}">${keptPic(e)}<h3>${esc(e.name)}</h3><p class="dust small">${keptLine(e)}</p></button></div>`).join("")}</div>`:`<p class="dust">Everybody and everything in your library is in it already.</p>`); d.showModal();
  },
  serin:async b=>{const {id}=b.dataset; await closed(); await serSay({add:[id]});},
});
let serBack="";

// ---- newer in the library: the film keeps its copies, and the user decides ----
let NEWER={key:"",items:[],who:[],changed:[]};  // who, changed: what the film asks (keeper.py)
const newerKey=()=>F.fid+JSON.stringify([F.cast.map(c=>[c.id,c.name,c.kind,c.another,c.apart,c.saved,c.image,c.sample?.wav,c.voice,c.manner,c.aside,c.looks?.map(l=>l.file)]),F.scenes.map(s=>s.line?.wav)]);
async function lookNewer(){
  const key=newerKey(), f=F.fid; if(NEWER.key===key||pending||saving||!F.cast.some(c=>c.saved||c.name)) return; NEWER={key,items:[],who:[],changed:[]};  // what is typed has to be saved first
  try{const got=await api(`/film/${f}/newer`); if(F?.fid===f&&NEWER.key===key){Object.assign(NEWER,got); if(got.items.length+got.who.length+got.changed.length&&!$("#side").contains(document.activeElement?.closest("input,textarea"))) paintFields();}}catch{NEWER.key="";}
}
const newerSaid=x=>{const w={picture:"another picture",looks:x.looks.length===1?"another picture of one look":"other pictures of its looks",sound:"another sound",voice:"another voice"}; return x.what.map(k=>w[k]).join(" and ");};
const peek=(src,k)=>`<span class="face">${src?`<img src="${esc(url(src))}" alt="">`:icon({person:"person",place:"place",object:"object"}[k])}</span>`;
function whoNote(x,c){  // somebody of this name is in the library: nothing is put together without a word
  const name=esc(nameless(c)), one=x.entries.length===1;
  return `<div class="note warn asked" role="status"><b>${tr("Is this your {name}?",{name})}</b> ${tr("The library has this name already. If it is the same one, this film takes the picture and the voice from there.")}${x.scenes?" "+(x.scenes===1?tr("One scene is drawn again."):tr("{n} scenes are drawn again.",{n:x.scenes})):""}
    <ul>${x.entries.map((e,i)=>`<li>${peek(e.image,c.kind)}<span class="small">${esc(e.name)}<small class="dust">${e.from?tr("from “{title}”",{title:esc(e.from)}):tr("Your own")}</small></span><button type="button" data-act="isthem" data-id="${x.id}" data-v="${e.id}" data-k="is${x.id}${i}"${busy()?" disabled":""}>${one?tr("Yes"):tr("This one")}</button></li>`).join("")}</ul>
    <button type="button" class="quiet" data-act="keptsay" data-id="${x.id}" data-v="another" data-k="not${x.id}">${one?tr("No, another one"):tr("None of them")}</button></div>`;
}
const changedNote=(x,c)=>`<div class="note warn asked" role="status"><b>${tr("{name} has a new picture here.",{name:esc(nameless(c))})}</b> ${tr("The library keeps the one from before, because it is your own or others use it too.")}
    <ul><li>${peek(c.image,c.kind)}<span class="small">${tr("In this film")}</span></li><li>${peek(x.image,c.kind)}<span class="small">${tr("In the library")}</span></li></ul>
    <button type="button" data-act="keptsay" data-id="${x.id}" data-v="update" data-k="up${x.id}">${tr("Update in the library")}</button><button type="button" class="quiet" data-act="keptsay" data-id="${x.id}" data-v="apart" data-k="apart${x.id}">${tr("Only in this film")}</button></div>`;
const voiceNote=(x,c)=>`<div class="note warn asked" role="status"><b>${tr("{name} has another voice here.",{name:esc(nameless(c))})}</b> ${tr("The next film takes the one from the library.")}
    <ul><li>${listen(x.here,tr("Hear the one in this film"))}<span class="small">${tr("In this film")}</span></li><li>${listen(x.voice,tr("Hear the one in the library"))}<span class="small">${tr("In the library")}</span></li></ul>
    <button type="button" data-act="keptsay" data-id="${x.id}" data-v="voice" data-k="voice${x.id}">${tr("Update in the library")}</button><button type="button" class="quiet" data-act="keptsay" data-id="${x.id}" data-v="aside" data-k="aside${x.id}">${tr("Only in this film")}</button></div>`;
async function keptSay(id,say,entry){ // entry: they are this one of the library
  const {fid}=F, name=nameless(F.cast.find(c=>c.id===id));
  try{await settle(); const v=await api(`/film/${fid}/${entry?"bring":"kept"}`,entry?{entry,member:id}:{member:id,say}); if(F?.fid!==fid) return; NEWER.key="";
    took(v,say==="update"?tr("{name} has this picture in the library now.",{name}):say==="apart"?tr("The library keeps its picture of {name}.",{name}):say==="voice"?tr("{name} has this voice in the library now.",{name}):say==="aside"?tr("The library keeps its voice of {name}.",{name}):entry?tr("{name} is the one from the library now.",{name}):tr("{name} is somebody else.",{name}));}catch(e){oops(e);}
}
function newerNotes(){
  lookNewer(); const N=NEWER.key===newerKey()?NEWER:{items:[],who:[],changed:[]}, done=F.status==="done", here=[...N.who.map(x=>[whoNote,x]),...N.changed.map(x=>[x.voice?voiceNote:changedNote,x]),...N.items.map(x=>[null,x])];
  return here.slice(0,3).map(([note,x])=>{const c=F.cast.find(c=>c.id===x.id); return c&&note?note(x,c):c?`<div class="note warn" role="status"><b>${esc(nameless(c))} is newer in the library:</b> ${newerSaid(x)}. ${done?"This film is finished and stays as it is, unless you take it over.":"This film still has the one from before."}<br><button type="button" data-act="newer" data-id="${x.id}" data-k="newer${x.id}" aria-haspopup="dialog">Compare</button><button type="button" class="quiet" data-act="newerno" data-id="${x.id}">Leave it as it is</button></div>`:"";}).join("")+(here.length>3?`<p class="dust small">And ${here.length-3} more, after these.</p>`:"");
}
function newerDialog(id){
  const x=NEWER.items.find(x=>x.id===id), c=F.cast.find(c=>c.id===id), d=$("#dialog"), name=esc(nameless(c)), n=x.scenes, pair=(was,now,what)=>`<div class="versus"><figure><span class="pic">${was?`<img src="${esc(url(was))}" alt="">`:""}</span><figcaption class="dust small">${what} in this film</figcaption></figure><figure><span class="pic"><img src="${esc(now)}" alt=""></span><figcaption class="small">${what} in the library</figcaption></figure></div>`;
  d.className="overtake"; d.onclose=()=>{d.innerHTML=""; $(`[data-k="newer${id}"]`)?.focus();};
  const say=[n?`${n===1?"One scene is":n+" scenes are"} drawn again${x.sec>60?`, about ${Math.round(x.sec/60)} min for the videos`:""}.`:"",x.lines?`${x.lines===1?"One line is":x.lines+" lines are"} spoken again.`:"",n||x.lines?"That happens when you render the next time. Until then you can undo it.":"No scene has to be made again."].filter(Boolean).join(" ");
  d.innerHTML=`<div class="shead"><h2>Take over the newer ${name}?</h2><form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div>
    ${x.what.includes("picture")?pair(c.image,x.image,"The picture"):""}${x.looks.map(l=>pair(l.was,l.image,`“${esc(l.name)}”`)).join("")}${x.what.includes("voice")||x.what.includes("sound")?`<p>${x.what.includes("voice")?"The voice":"The sound of this place"} is another one, too. ${listen(c.sample.wav,"Hear the one in this film")} in this film, ${listen(x.sample,"Hear the one in the library")} in the library.</p>`:""}
    <p>${say}</p><div class="end"><button type="button" data-act="newerno" data-id="${id}">Leave it as it is</button><button type="button" class="primary" data-act="neweryes" data-id="${id}">Take it over</button></div>`; d.showModal();
}
async function newerDo(id,take){
  const {fid}=F, name=nameless(F.cast.find(c=>c.id===id)); if($("#dialog").open) await closed();
  try{await settle(); const v=await api(`/film/${fid}/newer`,{member:id,take}); if(F?.fid!==fid) return; NEWER.key=""; if(take){took(v,""); toast(`This film has the newer ${name} now.`,"undo","Undo");}else took(v,`${name} stays as it is here. You hear of it again when the library changes once more.`);}catch(e){oops(e);}
}

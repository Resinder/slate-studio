"use strict";
// The third view of a film, beside the storyboard and the timeline: every picture and line on one page before anything is animated. A scene is fine, drawn again, or changed with words;
// what is said about it is kept by the server (backend/sheet.py), also while the film renders, and is gone when the scene changes.
let checkOn=false;                   // this view is on show
let SH=null, shFor="";               // what the server says about it, and for which film it said so
let sheetAt=null, sheetShow="all";   // the scene that the keys are about, and which scenes are inSheet: all, open, weak
let changing=null;                   // the scene whose words are being typed
let telling=Promise.resolve(), toTell=0, toldSo=0;  // answers go out one after the other; toldSo: how many there were
const SHEET=`<div class="sheet"><div id="sheethead"></div><div id="sheetgrid" role="list" aria-label="Scenes"></div><div id="sheetbar"></div></div>`;
const counted=(n,one,many)=>n===1?one:many;
const isMade=s=>s.state==="ok", ownPicture=s=>!(s.continues&&F.scenes[0]!==s);
const verdict=s=>isMade(s)?current(s).qc:s.vet?.image===s.image?s.vet:null;  // what the checker says about the picture that is on show
const isWeak=s=>{const q=verdict(s); return !!q&&q.match<F.settings.qc_threshold;};
const saidOf=s=>SH?.said[s.id], isOpen=s=>!isMade(s)&&!saidOf(s);
const inSheet=()=>F.scenes.filter(s=>sheetShow==="open"?isOpen(s):sheetShow==="weak"?isWeak(s):true);
const sheetCard=id=>$(`#sheetgrid>[data-id="${id}"]`);

async function loadSheet(){
  const f=F, now=f.fid+f.rev+f.status; if(shFor===now) return; shFor=now; const n=toldSo;
  try{if(pending||saving) await settle(); const v=await api(`/film/${f.fid}/sheet`); if(F?.fid!==f.fid||toTell||n!==toldSo) return; SH=v; if(checkOn&&page==="film") paintSheet();}catch(e){shFor=""; if(e.status!==404) oops(e);}
}
function openSheet(on=true){
  still(); checkOn=on; if(on){sel=tone=block=null; also.clear(); board=true; watching=false; sheetShow="all"; changing=null; if(SH?.fid!==F.fid) SH=null; shFor="";}
  paint(); paintFields(); if(on) focusCard(sheetAt=F.scenes.find(s=>s.id===sheetAt)?.id||F.scenes[0]?.id);
}
const focusCard=id=>{const c=sheetCard(id); if(c){c.focus({preventScroll:true}); c.scrollIntoView({block:"nearest"});}};

// ---------------- painting ----------------
const verdictWords=q=>{const issues=/^none\b/i.test(q.issues||"")?"":q.issues; return `<b>${tr("{n}% match",{n:q.match})}</b>${issues?" "+esc(issues):""}`;};
function sheetHtml(s,i){
  const made=isMade(s), pic=made?current(s).thumb:s.image, q=verdict(s), m=saidOf(s), own=ownPicture(s), before=F.scenes[i-1], words=says(s), n=i+1;
  const waits=!own&&!made&&before&&before.state!=="ok"&&saidOf(before)?.what!=="fine";
  const mark=made?`<span class="told made">${icon("motion")}${tr("Animated")}</span>`:m?`<span class="told ${m.what}">${icon({fine:"check",redo:"redo",change:"pen"}[m.what])}${m.what==="fine"?tr("Fine"):m.what==="redo"?tr("Gets a new picture"):tr("Gets changed")}</span>`:"";
  const say=(v,pic,name,key)=>`<button type="button" data-act="sheetsay" data-v="${v}" data-id="${s.id}" data-k="${v}${s.id}" aria-pressed="${m?.what===v}"${noMouse?"":` title="${name} (${key})"`}>${icon(pic)}${name}</button>`;
  const form=changing===s.id?`<form id="sheetform" data-id="${s.id}"><label for="sheetwords">${tr("What should be different in this picture?")}</label><textarea id="sheetwords" maxlength="1000" required placeholder="${tr("Make it night. The rest stays as it is.")}">${esc(m?.text||"")}</textarea><div class="btnrow"><button type="button" data-act="sheetnot">${tr("Cancel")}</button><button class="primary">${tr("Remember it")}</button></div></form>`:"";
  return `<div class="look">${pic?`<img src="${url(pic)}" alt="${esc(s.visual||tr("Picture of scene {n}",{n}))}" loading="lazy" decoding="async">`:`<p class="nothing">${icon(own?"picture":"join")}${own?tr("No picture yet"):tr("Goes on from scene {n}, so its first picture is the last one of that scene",{n:i})}</p>`}<span class="no"><span class="sr">${tr("Scene")} </span>${n}</span>${mark}<span class="secs">${tr("{n} s",{n:Math.round(made?lasts(current(s)):+s.seconds)})}</span></div>
    <div class="about"><p class="line">${s.line?.fresh&&words?listen(s.line.wav,tr("Listen to scene {n}",{n})):""}<span>${words?quote(s):`<span class="dust">${tr("Nobody speaks here")}</span>`}</span></p>
    <p class="dust small sees">${esc(s.visual)||tr("This scene has no description yet.")}</p>
    ${q?`<p class="small verdict${isWeak(s)?" weak":""}">${icon(isWeak(s)?"ask":"check")}<span>${verdictWords(q)}${!made&&q.first?` <span class="dust">${tr("Drawn again: the first one had {n}%.",{n:q.first.match})}</span>`:""}</span></p>`:""}
    ${m?.what==="change"&&changing!==s.id?`<p class="small wish">“${esc(m.text)}”</p>`:""}${waits?`<p class="dust small">${tr("Waits until scene {n} is fine.",{n:i})}</p>`:""}
    ${form||`<div class="says4">${made||!pic&&own?"":say("fine","check",tr("Fine"),"Space")}${made||!pic||!own?"":(s.own?"":say("redo","redo",tr("New picture"),"R"))+(can("references")?say("change","pen",tr("Change"),"C"):"")}<button type="button" class="quiet" data-act="sheetopen" data-id="${s.id}" data-k="open${s.id}" aria-label="${tr("Open scene {n}",{n})}">${tr("Open")}</button></div>`}</div>`;
}
function headHtml(){
  const all=F.scenes.length, open=F.scenes.filter(isOpen).length, weak=F.scenes.filter(isWeak).length, tab=(v,name,n)=>`<button type="button" data-act="sheetshow" data-v="${v}" data-k="show${v}" aria-pressed="${sheetShow===v}">${name} ${n}</button>`;
  return `${all>6?`<div class="seg" role="group" aria-label="${tr("Which scenes")}">${tab("all",tr("All"),all)}${tab("open",tr("To decide"),open)}${tab("weak",tr("Weak"),weak)}</div>`:""}${noMouse?"":`<p class="huntkeys dust small"><span><kbd>← →</kbd> ${tr("next scene")}</span><span><kbd>${tr("Space")}</kbd> ${tr("fine")}</span><span><kbd>R</kbd> ${tr("new picture")}</span>${can("references")?`<span><kbd>C</kbd> ${tr("change")}</span>`:""}<span><kbd>P</kbd> ${tr("listen")}</span></p>`}`;
}
function barHtml(){
  const all=F.scenes.length, made=F.scenes.filter(isMade).length, left=all-made, run=busy(); if(!SH) return `<p class="dust small">${tr("Looking at the scenes…")}</p>`;
  const fine=F.scenes.filter(s=>!isMade(s)&&saidOf(s)?.what==="fine").length, free=F.scenes.filter(s=>isOpen(s)&&(s.image||!ownPicture(s))).length, {make,ready,animate,making}=SH, much=make.new+make.lines, go=ready.length;
  const button=(act,name,sec,main,guessed)=>`<button type="button" data-act="${act}" data-k="${act}"${main?' class="primary"':""}>${name}${sec?`<span class="small">${about(sec)}${unmeasured(guessed)}</span>`:""}</button>`;
  const state=!left?tr("Every scene is animated."):tr("{n} of {all} fine",{n:fine,all:left})+(made?", "+tr("{n} animated already",{n:made}):"");
  const making2=much?tr("Draw pictures and record lines"):make.again?counted(make.again,tr("Make 1 picture again"),tr("Make {n} pictures again",{n:make.again})):make.look?tr("Check the pictures"):"";
  const wait=toTell?0:fine-go, note=run?tr("You can go on choosing while Slate Studio works."):go&&F.settings.qc_check&&F.settings.autofix?tr("A clip that the checker finds weak is made once more. That time comes on top."):wait>0&&!go?tr("What is fine goes on from a scene that is not fine yet."):"";
  return `<p><b>${state}</b>${note?`<span class="dust small">${note}</span>`:""}</p><div class="btnrow">${free>1?button("sheetall",fine?tr("The rest is fine"):tr("All are fine")):""}${run?"":(making2?button("sheetmake",making2,making,!!much||!go):"")
    +(go?button("sheetgo",go===left?tr("Animate all and finish the film"):counted(go,tr("Animate 1 scene"),tr("Animate {n} scenes",{n:go})),animate,!much,SH.guessed):!left&&F.status!=="done"?button("film",tr("Finish the film"),F.estimate,true,F.guessed):"")}</div>`;
}
function paintSheet(){ // like the storyboard: a card is written again only when something in it changed
  const box=$("#sheetgrid"); if(!box) return; loadSheet(); put($("#sheethead"),headHtml()); put($("#sheetbar"),barHtml());
  const show=inSheet(), old=new Map([...box.children].map(c=>[c.dataset.id,c])); let before=null; if(!show.some(s=>s.id===sheetAt)) sheetAt=show[0]?.id||null;
  for(const [id,c] of old) if(!show.some(s=>s.id===id)) c.remove();
  for(const s of show){
    const i=F.scenes.indexOf(s); let c=old.get(s.id); if(!c){c=document.createElement("div"); c.dataset.id=s.id; c.setAttribute("role","listitem");}
    put(c,sheetHtml(s,i)); c.setAttribute("aria-label",`${tr("Scene")} ${i+1}`); c.tabIndex=s.id===sheetAt?0:-1; c.className=(saidOf(s)?.what||"")+(busy()&&F.job?.scene===s.id?" busy":"");
    const at=before?before.nextElementSibling:box.firstElementChild; if(at!==c) box.insertBefore(c,at); before=c;
  }
  box.classList.toggle("single",show.length===1); box.dataset.none=show.length?"":tr("No scene is like this.");
}

// ---------------- saying it ----------------
function tellSheet(ids,what,text=""){ // the page shows it at once, the server hears it in its turn
  const f=F; if(!SH||!ids.length) return; ids.forEach(id=>{if(what) SH.said[id]={what,text}; else delete SH.said[id];}); toTell++; toldSo++;
  telling=telling.then(async()=>{let v=null; try{if(pending||saving) await settle(); v=await api(`/film/${f.fid}/sheet`,{scenes:ids,what,text});}catch(e){oops(e);}
    toTell--; if(F!==f&&F?.fid!==f.fid||toTell) return; if(v) SH=v; else shFor=""; if(checkOn&&page==="film") paintSheet();});
  paintSheet();
}
function sayOf(id,what){ // said twice, it is taken back; else the next scene has its turn
  const s=F.scenes.find(s=>s.id===id); if(!s||!SH||isMade(s)) return; const own=ownPicture(s); if(what==="fine"&&own&&!s.image||what!=="fine"&&(!own||!s.image)||what==="redo"&&s.own) return;
  if(what==="change"){if(!can("references")) return; changing=id; sheetAt=id; paintSheet(); return $("#sheetwords")?.focus();}
  const back=saidOf(s)?.what===what, list=inSheet(), after=list[list.indexOf(s)+1]?.id; tellSheet([id],back?"":what); if(!back&&after) sheetAt=after; paintSheet(); focusCard(back?id:after||sheetAt);
}
function sheetChange(form){const id=form.dataset.id, text=form.querySelector("textarea").value.trim(); if(!text) return; changing=null; tellSheet([id],"change",text); focusCard(id);}
async function sheetRun(what){await telling; if(F&&page==="film") render(what);}

// ---------------- keys ----------------
function sheetKey(e){ // true: nothing else may do something with this key
  if(!checkOn) return false; const k=e.key, low=k.toLowerCase(), el=e.target, done=()=>{e.preventDefault(); return true;};
  if(k==="Escape"&&changing){const id=changing; changing=null; paintSheet(); focusCard(id); return done();}
  if(el.matches?.("input,textarea,select")) return true; if(e.ctrlKey||e.metaKey) return !["z","y"].includes(low); if(e.altKey) return true;
  const all=[...document.querySelectorAll("#sheetgrid>div")], here=el.closest?.("#sheetgrid>div")?.dataset.id||sheetAt, i=all.findIndex(c=>c.dataset.id===here), free=el===document.body||el===app||el.matches?.("#sheetgrid>div"); if(i<0) return true;
  const top=all[i].offsetTop, row=all.filter(c=>c.offsetTop===top).length, to={ArrowRight:i+1,ArrowLeft:i-1,ArrowDown:i+row,ArrowUp:i-row,Home:0,End:all.length-1}[k];
  if(to!==undefined){if(all[to]){sheetAt=all[to].dataset.id; all.forEach(c=>{c.tabIndex=c.dataset.id===sheetAt?0:-1;}); focusCard(sheetAt);} return done();}
  if(e.repeat) return true;
  if(k===" "&&free){sayOf(here,"fine"); return done();} if(low==="r"){sayOf(here,"redo"); return done();} if(low==="c"){sayOf(here,"change"); return done();}
  if(low==="p"){const wav=F.scenes.find(s=>s.id===here)?.line; if(wav?.fresh) hear(wav.wav); return done();}
  return true;  // Enter and Space on a button are the browser's
}
const sheetActs={
  checkfirst:()=>{const lacks=F.scenes.some(s=>s.state==="new"&&!s.image&&ownPicture(s)); openSheet(); if(lacks) sheetRun("sheet");},
  sheet:()=>openSheet(), sheetsay:b=>sayOf(b.dataset.id,b.dataset.v), sheetnot:()=>{const id=changing; changing=null; paintSheet(); focusCard(id);}, sheetshow:b=>{sheetShow=b.dataset.v; paintSheet();},
  sheetall:()=>tellSheet(F.scenes.filter(s=>isOpen(s)&&(s.image||!ownPicture(s))).map(s=>s.id),"fine"), sheetmake:()=>sheetRun("sheet"), sheetgo:()=>sheetRun("approved"),
  sheetopen:b=>{checkOn=false; board=true; pick(b.dataset.id);},
};

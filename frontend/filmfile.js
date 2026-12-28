"use strict";
// ================= a whole film: a copy beside it, or one .slate file to keep or to take to another computer =================
const isFilm=f=>/\.slate$/i.test(f.name);
const lasting=msg=>{toast(msg); clearTimeout(toastTimer);};  // stays until something else is said
async function copyDialog(){
  try{await settle();}catch(e){return oops(e);}  // the file is made from what is saved
  const d=$("#dialog"), off=busy(), name=(F.title.replace(/[^\p{L}\p{N} -]+/gu,"").trim()||"Film")+".slate"; d.className="export"; d.onclose=()=>{d.innerHTML="";};
  d.innerHTML=`<div class="shead"><h2>Copy or save</h2><form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div>
    ${off?`<p class="note warn">This works when the film is not rendering.</p>`:""}
    <h3>Make a copy</h3><p class="dust">A second film with the same scenes, takes, voices and music. Change its format or its story: this one stays as it is.</p>
    ${tongueChips(tr("In other languages"),[F.settings.lang])}
    <p class="dust small">${tr("Choose one or several, and each becomes a film of its own: the writer translates what is said and what is written on the picture. You can read it before anything is spoken. Choose none for a copy in {lang}.",{lang:esc(tongue(F.settings.lang))})}</p>
    <button type="button" data-act="copyfilm"${off?" disabled":""}>${icon("copy")}<span>Make a copy</span></button>
    <h3>Save as a file</h3><p class="dust">One file with everything in this film, as a backup or for another computer. To open it, drop it on any page or choose “Start from a file”.</p>${stayFonts()}
    ${off?`<button type="button" disabled>${icon("download")}Save the file</button>`:`<a class="btn" href="/film/${F.fid}/file" download="${esc(name)}">${icon("download")}Save the file</a>`}`;
  const chosen=d.querySelector(".tongues"); chosen.disabled=off; chosen.oninput=()=>{const n=tonguesIn(d).length; d.querySelector("[data-act=copyfilm] span").textContent=n>1?tr("Make {n} copies",{n}):"Make a copy";};
  d.showModal();
}
// ---- the film in other languages, and those whose original was changed since: at the top of the panel ----
let KIN=null;                        // {fid, rev, said, also, behind}: GET /film/<id>/also, for the film as it was then
const filmWords=f=>JSON.stringify(f.scenes.map(s=>[s.narration,...(s.replies||[]).map(r=>r.narration)]));
async function loadKin(){
  const {fid,rev}=F, now={fid,rev,said:filmWords(F),also:[],behind:[]}; KIN=KIN?.fid===fid?{...KIN,rev,said:now.said}:now;
  try{const got=await api(`/film/${fid}/also`); if(KIN.fid===fid) Object.assign(KIN,got);}catch{return;}  // it is only a hint
  if(page==="film"&&F.fid===fid) paintKin();
}
function paintKin(){
  if(KIN?.fid!==F.fid||KIN.also.length&&KIN.rev!==F.rev&&KIN.said!==filmWords(F)&&!busy()) loadKin();  // the rev is new when the words are saved
  const {also,behind}=KIN, late=busy()||sel?[]:behind;  // not above the words that somebody types in a scene
  put($("#kin"),(also.length&&!sel?`<p class="small">${tr("Also in {langs}",{langs:tongueList(also.map(x=>`<a href="#/film/${x.fid}" title="${esc(x.title)}">${esc(tongue(x.lang))}</a>`))})}</p>`:"")
    +(late.length?`<div class="note">${tr("The original was corrected since it was translated into {langs}. What you corrected there by hand stays.",{langs:tongueList(late.map(x=>esc(tongue(x.lang))))})}<br><button type="button" data-act="kinfollow" data-k="kinfollow">${icon("redo")}${tr("Translate these lines again")}</button></div>`:""));
}
async function openFilm(file){
  lasting(`Opening “${file.name}”…`); const fd=new FormData(); fd.set("file",file);
  try{const v=await api("/film/open",fd); toast(`“${v.title}” is open.`); go("#/film/"+v.fid);}catch(e){oops(e);}
}
// a font whose maker does not let it go along: only its name is in the file
function stayFonts(){
  const stay=[F.settings.lettering,F.settings.textfont,F.settings.captions&&F.settings.captions_font].map(id=>faceOf(id)).filter(x=>x&&!x.may);
  return stay.length?`<p class="note small">${tr("The font “{name}” does not go along: its maker does not allow it. On another computer add it there.",{name:esc(stay[0].name)})}</p>`:"";
}
let copied="";  // the last copy, for the button in the message
const fileActs={
  opencopy:()=>go("#/film/"+copied),
  copydialog:copyDialog,
  clearfilm:async()=>{ // the takes that the film does not show; they go for good, or nothing would be freed
    $("#toast").hidden=true; let x; const f=F;
    try{await settle(); x=await api(`/film/${f.fid}/unused`);}catch(e){return oops(e);} if(page!=="film"||F.fid!==f.fid) return;
    if(!x.size) return toast("There is nothing to delete here: the film needs all of its files.");
    const takes=x.takes?`${x.takes===1?"One take":`${x.takes} takes`} that the film does not show, and larger copies of clips that it does not need`:"Larger copies of clips that the film does not need";
    if(!await ask("Free up space?",`${takes} will be deleted for good${x.own?`, with ${x.own===1?"a video":`${x.own} videos`} you uploaded`:""}. That frees ${gb(x.size)}. The film stays as it is, but what you changed until now cannot be undone after this, and scenes you took out cannot come back.`,`Delete, ${gb(x.size)}`)) return;
    lasting("Deleting…");
    try{letGoOf(f.fid); const v=await api(`/film/${f.fid}/unused`,undefined,"DELETE"); toast(`${gb(v.freed)} freed.${v.freed<x.size?" Some files are open in another program and are still there.":""}`);}catch(e){oops(e);}
    if(page==="film"&&F.fid===f.fid) route();},
  copyfilm:async b=>{
    const d=$("#dialog"), langs=tonguesIn(d), {fid}=F; b.disabled=true; lasting(langs.length?"Translating the film. You can go on meanwhile…":"Copying the film…");
    if(!langs.length) try{const v=await api(`/film/${fid}/copy`,{}); copied=v.fid; if(d.open) await closed(); toast("This is the copy."); return go("#/film/"+v.fid);}catch(e){b.disabled=false; return oops(e);}
    const jobs=[], good=[], bad=[]; for(const lang of langs) jobs.push([lang,await api(`/film/${fid}/copy`,{lang}).catch(e=>e)]);  // one after the other, so they wait in this order
    await Promise.all(jobs.map(async([lang,j])=>{try{if(j instanceof Error) throw j; good.push({lang,...await jobDone(j)});}catch(e){bad.push(`${tongue(lang)}: ${e.message}`);}}));  // one that fails does not stop the others
    if(page==="film"&&F.fid===fid) loadKin(); if(!good.length){b.disabled=false; return toast(bad.join(" "));}
    copied=good[0].fid; const one=good.length===1&&tongue(good[0].lang), said=[one?`The ${one} copy is ready. Read its lines, then update the film.`:tr("The copies in {langs} are ready. Read their lines, then update each film.",{langs:tongueList(good.map(x=>tongue(x.lang)))}),
      good.some(x=>x.recordings)?"Your own recordings are still in the old language.":"",...bad].filter(Boolean).join(" ");
    if(b.isConnected&&d.open) await closed(); else if(one) return toast(said,"opencopy","Open");  // the dialog was closed meanwhile: whoever works on something else stays there
    if(langs.length>1) return toast(said,"opencopy",one?"Open":"Open the first"); toast(said); go("#/film/"+copied);},
  kinfollow:async b=>{ // each in its own film; this one last, because the page then watches it
    b.disabled=true; const {fid}=F, late=KIN.behind; let bad=null, sent=0;
    try{await settle();}catch(e){b.disabled=false; return oops(e);}
    for(const x of late) if(x.fid!==fid) try{await api(`/film/${x.fid}/follow`,{}); sent++;}catch(e){bad=e;}
    if(KIN.fid===fid) KIN.behind=KIN.behind.filter(x=>bad&&x.fid!==fid);
    if(late.some(x=>x.fid===fid)) try{const v=await filmOrder("Starting…",id=>api(`/film/${id}/follow`,{})); if(v){F=v; stopping=false; goal="follow"; paint(); paintFields(); poll();}}catch(e){bad=e;}
    if(page==="film"&&F.fid===fid) paintKin(); if(bad) oops(bad); else if(sent) toast(tr("The lines are being translated again. Read them there, then make the new version."));},
};

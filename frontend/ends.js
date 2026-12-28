"use strict";
// How an episode begins and ends (ends.py): the dialog "Start and end" of a film in a series, and what the series keeps for it on its page. All of it goes into the film as ordinary scenes.
let EPI=null;   // the open dialog: {fid, got: as the server says it, want: what is chosen, open: the folds that are, busy: what the writer does}
let endsTimer=0; // words of a kept scene wait to be saved
const endsPlace={opening:0,credits:0};  // a scene of this film is being chosen for it
const endsName=k=>({recap:tr("Previously"),opening:tr("Opening"),credits:tr("End credits"),next:tr("Next time")})[k];
const endsOf=k=>EPI.got[k==="recap"?"before":"after"], endsAt=(k,x)=>{const e=endsOf(k).find(e=>e.fid===x.film), n=e?e.scenes.findIndex(s=>s.id===x.scene):-1; return n<0?null:{e,n,s:e.scenes[n]};};
const endsRank=(k,x)=>{const at=endsAt(k,x); return at?at.e.n*1000+at.n:0;};

async function endsOpen(){
  if($("#dialog").open) await closed(); const {fid}=F; let got;
  try{await settle(); got=await api(`/film/${fid}/ends`);}catch(e){return oops(e);} if(page!=="film"||F.fid!==fid) return;
  const here=(k,all)=>got.here[k].filter(x=>x.came.length&&all.some(e=>e.fid===x.came[0]&&e.scenes.some(s=>s.id===x.came[1]))).map(x=>({film:x.came[0],scene:x.came[1],line:x.line})), any=Object.values(got.here).some(x=>x.length);
  // nothing is in it yet: the scenes that were marked are chosen, the last ones first when they are many
  const marked=got.before.flatMap(e=>e.scenes.filter(s=>s.recall).map(s=>({film:e.fid,scene:s.id,line:""}))).slice(-got.most);
  EPI={fid,got,busy:"",open:new Set([got.before.at(-1)?.fid,got.after[0]?.fid]),want:{recap:any?here("recap",got.before):marked,next:here("next",got.after),line:got.here.next.find(x=>!x.came.length)?.line||"",
    opening:any?!!got.here.opening.length:!!got.opening.length,credits:any?!!got.here.credits.length:!!got.credits.length,renew:[]}};
  endsPlace.opening=endsPlace.credits=0; const d=$("#dialog"); d._html=null; d.className="ends"; d.onclose=()=>{d.innerHTML=""; d.oninput=null; EPI=null;};
  d.oninput=e=>{const t=e.target.dataset, w=EPI.want; if(t.line) w[t.line][+t.n].line=e.target.value; else if("said" in t) w.line=e.target.value; else if(t.has){w[t.has]=e.target.checked; endsPaint();} else if(t.renew) w.renew=e.target.checked?[...w.renew,t.renew]:w.renew.filter(k=>k!==t.renew);};
  d.innerHTML=`<div class="shead"><h2>${tr("Start and end of episode {n}",{n:got.n})}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div><p class="dust">${tr("All of it becomes scenes of this film. You can move, cut and change them like any other.")}</p><div id="endsin"></div>`;
  endsPaint(); d.showModal();
}
const endsTile=(act,s,n,on,more="")=>`<button type="button" class="glance" data-act="${act}" data-id="${s.id}" data-k="${act}${more}${s.id}" data-of="${more}" aria-pressed="${on}" aria-label="${esc(tr("Scene {n}: {what}",{n,what:(s.words||s.visual).slice(0,120)}))}"><img src="${url(s.thumb)}" alt="" loading="lazy"><span>${s.recall?icon("star"):""}${n}</span></button>`;
function endsChoice(k){ // the scenes of other episodes: those chosen, each with its line, and all there are
  const {want}=EPI, some=want[k], all=endsOf(k), has=e=>some.filter(x=>x.film===e.fid).length;
  return (some.length?`<ol class="picked">${some.map((x,i)=>{const at=endsAt(k,x), name=tr("Episode {n}, scene {m}",{n:at.e.n,m:at.n+1}); return `<li><img src="${url(at.s.thumb)}" alt=""><div><b>${name}</b><textarea rows="2" maxlength="300" data-line="${k}" data-n="${i}" data-k="line${k}${x.scene}" aria-label="${tr("What the narrator says over it")}: ${name}" placeholder="${esc(at.s.words?tr("Empty: you hear “{words}”",{words:at.s.words.slice(0,90)}):tr("What the narrator says over it"))}">${esc(x.line)}</textarea></div><button type="button" class="quiet icon" data-act="endspick" data-id="${x.scene}" data-of="${k}" title="${tr("Remove")}" aria-label="${tr("Remove")}: ${name}">${icon("x")}</button></li>`;}).join("")}</ol>
      <button type="button" data-act="endslines" data-v="${k}" data-k="endslines${k}"${EPI.busy?" disabled":""}>${icon("spark")}${EPI.busy===k?tr("The writer is writing…"):tr("Let the writer propose the lines")}</button>`:"")
    +all.map(e=>`<details data-fold="${e.fid}"${EPI.open.has(e.fid)?" open":""}><summary>${tr("Episode {n}",{n:e.n})}${e.title?`, ${esc(e.title)}`:""}${has(e)?` <span class="dust small">${tr("{n} chosen",{n:has(e)})}</span>`:""}</summary>${e.scenes.length?`<div class="glances" role="group" aria-label="${esc(tr("Scenes of episode {n}",{n:e.n}))}">${e.scenes.map((s,i)=>endsTile("endspick",s,i+1,some.some(x=>x.film===e.fid&&x.scene===s.id),k)).join("")}</div>`:`<p class="dust small">${tr("No scene of it is rendered yet.")}</p>`}</details>`).join("");
}
function endsKept(k){ // what the series keeps
  const {got,want}=EPI, n=got[k].length, own=got.own, more=got.changed.includes(k), choose=endsPlace[k];
  return (n?check(`data-has="${k}" data-k="has${k}"`,want[k],k==="opening"?tr("Begin with the opening of the series"):tr("End with the credits of the series"),n===1?tr("One scene"):tr("{n} scenes",{n})):`<p class="dust small">${k==="opening"?tr("The series has no opening yet. Choose scenes of this film for it, or make one on the page of the series."):tr("The series has no end credits yet. Choose scenes of this film for them, or write them on the page of the series.")}</p>`)
    +(n&&more&&want[k]?check(`data-renew="${k}"`,want.renew.includes(k),tr("Take it from the series again"),tr("The series has changed it since. What you changed about it in this film is lost then.")):"")
    +(own.length?`<button type="button" class="quiet" data-act="endsown" data-v="${k}" data-k="endsown${k}" aria-expanded="${!!choose}">${icon("scenes")}${n?tr("Choose other scenes of this film"):tr("Choose scenes of this film")}</button>`:"")
    +(choose?`<div class="glances" role="group" aria-label="${tr("Scenes of this film")}">${own.map((s,i)=>endsTile("endsownpick",s,F.scenes.findIndex(x=>x.id===s.id)+1,choose.has(s.id),k)).join("")}</div><button type="button" data-act="endskeep" data-v="${k}" data-k="endskeep${k}"${choose.size?"":" disabled"}>${k==="opening"?tr("Keep as the opening of the series"):tr("Keep as the end credits of the series")}</button>`:"");
}
function endsPaint(){
  const {got,want}=EPI, part=(k,html)=>`<section aria-labelledby="ends${k}"><h3 id="ends${k}">${endsName(k)}</h3>${html}</section>`, d=$("#dialog"), at=d.scrollTop;
  put($("#endsin"),part("recap",got.before.length?`<p class="dust small">${tr("Short looks back at earlier episodes. A star is a scene you marked for this.")}</p>`+endsChoice("recap"):`<p class="dust small">${tr("This is the first episode, so nothing was before.")}</p>`)+part("opening",endsKept("opening"))+part("credits",endsKept("credits"))
    +part("next",(got.after.length?`<p class="dust small">${tr("Scenes of the episode after this one.")}</p>`+endsChoice("next"):"")
      +(want.next.length?"":`<div class="field"><label for="endssaid">${got.after.length?tr("Or only words on black. What does the narrator say?"):tr("The next episode is not made yet, so these are words on black. What does the narrator say?")}</label><textarea id="endssaid" rows="2" maxlength="300" data-said data-k="endssaid" placeholder="${tr("Will the shadow come back?")}">${esc(want.line)}</textarea></div><button type="button" data-act="endslines" data-v="line" data-k="endslinesline"${EPI.busy?" disabled":""}>${icon("spark")}${EPI.busy==="line"?tr("The writer is writing…"):tr("Let the writer propose it")}</button>`))
    +`<div class="end"><button type="button" class="primary" data-act="endsput" data-k="endsput">${tr("Put it in the film")}</button></div>`); d.scrollTop=at;
}
document.addEventListener("toggle",e=>{if(EPI&&e.target.matches?.(".ends details")) EPI.open[e.target.open?"add":"delete"](e.target.dataset.fold);},true);
const endsActs={
  ends:()=>endsOpen(),
  endspick:b=>{const {id,of}=b.dataset, some=EPI.want[of], n=some.findIndex(x=>x.scene===id);
    if(n>=0) some.splice(n,1); else{if(some.length>=EPI.got.most) return toast(tr("Choose at most {n} scenes.",{n:EPI.got.most})); const x={film:endsOf(of).find(e=>e.scenes.some(s=>s.id===id)).fid,scene:id,line:""}, to=some.findIndex(y=>endsRank(of,y)>endsRank(of,x)); some.splice(to<0?some.length:to,0,x);}
    endsPaint(); if(document.activeElement===document.body) $(`#endsin [data-k="endspick${of}${id}"]`)?.focus();},
  endslines:async b=>{const E=EPI, k=b.dataset.v, w=E.want; E.busy=k; const sent=(w[k]&&k!=="line"?w[k]:[]).map(x=>x.scene); endsPaint(); let got;
    try{got=await jobDone(await api(`/film/${E.fid}/ends/lines`,{want:k==="line"?{ask:true}:{[k]:w[k]}}));}catch(e){oops(e);} E.busy=""; if(EPI!==E) return;
    if(got&&k==="line") w.line=got.line; else if(got) w[k]=w[k].map(x=>{const n=sent.indexOf(x.scene); return n<0?x:{...x,line:got[k][n]};}); endsPaint();},
  endsown:b=>{const k=b.dataset.v; endsPlace[k]=endsPlace[k]?0:new Set(); endsPaint();},
  endsownpick:b=>{const {id,of}=b.dataset, some=endsPlace[of]; some.has(id)?some.delete(id):some.add(id); endsPaint();},
  endskeep:async b=>{const E=EPI, k=b.dataset.v, scenes=[...endsPlace[k]]; b.disabled=true; lasting(tr("Keeping it with the series…"));
    try{const s=await api("/series/ends/keep",{name:E.got.series,part:k,film:E.fid,scenes}); toast(k==="opening"?tr("Every new episode begins with it from now on."):tr("Every new episode ends with it from now on.")); if(EPI!==E) return; E.got[k]=s[k]; endsPlace[k]=0;
      if(!E.got.here[k].length) E.want[k]=false; else if(!E.got.changed.includes(k)) E.got.changed.push(k);}  // the scenes are in this film already
    catch(e){oops(e);} if(EPI===E) endsPaint();},
  endsput:async b=>{const {fid,want}=EPI; b.disabled=true; b.setAttribute("aria-busy","true"); lasting(tr("Putting the scenes together…"));
    try{await settle(); const v=await api(`/film/${fid}/ends`,{want}); if($("#dialog").open&&EPI?.fid===fid) await closed(); if(F?.fid!==fid) return; took(v,""); toast(tr("The start and the end are in the film. Render it to see them."),"undo",tr("Undo"));}
    catch(e){oops(e); b.disabled=false; b.removeAttribute("aria-busy");}},
  recall:()=>{change(()=>{const s=scene(); s.recall=!s.recall;}); toast(scene().recall?tr("Marked. A later episode offers this scene for “Previously”."):tr("Not marked any more."));},
  // ---- on the page of the series ----
  endsblack:b=>{const k=b.dataset.v; endsSay(k,[...SER[k],k==="opening"?{text:"{series}",text_at:"middle",text_size:"large",sec:3}:{text:"{series}\n\n{cast}",text_at:"roll",text_size:"medium",sec:12}]);},
  endsfile:b=>{const k=b.dataset.v, f=document.createElement("input"); Object.assign(f,{type:"file",accept:"video/*",onchange:async()=>{
    const fd=new FormData(); fd.set("name",SER.name); fd.set("part",k); fd.set("file",f.files[0]); lasting(tr("Reading your video…")); try{await endsSaved(); SER=await api("/series/ends/file",fd); toast(tr("It is kept with the series."));}catch(e){oops(e);} if(page==="work") paintAll();}}); f.click();},
  endsout:async b=>{const {v:k,id}=b.dataset; await endsSaved(); endsBack={k,all:SER[k]}; await endsSay(k,SER[k].filter(e=>e.id!==id)); toast(tr("Removed. The episodes that have it keep it."),"endsback",tr("Undo"));},
  endsback:()=>{$("#toast").hidden=true; if(SER&&endsBack) endsSay(endsBack.k,endsBack.all);},
  endsup:async b=>{const {v:k,id}=b.dataset; await endsSaved(); const l=[...SER[k]], n=l.findIndex(e=>e.id===id); l.splice(n-1,0,...l.splice(n,1)); endsSay(k,l);},
};
let endsBack=null;

// what the page of a series shows of it
function endsPart(){
  const row=(k,e,i)=>{const name=`${endsName(k)}, ${i+1}`; return `<li>${e.clip?`<video src="/series/ends/${e.clip}#t=${(e.trim[0]+.1).toFixed(1)}" muted playsinline preload="metadata" controls aria-label="${esc(name)}"></video>`:`<span class="black" aria-hidden="true">${icon("text")}</span>`}
      <div class="does"><textarea rows="3" maxlength="${e.text_at==="roll"?2000:300}" data-ends="${k}" data-id="${e.id}" data-f2="text" data-k="ew${e.id}" aria-label="${esc(tr("Words on the picture"))}: ${esc(name)}" placeholder="${tr("Words on the picture")}">${esc(e.text)}</textarea>
      <div class="how"><select data-ends="${k}" data-id="${e.id}" data-f2="text_at" data-k="ea${e.id}" aria-label="${tr("Where the words are")}: ${esc(name)}">${[["top",tr("Top")],["middle",tr("Middle")],["bottom",tr("Bottom")],["roll",tr("Rolls up")]].map(([v,n])=>opt(v,n,e.text_at)).join("")}</select><select data-ends="${k}" data-id="${e.id}" data-f2="text_size" data-k="es${e.id}" aria-label="${tr("Size of the words")}: ${esc(name)}">${[["small",tr("Small")],["medium",tr("Medium")],["large",tr("Large")]].map(([v,n])=>opt(v,n,e.text_size)).join("")}</select>
      ${e.clip?`<span class="dust small">${secs(e.sec-e.trim[0]-e.trim[1])}</span>`:`<label class="small"><input type="number" min="1" max="60" step="1" value="${e.sec}" data-ends="${k}" data-id="${e.id}" data-f2="sec" data-k="et${e.id}" aria-label="${tr("Seconds")}: ${esc(name)}"> ${tr("Seconds")}</label>`}</div></div>
      <div class="tools">${i?`<button type="button" class="quiet icon" data-act="endsup" data-v="${k}" data-id="${e.id}" data-k="eu${e.id}" title="${tr("Move up")}" aria-label="${tr("Move up")}: ${esc(name)}">${icon("up")}</button>`:""}<button type="button" class="quiet icon" data-act="endsout" data-v="${k}" data-id="${e.id}" title="${tr("Remove")}" aria-label="${tr("Remove")}: ${esc(name)}">${icon("x")}</button></div></li>`;};
  const part=(k,about)=>`<section><h3>${endsName(k)}</h3><p class="dust small">${about}</p>${SER[k].length?`<ul class="kepts">${SER[k].map((e,i)=>row(k,e,i)).join("")}</ul>`:""}<div class="btnrow"><button type="button" data-act="endsblack" data-v="${k}" data-k="endsblack${k}">${icon("plus")}${tr("Words on black")}</button><button type="button" data-act="endsfile" data-v="${k}" data-k="endsfile${k}">${icon("upload")}${tr("Your video")}</button></div></section>`;
  return `<div class="serial starts">${part("opening",tr("Every new episode begins with it. In a film, “Start and end” in its three dots keeps scenes of that film here."))}${part("credits",tr("Every new episode ends with them."))}</div><p class="dust small">${tr("{series}, {episode}, {title} and {cast} in the words become the name of the series, the number and the name of the episode, and who is in it.")}</p>`;
}
async function endsSay(k,scenes){const name=SER.name; try{const s=await api("/series/ends",{name,part:k,scenes}); if(SER?.name===name) SER=s;}catch(e){oops(e);} if(page==="work") paintAll();}
let endsTyped=null;  // {name, k, all}: not saved yet
async function endsSaved(){clearTimeout(endsTimer); const t=endsTyped; endsTyped=null; if(!t) return; try{const s=await api("/series/ends",{name:t.name,part:t.k,scenes:t.all}); if(SER?.name===t.name&&!endsTyped) SER={...SER,[t.k]:s[t.k]};}catch(e){oops(e);}}
document.addEventListener("input",e=>{const {ends:k,id,f2}=e.target.dataset; if(!k||e.target.tagName==="SELECT") return; if(endsTyped&&endsTyped.k!==k) endsSaved();
  const v=f2==="sec"?+e.target.value:e.target.value; if(f2==="sec"&&!v) return; SER={...SER,[k]:SER[k].map(x=>x.id===id?{...x,[f2]:v}:x)}; endsTyped={name:SER.name,k,all:SER[k]}; clearTimeout(endsTimer); endsTimer=setTimeout(endsSaved,700);});
document.addEventListener("change",async e=>{const {ends:k,id,f2}=e.target.dataset; if(!k) return; if(e.target.tagName!=="SELECT") return endsSaved();
  const v=e.target.value, x=SER[k].find(x=>x.id===id); if(f2==="text_at"&&v!=="roll"&&x.text.length>300){e.target.value=x.text_at; return toast(tr("Only words that roll up can be longer than 300 letters."));}
  await endsSaved(); endsSay(k,SER[k].map(x=>x.id===id?{...x,[f2]:v}:x));});

// a scene that is one of these says so in its panel
const endsNote=s=>s.part?`<p class="note small">${tr("This scene belongs to “{part}”.",{part:endsName(s.part)})} <button type="button" data-act="ends" data-k="endsnote" aria-haspopup="dialog">${tr("Start and end…")}</button></p>`:"";

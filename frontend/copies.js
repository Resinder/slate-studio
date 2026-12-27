"use strict";
// The part of the Setup page about copies of the films on another disk or a shared folder: where, when the last one was made, and bringing films back from there.
let copiesAt=null, copiesTimer=0, copied_=[];  // the answer of /setup/copies; what the folder holds, for the dialog
const copyWhen=at=>new Date(at*1000).toLocaleString(SPEAKS.lang,{dateStyle:"medium",timeStyle:"short"});

async function loadCopies(){
  clearTimeout(copiesTimer); let v; try{v=await api("/setup/copies");}catch{return;} if(page!=="setup") return;  // loadSetup asks again
  copiesAt=v; paintCopies(); if(v.folder) copiesTimer=setTimeout(loadCopies,v.doing.of||!v.at?2000:15000);
}
function paintCopies(){
  const v=copiesAt, el=$("#copies"), d=v.doing, at=`<b class="path">${esc(v.folder)}</b>`, warn=t=>`<p class="note warn">${t}</p>`, last=v.at?tr("Last copied on {when}.",{when:copyWhen(v.at)}):"";
  if(!el.firstChild) el.innerHTML=`<div id="copiesnow"></div><details><summary>${tr("Copies of your films")}</summary><div id="copiesinfo"></div><div id="copiesform"></div></details>`;
  put($("#copiesnow"),!v.folder?"":(v.away?warn(`${tr("The folder with the copies of your films is not there: {folder}. Connect the disk, or switch on the computer that shares it.",{folder:at})} ${last}`)
      :v.why?warn(`${tr("Your films were not copied.")} ${esc(v.why)} ${last}`):v.old&&!d.of?warn(`${tr("Your films have not been copied for a long time.")} ${last}`):"")
    +(v.same?warn(tr("The copies are on the same disk as your films. If that disk breaks, both are gone: choose a folder on another one.")):""));
  const to=x=>x.path+(S.windows?"Slate copies":x.path.endsWith("/")?"slate-copies":"/slate-copies");
  put($("#copiesinfo"),`<p class="dust small" style="max-width:70ch;margin-bottom:14px">${tr("Films with their takes, pictures and everything else you made are copied to another disk or a shared folder, by themselves, while nothing is being made. Only what is new or has changed is copied. What you delete here stays there. Your library is not in it: use Backup for that.")}</p>
    ${v.folder?`<p style="margin-bottom:14px;overflow-wrap:anywhere">${tr("The copies are in {folder}.",{folder:at})} ${d.of?tr("Copying now: {done} of {all}.",{done:gb(d.done),all:gb(d.of)}):last||(v.away||v.why?"":tr("The first copy begins as soon as nothing is being made."))}${v.newer?" "+tr("Changed later on another computer, and left there as they are: {n}.",{n:v.newer}):""}</p>
      ${d.of?`<div class="load"><progress max="1" value="${d.done/d.of}" aria-label="${tr("Copying your films")}"></progress></div>`:""}
      <div class="btnrow" style="margin-bottom:18px"><button type="button" data-act="copiesall" data-k="copiesall"${v.away?" disabled":""}>${icon("upload")}${tr("Bring films back")}</button><button type="button" class="quiet" data-act="copiesoff" data-k="copiesoff">${tr("Stop copying")}</button></div>`:""}`);
  if($("#copiesto input")?.value||document.activeElement?.closest("#copiesto")) return;  // somebody types there
  put($("#copiesform"),`<form id="copiesto">${field(v.folder?tr("Another folder"):tr("Copy them to"),`<input type="text" name="folder" required maxlength="240" spellcheck="false" autocomplete="off" placeholder="${esc(S.windows?"\\\\nas\\films":"/media/you/slate-copies")}">`)}
    <div class="drives" role="group" aria-label="${tr("Choose a disk")}">${S.disks.map(x=>`<button type="button" data-act="copiesdisk" data-v="${esc(to(x))}">${esc(x.path)} ${gb(x.free)} ${tr("free")}</button>`).join("")}</div>
    <button>${tr("Use this folder")}</button> <span class="dust small">${tr("On a new computer, choose the folder that already holds your copies.")}</span></form>`);
}
async function copiesTo(folder){
  try{copiesAt=await api("/setup/copies",{folder}); document.activeElement.blur(); $("#copiesto")?.reset(); paintCopies(); loadCopies(); toast(folder?tr("Your films are copied there from now on."):tr("Nothing is copied any more. The copies stay where they are."));}catch(e){oops(e);}
}
function paintCopied(){
  const lost=copied_.filter(x=>!x.here&&!x.deleted), line=x=>[binKind(x),gb(x.size),copyWhen(x.at)].filter(Boolean).join(", ");
  put($("#dialog"),`<div class="shead"><h2>${tr("Bring films back")}</h2><form method="dialog"><button class="icon quiet" data-k="close" aria-label="${tr("Close")}">${icon("x")}</button></form></div>
    <p class="dust">${copied_.length?tr("This only brings what is missing here. What is on this computer stays as it is."):tr("There are no copies in this folder yet.")}</p>
    ${lost.length?`<div class="btnrow" style="margin-top:14px"><button type="button" class="primary" data-act="copiesback" data-k="copiesback">${icon("upload")}${tr("Bring back all that is missing ({n})",{n:lost.length})}</button><span class="dust small">${gb(lost.reduce((n,x)=>n+x.size,0))}</span></div>`:""}
    ${siftBox("copied",copied_.length,"the copies","li")}<ul>${copied_.map(x=>`<li><div><b>${binName(x)}</b><span class="dust small">${line(x)}${x.deleted?". "+tr("You deleted it here."):""}</span></div>${x.here?`<span class="dust small">${tr("On this computer")}</span>`
      :`<button type="button" data-act="copiesback" data-id="${x.id}" data-k="c${x.id}" aria-label="${tr("Bring back {title}",{title:binName(x)})}">${tr("Bring back")}</button>`}</li>`).join("")}</ul>`); sift("copied");
}
Object.assign(acts,together(acts,{
  copiesdisk:b=>{const i=$("#copiesto [name=folder]"); i.value=b.dataset.v; i.focus();},
  copiesoff:async()=>{if(await ask(tr("Stop copying your films?"),tr("New films are then only on this computer. The copies that are there stay."),tr("Stop copying"))) copiesTo("");},
  copiesall:async b=>{b.disabled=true; lasting(tr("Looking at the copies…"));
    try{copied_=(await api("/setup/copies/all")).items; $("#toast").hidden=true;}catch(e){oops(e); return loadCopies();}finally{b.disabled=false;}
    const d=$("#dialog"); d.className="trash"; d.onclose=()=>{d.className="";}; d.innerHTML=""; d._html=null; sifts.copied=""; paintCopied(); d.showModal();},
  copiesback:async b=>{const ids=b.dataset.id?[b.dataset.id]:copied_.filter(x=>!x.here&&!x.deleted).map(x=>x.id); $("#dialog").querySelectorAll("[data-act=copiesback]").forEach(x=>{x.disabled=true;}); lasting(tr("Bringing back…"));
    try{const r=await jobDone(await api("/setup/copies/back",{ids}),j=>{if(j.status==="running"&&j.share!==undefined) lasting(`${tr("Bringing back…")} ${j.step}`);});
      toast((r.back===1?tr("It is back, under Your work."):tr("Back again, under Your work: {n}.",{n:r.back}))+(r.failed.length?" "+tr("Could not be brought back: {titles}.",{titles:r.failed.map(t=>t||tr("Without a name")).join(", ")}):""));}catch(e){oops(e);}
    await refetch().catch(oops); try{copied_=(await api("/setup/copies/all")).items;}catch{} if($("#dialog").open&&$("#copies")){$("#dialog")._html=null; paintCopied(); ($("#dialog [data-act=copiesback]")||$("#dialog button")).focus();}},
  seecopies:()=>toSpot("#/setup","#copies")(),
}));

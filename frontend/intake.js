"use strict";
// Many files at once into the library: dropped on its page, chosen, or a whole folder. Each picture or video becomes an entry; a sound with the same name is its voice, any other sound a voice of its own.
// The list is looked through first. What could not be added stays in it, with the reason.
let I2=null; // {rows: [{name, kind, photo, recording, show, wrong}], agreed, at: the row on its way, or -1}
const stemOf=f=>(f.webkitRelativePath||f.from||f.name).replace(/\.[^./]+$/,""), calledBy=f=>cap(stemOf(f).split("/").at(-1).replace(/[_\s]+/g," ").trim()).slice(0,60)||tr("Untitled");
const ofSomebody=r=>r.kind==="person"||r.kind==="voice";

function rowsOf(files){
  const seen=files.filter(f=>["image","video"].includes(kindOf(f))), sounds=new Map(files.filter(isSound).map(f=>[stemOf(f),f]));
  const rows=seen.map(photo=>{const recording=sounds.get(stemOf(photo)); if(recording) sounds.delete(stemOf(photo)); return {name:calledBy(photo),kind:"person",photo,recording,show:URL.createObjectURL(photo)};});
  return [...rows,...[...sounds.values()].map(recording=>({name:calledBy(recording),kind:"voice",recording}))];
}
function intake(files){
  const rows=rowsOf(files), d=$("#dialog"), mine={rows,agreed:false,at:-1}; if(d.open) return; if(!rows.length) return toast(tr("Slate Studio works with pictures, videos and sound."));
  I2=mine; d.className="intake"; d.onclose=()=>{rows.forEach(r=>r.show&&URL.revokeObjectURL(r.show)); if(I2===mine) I2=null; d.oninput=null; d.innerHTML="";};
  d.oninput=e=>{const {n,of}=e.target.dataset; if(of==="agreed") mine.agreed=e.target.checked; else if(of) mine.rows[n][of]=e.target.value; if(of==="kind") paintIntake();};
  paintIntake(); d.showModal();
}
const kindsFor=r=>Object.entries({person:tr("Person"),place:tr("Place"),object:tr("Thing")}).map(([k,name])=>opt(k,name,r.kind)).join("");
function paintIntake(){
  const {rows,agreed,at}=I2, off=at>=0?" disabled":"", pics=rows.filter(r=>r.photo), all=new Set(pics.map(r=>r.kind)), n=rows.length;
  put($("#dialog"),`<div class="shead"><h2>${n===1?tr("Add 1 to the library"):tr("Add {n} to the library",{n})}</h2><form method="dialog"><button${touchy} class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div><form id="intake">
    ${pics.length>1?`<div class="seg" role="group" aria-label="${tr("What they are")}">${Object.entries({person:tr("All are people"),place:tr("All are places"),object:tr("All are things")}).map(([k,name])=>`<button type="button" data-act="intakeall" data-v="${k}" data-k="all${k}" aria-pressed="${all.size===1&&all.has(k)}"${off}>${name}</button>`).join("")}</div>`:""}
    <ul>${rows.map((r,i)=>`<li${i===at?' aria-busy="true"':""}><span class="pic">${!r.photo?icon("voice"):isVideo(r.photo)?`<video src="${r.show}" muted playsinline preload="metadata"></video>`:`<img src="${r.show}" alt="" loading="lazy">`}</span>
      <div><input type="text" required maxlength="60" data-of="name" data-n="${i}" data-k="n${i}" value="${esc(r.name)}" aria-label="${tr("Name")}"${off}><small class="dust">${esc((r.photo||r.recording).name)}${r.photo&&r.recording?" + "+esc(r.recording.name):r.photo&&isVideo(r.photo)?", "+(r.kind==="person"?tr("face and voice are taken from it"):tr("a picture is taken from it")):""}</small>${r.wrong?`<small class="bad" role="alert">${esc(r.wrong)}</small>`:""}</div>
      ${r.photo?`<select data-of="kind" data-n="${i}" data-k="k${i}" aria-label="${tr("What it is")}"${off}>${kindsFor(r)}</select>`:`<span class="dust">${tr("Voice")}</span>`}
      <button type="button" class="icon quiet" data-act="intakeout" data-n="${i}" data-k="x${i}" title="${tr("Leave out")}" aria-label="${tr("Leave out")} ${esc(r.name)}"${off}>${icon("x")}</button></li>`).join("")}</ul>
    ${rows.some(ofSomebody)?`<label class="check"><input type="checkbox" required data-of="agreed"${agreed?" checked":""}${off}><span>${tr("They are me, or they agreed to it")}<small>${tr("Copying a face or a voice without permission can be against the law.")}</small></span></label>`:""}
    <div class="end"><button class="primary"${off}>${at<0?tr("Add to the library"):tr("Adding, {n} left…",{n:n-at})}</button></div></form>`);
}
async function takeIn(){
  const mine=I2; let n=0, left=0; if(!mine||mine.at>=0) return;
  mine.rows.forEach(r=>{r.wrong="";});
  while(I2===mine&&left<mine.rows.length){  // closing the dialog stops it; what is in stays
    mine.at=left; paintIntake(); const r=mine.rows[left], f=new FormData(); f.append("name",r.name); f.append("kind",r.kind); if(r.photo) f.append("photo",r.photo,r.photo.name); if(r.recording&&ofSomebody(r)) f.append("recording",r.recording,r.recording.name);
    try{await api("/library",f); n++; mine.rows.splice(left,1); if(r.show) URL.revokeObjectURL(r.show);}catch(e){r.wrong=e.message; left++;}
  }
  mine.at=-1; if(n) try{await loadKept();}catch(e){oops(e);}
  if(page==="library") paintKept(); if(n) toast(n===1?tr("1 is in your library now."):tr("{n} are in your library now.",{n}));
  if(I2===mine){if(mine.rows.length) paintIntake(); else $("#dialog").close();}
}

// ---- a folder that is dropped comes as one thing without content ----
const isFolder=item=>!!item.webkitGetAsEntry?.()?.isDirectory;
async function unfolded(items){
  const out=[], walk=async entry=>{
    if(entry.isFile) return out.push(await new Promise((ok,no)=>entry.file(f=>{f.from=entry.fullPath; ok(f);},no)));
    const reader=entry.createReader(); for(let some;(some=await new Promise((ok,no)=>reader.readEntries(ok,no))).length;) for(const x of some) await walk(x);  // it gives a hundred at a time
  };
  for(const entry of [...items].map(i=>i.webkitGetAsEntry()).filter(Boolean)) await walk(entry);
  return out;
}
const manyPart=()=>`<div class="tools many"><span class="dust small">${tr("Several at once:")}</span><button type="button" class="quiet" data-act="intakefiles">${icon("upload")}${tr("Files")}</button>${noMouse?"":`<button type="button" class="quiet" data-act="intakefolder">${icon("work")}${tr("A folder")}</button>`}</div>`;
function askFiles(more){const f=document.createElement("input"); Object.assign(f,{type:"file",multiple:true,...more,onchange:async()=>{const files=[...f.files]; if($("#dialog").open) await closed(); arrive(files);}}); f.click();}
const intakeActs={
  intakefiles:()=>askFiles({accept:ACCEPT.clips+",.slatebackup"}), intakefolder:()=>askFiles({webkitdirectory:true}),
  intakeall:b=>{I2.rows.forEach(r=>{if(r.photo) r.kind=b.dataset.v;}); paintIntake();},
  intakeout:b=>{const [r]=I2.rows.splice(b.dataset.n,1); if(r.show) URL.revokeObjectURL(r.show); if(I2.rows.length) paintIntake(); else $("#dialog").close();},
};

"use strict";
// "Made with": which models made a result or a film, their licences, and a text that names them. A line that opens under a result, and one in the Export dialog.
const MADEJOBS=()=>({writer:tr("Writer"),pictures:tr("Pictures"),video:tr("Video"),voice:tr("Voices"),music:tr("Music"),effects:tr("Sound effects"),object:tr("3D model")});
const WARNED={no:["x","low",()=>tr("Its licence does not allow ads or other paid work.")],limit:["bell","mid",()=>tr("Its licence sets a condition for paid work. Read it first.")],unknown:["ask","dust",()=>tr("Its licence is not known here. Read it before you use this for paid work.")]};
const madeOf={};                         // {address: its list}, null: not recorded
const inRuns=list=>{const out=[]; for(const n of [...list].sort((a,b)=>a-b)){const l=out.at(-1); if(l&&l[1]===n-1) l[1]=n; else out.push([n,n]);} return out.length>8?"":out.map(([a,b])=>a===b?a:b===a+1?`${a}, ${b}`:`${a}–${b}`).join(", ");};  // 1, 2, 3, 7: 1–3, 7. Nothing when that gets too long to read
const nameLink=(name,to)=>to?`<a href="${esc(to)}" target="_blank" rel="noopener noreferrer">${esc(name)}</a>`:esc(name);
function madeEntry(e){
  const where=e.scenes?.length?`<small>${e.scenes.length===1?tr("Scene {list}",{list:e.scenes[0]}):inRuns(e.scenes)?tr("Scenes {list}",{list:inRuns(e.scenes)}):tr("In {n} scenes",{n:e.scenes.length})}</small>`:"";
  if(e.own||e.lost) return `<li><b>${e.own?tr("Your own"):tr("Not recorded")}</b>${e.lost?`<small>${tr("Made before Slate Studio kept this.")}</small>`:""}${where}</li>`;
  const [pic,look,why]=WARNED[e.warn]||[], under=[e.by&&esc(e.by),e.licence&&esc(e.licence),e.seed!=null&&tr("Seed {n}",{n:e.seed})].filter(Boolean).join(" · ");
  return `<li><b>${nameLink(e.name,e.url)}</b>${under?`<small>${under}</small>`:""}${e.addons.map(a=>`<small>${tr("Add-on: {name}",{name:nameLink(a.name,a.url)})}${a.licence?` · ${esc(a.licence)}`:""}</small>`).join("")}${where}${why?`<span class="warned ${look}">${icon(pic)}${why()}</span>`:""}</li>`;
}
function creditText(items){ // what stands under a video that is put online: names and makers, and the words a licence asks for
  const ai=items.filter(e=>e.name), jobs=MADEJOBS(); if(!ai.length) return "";
  return [tr("Made with AI in Slate Studio."),...Object.keys(jobs).map(j=>[jobs[j],[...new Set(ai.filter(e=>e.job===j).flatMap(e=>[e,...e.addons]).map(e=>e.name+(e.by?` (${e.by})`:"")))]]).filter(([,l])=>l.length).map(([j,l])=>`${j}: ${l.join(", ")}`),...new Set(ai.map(e=>e.credit).filter(Boolean))].join("\n");
}
function madeList(items){
  if(!items) return `<p class="dust">${tr("Not recorded: this was made before Slate Studio kept it.")}</p>`;
  if(!items.length) return `<p class="dust">${tr("No AI model worked on this.")}</p>`;
  const jobs=MADEJOBS(), text=creditText(items);
  return `<dl class="madewith">${Object.keys(jobs).map(j=>[jobs[j],items.filter(e=>e.job===j)]).filter(([,l])=>l.length).map(([n,l])=>`<div><dt>${n}</dt><dd><ul>${l.map(madeEntry).join("")}</ul></dd></div>`).join("")}</dl>
    ${text?`<button type="button" data-act="copytext" data-v="${esc(text)}">${icon("copy")}${tr("Copy a credit text")}</button>`:""}`;
}
async function madeLoad(box){ // the server knows it; it is asked when the line is opened
  const from=box.dataset.made; try{madeOf[from]=(await api(from)).items; box.innerHTML=madeList(madeOf[from]);}catch(e){box.innerHTML=`<p class="dust">${esc(e.message)}</p>`;}
}
const madeBox=from=>`<div class="madebox" data-made="${from}">${from in madeOf?madeList(madeOf[from]):""}</div>`;
const madeLine=x=>`<details class="madeline"><summary>${tr("Made with")}</summary>${madeBox(`/item/${x.id}/made`)}</details>`;
const madePart=()=>fold("made",tr("Made with"),tr("Models, licences, credit text"),madeBox(`/film/${F.fid}/made`));
document.addEventListener("toggle",e=>{const box=e.target.open&&e.target.querySelector?.("[data-made]"); if(box) madeLoad(box);},true);

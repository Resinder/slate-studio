"use strict";
// The report on the first page after long work: what was made, what was made again and why, and what needs a look (backend/night.py). It stays until it is closed.
let nightly=null, nightPick=null;    // the report; {fid,id}: the scene that is chosen when its film has opened
async function loadNight(){try{nightly=await api("/night");}catch{return;} paintNight();}
const nightTime=s=>s<3600?tr("{n} min",{n:Math.max(1,Math.round(s/60))}):tr("{n} h",{n:(s/3600).toFixed(1)});
function nightWhy(x){
  return x.kind==="jump"?tr("there is a jump where it starts"):x.kind==="weak"?`${tr("{n}% match",{n:x.match})}. ${esc(/^none\b/i.test(x.why)?"":x.why)}`:x.kind==="other"?tr("{name} looks different than in the other scenes",{name:esc(x.why)}):tr("{name} may look like somebody else",{name:esc(x.why)});
}
function nightFilm(f){
  const made=[f.scenes&&counted(f.scenes,tr("1 scene animated"),tr("{n} scenes animated",{n:f.scenes})),f.pictures&&counted(f.pictures,tr("1 picture drawn"),tr("{n} pictures drawn",{n:f.pictures}))].filter(Boolean).join(", ");
  const how=f.end==="failed"?`<span class="bad">${tr("Stopped with an error.")}</span> ${esc(f.error||"")}`:f.end==="stopped"?tr("It was stopped."):f.status==="done"?tr("The film is ready."):f.status==="running"?tr("It goes on now."):tr("Not finished yet.");
  const more=n=>n>0?`<li class="dust">${tr("and {n} more",{n})}</li>`:"";
  return `<li><a class="pic" href="#/film/${f.fid}" tabindex="-1" aria-hidden="true">${f.thumb?`<img src="${url(f.thumb)}" alt="" loading="lazy">`:icon("scenes")}</a><div><h3><a href="#/film/${f.fid}" data-k="night${f.fid}">${esc(f.title)}</a></h3><p class="small">${how}${made?` <span class="dust">${made}, ${nightTime(f.sec)}</span>`:""}</p>
    ${f.looks?`<div class="tosee"><b>${icon("ask")}${counted(f.looks,tr("1 scene needs a look"),tr("{n} scenes need a look",{n:f.looks}))}</b><ul>${f.look.map(x=>`<li><button type="button" class="quiet" data-act="nightgo" data-f="${f.fid}" data-id="${x.id}">${tr("Scene")} ${x.n}</button><span>${nightWhy(x)}</span></li>`).join("")}${more(f.looks-f.look.length)}</ul></div>`:""}
    ${f.agains?`<details><summary>${icon("redo")}${counted(f.agains,tr("1 was made again"),tr("{n} were made again",{n:f.agains}))}</summary><ul>${f.again.map(x=>`<li><b>${tr("Scene")} ${x.n}</b>, ${x.what==="clip"?tr("clip"):tr("picture")}: ${x.match}%${x.now==null?"":` → ${x.now}%`}. ${esc(/^none\b/i.test(x.why)?"":x.why)}</li>`).join("")}${more(f.agains-f.again.length)}</ul></details>`:""}</div></li>`;
}
function paintNight(){
  const list=nightly?.films||[], n=list.length, some=x=>`<ul class="nights">${x.map(nightFilm).join("")}</ul>`;
  put($("#night"),n?`<section aria-labelledby="nightname"><div class="shelf"><h2 id="nightname">${tr("While you were away")}</h2><span class="dust small">${counted(n,tr("{time} of work on 1 film",{time:nightTime(nightly.sec)}),tr("{time} of work on {n} films",{n,time:nightTime(nightly.sec)}))}</span><button type="button" data-act="nightread" data-k="nightread">${icon("check")}${tr("I have read it")}</button></div>${some(list.slice(0,3))}${n>3?`<details class="nightmore"><summary>${counted(n-3,tr("1 more film"),tr("{n} more films",{n:n-3}))}</summary>${some(list.slice(3))}</details>`:""}</section>`:"");
}
const nightActs={
  nightgo:b=>{nightPick={fid:b.dataset.f,id:b.dataset.id}; go("#/film/"+b.dataset.f);},
  nightread:async()=>{const {upto}=nightly; try{await api("/night/read",{upto}); nightly=null; paintNight(); intoPage();}catch(e){oops(e);}},
};

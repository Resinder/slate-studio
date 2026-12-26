"use strict";
// The report on the first page after long work: what was made, what was made again and why, and what needs a look (backend/night.py). It stays until it is closed. And the list of films for the night.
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

// ---- the films that are made one after another while nobody uses the computer (backend/tonight.py) ----
const TOLD=5;                            // rows that stand there at first
let tonight=null, tonightTimer=0, tonightShow=false;  // show: the page goes to the list as soon as it stands there
async function loadTonight(){
  clearTimeout(tonightTimer); if(page!=="home") return;
  try{const was=tonight; tonight=await api("/tonight"); if(was?.films.some(x=>!tonight.films.some(y=>y.fid===x.fid))) loadNight();}catch{}  // one is ready: the report has it
  if(page!=="home") return; paintTonight(); if(tonightShow){tonightShow=false; $("#tonight").scrollIntoView({block:"center"});} if(tonight?.on) tonightTimer=setTimeout(loadTonight,4000);
}
async function sayTonight(change){try{tonight=await api("/tonight",change); await loadTonight();}catch(e){oops(e);}}
const tonightAt=v=>{if(!v) return 0; const d=new Date(); d.setHours(...v.split(":"),0,0); if(d<=new Date()) d.setDate(d.getDate()+1); return d/1000;};  // the next time that the clock says so
const clockAt=(at,how)=>new Date(at*1000).toLocaleString(SPEAKS.lang==="en"?"en-GB":SPEAKS.lang,{hour:"2-digit",minute:"2-digit",...how});
function tonightNow(t){
  const now=t.films.find(x=>x.state==="making"), at=new Date(t.from*1000);
  return now?`<span class="live">${tr("Rendering")}</span> ${esc(now.title)}. ${esc(now.step)}`:!t.on?"":t.waits==="time"?tr("Begins at {time} at the earliest.",{time:clockAt(t.from,at.toDateString()===new Date().toDateString()?{}:{weekday:"long"})}):t.waits==="used"?tr("Waits until nobody has used this computer for 10 minutes."):t.waits==="work"?tr("Waits until the other work is done."):tr("Begins in a moment.");
}
function tonightRow(x,i){
  const name=esc(x.title.slice(0,60)), move=(by,pic,label,stuck)=>`<button type="button" class="quiet icon" data-act="tonightmove" data-id="${x.fid}" data-by="${by}" data-k="tn${pic}${x.fid}" title="${label}" aria-label="${label}: ${name}"${stuck?' aria-disabled="true"':""}>${icon(pic)}</button>`;
  return `<li><span class="dust">${i+1}</span><div class="pic">${x.thumb?`<img src="${url(x.thumb)}" alt="" loading="lazy">`:icon("scenes")}</div><div class="what"><a href="#/film/${x.fid}" data-k="tn${x.fid}">${esc(x.title)}</a><small class="dust">${x.state==="failed"?`<span class="bad">${tr("Stopped with an error.")}</span> ${esc(x.why)}`:x.state==="making"?`<span class="live">${tr("Rendering")}</span>`:tr("about {time}",{time:nightTime(x.sec)})}</small></div>
    <div class="does">${x.state==="failed"?`<button type="button" data-act="tonightagain" data-id="${x.fid}" data-k="tnagain${x.fid}">${tr("Try again")}</button>`:""}${move(-1,"up",tr("Earlier"),!i)}${move(1,"down",tr("Later"),i===tonight.films.length-1)}<button type="button" class="quiet icon" data-act="tonightoff" data-id="${x.fid}" data-k="tnx${x.fid}" title="${tr("Take off the list")}" aria-label="${tr("Take off the list")}: ${name}">${icon("x")}</button></div></li>`;
}
function paintTonight(){
  const t=tonight, box=$("#tonight"), films=t?.films||[], n=films.length; if(!box) return; if(!n) return put(box,"");
  put(box,`<section aria-labelledby="tonightname"><div class="shelf"><h2 id="tonightname">${tr("To render tonight")}</h2><span class="dust small" id="tonightsum"></span></div><div class="tonight"><div id="tonighthow"></div><p id="tonightnow" class="small"></p><div id="tonightlist"></div></div></section>`);
  const left=films.filter(x=>x.state!=="failed").length, open=$("#tonightlist details")?.open;
  put($("#tonightsum"),left?counted(left,tr("1 film, about {time}",{time:nightTime(t.sec)}),tr("{n} films, about {time}",{n:left,time:nightTime(t.sec)})):"");
  put($("#tonighthow"),`<div class="when"><label>${tr("Not before")} <input type="time" id="tonightfrom" data-k="tonightfrom" value="${t.from?clockAt(t.from,{hourCycle:"h23"}):""}"></label>${check(`id="tonightback" data-k="tonightback"`,t.back,tr("Stop when I come back"),t.knows?tr("It begins when nobody has used this computer for 10 minutes, and goes on when you leave again."):tr("This computer does not tell whether somebody uses it: it stops when you render something else, and goes on after that."))}
    ${t.on?`<button type="button" data-act="tonightstop" data-k="tonightgo">${icon("pause")}${tr("Stop")}</button>`:`<button type="button" class="primary" data-act="tonightgo" data-k="tonightgo"${left?"":" disabled"}>${icon("moon")}${tr("Start")}</button>`}</div>`);
  put($("#tonightnow"),tonightNow(t));
  const rows=(some,from)=>`<ol>${some.map((x,i)=>tonightRow(x,i+from)).join("")}</ol>`;
  put($("#tonightlist"),rows(films.slice(0,TOLD),0)+(n>TOLD?`<details class="nightmore"${open?" open":""}><summary>${counted(n-TOLD,tr("1 more film"),tr("{n} more films",{n:n-TOLD}))}</summary>${rows(films.slice(TOLD),TOLD)}</details>`:""));
}
document.addEventListener("change",e=>{if(e.target.id==="tonightback") sayTonight({back:e.target.checked}); else if(e.target.id==="tonightfrom"&&tonight.on) sayTonight({from:tonightAt(e.target.value)});});
async function addTonight(ids){try{tonight=await api("/tonight",{add:ids}); toast(tr("It is on the list for tonight. Start it on the first page."),"tonightsee",tr("Show")); if(page==="home") loadTonight();}catch(e){oops(e);}}
const nightActs={
  tonightone:b=>addTonight([b.dataset.id]),
  tonightall:async()=>{const ids=[...handful].filter(id=>listed.find(x=>x.id===id)?.open); await addTonight(ids); worksActs.pickno();},
  tonightsee:()=>{$("#toast").hidden=true; tonightShow=true; go("#/");},
  tonightgo:()=>sayTonight({on:true,from:tonightAt($("#tonightfrom").value)}),
  tonightstop:()=>sayTonight({on:false}),
  tonightagain:b=>sayTonight({add:[b.dataset.id]}),
  tonightoff:async b=>{await sayTonight({remove:[b.dataset.id]}); intoPage();},
  tonightmove:b=>{const ids=tonight.films.map(x=>x.fid), i=ids.indexOf(b.dataset.id), to=i+ +b.dataset.by; if(to<0||to>=ids.length) return; [ids[i],ids[to]]=[ids[to],ids[i]]; sayTonight({order:ids});},
  nightgo:b=>{nightPick={fid:b.dataset.f,id:b.dataset.id}; go("#/film/"+b.dataset.f);},
  nightread:async()=>{const {upto}=nightly; try{await api("/night/read",{upto}); nightly=null; paintNight(); intoPage();}catch(e){oops(e);}},
};

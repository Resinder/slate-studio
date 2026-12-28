"use strict";
// The course of the story, over the cards of the storyboard: the tension of each scene as a line, who appears where, the moods, and which threads are open.
// The writer guesses (writer.course); what the user has said stays (tension_own, own of a thread). On the page of a series: all its episodes in a row.
let courseOn=false, courseHeld=false;   // is it on show; a point of the line or a button is being pressed, so nothing is painted under the finger: a button painted anew before it is let go gets no click
try{courseOn=localStorage.getItem("slate.course")==="1";}catch{}
const THREADS_MAX=40, threadScene=id=>F.scenes.findIndex(s=>s.id===id);
const stretches=list=>list.reduce((all,v,i)=>{const last=all.at(-1); if(last&&last.v===v) last.to=i; else all.push({v,from:i,to:i}); return all;},[]).filter(r=>r.v);  // neighbours with the same value, as one piece
const inWords=pieces=>pieces.map(r=>r.from===r.to?r.from+1:`${r.from+1}–${r.to+1}`).join(", ");
// The line through the scenes that have a tension, 100 wide for each scene. A scene without one is passed over.
const tensionLine=list=>list.map((t,i)=>t?`${i*100+50},${(10-t)*10}`:"").filter(Boolean).join(" ");
const tensionSvg=(list,more="")=>`<svg viewBox="0 0 ${list.length*100} 90" preserveAspectRatio="none" ${more||'aria-hidden="true"'}><polyline points="${tensionLine(list)}"/></svg>`;
const courseButton=()=>`<button data-act="course" data-k="course" aria-pressed="${courseOn}" title="${tr("Tension, who appears where, and open threads")}">${icon("story")}<span>${tr("Course")}</span></button>`;

function courseHtml(){
  const all=F.scenes, off=busy()?" disabled":"", at=(row,from,to)=>`grid-area:${row}/${from+2}/auto/${to+3}`; let row=3;
  const line=(name,pieces,say,cls="",text=()=>"")=>{const r=row++; return `<span class="name" style="grid-row:${r}" title="${name}"><span>${name}</span><span class="sr">: ${say}</span></span>${pieces.map(p=>`<i class="${cls}${p.open?" open":""}" aria-hidden="true" title="${name}" style="${at(r,p.from,p.to)}">${text(p)}</i>`).join("")}`;};
  const moods=stretches(all.map(s=>s.music_mood.trim())), folk=F.cast.filter(c=>c.kind!=="place").map(c=>[c,stretches(all.map(s=>s.cast.includes(c.id)))]).filter(([,r])=>r.length);
  const span=t=>{const a=Math.max(0,threadScene(t.from)), b=threadScene(t.to), open=b<0; return {from:a,to:open?all.length-1:Math.max(a,b),open};};
  const threads=F.threads.filter(t=>t.text), pick=(t,k,first)=>`<select data-thread="${t.id}" data-part="${k}" data-k="${k}${t.id}" aria-label="${k==="from"?tr("Opens in"):tr("Closes in")}: ${esc(t.text)}"${off}>${opt("",first,threadScene(t[k])<0?"":t[k])}${all.map((s,i)=>opt(s.id,`${tr("Scene")} ${i+1}`,t[k])).join("")}</select>`;
  const chart=`<div class="coursegrid" style="grid-template-columns:var(--names) repeat(${all.length},minmax(var(--one),1fr))">
      <span class="name" style="grid-row:1">${tr("Scene")}</span>${all.map((s,i)=>`<button type="button" class="quiet" data-act="clip" data-id="${s.id}" data-k="co${s.id}" aria-pressed="${s.id===sel}" aria-label="${tr("Scene")} ${i+1}" title="${esc(s.visual)}" style="${at(1,i,i)}">${i+1}</button>`).join("")}
      <span class="name" style="grid-row:2">${tr("Tension")}</span><span class="tense" style="${at(2,0,all.length-1)}">${tensionSvg(all.map(s=>s.tension))}</span>
      ${all.map((s,i)=>`<label class="point${s.tension?"":" unset"}" style="${at(2,i,i)}"><span class="sr">${tr("Tension of scene {n}",{n:i+1})}</span><output>${s.tension||"–"}</output><input type="range" min="1" max="10" value="${s.tension||5}" data-tension="${s.id}" data-k="te${s.id}" data-unit=""${s.tension?"":` aria-valuetext="${tr("not set")}"`}${off}></label>`).join("")}
      ${moods.length?line(tr("Mood"),moods,moods.map(r=>`${inWords([r])} ${esc(r.v)}`).join("; "),"mood",r=>esc(r.v)):""}
      ${folk.map(([c,r])=>line(esc(nameless(c)),r,`${tr("in scene")} ${inWords(r)}`)).join("")}
      ${threads.map(t=>{const p=span(t); return line(esc(t.text),[p],p.open?tr("open from scene {n} on",{n:p.from+1}):tr("from scene {a} to {b}",{a:p.from+1,b:p.to+1}),"thread");}).join("")}</div>`;
  return `<div class="courseroll">${chart}</div>
    <div class="threads">${F.threads.length?`<h2>${tr("Threads")}</h2><p class="dust small">${tr("What the story has begun and the viewer waits for. What stays open goes on into the next episode of a series.")}</p><ul>${F.threads.map(t=>`<li><input type="text" maxlength="200" value="${esc(t.text)}" data-thread="${t.id}" data-part="text" data-k="text${t.id}" aria-label="${tr("Thread")}" placeholder="${tr("for example: Who sent the letter?")}"${off}>${pick(t,"from",tr("Before this film"))}${pick(t,"to",tr("Still open"))}<button type="button" class="quiet icon" data-act="threadout" data-id="${t.id}" data-k="out${t.id}" aria-label="${tr("Remove the thread")}: ${esc(t.text)}" title="${tr("Remove the thread")}"${off}>${icon("x")}</button></li>`).join("")}</ul>`:""}
      <div><button type="button" data-act="courseguess" data-k="courseguess" title="${tr("The writer reads the scenes. What you have set yourself stays.")}"${off||(thinking?" disabled":"")}>${icon("spark")}${tr("Let the writer guess")}</button><button type="button" class="quiet" data-act="threadadd" data-k="threadadd"${off||(F.threads.length<THREADS_MAX?"":" disabled")}>${icon("plus")}${tr("Thread")}</button></div></div>`;
}
function paintCourse(){
  const el=$(".course"); if(!el) return; const on=courseOn&&phase===""&&F.scenes.length>0; el.hidden=!on; if(!on||courseHeld||el.contains(document.activeElement)&&document.activeElement.type==="text") return;
  const roll=el.querySelector(".courseroll")?.scrollLeft; put(el,courseHtml()); if(roll) el.querySelector(".courseroll").scrollLeft=roll;
}
document.addEventListener("input",e=>{ // before the page's own listener has the number for the screen; the line follows without being painted anew
  const el=e.target, d=el.dataset; if(!d.tension&&!d.thread||page!=="film") return;
  typedStep(d.tension?{tension:d.tension}:{thread:d.thread,part:d.part});
  if(d.tension){const s=F.scenes.find(s=>s.id===d.tension); s.tension=+el.value; s.tension_own=true; el.removeAttribute("aria-valuetext"); el.parentElement.classList.remove("unset"); $(".course polyline").setAttribute("points",tensionLine(F.scenes.map(s=>s.tension)));}
  else{const t=F.threads.find(t=>t.id===d.thread); t[d.part]=el.value; t.own=true;}
  dirty();
});
document.addEventListener("pointerdown",e=>{if(e.target.closest?.(".course :is(button,[data-tension])")) courseHeld=true;});
for(const kind of ["pointerup","pointercancel"]) document.addEventListener(kind,()=>{if(courseHeld){courseHeld=false; setTimeout(()=>page==="film"&&paintCourse());}});
for(const kind of ["change","focusout"]) document.addEventListener(kind,e=>{if(e.target.dataset?.thread) setTimeout(()=>page==="film"&&F&&paintCourse());});

async function guessCourse(){
  if(atWork()) return; const {fid}=F; let got; thinking={fid,text:tr("The writer reads the story…")}; paint();
  try{await settle(); got=await jobDone(await api(`/film/${fid}/course`,{}));}catch(e){oops(e);}
  thinking=null; if(page==="film") paint(); if(!got) return;
  if(page!=="film"||F.fid!==fid) return toast(tr("The writer is ready, but you left the film. Nothing was changed."));
  if(busy()) return toast(tr("The film is rendering now, so the writer changed nothing. Ask again when it is done."));
  change(()=>{putGuess(got);}); toast(tr("This is the writer’s guess. Move what you see otherwise."),"undo",tr("Undo"));
}
function putGuess({tension,threads}){ // the guess goes around what the user has said
  for(const s of F.scenes) if(!s.tension_own&&tension[s.id]) s.tension=tension[s.id];
  const own=F.threads.filter(t=>t.own), have=new Set(own.map(t=>t.id)); F.threads=[...own,...threads.filter(t=>!have.has(t.id))].slice(0,THREADS_MAX);
}
const courseActs={
  course:()=>{courseOn=!courseOn; try{localStorage.setItem("slate.course",courseOn?"1":"0");}catch{} paintView();}, courseguess:guessCourse,
  threadadd:()=>{const t={id:newId(),text:"",from:sel||F.scenes[0].id,to:"",own:true}; change(()=>F.threads.push(t)); $(`[data-k=text${t.id}]`).focus();},
  threadout:b=>{const i=F.threads.findIndex(t=>t.id===b.dataset.id); change(()=>F.threads.splice(i,1)); ($(`[data-k=text${F.threads[Math.min(i,F.threads.length-1)]?.id}]`)||$("[data-k=threadadd]")).focus();},
};

// ---- on the page of a series ----
function coursePart(){
  const all=SER.course.filter(e=>e.tension.some(Boolean)), no=fid=>SER.told.findIndex(x=>x.fid===fid)+1; if(!all.length&&!SER.threads.length) return "";
  return `<section class="sofar"><h3>${tr("The course of the series")}</h3><p class="dust small">${tr("The tension of every episode, and what the viewer still waits for. You set both over the storyboard of an episode.")}</p>
    ${all.length?`<div class="arcs">${all.map(e=>`<a href="#/film/${e.fid}" style="flex-grow:${e.tension.length}">${tensionSvg(e.tension,`role="img" aria-label="${tr("Tension by scene")}: ${e.tension.map(t=>t||"–").join(", ")}"`)}<span class="small">${tr("Episode {a}",{a:no(e.fid)})}</span></a>`).join("")}</div>`:""}
    ${SER.threads.length?`<ul class="waits">${[...SER.threads].sort((a,b)=>!!a.to-!!b.to).map(t=>`<li${t.to?"":' class="open"'}><span>${esc(t.text)}</span><span class="dust small">${t.to?t.to===t.from?tr("Episode {a}",{a:no(t.from)}):tr("Episode {a} to {b}",{a:no(t.from),b:no(t.to)}):tr("Open since episode {a}",{a:no(t.from)})}</span></li>`).join("")}</ul>`:""}</section>`;
}

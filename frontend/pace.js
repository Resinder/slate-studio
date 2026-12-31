"use strict";
// Time inside a scene: slow motion, a held moment, speeding up. A few points on a line, tried out here with the browser's own playback; pace.py makes the take.
const PACE=[.1,4], STANDS=5, POINTS=12;                      // as in pace.py
let pacing=null;                                           // {id, t: the take as it was before, points: [[second, speed, seconds it stands still]], at: the one that is open, sync, now} while the window is open
const evenTake=t=>t?.pace?{...t,...t.plain}:t;             // the take before time changed in it
const speedAt=(p,u)=>{if(!p.length) return 1; const n=p.findIndex(x=>x[0]>=u); if(n<0) return p.at(-1)[1]; if(!n) return p[0][1]; const [a,v]=p[n-1], [b,w]=p[n]; return v+(w-v)*(u-a)/(b-a);};
const paceLasts=(p,sec)=>{const n=Math.ceil(sec*200), d=sec/n; let t=p.reduce((sum,x)=>sum+x[2],0); for(let i=0;i<n;i++) t+=d/speedAt(p,(i+.5)*d); return t;};
const timeButton=s=>{const t=s.state==="new"?null:current(s); return t?`<button type="button" class="wide intime" data-act="time" data-k="time" aria-haspopup="dialog">${icon("pace")}${t.pace?tr("Time changes in this scene"):tr("Slow motion, hold, speed up")}</button>`:"";};
const QUICKTIME={ // what a button puts on the line at second u
  slow:u=>[[u-.2,1,0],[u,.25,0],[u+.4,.25,0],[u+.7,1,0]], hold:(u,p)=>[[u,+speedAt(p,u).toFixed(2),1]], fast:u=>[[u,1,0],[u+.3,2,0]]};

function timeOpen(){
  const s=scene(), t=s&&current(s); if(!t||busy()) return; if(t.lead) return toast(tr("The lips follow the voice in this scene, so time runs evenly in it."));
  const plain=evenTake(t); if(rolling) roll(false); pacing={id:s.id,t:plain,points:(t.pace||[]).map(x=>[...x]),at:t.pace?0:-1,sync:t.pace?t.sync:!s.speech,now:t.pace?t.pace[0][0]:plain.sec/2,was:!!t.pace,play:0};
  const d=$("#dialog"), drawn=can("between"); d.className="time"; d._html=null;
  d.innerHTML=`<h2>${tr("Time in this scene")}</h2><form method="dialog"><video src="${url(plain.clip)}" poster="${url(plain.thumb)}" muted playsinline preload="auto" aria-label="${tr("The scene, without sound")}"></video>
    <div class="timebar"><button type="button" class="icon" data-act="timeplay" data-k="timeplay"></button><div class="timeway"><svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"></svg><input type="range" data-pace="now" min="0" max="${plain.sec}" step="0.01" aria-label="${tr("Moment in the scene")}"></div></div>
    <p class="dust small">${tr("Go to the moment, then choose what happens there.")}</p>
    <div class="chips" role="group" aria-label="${tr("At this moment")}">${[["slow",tr("Slow motion here")],["hold",tr("Hold it here")],["fast",tr("Faster from here")]].map(([v,n])=>`<button type="button" class="chip" data-act="timeadd" data-v="${v}" data-k="timeadd${v}">${n}</button>`).join("")}</div>
    <div id="timepoints"></div>${check(`data-pace="sync"`,pacing.sync,tr("The sound slows down with it"),tr("Its own sound and the effects. Off: they go on as they were. Voice and music never change."))}
    ${drawn?"":`<p class="note small">${tr("The slow part is smoothest with Wan 2.2: it draws the pictures in between. Without it each picture is shown longer.")}</p>`}
    <p id="timesum" role="status"></p><div class="end">${pacing.was?`<button value="even" class="quiet">${tr("Run evenly again")}</button>`:""}<button value="">${tr("Cancel")}</button><button class="primary" value="yes" id="timego">${tr("Make it")}</button></div></form>`;
  timePaint(); timeNow(pacing.now,true); d.returnValue="";
  d.onclose=()=>{const p=pacing; timeStop(); pacing=null; d.className=""; d.innerHTML=""; const how=d.returnValue; if(how==="even"||how==="yes") render("pace",p.id,JSON.stringify({points:how==="even"?[]:p.points,sync:p.sync}));}; d.showModal();
}
const pointName=x=>`${x[0].toFixed(1)} s, ${Math.round(x[1]*100)}%${x[2]?`, ${tr("stands still")}`:""}`;
function timePaint(){ // the points, and the fields of the one that is open
  const {points:p,t,at}=pacing, x=p[at];
  put($("#timepoints"),p.length?`<span class="lab">${tr("Points")}</span><div class="chips" role="group" aria-label="${tr("Points")}">${p.map((x,n)=>`<button type="button" class="chip" data-act="timepoint" data-n="${n}" data-k="timepoint${n}"></button>`).join("")}</div>`
    +(x?`<div class="timepoint">${slide(`data-pace="0"`,tr("When"),+x[0].toFixed(2),0,+t.sec.toFixed(2),.01," s")}${slide(`data-pace="1"`,tr("Speed"),Math.round(x[1]*100),PACE[0]*100,PACE[1]*100,5,"%")}${slide(`data-pace="2"`,tr("Stands still"),x[2],0,STANDS,.1," s")}<button type="button" class="quiet" data-act="timedrop" data-k="timedrop">${icon("trash")}${tr("Delete this point")}</button></div>`:""):"");
  timeLine();
}
function timeLine(){ // what a value changes while it is pulled: the field in the hand stays
  const {points:p,t,at}=pacing, d=$("#dialog"), y=v=>20-15*Math.log(v)/Math.log(v<1?10:4), xs=[...Array(101)].map((_,i)=>i*t.sec/100).concat(p.map(x=>x[0])).sort((a,b)=>a-b), to=(u,v)=>`${(u/t.sec*100).toFixed(2)} ${y(v).toFixed(2)}`;
  d.querySelector(".timeway svg").innerHTML=`<path class="even" d="M0 20H100"/><path d="M${xs.map(u=>to(u,speedAt(p,u))).join("L")}"/>${p.map((x,n)=>`<path class="spot${n===at?" on":""}${x[2]?" held":""}" d="M${to(x[0],x[1])}h0"/>`).join("")}`;
  d.querySelectorAll("[data-act=timepoint]").forEach((b,n)=>{b.textContent=pointName(p[n]); b.ariaPressed=n===at;}); timeSum();
}
function timeSum(){
  const {points:p,t}=pacing, some=p.some(x=>x[1]!==1||x[2]); $("#timego").disabled=!some;
  $("#timesum").textContent=some?tr("The scene then lasts {now} instead of {was}.",{now:secs(paceLasts(p,t.sec)),was:secs(t.sec)}):tr("Time runs evenly.");
}
function timeNow(u,seek){const d=$("#dialog"), r=d.querySelector("[data-pace=now]"); pacing.now=u; r.value=u; r.ariaValueText=secs(u); if(seek) d.querySelector("video").currentTime=u; if(seek||!pacing.play) timeButtonNow();}
function timeButtonNow(){const b=$("#dialog [data-act=timeplay]"), on=!!pacing.play; b.innerHTML=icon(on?"pause":"play"); b.ariaLabel=b.title=on?tr("Pause"):tr("Try it out");}
function timeStop(){if(!pacing?.play) return; cancelAnimationFrame(pacing.play); pacing.play=0; const v=$("#dialog video"); if(v){v.pause(); timeButtonNow();}}
function timePlay(){ // tried out with the clip as it is: a clock goes along the line, and the video follows it at the speed the browser can play
  if(pacing.play) return timeStop(); const v=$("#dialog video"), p=pacing, end=p.t.sec, stood=new Set(); if(p.now>=end-.05) timeNow(0,true); let last=0, u=p.now, still=0;
  const tick=now=>{if(pacing!==p||!p.play) return; p.play=requestAnimationFrame(tick); const d=last?Math.min(.25,(now-last)/1000):0; last=now;  // a computer that comes late skips nothing
    for(let left=d;left>0&&(u<end||still>0);){ const step=Math.min(.004,left); left-=step;
      if(still>0){still-=step; continue;} const to=u+step*speedAt(p.points,u), x=p.points.find(x=>x[2]&&!stood.has(x)&&x[0]>=u&&x[0]<=to); if(x){stood.add(x); u=x[0]; still=x[2];} else u=to;}
    timeNow(Math.min(u,end)); if(u>=end&&still<=0) return timeStop();
    if(still>0) v.pause(); else{v.playbackRate=Math.max(.0625,speedAt(p.points,u)); if(v.paused&&!v.ended&&u<end-.1) v.play().catch(()=>{});}
    if(!v.seeking&&Math.abs(v.currentTime-u)>.15) v.currentTime=u;};
  p.play=requestAnimationFrame(tick); timeButtonNow();
}
function timeAdd(kind){
  const p=pacing, more=QUICKTIME[kind](p.now,p.points).map(([a,v,h])=>[Math.max(0,Math.min(p.t.sec,cap3(a))),v,h]), lo=more[0][0], hi=kind==="fast"?Infinity:more.at(-1)[0], all=new Map([...p.points.filter(x=>x[0]<lo||x[0]>hi),...more].map(x=>[x[0],x]));
  if(all.size>POINTS) return toast(tr("A scene can have {n} points. Delete one first.",{n:POINTS}));
  timeStop(); p.points=[...all.values()].sort((a,b)=>a[0]-b[0]); p.at=p.points.indexOf(all.get(more[kind==="hold"?0:1][0])); timePaint();
}
document.addEventListener("input",e=>{
  const k=e.target.dataset?.pace; if(!pacing||!k) return; const p=pacing, v=+e.target.value; if(k==="sync"){p.sync=e.target.checked; return;} timeStop(); if(k==="now") return timeNow(v,true);
  const x=p.points[p.at]; e.target.previousElementSibling.textContent=v+e.target.dataset.unit; x[k]=k==="1"?v/100:v;
  if(k==="0"){p.points.sort((a,b)=>a[0]-b[0]); p.at=p.points.indexOf(x); timeNow(v,true);} timeLine();
});
const timeActs={time:timeOpen,timeplay:timePlay,timeadd:b=>timeAdd(b.dataset.v),timepoint:b=>{timeStop(); pacing.at=+b.dataset.n; timePaint(); timeNow(pacing.points[pacing.at][0],true); $(`#dialog [data-k=timepoint${pacing.at}]`)?.focus();},
  timedrop:()=>{timeStop(); pacing.points.splice(pacing.at,1); pacing.at=Math.min(pacing.at,pacing.points.length-1); timePaint(); ($("#dialog [data-act=timepoint][aria-pressed=true]")||$("#dialog [data-act=timeadd]")).focus();}};

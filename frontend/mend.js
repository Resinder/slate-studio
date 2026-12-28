"use strict";
// One moment of a finished clip, corrected by hand: mannequins lie over the people in the picture, a dot moves a joint, and only the seconds around it are made again (backend/mend.py).
// The server knows where the joints are and how a body bends; the page shows the picture of the clip and draws the mannequins over it.
let MEND=null;                       // {id, clip, moment, was: earlier corrections, for undo, people, time, moves, who, grip, hold, busy, error}
const MENDS={pelvis:()=>tr("Whole body")}, gripName=g=>MENDS[g]?.()||GRIPS[g];
const LOOSE=.5;                      // seconds before and after the moment, to begin with
const mendable=s=>s.state!=="new"&&!s.photo&&!!current(s);
const mendFps=()=>current(scene()).fps||24;

function mendDialog(){
  const s=scene(), t=current(s), d=$("#dialog"), [a,b]=ends(t), first=starts()[F.scenes.indexOf(s)], at=+Math.max(a,Math.min(t.sec-b-1/(t.fps||24),a+T-first)).toFixed(2), last=t.sec-b;
  MEND={id:s.id,clip:t.clip,talks:!!t.said,moment:{at,from:+Math.max(a,at-LOOSE).toFixed(2),to:+Math.min(last,at+LOOSE).toFixed(2),people:[]},least:a,most:last,was:[],people:null,time:[0,0],who:"",grip:"",hold:null,asked:0,error:""}; const m=MEND;
  d.className="onstage mending"; d.returnValue="";
  d.innerHTML=`<div class="shead"><h2>${tr("Correct this moment")}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div>
    <div class="set"><div class="views"><figure class="lookin" style="--shape:${F.size[0]/F.size[1]}"><video id="mendpic" src="${url(t.clip)}" muted playsinline preload="auto" aria-label="${tr("The picture at this moment")}"></video><svg id="mendmen" viewBox="0 0 ${F.size[0]} ${F.size[1]}" aria-hidden="true"></svg><div id="mendgrips" role="group" aria-label="${tr("Arms, legs and upper body")}"></div></figure><div id="mendbar"></div></div>
    <div id="mendside"></div></div>
    <form method="dialog" class="end"><button value="">${tr("Cancel")}</button><button class="primary" value="yes" id="mendgo" disabled>${tr("Make these seconds again")}</button></form>`;
  bindMend($("#mendgrips")); seekMend(); paintMend(); askMend(); d.showModal();
  return new Promise(ok=>{d.onclose=()=>{const v=d.returnValue; MEND=null; clearTimeout(m.timer); d.innerHTML=d.returnValue=""; ok(v==="yes"&&m.moment.people.length?m.moment:null);};});
}
const seekMend=()=>{const v=$("#mendpic"), f=mendFps(); if(v) v.currentTime=(Math.floor(MEND.moment.at*f+.001)+.5)/f;};
async function askMend(more={}){ // the newest answer wins
  const m=MEND, n=++m.asked; let out; try{out=await api(`/film/${F.fid}/moment`,{scene:m.id,moment:m.moment,...more});}catch(e){if(MEND===m&&n===m.asked){m.error=e.message; m.people||=[]; paintMend();} return false;}
  if(MEND!==m||n!==m.asked) return false; m.moment=out.moment; m.people=out.people; m.time=out.time; if(!more.grip) m.moves=out.moves; m.error=""; if(!m.people.some(p=>p.id===m.who)) m.who=m.people[0]?.id||""; paintMend(); return true;
}
const mendTakes=()=>tr("This takes {time}.",{time:about(MEND.time[0]+MEND.time[1]*(MEND.moment.to-MEND.moment.from))});
const mendWho=(p,i)=>{const c=F.cast.find(c=>c.id===p.who); return c?nameless(c):tr("Person {n}",{n:i+1});};
function paintMend(){
  const m=MEND, all=m.people||[], p=all.find(p=>p.id===m.who), [W,H]=F.size, fixed=m.moment.people, svg=$("#mendmen"); if(!svg) return;
  svg.innerHTML=all.map((q,i)=>`<g opacity="${q===p?.75:.4}" stroke="${FIGURES[i%FIGURES.length]}" stroke-linecap="round">${TUBES.map(([a,b,r])=>({a:q.joints[a],b:q.joints[b],r})).sort((x,y)=>y.a[2]+y.b[2]-x.a[2]-x.b[2]).map(({a,b,r})=>`<path d="M${a[0]*W} ${a[1]*H}L${b[0]*W+.01} ${b[1]*H}" stroke-width="${(2*r*q.thick*H/((a[2]+b[2])/2)).toFixed(1)}"/>`).join("")}</g>`).join("");
  put($("#mendgrips"),p?p.grips.map(g=>`<button type="button" class="grip" data-act="mendgrip" data-id="${g}" data-k="mend${g}" aria-pressed="${g===m.grip}" style="left:${p.joints[g][0]*100}%;top:${p.joints[g][1]*100}%" aria-label="${tr("{part}. The arrow keys move it.",{part:gripName(g)})}" title="${gripName(g)}"></button>`).join(""):"");
  put($("#mendbar"),!p?"":(m.grip&&p.grips.includes(m.grip)?`<b>${gripName(m.grip)}</b>`+(m.grip==="pelvis"?"":`<button type="button" data-act="mendnear" data-v=".08" data-k="mendnear">${tr("Nearer")}</button><button type="button" data-act="mendnear" data-v="-.08" data-k="mendfar">${tr("Farther")}</button>`):tr("Drag a dot to where the joint belongs. The dot at the hips moves the whole body."))
    +(m.was.length?`<button type="button" class="quiet" data-act="mendundo" data-k="mendundo">${icon("undo")}${tr("Undo")}</button>`:""));
  const time=(k,name)=>slide(`data-mend="${k}"`,name,m.moment[k],+m.least.toFixed(2),+m.most.toFixed(2),.05," s");  // one scale for all three
  const key=document.activeElement?.dataset?.mend, note=(t,bad)=>t?`<p class="note small${bad?" bad":""}">${t}</p>`:"";
  $("#mendside").innerHTML=(all.length>1?`<div class="chips" role="group" aria-label="${tr("Who")}">${all.map((q,i)=>`<button type="button" class="chip" data-act="mendwho" data-id="${q.id}" data-k="mendwho${q.id}" aria-pressed="${q===p}"><i class="dot" style="background:${FIGURES[i%FIGURES.length]}"></i>${esc(mendWho(q,i))}</button>`).join("")}</div>`:"")
    +time("at",tr("The moment"))+time("from",tr("Made again from"))+time("to",tr("Made again to"))
    +`<div role="status">${!m.people?`<p class="dust">${tr("Looking for the people…")}</p>`:m.error?note(esc(m.error),true):!all.length?note(tr("Nobody was found in this picture. Choose another moment, in which somebody is seen larger or from the head to the hips."),true):""}</div>`
    +(all.length?note(tr("The people go on moving as they do, with your correction in it. It comes in softly after “from” and is gone at “to”. All before and after stays, and so does the take you have now."))
      +(m.moves?note(tr("The camera moves in this video. In the seconds that are made again it may stand still, so look at the result.")):"")+(m.talks?note(tr("Somebody speaks here. In these seconds the lips do not follow the voice.")):"")
      +`<p class="note small" id="mendtime">${mendTakes()}</p>`:"");
  if(key) document.querySelector(`#mendside [data-mend="${key}"]`)?.focus(); $("#mendgo").disabled=!fixed.length||!!m.hold;
}
function mendTimed(k,v){ // the corrections belong to their moment: another one begins without them, and undo brings them back
  const m=MEND, o=m.moment; if(!m) return; if(k!=="at"){o[k]=k==="from"?Math.min(v,o.at):Math.max(v,o.at); const el=document.querySelector(`[data-mend="${k}"]`); el.value=o[k]; el.previousElementSibling.textContent=o[k]+" s";}
  else{if(o.people.length) m.was.push(structuredClone(o)); const by=v-o.at; Object.assign(o,{at:v,from:+Math.max(m.least,Math.min(v,o.from+by)).toFixed(2),to:+Math.min(m.most,Math.max(v,o.to+by)).toFixed(2),people:[]}); m.people=null; seekMend(); paintMend(); clearTimeout(m.timer); m.asked++; m.timer=setTimeout(()=>MEND===m&&askMend(),250); return;}
  put($("#mendtime"),mendTakes());
}
// Every pull is told from the correction as it was when it began. One request at a time; the newest point wins.
function mendHold(grip){const m=MEND; return m.hold={grip,from:structuredClone(m.moment),near:0,busy:false,more:false,done:false};}
async function mendPull(h){
  const m=MEND; h.more=true; if(h.busy) return; h.busy=true;
  while(h.more&&MEND===m&&m.hold===h){h.more=false; if(!await askMend({moment:h.from,id:m.who,grip:h.grip,x:h.x,y:h.y,near:h.near})&&m.error) break;}
  h.busy=false; if(h.done&&MEND===m) mendLet(h);
}
function mendLet(h){const m=MEND; h.done=true; if(h.busy||m.hold!==h) return; m.hold=null; if(m.moment!==h.from&&!m.error) m.was.push(h.from); paintMend();}
function bindMend(el){
  const at=e=>{const r=el.getBoundingClientRect(); return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height,r];}, dots=()=>MEND.people.find(p=>p.id===MEND.who);
  el.onpointerdown=e=>{ // dots can lie close together: the nearest one
    const m=MEND; if(e.button||m.hold||!e.target.closest(".grip")) return; e.preventDefault(); const [x,y,r]=at(e), p=dots(), far=g=>Math.hypot((p.joints[g][0]-x)*r.width,(p.joints[g][1]-y)*r.height), g=[...p.grips].sort((a,b)=>far(a)-far(b))[0];
    m.grip=g; Object.assign(mendHold(g),{dx:p.joints[g][0]-x,dy:p.joints[g][1]-y}); el.setPointerCapture(e.pointerId); paintMend(); el.querySelector(`[data-id=${g}]`)?.focus();
  };
  el.onpointermove=e=>{const h=MEND.hold; if(!h||h.dx===undefined||h.done) return; const [x,y]=at(e); h.x=x+h.dx; h.y=y+h.dy; mendPull(h);};
  el.onpointerup=el.onpointercancel=()=>{const h=MEND.hold; if(h?.dx===undefined) return; if(h.x===undefined){MEND.hold=null; paintMend();} else mendLet(h);};
  el.onkeydown=e=>{
    const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key], g=e.target.dataset.id; if(!by||!g) return; e.preventDefault(); if(MEND.hold) return;
    const [x,y]=dots().joints[g], h=Object.assign(mendHold(MEND.grip=g),{x:x+by[0]*.01,y:y+by[1]*.01}); mendPull(h); mendLet(h);
  };
}
const mendActs={
  mend:async()=>{
    const s=scene(), id=s.id; if(!can("follow")||!can("pose")&&!current(s).danced) return toast(tr("Correcting a moment needs {name}. You can download it on the Models page.",{name:can("follow")?tr("the pose reader"):"SCAIL-2"}));
    const moment=await mendDialog(); if(moment) render("mend",id,"",[],moment);},
  mendwho:b=>{MEND.who=b.dataset.id; MEND.grip=""; paintMend();},
  mendgrip:b=>{MEND.grip=b.dataset.id; paintMend();},
  mendnear:b=>{const m=MEND; if(m.hold||!m.grip) return; const h=Object.assign(mendHold(m.grip),{near:+b.dataset.v}); mendPull(h); mendLet(h);},
  mendundo:()=>{const m=MEND; if(m.hold) return; const old=m.was.pop(), there=old.at!==m.moment.at; m.moment=old; if(there){m.people=null; seekMend();} paintMend(); askMend();},
};

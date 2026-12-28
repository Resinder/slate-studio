"use strict";
// The stage: where the people of a scene stand, what pose they are in, where they look, and what they do until its end.
// Between its beginning and its end a scene can have key moments: how everybody stands at a second, or a blow (backend/moments.py).
// The server draws what the camera sees (backend/stage.py); the view from above is drawn here, in metres: x to the right, z toward the camera.
const STAGE={s:null,from:"",later:false,talks:false,end:false,who:"",list:false,find:"",view:{},error:"",touched:false,drag:null,eye:null,asked:0,timer:0,grip:"",hold:null,spots:{},at:null,film:null};  // at: the key moment that is shown; film: what is being played
const FIGURES=["#5b8fdc","#e08a50","#57b56a","#b45fb0"];  // the mannequins' colours in backend/stage.py
const LOOKING={ahead:"Straight ahead",camera:"Into the camera",left:"To their left",right:"To their right",up:"Up",down:"Down"};
const HEAD=[["Head turned to their left",73,-73],["Head tilted to their left",40,-40],["Head down",60,-65]];  // how far a neck goes: NECK in backend/stage.py
const GRIPS={head:"Head",neck:"Upper body",lelb:"Left elbow",lwri:"Left hand",relb:"Right elbow",rwri:"Right hand",lkne:"Left knee",lank:"Left foot",rkne:"Right knee",rank:"Right foot"};
const POSE_GROUPS={standing:"Standing",sitting:"Sitting",moving:"Moving",gestures:"Gestures",ground:"On the ground",things:"Things"};
const poseGroups=()=>[...new Set([...Object.keys(POSE_GROUPS),...O.poses.map(p=>p.group)])].map(g=>[g,POSE_GROUPS[g]||cap(g)]);  // a new folder of poses needs no line here
const poseOf=name=>O.poses.find(p=>p.name===name)||O.poses.find(p=>p.name==="stand");
const isThing=p=>!!poseOf(p.pose).thing;
const posePic=(name,group)=>`/static/examples/poses/${group}/${slug(name)}.webp`;
const crowd=()=>STAGE.at?STAGE.at.blow?STAGE.view.moment?.people||STAGE.s.stage:STAGE.at.people:STAGE.s[STAGE.end?"stage_end":"stage"];
const picked=()=>crowd().find(p=>p.id===STAGE.who)||crowd()[0];
const whichMoment=()=>STAGE.at?"moment":STAGE.end?"end":"start";
const seenNow=()=>STAGE.view[whichMoment()];
const momentNo=()=>STAGE.at?{moment:STAGE.s.moments.indexOf(STAGE.at)}:{};
const calledOn=(p,all)=>{const c=F.cast.find(c=>c.id===p.who); return c?nameless(c):isThing(p)?"A thing":all.length>1?`Person ${all.indexOf(p)+1}`:"Somebody";};
const wrapTurn=a=>Math.round(((a+180)%360+360)%360-180);
const toward=(p,x,z)=>wrapTurn(Math.atan2(x-p.x,z-p.z)*180/Math.PI);
const onSet=v=>+Math.max(-8,Math.min(8,v)).toFixed(2);
const goesOn=s=>s.continues&&F.scenes[0]!==s;  // its first picture is there already, so only its end can be placed
const onStage=s=>(goesOn(s)?0:s.stage.length)+s.stage_end.length>0;
function tallOf(id){ // metres, from what the cast says about them: the height itself, or the age of a child. undefined: nobody said it
  const look=F.cast.find(c=>c.id===id&&c.kind==="person")?.look||"", m=/\b([12][.,]\d{1,2}) ?m\b/i.exec(look)?.[1].replace(",","."), cm=/\b(\d{2,3}) ?cm\b/i.exec(look)?.[1]/100, near=v=>+(Math.round(v*20)/20).toFixed(2);
  const age=/\bage (\d{1,2})\b|\b(\d{1,2})[- ]years?[- ]old|(\d{1,2}) yaşında|\b(?:boy|girl|child) of (\d{1,2})\b/i.exec(look)?.slice(1).find(Boolean);
  return m?near(+m):cm>=.8&&cm<=2.3?near(cm):age<18?near(Math.min(1.7,.8+.06*age)):undefined;  // the same as ages.tall
}
const newcomer=(who,pose,all)=>({id:[..."abcdefgh"].find(i=>all.every(p=>p.id!==i)),who,pose,x:all.length?onSet(Math.max(...all.map(p=>p.x))+.9):0,z:0,turn:0,gaze:"ahead",tall:!poseOf(pose).thing&&tallOf(who)||poseOf(pose).tall});
function everyone(s){ // the people of the scene side by side; nobody in the cast: somebody
  const all=[], here=F.cast.filter(c=>c.kind==="person"&&s.cast.includes(c.id)).map(c=>c.id).slice(0,O.most_on_stage);
  for(const id of here.length?here:[""]) all.push(newcomer(id,"stand",all));
  const mid=all.at(-1).x/2; all.forEach(p=>p.x=onSet(p.x-mid)); return all;
}
function offMoments(s,gone){ // who is not on the stage at the beginning is in no key moment
  s.moments=s.moments.filter(m=>!m.blow||!gone.includes(m.blow.from)&&!gone.includes(m.blow.to)); for(const m of s.moments){m.people=m.people.filter(p=>!gone.includes(p.id)); m.people.forEach(p=>{if(gone.includes(p.gaze)) p.gaze="ahead";});}
}
function offStage(s,who){ // somebody leaves the scene
  offMoments(s,s.stage.filter(p=>p.who===who).map(p=>p.id));
  for(const k of ["stage","stage_end"]){const gone=s[k].filter(p=>p.who===who).map(p=>p.id); s[k]=s[k].filter(p=>p.who!==who); s[k].forEach(p=>{if(gone.includes(p.gaze)) p.gaze="ahead";});}
}

// ---- in the scene's panel ----
const stageCard=(s,end)=>{const all=end?s.stage_end:s.stage;
  return `<button type="button" class="choice big" data-act="stage" data-k="stage" data-end="${end?1:""}"><span class="ex"><img data-stage="${end?"end":"start"}" alt="" hidden>${icon("person")}</span><span class="txt"><small>${end?"Position and pose at the end":"Position and pose"}</small>${all.length?all.map(p=>`${esc(calledOn(p,all))}: ${esc(p.pose)}${p.limbs?", changed":""}`).join("<br>"):end?"Free":"Place everyone"}</span></button>`;};
const momentsCard=s=>`<button type="button" class="wide" data-act="stage" data-k="moments">${icon("motion")}${s.moments.length?tr("Key moments: {n}",{n:s.moments.length}):tr("Set key moments: who does what, and when")}</button>`;
const stageSeen={key:"",out:null};
async function stageThumbs(){
  const s=scene(); if(!s||!document.querySelector("#fields [data-stage]")||!onStage(s)) return;
  const ask={scene:{...words(s),continues:goesOn(s)},w:F.size[0],h:F.size[1]}, key=JSON.stringify([s.stage,s.stage_end,s.shot,s.angle,s.lens,s.motion,s.speaker,goesOn(s),F.size,s.aim]);
  if(key!==stageSeen.key){let out; try{out=await api("/stage",ask);}catch{return;} stageSeen.key=key; stageSeen.out=out;}
  if(s===scene()) document.querySelectorAll("#fields [data-stage]").forEach(i=>{const v=stageSeen.out[i.dataset.stage]; if(v){i.src=v.image; i.hidden=false;}});
}

// ---- the dialog ----
function stageDialog(end,proposed=null){ // proposed: {stage, shot, aim}, from a sketch
  const s=scene(), d=$("#dialog"), T=STAGE, later=goesOn(s);
  Object.assign(T,{s:{...words(s),continues:later,seconds:+s.seconds||5},at:null,film:null,from:s.id,later,talks:s.talks,end:later||end,list:false,find:"",view:{},error:"",touched:false,drag:null,grip:"",hold:null});
  if(proposed) Object.assign(T.s,structuredClone(proposed)); else if(!later&&!s.stage.length){T.s.stage=everyone(s); T.end=false;}
  T.who=crowd()[0]?.id||""; d.className="onstage"; d.returnValue="";
  const pick4=[["shot","Shot size",O.shots],["angle","Camera angle",O.angles],["lens","Lens",O.lenses],["motion","Camera move",O.cameras]];
  d.innerHTML=`<div class="shead"><h2>Position and pose</h2><div class="seg" role="group" aria-label="Which moment"></div><button type="button" id="stageplay" data-act="stageplay" hidden></button><form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div>
    <div class="set"><div class="views">
      <figure class="lookin" style="--shape:${F.size[0]/F.size[1]}"><img id="seen" alt="What the camera sees" hidden><canvas id="stagefilm" role="img" aria-label="${tr("The movement, played with mannequins")}" hidden></canvas><div id="grips" role="group" aria-label="Arms, legs and upper body"></div></figure><div id="gripbar"></div><div id="stagenote" role="status"></div>
      ${proposed?`<p class="note small">${tr("This is a proposal from your sketch. Move, turn and change everybody as you like; nothing is placed before you choose “Use this”.")}</p>`:""}
      <div class="lenses">${pick4.map(([k,name,list])=>field(name,`<select data-t="${k}">${k==="motion"?"":opt("","Automatic",T.s[k])}${(Array.isArray(list)?list:Object.keys(list)).map(v=>opt(v,nameOf(k,v),T.s[k])).join("")}</select>`)).join("")}</div>
      <details class="framing"${T.s.aim+""!=="0,0,1"?" open":""}><summary>${tr("Move the frame")}</summary><div id="framing"></div></details>
      <figure class="above"><svg id="above" role="group" aria-label="The stage from above"></svg><figcaption>From above. Drag people to move them, and the yellow dot to turn them.</figcaption></figure></div>
    <div id="person"></div></div>
    <form method="dialog" class="end">${onStage(s)?`<button type="button" class="quiet" data-act="stageoff">${icon("trash")}Clear the stage</button>`:""}<button class="primary" value="use">Use this</button></form>`;
  d.onclose=()=>{const use=d.returnValue==="use"||T.touched; clearTimeout(T.timer); T.asked++; T.hold=null; T.film=null; d.innerHTML=d.returnValue=""; if(use) stageUsed();};
  bindAbove($("#above")); bindGrips($("#grips")); paintStage(); seeStage(0); d.showModal(); $("#person button")?.focus({preventScroll:true});
}
function stageUsed(){
  const T=STAGE, s=page==="film"&&F.scenes.find(s=>s.id===T.from); if(!s) return;
  change(()=>{for(const k of ["stage","stage_end","moments","shot","angle","lens","motion","aim"]) s[k]=T.s[k]; for(const p of [...s.stage,...s.stage_end]) if(p.who&&!s.cast.includes(p.who)) s.cast.push(p.who);});
  document.querySelector(`#fields [data-k="stage"]`)?.focus();
}
function seeStage(wait=140){ // the newest picture wins; an older one that comes late is left out
  const T=STAGE, n=++T.asked, m=T.at; clearTimeout(T.timer);
  T.timer=setTimeout(async()=>{
    let out=T.view, error=""; try{out=await api("/stage",{scene:T.s,w:F.size[0],h:F.size[1],...momentNo()});}catch(e){error=e.message||"The preview did not arrive.";}
    if(n!==T.asked) return; const first=m&&(m.blow?!T.view.moment:!m.people.length); T.view=out; T.error=error; if(first&&!m.blow&&!error) m.people=out.moment.people;
    showSeen(); if(!T.drag) paintAbove(); if(first) paintPerson();
  },wait);
}
function showSeen(){
  const T=STAGE, v=seenNow(), img=$("#seen"), all=crowd(), out=all.filter(p=>v?.out?.includes(p.id));
  img.hidden=!v||!all.length; if(v) img.src=v.image; paintGrips();
  const close=["close-up","extreme close-up"].includes(T.s.shot)&&all.filter(p=>!isThing(p)).length>1;
  put($("#stagenote"),[T.at&&v?.wrong&&`<span class="err">${esc(v.wrong)}</span>`,T.s.moments.length&&T.talks&&tr("Somebody speaks in this scene. With key moments the lips do not follow the voice."),T.error&&`<span class="err">${esc(T.error)}</span>`,
    out.length&&`${out.map(p=>esc(calledOn(p,all))).join(" and ")} ${out.length>1?"are":"is"} outside the picture${close?". A close-up shows one person: the one who speaks, or else the first":""}.`,
    T.end&&all.length&&T.s.motion==="orbit"&&"The camera walks around them here, so the video model gets this end in words, without a last picture.",
    T.end&&all.length&&T.talks&&"Somebody speaks in this scene. The model that moves the lips gets this end in words, without a last picture."].filter(Boolean).map(t=>`<p class="note small">${t}</p>`).join("")+(T.s.moments.length&&!can("follow")?needs(tr("Moving exactly from moment to moment"),"SCAIL-2"):""));
}
function paintStage(){
  paintTimes(); $("#dialog .above figcaption").hidden=!!STAGE.at?.blow; paintFraming(); paintAbove(); paintPerson(); showSeen();
}
const momentName=m=>`${m.t} s${m.blow?" · "+esc(cap(m.blow.move.split(",")[0])):""}`;
function paintTimes(){ // the beginning, each key moment, the end
  const T=STAGE, tab=(v,n,on)=>`<button type="button" data-act="stagetime" data-v="${v}" data-k="time${v}" aria-pressed="${on}">${n}</button>`, some=!T.later&&T.s.stage.length>0;
  put($("#dialog .shead .seg"),T.later?"":tab("","At the start",!T.end&&!T.at)+T.s.moments.map((m,i)=>tab("m"+i,momentName(m),m===T.at)).join("")
    +(some&&T.s.moments.length<O.most_moments?`<button type="button" data-act="momentadd" data-k="momentadd" title="${tr("Add a key moment")}" aria-label="${tr("Add a key moment")}">${icon("plus")}</button>`:"")+tab("1","At the end",T.end));
  $("#dialog .shead .seg").hidden=T.later; const b=$("#stageplay"); b.hidden=!some||!T.s.moments.length&&!T.s.stage_end.length; put(b,T.film?icon("x")+tr("Stop"):icon("play")+tr("Play"));
}
function changed(fn,form=true){fn(); STAGE.film=null; STAGE.touched=true; form?paintStage():paintAbove(); seeStage();}

function showTime(m,end){
  const T=STAGE; T.at=m; T.end=end; T.list=false; T.film=null; T.view={...T.view,moment:null}; paintStage(); seeStage(0); document.querySelector("#dialog .seg [aria-pressed=true]")?.focus();
}
// ---- the whole movement, played with mannequins: the server says where the joints are ----
const TUBES=[["pelvis","chest",.1],["chest","neck",.05],["lsho","rsho",.058],["lhip","rhip",.09],["head","head",.1],...["l","r"].flatMap(s=>[["sho","elb",.046],["elb","wri",.034],["wri","han",.04],["hip","kne",.066],["kne","ank",.043],["ank","toe",.035]].map(([a,b,r])=>[s+a,s+b,r]))];
const BOX=[...Array(8).keys()].flatMap(n=>[1,2,4].filter(b=>!(n&b)).map(b=>[n,n|b,.012]));  // a thing: the edges between its corners
async function playStage(){
  const T=STAGE; if(T.film){T.film=null; return showSeen(),paintTimes();}
  const film=T.film={}, c=$("#stagefilm"); paintTimes(); c.parentElement.scrollIntoView({block:"nearest"}); let got; try{got=await api("/stage/play",{scene:T.s,w:F.size[0],h:F.size[1]});}catch(e){if(T.film===film){T.film=null; T.error=e.message; showSeen(); paintTimes();} return;}
  if(T.film!==film) return; const box=c.parentElement.getBoundingClientRect(), k=devicePixelRatio||1, g=c.getContext("2d"), W=c.width=Math.round(box.width*k), H=c.height=Math.round(box.height*k), long=got.pictures.length/got.fps; c.hidden=false; $("#grips").hidden=true; let began=0;
  const step=now=>{
    if(T.film!==film||!c.isConnected){if(c.isConnected&&!T.film){c.hidden=true; $("#grips").hidden=false; paintTimes();} return;}
    began||=now; const t=(now-began)/1000; if(t>long+.4){T.film=null; return step(now);}
    const pic=got.pictures[Math.min(got.pictures.length-1,Math.floor(t*got.fps))]; g.fillStyle="#e8e8e8"; g.fillRect(0,0,W,H); g.lineCap="round"; g.font=`${14*k}px sans-serif`; g.fillStyle="#333"; g.fillText(`${Math.min(t,T.s.seconds).toFixed(1)} s`,10*k,22*k);
    pic.flatMap((J,i)=>("0" in J?BOX:TUBES).map(([a,b,r])=>({a:J[a],b:J[b],r,i,z:(J[a][2]+J[b][2])/2}))).filter(l=>Math.min(l.a[2],l.b[2])>.1).sort((x,y)=>y.z-x.z).forEach(({a,b,r,i,z})=>{
      g.strokeStyle=FIGURES[i%FIGURES.length]; g.lineWidth=Math.max(1,2*r*got.thick*H/z); g.beginPath(); g.moveTo(a[0]*W,a[1]*H); g.lineTo(b[0]*W+.01,b[1]*H); g.stroke();});
    requestAnimationFrame(step);
  }; requestAnimationFrame(step);
}

// ---- the dots in the picture pull an arm, a leg or the upper body; the server knows the body and the camera ----
const APART=26;  // pixels between two dots: 28 wide ones then keep more than the 24 that a finger needs
const WAYS=Array.from({length:81*81},(_,i)=>[(i%81-40)*4,((i/81|0)-40)*4]).sort((a,b)=>Math.hypot(...a)-Math.hypot(...b)); // from a joint to a free place, the shortest first
function gripSpots(dots,w,h,held){ // where the dots are shown, {joint: [x, y]} in shares of the picture. On a small figure the joints lie closer than fingers are wide. held: the one that is being pulled stays under the finger
  const taken={}, free=(x,y)=>Object.values(taken).every(([X,Y])=>Math.abs(x-X)>=APART||Math.abs(y-Y)>=APART), xs=Object.values(dots).map(([a])=>a*w), middle=xs.reduce((a,b)=>a+b,0)/xs.length;
  if(held&&dots[held.grip]) taken[held.grip]=[(dots[held.grip][0]+held.off[0])*w,(dots[held.grip][1]+held.off[1])*h];
  for(const [g,[a,b]] of Object.entries(dots)) if(!taken[g]){
    const x=a*w, y=b*h; let best=[0,0], least=Infinity;
    for(const [dx,dy] of WAYS){ // across the body counts as farther: a left knee is looked for on the left
      const far=Math.hypot(dx,dy); if(far>=least) break; const cost=far+(dx*(x-middle)<0?2*Math.abs(dx):0);
      if(cost<least&&(!far||x+dx>=0&&x+dx<=w&&y+dy>=0&&y+dy<=h)&&free(x+dx,y+dy)){best=[dx,dy]; least=cost;}
    }
    taken[g]=[x+best[0],y+best[1]];
  }
  return Object.fromEntries(Object.entries(taken).map(([g,[x,y]])=>[g,[x/w,y/h]]));
}
function paintGrips(){
  const T=STAGE, p=picked(), at=p&&!$("#seen").hidden&&seenNow()?.camera.grips?.[p.id]||{}; if(!at[T.grip]&&!T.hold) T.grip="";
  const {width:w,height:h}=$("#grips").getBoundingClientRect(), spots=T.spots=w&&h?gripSpots(at,w,h,T.hold):at, away=Object.keys(at).filter(g=>Math.hypot((spots[g][0]-at[g][0])*w,(spots[g][1]-at[g][1])*h)>3);
  put($("#grips"),(away.length?`<svg aria-hidden="true">${["dark","light"].map(c=>away.map(g=>`<line class="${c}" x1="${at[g][0]*100}%" y1="${at[g][1]*100}%" x2="${spots[g][0]*100}%" y2="${spots[g][1]*100}%"/>`).join("")).join("")}</svg>`:"")+Object.keys(GRIPS).filter(g=>at[g]).map(g=>[g,spots[g]]).map(([g,[x,y]])=>`<button type="button" class="grip" data-k="grip${g}" data-act="grip" data-id="${g}" aria-pressed="${g===T.grip}" style="left:${x*100}%;top:${y*100}%" aria-label="${GRIPS[g]}. The arrow keys move it." title="${GRIPS[g]}"></button>`).join(""));
  put($("#gripbar"),!Object.keys(at).length?"":(T.grip?`<b>${GRIPS[T.grip]}</b><button type="button" data-act="gripnear" data-k="near" data-v=".08" title="Nearer to the camera">Nearer</button><button type="button" data-act="gripnear" data-k="far" data-v="-.08" title="Farther from the camera">Farther</button>`:"Drag a dot to move an arm, a leg, the head or the upper body.")
    +((T.at?.blow?T.at.people.some(o=>o.id===p.id&&o.limbs):p.limbs)?`<button type="button" class="quiet" data-act="gripsoff" data-k="gripsoff">${icon("undo")}${T.at?.blow?tr("Back to the move"):`Back to “${esc(p.pose)}”`}</button>`:""));
}
// Every pull is told from where the body was when it began, so nothing adds up. One request at a time; the newest point wins.
function hold(grip){const T=STAGE; clearTimeout(T.timer); T.asked++; T.film=null; return T.hold={grip,id:picked().id,at:T.at,...momentNo(),end:T.end,scene:structuredClone(T.s),near:0,busy:false,more:false,done:false,off:[0,1].map(k=>(T.spots[grip]?.[k]??0)-(seenNow().camera.grips[picked().id][grip]?.[k]??0))};}
async function pullTo(h){
  const T=STAGE; h.more=true; if(h.busy) return; h.busy=true;
  while(h.more&&T.hold===h){
    h.more=false; let out; try{out=await api("/stage/pull",{scene:h.scene,w:F.size[0],h:F.size[1],end:h.end,moment:h.moment,id:h.id,grip:h.grip,x:h.x,y:h.y,near:h.near});}catch(e){if(T.hold===h){T.error=e.message; T.hold=null; showSeen();} return;}
    if(T.hold!==h) return; const {limbs,...v}=out; T.touched=true; T.error="";
    if(h.at?.blow) h.at.people=[...h.at.people.filter(p=>p.id!==h.id),{id:h.id,limbs}]; else crowd().find(p=>p.id===h.id).limbs=limbs;  // of a blow only the correction is kept
    T.view={...T.view,[whichMoment()]:v}; showSeen();
  }
  h.busy=false; if(h.done) letGrip(h);
}
function letGrip(h){h.done=true; if(h.busy||STAGE.hold!==h) return; STAGE.hold=null; changed(()=>{});}
function bindGrips(el){
  const T=STAGE, at=e=>{const r=el.getBoundingClientRect(); return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height,r];};
  new ResizeObserver(()=>{if(el.isConnected&&el.offsetWidth) paintGrips();}).observe(el);
  el.onpointerdown=e=>{ // the nearest dot
    if(e.button||T.hold||!e.target.closest(".grip")) return; e.preventDefault(); const [x,y,r]=at(e), dots=seenNow().camera.grips[picked().id], spots=T.spots, far=g=>Math.hypot((spots[g][0]-x)*r.width,(spots[g][1]-y)*r.height), g=Object.keys(dots).sort((a,b)=>far(a)-far(b))[0];
    T.grip=g; Object.assign(hold(g),{dx:dots[g][0]-x,dy:dots[g][1]-y}); el.setPointerCapture(e.pointerId); paintGrips(); el.querySelector(`[data-id=${g}]`)?.focus();
  };
  el.onpointermove=e=>{const h=T.hold; if(!h||h.dx===undefined||h.done) return; const [x,y]=at(e); h.x=x+h.dx; h.y=y+h.dy; pullTo(h);};
  el.onpointerup=el.onpointercancel=()=>{const h=T.hold; if(h?.dx===undefined) return; if(h.x===undefined){T.hold=null; seeStage(0);} else letGrip(h);};
  el.onkeydown=e=>{
    const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key], g=e.target.dataset.id; if(!by||!g) return; e.preventDefault(); if(T.hold) return;
    const [x,y]=seenNow().camera.grips[picked().id][g], h=Object.assign(hold(T.grip=g),{x:x+by[0]*.02,y:y+by[1]*.02}); pullTo(h); letGrip(h);
  };
}
async function poseTook(el){ // the pose of the person in a photo, turned to this camera as in the photo
  const T=STAGE, s=T.s, p=picked(), b=$("#person [data-act=posephoto]"), fd=new FormData(); fd.append("file",el.files[0]); el.value=""; b.disabled=true; b.lastChild.textContent="Reading the pose…"; let got; T.error="";
  try{got=await api("/stage/photo",fd);}catch(e){T.error=e.message;}
  if(T.s!==s||!$("#person")) return; if(!got){paintPerson(); return showSeen();}
  const cam=seenNow()?.camera.at; changed(()=>{takePose(p,got.pose); p.limbs=got.limbs; if(cam) p.turn=wrapTurn(toward(p,...cam)+got.turn);});
}

// ---- the view from above ----
function paintAbove(){
  const T=STAGE, svg=$("#above"), all=crowd(), cam=seenNow()?.camera, before=T.end||T.at?T.s.stage:[];
  if(!T.drag){ // the view keeps its size while somebody is dragged
    const pts=[...all,...before,{x:0,z:0}], ends=(k,list)=>[Math.min(...list.map(p=>p[k])),Math.max(...list.map(p=>p[k]))], mid=k=>{const [a,b]=ends(k,pts); return (a+b)/2;}; T.eye=null;
    if(cam){const [x,z]=[mid("x"),mid("z")], dx=cam.at[0]-x, dz=cam.at[1]-z, far=Math.hypot(dx,dz), k=Math.min(1,3/(far||1)); T.eye={x:x+dx*k,z:z+dz*k,far:k<1?Math.round(far):0}; pts.push(T.eye);}
    const [x,X]=ends("x",pts), [z,Z]=ends("z",pts); svg.setAttribute("viewBox",`${x-1.1} ${z-1.1} ${X-x+2.2} ${Z-z+2.2}`);
  }
  const body=(p,i,ghost)=>{
    const {thing}=poseOf(p.pose), fill=FIGURES[i%FIGURES.length], on=!ghost&&p===picked(), name=esc(calledOn(p,ghost?before:all));
    const shape=thing?`<rect x="${-p.tall*thing[0]/2}" y="${-p.tall*thing[1]/2}" width="${p.tall*thing[0]}" height="${p.tall*thing[1]}" rx=".04" fill="${fill}"/>`
      :`<g transform="scale(${p.tall/1.75})"><ellipse rx=".27" ry=".14" fill="${fill}"/><path d="M-.07 .08L0 .22L.07 .08z" fill="#fff"/><circle r=".115" fill="${fill}" stroke="#fff" stroke-width=".025"/></g>`;
    if(ghost) return `<g transform="translate(${p.x} ${p.z}) rotate(${-p.turn})" opacity=".3">${shape}</g>`;
    return `<g class="body" transform="translate(${p.x} ${p.z})" data-p="${p.id}" tabindex="0" role="button" aria-pressed="${on}" aria-label="${name}. The arrow keys move, with Shift they turn."><circle class="ring" r=".5"/><g transform="rotate(${-p.turn})">${shape}${on&&!T.at?.blow?`<path class="stick" d="M0 .3V.6"/><circle class="turn" data-turn="${p.id}" cy=".72" r=".12"/>`:""}</g><text y="-.6">${name}</text></g>`;};
  const way=before.map(a=>{const b=all.find(p=>p.id===a.id); return b&&Math.hypot(b.x-a.x,b.z-a.z)>.3?`<path class="way" d="M${a.x} ${a.z}L${b.x} ${b.z}"/>`:"";}).join("");
  let eye=""; if(cam&&T.eye){
    const {x,z,far}=T.eye, a=Math.atan2(cam.to[0],cam.to[1]), half=cam.half*Math.PI/180, level=Math.hypot(...cam.to)>.35, ray=q=>`${x+Math.sin(q)*20} ${z+Math.cos(q)*20}`;
    eye=(level&&!far?`<path class="sees" d="M${x} ${z}L${ray(a-half)}L${ray(a+half)}z"/>`:"")+`<g class="eye" transform="translate(${x} ${z}) rotate(${-a*180/Math.PI})"><rect x="-.16" y="-.24" width=".32" height=".34" rx=".05"/><path d="M-.07 .1H.07L.14 .26H-.14z"/></g><text x="${x}" y="${z+.62}">${far?`Camera, ${far} m away`:level?"Camera":"Camera, from above"}</text>`;}
  const key=document.activeElement?.closest?.("#above .body")?.dataset.p;
  svg.innerHTML=`<defs><pattern id="metres" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M1 0H0V1"/></pattern></defs><rect x="-60" y="-60" width="120" height="120" fill="url(#metres)"/>${eye}${before.map((p,i)=>body(p,i,true)).join("")}${way}${all.map((p,i)=>[!isThing(p),body(p,i)]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]).join("")}`;
  if(key&&key===T.who) svg.querySelector(`[data-p="${key}"]`)?.focus();
}
function bindAbove(svg){
  const T=STAGE, at=e=>{const q=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse()); return [q.x,q.y];};
  const choose=id=>{T.who=id; T.list=false; paintStage();};
  svg.onpointerdown=e=>{
    const id=e.target.closest("[data-p]")?.dataset.p; if(!id||e.button) return; e.preventDefault();
    const p=crowd().find(p=>p.id===id), [x,z]=at(e); if(T.at?.blow) return choose(id); T.drag={p,turn:!!e.target.dataset.turn,dx:p.x-x,dz:p.z-z}; svg.setPointerCapture(e.pointerId); choose(id);
  };
  svg.onpointermove=e=>{const g=T.drag; if(!g) return; const [x,z]=at(e); changed(()=>{if(g.turn) g.p.turn=toward(g.p,x,z); else{g.p.x=onSet(x+g.dx); g.p.z=onSet(z+g.dz);}},false);};
  svg.onpointerup=svg.onpointercancel=()=>{if(T.drag){T.drag=null; paintStage(); svg.querySelector(`[data-p="${T.who}"]`)?.focus();}};
  svg.addEventListener("focusin",e=>{const id=e.target.dataset.p; if(id&&id!==picked()?.id&&!T.drag) choose(id);});
  svg.onkeydown=e=>{
    const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key], p=crowd().find(p=>p.id===e.target.dataset.p); if(!by||!p||T.at?.blow) return; e.preventDefault();
    changed(()=>{if(e.shiftKey) p.turn=wrapTurn(p.turn+(by[0]||by[1])*10); else{p.x=onSet(p.x+by[0]*.1); p.z=onSet(p.z+by[1]*.1);}});
  };
}

// ---- the chosen person ----
function paintPerson(){
  const el=$("#person"), key=document.activeElement?.closest?.("#person [data-k]")?.dataset.k;
  el.innerHTML=STAGE.list?poseList():personForm(); if(STAGE.list) findPose(); if(key) el.querySelector(`[data-k="${CSS.escape(key)}"]`)?.focus();
}
function personForm(){
  const T=STAGE, all=crowd(), p=picked();
  if(T.at&&!p) return `<p class="dust" role="status">${tr("Loading…")}</p>`;
  if(T.at?.blow) return blowForm();
  if(!p) return `<p class="lead">The end of this scene is free: the video model decides how the movement goes on.</p><button type="button" class="wide" data-act="stageend">${icon("person")}${T.later?"Place everyone":"Begin with where they are at the start"}</button>`;
  const thing=isThing(p), others=all.filter(o=>o!==p), fits=F.cast.filter(c=>(c.kind==="person")!==thing), who=F.cast.some(c=>c.id===p.who)?p.who:"";
  const pill=(act,id,on,name,pic="")=>`<button type="button" class="chip${pic?" who":""}" data-act="${act}" data-id="${esc(id)}" data-k="${act}${esc(id)}"${on===null?"":` aria-pressed="${on}"`}>${pic}${esc(name)}</button>`;
  const row=(name,list)=>`<span class="lab">${name}</span><div class="chips" role="group" aria-label="${name}">${list.join("")}</div>`;
  const fighters=T.at&&!thing&&others.some(o=>!isThing(o));
  return `${T.at?whenForm():""}<div class="chips" role="group" aria-label="On the stage">${all.map((o,i)=>pill("stagepick",o.id,o===p,calledOn(o,all),`<i class="dot" style="background:${FIGURES[i%FIGURES.length]}"></i>`)).join("")}${all.length<O.most_on_stage&&!T.at?pill("stageadd","person",null,"Person",icon("plus"))+pill("stageadd","thing",null,"Thing",icon("plus")):""}</div>
    <button type="button" class="choice big" data-act="stageposes" data-k="pose"><span class="ex"><img src="${posePic(p.pose,poseOf(p.pose).group)}" alt=""></span><span class="txt"><small>${thing?"What it is":p.limbs?"Pose, changed":"Pose"}</small>${esc(cap(p.pose))}</span></button>
    ${fighters&&O.blows.length?`<button type="button" class="wide" data-act="blowset" data-k="blowset">${icon("motion")}${tr("A blow at this moment")}</button>`:""}
    ${thing?"":can("pose")?`<button type="button" class="wide" data-act="posephoto" data-k="posephoto">${icon("picture")}Take the pose from a photo</button><input type="file" id="posephoto" accept="${ACCEPT.image}" aria-label="A photo of somebody in the pose" hidden>`:needs("Taking a pose from a photo","the pose reader")}
    ${T.end||T.at||thing?"":`<span class="lab">What happens until the end</span><div class="acts">${O.actions.map(a=>`<button type="button" data-act="stagedo" data-id="${esc(a.name)}"><img src="${posePic(a.name,"actions")}" alt="" loading="lazy">${esc(cap(a.name))}</button>`).join("")}</div>`}
    ${fits.length&&!T.at?row(thing?"Which one":"Who this is",[pill("stagewho","",!who,thing?"Anything":"Anybody"),...fits.map(c=>pill("stagewho",c.id,who===c.id,nameless(c),mini(c)))]):""}
    ${thing?"":row("Looks",[...O.gazes.map(g=>pill("stagelook",g,p.gaze===g,LOOKING[g]||g)),...others.map(o=>pill("stagelook",o.id,p.gaze===o.id,"At "+calledOn(o,all)))])}
    ${thing?"":HEAD.map(([name,most,least],i)=>slide(`data-t="head${i}"`,name,p.limbs?.head?.[i]||0,least,most,1,"°")).join("")}
    ${row("Turn toward",[pill("stageturn","",null,"The camera"),...others.map(o=>pill("stageturn",o.id,null,calledOn(o,all))),all.length===2&&!all.some(isThing)?pill("stageface","",null,"Face each other"):""])}
    ${slide(`data-t="turn"`,"Turned",p.turn,-180,180,5,"°")}${T.at?"":slide(`data-t="tall"`,"Height",p.tall,thing?.1:.5,thing?6:2.4,.05," m")}
    <div class="tools">${T.end&&!T.later?`<button type="button" data-act="stagefree">${icon("x")}Leave the end free</button>`:""}${T.at?momentOff():all.length>1||T.end?`<button type="button" data-act="stageout">${icon("x")}Remove ${esc(calledOn(p,all))}</button>`:""}</div>`;
}
const whenForm=()=>slide(`data-t="when"`,tr("At second"),STAGE.at.t,.1,Math.max(.2,+(STAGE.s.seconds-.1).toFixed(1)),.05," s");
const momentOff=()=>`<button type="button" data-act="momentoff">${icon("trash")}${tr("Delete this moment")}</button>`;
const AIMED={face:()=>tr("Face"),chin:()=>tr("Chin"),temple:()=>tr("Temple"),stomach:()=>tr("Stomach"),liver:()=>tr("Liver")};
const ANSWERS={hit:()=>tr("Is hit"),block:()=>tr("Takes it on the gloves")};
const stanceOf=p=>p?.pose.endsWith("southpaw")?"southpaw":"orthodox";
function blowForm(){ // who strikes whom, with what, where it lands, and what the other one does
  const {s,at:{blow:b}}=STAGE, men=s.stage.filter(p=>!isThing(p)), name=id=>calledOn(s.stage.find(p=>p.id===id),s.stage), two=s.stage.find(p=>p.id===b.to);
  const row=(label,key,list)=>`<span class="lab">${label}</span><div class="chips" role="group" aria-label="${label}">${list.map(([v,n])=>`<button type="button" class="chip" data-act="blow" data-id="${key}" data-v="${esc(v)}" data-k="blow${key}${esc(v)}" aria-pressed="${b[key]===v}">${esc(n)}</button>`).join("")}</div>`;
  return whenForm()+field(tr("The blow"),`<select data-t="move" data-k="move">${O.blows.map(m=>opt(m.name,cap(m.name),b.move)).join("")}</select>`)
    +row(tr("Who strikes"),"from",men.map(p=>[p.id,name(p.id)]))+(men.length>2?row(tr("Whom"),"to",men.filter(p=>p.id!==b.from).map(p=>[p.id,name(p.id)])):"")
    +row(tr("{name} answers",{name:esc(name(b.to))}),"answer",[...Object.entries(ANSWERS).map(([k,n])=>[k,n()]),...O.dodges.filter(d=>d.stance===stanceOf(two)).map(d=>[d.name,cap(d.name.split(",")[0])])])
    +(b.answer==="block"?"":row(tr("Where it goes"),"at",O.targets.map(a=>[a,AIMED[a]?.()||cap(a)])))
    +`<p class="note small">${tr("Where the two stand follows from the blow: who strikes steps in. The dots in the picture correct the moment in which it lands.")}</p><div class="tools"><button type="button" data-act="blowoff">${icon("person")}${tr("Set the poses myself")}</button>${momentOff()}</div>`;
}
const poseList=()=>`<div class="find"><button type="button" class="quiet icon" data-act="stageposes" aria-label="Back">${icon("left")}</button><input type="search" data-t="find" value="${esc(STAGE.find)}" placeholder="Find a pose: wave, phone, work…" aria-label="Find a pose"></div><div id="poses"></div>`;
function findPose(){
  const found=O.poses.filter(x=>hasWords([x.name,x.group,x.about,...x.tags].join(" "),STAGE.find));
  $("#poses").innerHTML=poseGroups().map(([g,name])=>{const list=found.filter(x=>x.group===g);
    return list.length?`<h3>${name}</h3><div class="poses">${list.map(x=>`<button type="button" data-act="stagepose" data-id="${esc(x.name)}" aria-pressed="${x.name===picked().pose}"><img src="${posePic(x.name,g)}" alt="" loading="lazy">${esc(cap(x.name))}</button>`).join("")}</div>`:"";}).join("")
    ||`<p class="dust">There is no such pose. Take one that is close, and say the rest under “What we see”.</p>`;
}
function takePose(p,name){
  const was=isThing(p), pose=poseOf(name); p.pose=name; delete p.limbs;
  if(was!==!!pose.thing){p.who=""; p.gaze="ahead";} if(was||pose.thing) p.tall=pose.tall;  // a thing has its own size; a person stays as tall as they are
}
const FRAMING=[[()=>tr("Everybody to the right"),0,100,-100,100,1],[()=>tr("Everybody higher"),1,-100,-100,100,1],[()=>tr("Closer"),2,100,20,500,5]];  // what it is called, which number of aim, how many percent of it are shown, from, to, step
function paintFraming(){
  const {aim}=STAGE.s; put($("#framing"),FRAMING.map(([name,n,k,least,most,step])=>slide(`data-t="aim${n}" data-k="aim${n}"`,name(),Math.round(aim[n]*k)+0,least,most,step,"%")).join("")+`<button type="button" class="quiet" data-act="aimoff" data-k="aimoff"${aim+""==="0,0,1"?" disabled":""}>${icon("undo")}${tr("Back to the middle")}</button>`);
}
function stageTyped(k,v){
  if(k==="find"){STAGE.find=v; findPose();}
  else if(k.startsWith("aim")) changed(()=>{const aim=[...STAGE.s.aim]; aim[k[3]]=v/FRAMING[k[3]][2]; STAGE.s.aim=aim; $("#framing [data-act=aimoff]").disabled=aim+""==="0,0,1";},false);
  else if(k==="when") changed(()=>{STAGE.at.t=v; STAGE.s.moments.sort((a,b)=>a.t-b.t); paintTimes();},false);
  else if(k==="move") changed(()=>{STAGE.at.blow.move=v; STAGE.at.blow.at=O.blows.find(m=>m.name===v).at; STAGE.at.people=[];});
  else if(k.startsWith("head")) changed(()=>{const p=picked(), head=[...p.limbs?.head||[0,0,0]]; head[k[4]]=v; const {head:_,...rest}=p.limbs||{}, limbs=head.some(Boolean)?{...rest,head}:rest; if(Object.keys(limbs).length) p.limbs=limbs; else delete p.limbs;},false);
  else changed(()=>(k==="turn"||k==="tall"?picked():STAGE.s)[k]=v,false);
}
const stageActs={
  stage:b=>stageDialog(!!b.dataset.end),
  stageoff:()=>{const T=STAGE; T.s.stage=[]; T.s.stage_end=[]; T.s.moments=[]; T.s.aim=[0,0,1]; T.touched=true; $("#dialog").close(); toast("The stage is empty.","undo","Undo");},
  stagetime:b=>{const v=b.dataset.v; showTime(v[0]==="m"?STAGE.s.moments[+v.slice(1)]:null,v==="1");},
  aimoff:()=>changed(()=>{STAGE.s.aim=[0,0,1];}),
  momentadd:()=>{ // in the middle between the one that is shown and the next
    const T=STAGE, all=T.s.moments, n=T.at?all.indexOf(T.at):T.end?all.length-1:-1, from=all[n]?.t||0, t=+((from+(all[n+1]?.t??T.s.seconds))/2).toFixed(1); if(t-from<.1||t>T.s.seconds-.1) return toast(tr("There is no time left here for another moment."));
    const m={t,people:[]}; all.splice(n+1,0,m); T.touched=true; showTime(m,false);},
  momentoff:()=>{const T=STAGE; T.s.moments=T.s.moments.filter(m=>m!==T.at); T.touched=true; showTime(null,false);},
  blowset:()=>changed(()=>{const T=STAGE, p=picked(), far=o=>Math.hypot(o.x-p.x,o.z-p.z), to=crowd().filter(o=>o!==p&&!isThing(o)).sort((a,b)=>far(a)-far(b))[0], move=O.blows.find(m=>m.name.endsWith(stanceOf(p)))||O.blows[0];
    T.at.blow={move:move.name,from:p.id,to:to.id,at:move.at,answer:"hit"}; T.at.people=[]; T.view={}; T.list=false;}),
  blowoff:()=>changed(()=>{const m=STAGE.at; m.people=structuredClone(crowd()); delete m.blow;}),
  blow:b=>changed(()=>{const w=STAGE.at.blow, k=b.dataset.id, was=w.from; w[k]=b.dataset.v; if(k==="from"&&w.to===w.from) w.to=was; STAGE.at.people=[];}),
  stageplay:()=>playStage(),
  stagepick:b=>{STAGE.who=b.dataset.id; paintStage();},
  stageadd:b=>changed(()=>{const all=crowd(), thing=b.dataset.id==="thing", free=F.cast.find(c=>(c.kind==="person")!==thing&&c.kind!=="place"&&STAGE.s.cast.includes(c.id)&&all.every(p=>p.who!==c.id)), n=newcomer(free?.id||"",thing?O.poses.find(p=>p.thing).name:"stand",all);
    if(thing){const {thing:[,deep],tall}=poseOf(n.pose); n.x=0; n.z=onSet(Math.min(...all.map(p=>p.z),0)-tall*deep/2-.6);}  // behind everyone, so that it hides nobody
    all.push(n); STAGE.who=n.id; const last=STAGE.s.stage_end; if(!STAGE.end&&last.length&&last.length<O.most_on_stage&&last.every(p=>p.id!==n.id)) last.push({...n});}),
  stageposes:()=>{STAGE.list=!STAGE.list; STAGE.find=""; paintPerson(); $(STAGE.list?"#person [type=search]":"#person [data-k=pose]").focus();},
  stagepose:b=>{STAGE.list=false; changed(()=>takePose(picked(),b.dataset.id)); $("#person [data-k=pose]").focus();},
  grip:b=>{STAGE.grip=b.dataset.id; paintGrips();},
  gripnear:b=>{const T=STAGE; if(T.hold||!T.grip) return; const h=Object.assign(hold(T.grip),{near:+b.dataset.v}); pullTo(h); letGrip(h);},
  gripsoff:()=>changed(()=>{const m=STAGE.at, p=picked(); if(m?.blow) m.people=m.people.filter(o=>o.id!==p.id); else delete p.limbs;}),
  posephoto:()=>$("#posephoto").click(),
  stagewho:b=>changed(()=>{const id=b.dataset.id, me=picked().id; for(const o of [...STAGE.s.stage,...STAGE.s.stage_end]) if(o.id===me){o.who=id; o.tall=!isThing(o)&&tallOf(id)||o.tall;} else if(id&&o.who===id) o.who="";}),
  stagelook:b=>changed(()=>picked().gaze=b.dataset.id),
  stageturn:b=>{const p=picked(), o=crowd().find(o=>o.id===b.dataset.id), to=o?[o.x,o.z]:seenNow()?.camera.at; if(to) changed(()=>p.turn=toward(p,...to));},
  stageface:()=>changed(()=>{const [a,b]=crowd(); a.turn=toward(a,b.x,b.z); b.turn=toward(b,a.x,a.z); a.gaze=b.id; b.gaze=a.id;}),
  stagedo:b=>changed(()=>{ // sets both moments; the way is told from the person: to the left, ahead, turned
    const T=STAGE, p=picked(), a=O.actions.find(a=>a.name===b.dataset.id), [aside,ahead,turn]=a.path, r=p.turn*Math.PI/180; p.pose=a.from; delete p.limbs;
    if(!T.s.stage_end.length) T.s.stage_end=structuredClone(T.s.stage); let e=T.s.stage_end.find(o=>o.id===p.id); if(!e) T.s.stage_end.push(e={});
    delete e.limbs; Object.assign(e,p,{pose:a.to,x:onSet(p.x+aside*Math.cos(r)+ahead*Math.sin(r)),z:onSet(p.z-aside*Math.sin(r)+ahead*Math.cos(r)),turn:wrapTurn(p.turn+turn),gaze:turn?"ahead":p.gaze}); T.end=true;}),
  stageend:()=>changed(()=>{const T=STAGE, last=T.later?F.scenes[F.scenes.findIndex(s=>s.id===T.from)-1]:T.s, from=T.later&&last.stage_end.length?last.stage_end:last.stage;
    T.s.stage_end=from.length?structuredClone(from):everyone(T.s); T.who=T.s.stage_end[0].id;}),
  stagefree:()=>changed(()=>STAGE.s.stage_end=[]),
  stageout:()=>changed(()=>{const T=STAGE, {id}=picked(); if(!T.end) offMoments(T.s,[id]); for(const k of T.end?["stage_end"]:["stage","stage_end"]){T.s[k]=T.s[k].filter(p=>p.id!==id); T.s[k].forEach(p=>{if(p.gaze===id) p.gaze="ahead";});} T.who=crowd()[0]?.id||"";}),
};

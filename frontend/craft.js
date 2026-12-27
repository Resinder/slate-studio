"use strict";
// Choosing by example: what a shot, a light or a camera move looks like, and what a voice sounds like.
// The files in examples/ are made with Slate itself, from the words the models get (config.py).
const CHOICES={ // field of a scene -> its list in /options, name, question, what an empty value means
  shot:{list:"shots",icon:"frame",name:"Shot size",ask:"How much do we see?",none:"Automatic"},
  angle:{list:"angles",icon:"camera",name:"Camera angle",ask:"Where does the camera stand?",none:"Automatic"},
  lens:{list:"lenses",icon:"lens",name:"Lens",ask:"Which lens?",none:"Automatic"},
  light:{list:"lights",icon:"sun",name:"Light",ask:"What light is it in?",none:"Automatic"},
  motion:{list:"cameras",icon:"motion",name:"Camera move",ask:"How does the camera move?",clip:true},
  enter:{list:"transitions",icon:"cut",name:"Starts with",ask:"How should it begin?",none:"A cut",clip:true},
  look:{list:"looks",icon:"look",name:"Look",ask:"What should it look like?",none:"Automatic"},
};
const WHY={
  shot:{"extreme wide":"The place is the story; people are tiny","wide":"The person and where they are","full":"Head to feet: posture and clothes","medium":"From the waist up: the usual shot for talking","close-up":"The face: what someone feels",
    "extreme close-up":"One detail fills the picture","over the shoulder":"Two people talking, seen past one of them","two shot":"Both people in one picture","point of view":"What the character sees","insert":"A thing that matters: a key, a letter, your product"},
  angle:{"eye level":"Neutral, as if you stood there","low":"Looking up: strong, heroic","high":"Looking down: small, vulnerable","overhead":"Straight down, like a map","ground":"From the floor: fast and close","dutch":"Tilted: something is wrong",
    "profile":"From the side","from behind":"We follow them","three-quarter":"Half turned: natural for portraits"},
  lens:{"ultra wide":"Everything in, edges stretched","wide 24mm":"Landscapes and rooms","natural 35mm":"Close to what the eye sees","portrait 85mm":"Flattering faces, soft background","telephoto 200mm":"The background comes close",
    "macro":"Tiny things, very large","fisheye":"Round and playful","anamorphic":"Wide cinema with light streaks","tilt-shift":"The world as a miniature"},
  motion:{"static":"The camera stands; the scene moves","dolly in":"Moves closer: more tension","dolly out":"Moves back: shows where we are","slow zoom":"Closer, hardly noticed","zoom out":"The view opens up","crash zoom":"Sudden and funny, or a shock",
    "pan left":"Turns to the left","pan right":"Turns to the right","whip pan":"Very fast turn, blurred","tilt up":"Looks up","tilt down":"Looks down","truck left":"Slides to the left","truck right":"Slides to the right",
    "crane up":"Rises above the scene","crane down":"Comes down to the scene","orbit":"Circles around the subject","tracking":"Goes along with the subject","leading":"Goes ahead of the subject",
    "aerial":"Seen from high above","handheld":"Slightly shaky, like a documentary"},
};
const NAMES={static:"Still camera",dutch:"Tilted","from behind":"From behind"};
const nameOf=(k,v)=>v?NAMES[v]||cap(v):CHOICES[k].none||"";
const byName=new Intl.Collator(undefined,{numeric:true,sensitivity:"base"}).compare;  // one for all: localeCompare makes its own for every pair, which takes 25 times as long
const folded=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ı/g,"i");  // for searching: "İstanbul" is found with "istanbul", "Müzik" with "muzik"
const hasWords=(text,asked)=>{const t=folded(text); return folded(asked).split(/\s+/).every(w=>t.includes(w));};
const slug=s=>s.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"");
const calm=matchMedia("(prefers-reduced-motion:reduce)");
const example=(k,v,play)=>{const f=`/static/examples/${CHOICES[k].list}/${slug(v)}`;
  return CHOICES[k].clip?`<video src="${f}.mp4#t=0.1" muted loop playsinline ${play&&!calm.matches?"autoplay":`preload="metadata"`}></video>`:`<img src="${f}.webp" alt="" loading="lazy">`;};
const choice=(k,cur,more="")=>`<button type="button" class="choice" data-act="choose" data-k="c${k}" data-v="${k}" data-now="${esc(cur)}"${more}><span class="ex">${cur?example(k,cur):icon(CHOICES[k].icon)}</span><span class="txt"><small>${CHOICES[k].name}</small>${esc(nameOf(k,cur))}</span></button>`;
let chosen=null;
function chooser(k,cur,done){
  const c=CHOICES[k], list=Array.isArray(O[c.list])?O[c.list]:Object.keys(O[c.list]), d=$("#dialog"); chosen=done; d.className="choices"; d.onclose=()=>d.innerHTML="";
  const tile=v=>`<div class="tile"><button class="open" data-act="chosen" data-v="${esc(v)}" aria-pressed="${v===cur}"><span class="pic">${v?example(k,v,true):icon(CHOICES[k].icon)}</span><h3>${esc(nameOf(k,v))}</h3>${v?WHY[k]?.[v]?`<p class="dust small">${WHY[k][v]}</p>`:"":k==="enter"?"":`<p class="dust small">The AI decides from your words</p>`}</button></div>`;
  d.innerHTML=`<div class="shead"><h2>${c.ask}</h2><form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div><div class="grid">${(c.none?["",...list]:list).map(tile).join("")}</div>`;
  d.showModal(); d.querySelector("[aria-pressed=true]")?.focus();
}

// ---- listening: one sound at a time ----
const player=new Audio(); let playing="";
const listen=(file,label="Listen")=>`<button type="button" class="quiet icon hear" data-act="hear" data-f="${esc(file)}" title="${label}" aria-label="${label}" aria-pressed="${file===playing}">${icon("play")}${icon("pause")}</button>`;
function hear(file){
  if(rolling) still(); playing=file===playing?"":file; if(playing){player.src=url(playing); player.play().catch(()=>hear(playing));} else player.pause();
  document.querySelectorAll("[data-act=hear]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.f===playing));
}
player.onended=()=>playing&&hear(playing);

// ---- what several pages need for a voice; it is made in the voice studio (voice.js) ----
// waits for a job of the server -> its result. look: sees the job every time
async function jobDone({job_id},look=()=>{}){
  let j; do{await new Promise(r=>setTimeout(r,500)); j=await api("/status/"+job_id); look(j);}while(j.status==="running");
  if(j.status!=="done") throw new Error(j.error||(j.status==="cancelled"?"Stopped.":"The engine did not answer.")); return j.result;
}
const took=(v,msg)=>{F=v; turned(v); paint(); paintFields(); toast(msg);};  // the server changed the film
const traits=v=>["gender","age","pitch","accent","style"].map(k=>v[k]).filter(Boolean), instruct=v=>[...traits(v),v.own?.trim()].filter(Boolean).join(", ");
const plain=w=>cap(w.replace(/ (pitch|accent)$/,"").replace(/^(american|british|australian|canadian|indian|chinese|japanese|korean|portuguese|russian)$/,cap));

const craftActs={
  choose:b=>{const k=b.dataset.v, again=()=>document.querySelector(`[data-k="c${k}"]`)?.focus(); chooser(k,b.dataset.now,v=>{
    if(page==="quick"){Q[k]=v; b.outerHTML=choice(k,v); askAuto();} else if(page==="films"){DRAFT.style=O.looks[v]||""; paintBrief();}
    else if(k==="look"){if(v) change(()=>F.style=O.looks[v]);} else change(()=>scene()[k]=v); again();});},
  chosen:b=>{$("#dialog").close(); chosen(b.dataset.v);},
  hear:b=>hear(b.dataset.f),
};

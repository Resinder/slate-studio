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

// ---- one colour: every field for one is a button that opens the same panel, with the colours of the brands, the last ones used, a code to type and the browser's own picker ----
// The value stands in a hidden field beside the button and tells the page of a change as any other field does. The panel lies outside the page, so that it stays while the page paints itself again.
const hexOf=text=>{const m=String(text).trim().match(/^#?([0-9a-f]{3}|[0-9a-f]{6})$/i); return m?"#"+(m[1].length===3?m[1].replace(/./g,"$&$&"):m[1]).toLowerCase():"";};
const parts=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16));
const shine=c=>parts(c).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0);
const apart=(a,b)=>{const [x,y]=[shine(a),shine(b)].sort((m,n)=>m-n); return (y+.05)/(x+.05);};  // as poster.contrast on the server
const cardInk=ground=>parts(ground).reduce((n,v,i)=>n+v*[.299,.587,.114][i],0)<140?"#ffffff":"#111111";  // the words of the end card, as titles.py chooses them
const hard=(ground,ink)=>!ground||apart(ground,ink||cardInk(ground))>=4.5?"":`<p class="note warn">${ink?tr("The words are hard to read on this ground. Make one of the two lighter or darker."):tr("The words of the end card are hard to read on this colour. Make it lighter or darker.")}</p>`;
const hardNote=(ks,...colours)=>`<div class="hard" data-of="${ks}">${hard(...colours.map(hexOf))}</div>`;  // ks: the fields it is about, the ground first
const lately=(list,c)=>[c,...list.filter(x=>x!==c)].slice(0,8);
let hues=[]; try{const l=JSON.parse(localStorage.getItem("slate.hues")); if(Array.isArray(l)) hues=l.map(hexOf).filter(Boolean).slice(0,8);}catch{}
// label: HTML; k: its name on the page; attrs: of the field that holds the value; more: of the whole
const hue=(label,k,attrs,value,more="")=>{const v=hexOf(value)||"#000000";
  return `<div class="field hue"${more}><span class="lab">${label}</span><button type="button" popovertarget="hues" data-act="hue" data-k="${k}" aria-haspopup="dialog" aria-label="${label}: ${v}"><i style="background:${v}"></i></button><input type="hidden" ${attrs} value="${v}"></div>`;};
let huesBox, hueKey="", hueWas="";     // the panel, held here because a dialog that is emptied takes it off the page; the field it is open for, and its colour before
const hueButton=k=>document.querySelector(`[data-act=hue][data-k="${CSS.escape(k)}"]`), hueNow=k=>hueButton(k)?.parentNode.querySelector("input").value;
const brandWorn=()=>page==="film"?F?.brand?.id:page==="brands"?kit?.id:$("#billlook")&&bill?library.find(x=>x.id===bill.id)?.brand:"";
function keepHue(){ // among the last ones used
  const v=hueNow(hueKey); if(!v||v===hueWas) return; hueWas=v; hues=lately(hues,v); try{localStorage.setItem("slate.hues",JSON.stringify(hues));}catch{}  // a browser may refuse
}
function openHues(b){
  const box=huesBox??=$("#hues"); if(box.matches(":popover-open")){keepHue(); if(b.dataset.k!==hueKey) box.hidePopover();}  // open for another field: the browser would now close it, so that it opens it instead
  const label=b.parentNode.querySelector(".lab").innerHTML, worn=brandWorn(), brands=brandList().map(x=>x.id===kit?.id?kit:x).sort((x,y)=>(y.id===worn)-(x.id===worn)); hueKey=b.dataset.k; hueWas=hueNow(hueKey);
  const dab=(c,name)=>`<button type="button" data-act="huepick" data-v="${c}" title="${name}" aria-label="${name}"><i style="background:${c}"></i></button>`;
  const row=(name,dabs)=>`<div class="dabs" role="group" aria-label="${name}"><span>${name}</span>${dabs}</div>`, named=[["ground",tr("Ground")],["ink",tr("Words")],["accent",tr("Accent")]];
  box.setAttribute("aria-label",b.parentNode.querySelector(".lab").textContent);
  box.innerHTML=`<div class="shead"><h2>${label}</h2><button type="button" class="icon quiet" popovertarget="hues" popovertargetaction="hide" aria-label="${tr("Close")}">${icon("x")}</button></div>
    ${brands.length?`<div class="kits">${brands.map(x=>row(esc(x.name),named.map(([k,n])=>dab(hexOf(x[k]),`${n}, ${hexOf(x[k])}`)).join("")+(x.extra||[]).map((c,i)=>dab(hexOf(c),`${tr("Colour {n}",{n:i+4})}, ${hexOf(c)}`)).join(""))).join("")}</div>`:""}${hues.length?row(tr("Last used"),hues.map(c=>dab(c,c)).join("")):""}
    <div class="pair">${field(tr("Colour code"),`<input type="text" data-hue="code" maxlength="7" autocomplete="off" spellcheck="false" placeholder="#2f7d4f">`)}${field(tr("Another colour"),`<input type="color" data-hue="own">`)}</div><div role="status"></div>`;
  tellHues(); (box.querySelector("[aria-pressed=true]")||box.querySelector("[data-act=huepick]")||box.querySelector("button")).autofocus=true; dock(box,b);
}
function tellHues(from){ // everything that shows the colour, but not the field it is being chosen in
  const v=hueNow(hueKey); if(!v) return;
  huesBox.querySelectorAll("[data-act=huepick]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===v)); huesBox.querySelectorAll("[data-hue]").forEach(el=>{if(el!==from){el.value=v; el.removeAttribute("aria-invalid");}});
  document.querySelectorAll(".hard").forEach(el=>{el.innerHTML=hard(...el.dataset.of.split(" ").map(hueNow));});
  put(huesBox.querySelector("[role=status]"),[...document.querySelectorAll(".hard")].find(el=>el.dataset.of.split(" ").includes(hueKey))?.innerHTML||"");
}
function hueSet(v,from){
  const b=hueButton(hueKey); if(!b||b.matches(":disabled")) return huesBox.hidePopover(); const el=b.parentNode.querySelector("input");
  if(el.value!==v){
    el.value=v; b.firstChild.style.background=v; b.setAttribute("aria-label",`${b.parentNode.querySelector(".lab").textContent}: ${v}`);
    let e=b; while(e&&!e._html) e=e.parentElement; if(e) e._html="";  // it shows something else now than what was painted: put() must not take it for the same
    el.dispatchEvent(new Event("input",{bubbles:true}));
  }
  tellHues(from);
}
document.addEventListener("input",e=>{const el=e.target; if(!el.dataset.hue) return; const v=hexOf(el.value); el.setAttribute("aria-invalid",!v); if(v&&el.value.trim().length>5) hueSet(v,el);});  // #2f7 may still become #2f7d4f
document.addEventListener("change",e=>{if(e.target.dataset.hue==="code"){const v=hexOf(e.target.value); v?hueSet(v):tellHues();}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.dataset?.hue==="code"){e.preventDefault(); const v=hexOf(e.target.value); if(v){hueSet(v); huesBox.hidePopover();}}});
document.addEventListener("toggle",e=>{
  if(e.target.id!=="hues"||e.newState!=="closed") return; keepHue();
  const a=document.activeElement; if(a===document.body||huesBox.contains(a)) hueButton(hueKey)?.focus({preventScroll:true});  // the page may have painted the button anew
},true);
window.addEventListener("hashchange",()=>huesBox?.matches(":popover-open")&&huesBox.hidePopover());

const craftActs={
  hue:openHues, huepick:b=>hueSet(b.dataset.v),
  choose:b=>{const k=b.dataset.v, again=()=>document.querySelector(`[data-k="c${k}"]`)?.focus(); chooser(k,b.dataset.now,v=>{
    if(page==="quick"){Q[k]=v; b.outerHTML=choice(k,v); askAuto();} else if(page==="films"){DRAFT.style=O.looks[v]||""; paintBrief();}
    else if(k==="look"){if(v) change(()=>F.style=O.looks[v]);} else change(()=>scene()[k]=v); again();});},
  chosen:b=>{$("#dialog").close(); chosen(b.dataset.v);},
  hear:b=>hear(b.dataset.f),
};

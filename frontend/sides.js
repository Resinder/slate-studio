"use strict";
// A person from every side: from the left, from behind, from above… As they are usually, above the looks of the entry, and again inside each look (looks.js). Kept at once, without the Save button of the entry.
const SIDE_NAMES={quarter:tr("Three quarters"),left:tr("Facing left"),right:tr("Facing right"),back:tr("From behind"),above:tr("From above"),below:tr("From below"),face:tr("Face, close"),profile:tr("Face from the side")};
const SIDE_MARKED={close:tr("The face is a little different. Is this them?"),other:tr("This does not look like them. No scene uses it until you say that it is them."),old:tr("Their picture has changed since. Draw this side again, so that it fits.")};
const personSides=(e,look="")=>e.pictures.filter(p=>p.role in SIDE_NAMES&&(p.look||"")===look);
const sideLacks=(e,look="")=>{const have=personSides(e,look); return Object.keys(SIDE_NAMES).filter(r=>{const p=have.find(p=>p.role===r); return !p||p.mark==="old";});};  // as missing() in backend/sides.py
const sideAt=()=>{const [look,role]=(E.side||":").split(":"); return {look,role,p:personSides(E,look).find(p=>p.role===role)};};
function sidePart(look=""){  // E.side: the open one as "look:role"
  const l=E.looks.find(l=>l.id===look), front=l?l.file:E.image; if(!E.id||E.kind!=="person"||!front) return "";
  const off=E.working?" disabled":"", have=personSides(E,look), lacks=sideLacks(E,look), busy=E.working==="sides"&&E.drawing?.look===look, again=can("references"), at=sideAt(), open=at.role&&at.look===look, name=SIDE_NAMES[at.role];
  const pic=(p,big)=>`<span class="pic">${p?`<img src="${esc(url(big?p.file:p.small))}" alt="" loading="lazy">`:icon("plus")}</span>`, mark=p=>["agreed","same"].includes(p.mark)?"":lookMark(p);
  const tiles=Object.keys(SIDE_NAMES).map(r=>{const p=have.find(p=>p.role===r); return `<button type="button" class="open" data-act="sideopen" data-id="${look}:${r}" data-k="side${look}:${r}" aria-expanded="${!!open&&at.role===r}"${off}>${pic(p)}<b>${SIDE_NAMES[r]}</b>${p?mark(p):""}</button>`;}).join("");
  const others=E.looks.filter(x=>x.file&&x.id!==look&&!personSides(E,x.id).length);
  const panel=!open?"":`<div class="lookopen" role="group" aria-label="${name}">${at.p?`<div class="lookpair"><div>${lookPic({file:front},true)}<p class="dust small">${tr("From the front")}</p></div><div>${pic(at.p,true)}<p class="small">${name}</p></div></div>${lookMark(at.p)}${SIDE_MARKED[at.p.mark]?`<p class="dust small">${SIDE_MARKED[at.p.mark]}</p>`:""}`:`<p class="dust small">${tr("There is no picture of this side yet. Use your own, or let Slate Studio draw it from the front.")}</p>`}
      <div class="tools">${at.p?`<button type="button" class="quiet" data-act="sidedrop"${off}>${icon("trash")}${tr("Remove")}</button>`:""}<button type="button" data-act="sidephoto" data-k="sidephoto"${off}>${icon("upload")}${tr("Use a photo")}</button>${again?`<button type="button" data-act="sidedraw" data-k="sidedraw"${off}>${icon(at.p?"redo":"spark")}${busy?tr("Drawing…"):at.p?tr("Draw again"):tr("Draw it")}</button>`:""}${["close","other"].includes(at.p?.mark)?`<button type="button" data-act="sideagreed"${off}>${icon("check")}${tr("This is them")}</button>`:""}</div>
      ${others.length?field(tr("Or one of the looks that is really this side"),`<select data-side="from"${off}>${opt("",tr("Choose"),"")}${others.map(x=>opt(x.id,x.name,"")).join("")}</select>`):""}<input type="file" name="sidefile" accept="${ACCEPT.image}" aria-label="${tr("A photo of this side")}" hidden></div>`;
  const inner=`<p class="dust small">${tr("A scene that shows them from a side is drawn from that picture, so the back of the coat and the line of the nose stay the same in the whole film.")}</p>
    <div class="lookgrid sides"><div class="open">${lookPic({file:front,small:l?l.small:E.small})}<b>${tr("From the front")}</b></div>${tiles}</div>${panel}
    ${again?lacks.length||busy?`<div class="tools"><button type="button" class="${E.working||!lacks.length?"":"primary"}" data-act="sidesdraw" data-v="${look}" data-k="sidesdraw${look}"${off}>${icon("spark")}${busy?(E.drawing.n?tr("Drawing {n} of {all}…",{n:E.drawing.n,all:E.drawing.all}):tr("Drawing…")):lacks.length===1?tr("Draw the missing side"):tr("Draw the {n} missing sides",{n:lacks.length})}</button>${busy&&E.drawing.job?`<button type="button" class="quiet" data-act="sidesstop" data-k="sidesstop">${tr("Stop")}</button>`:""}</div>`:"":needs(tr("Drawing these"),"FLUX.2 klein")}`;
  return l?`<div class="sidesin"><h4>${tr("This look from every side")}</h4>${inner}</div>`:`<section class="looks person" aria-label="${tr("From every side")}"><h3>${tr("From every side")}</h3>${inner}</section>`;
}
const freshSides=async mine=>{await loadKept(); const e=kept.find(e=>e.id===mine.id); if(e) looked(mine,e);};  // also what was there before something went wrong
const drawSides=(look,roles)=>working("sides",async mine=>{
  mine.drawing={look}; const show=()=>{if(E===mine) paintEntry();};
  try{const job=await api(`/library/${mine.id}/sides`,{look,roles}); mine.drawing.job=job.job_id; show();
    looked(mine,await jobDone(job,j=>{const [n,all]=j.sides||[]; if(!n||n===mine.drawing.n) return; Object.assign(mine.drawing,{n,all}); if(n>1) freshSides(mine).then(show,()=>{}); else show();}));
  }catch(e){await freshSides(mine).catch(()=>{}); throw e;}finally{mine.drawing=null;}
});
const sideSent=async (mine,to,...more)=>looked(mine,await api(`/library/${mine.id}/${to}`,...more));
document.addEventListener("change",e=>{
  const el=e.target; if(!E||!el.closest("#dialog")) return;
  if(el.name==="sidefile"&&el.files[0]){const {look,role}=sideAt(), f=new FormData(); f.append("file",el.files[0]); f.append("role",role); f.append("look",look); working("photo",mine=>sideSent(mine,"photos",f));}
  if(el.dataset.side==="from"&&el.value){const {look,role}=sideAt(), from=el.value; working("photo",mine=>sideSent(mine,`looks/${from}/side`,{role,of:look}));}
});
const sideActs={
  sideopen:b=>{const id=b.dataset.id; E.side=E.side===id?"":id; paintEntry(); $("#dialog .sides+.lookopen")?.scrollIntoView({block:"nearest"});},
  sidephoto:()=>$("#dialog [name=sidefile]").click(), sidesdraw:b=>drawSides(b.dataset.v,[]), sidedraw:()=>{const {look,role}=sideAt(); drawSides(look,[role]);},
  sidesstop:b=>{b.disabled=true; if(E.drawing?.job) api("/cancel/"+E.drawing.job,{}).catch(oops);},
  sideagreed:()=>working("photo",mine=>sideSent(mine,`sides/${sideAt().p.id}`,{agreed:true})), sidedrop:()=>working("drop",mine=>sideSent(mine,`sides/${sideAt().p.id}`,undefined,"DELETE")),
};

// ---- a picture that was made or found elsewhere, for somebody who is in the library already ----
let given=null;  // {file,who,look,role,url}
async function giveTo(file){
  try{await loadKept();}catch(e){return oops(e);}
  const all=inTurn(kept.filter(e=>e.kind!=="voice"&&e.image),ORDERS,"kept").sort((a,b)=>(a.kind!=="person")-(b.kind!=="person")); if(!all.length) return toast(tr("Nobody in your library has a picture yet. Keep this one first."));
  const d=$("#dialog"); if(d.open) return; given={file,all,who:all[0].id,look:"",role:"",url:URL.createObjectURL(file)}; d.className="offer"; d.onclose=()=>{URL.revokeObjectURL(given.url); given=null; d.innerHTML="";}; paintGiven(); d.showModal(); d.querySelector("select").focus();
}
function paintGiven(){
  const d=$("#dialog"), g=given, e=g.all.find(e=>e.id===g.who), person=e.kind==="person", at=document.activeElement?.dataset?.give, there=person&&g.role&&personSides(e,g.look).some(p=>p.role===g.role);
  d.innerHTML=`<div class="shead"><h2>${tr("Whose picture is this?")}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div><img src="${g.url}" alt=""><form id="give">
    ${field(tr("In the library"),`<select data-give="who">${g.all.map(x=>opt(x.id,x.name,g.who)).join("")}</select>`)}
    ${person?field(tr("What it shows"),`<select data-give="role">${opt("",tr("Another look: clothes, hair, a wound"),g.role)}${Object.entries(SIDE_NAMES).map(([k,n])=>opt(k,n,g.role)).join("")}</select>`):""}
    ${g.role&&person?e.looks.some(l=>l.file)?field(tr("Of which look"),`<select data-give="look">${opt("",tr("Usual"),g.look)}${e.looks.filter(l=>l.file).map(l=>opt(l.id,l.name,g.look)).join("")}</select>`):"":field(tr("Name"),`<input type="text" name="given" maxlength="60" required value="${esc(g.name??"")}" placeholder="${person?tr("With a cut above the eye"):tr("In the snow")}">`)}
    ${there?`<p class="note small">${tr("There is a picture of this side already. This one takes its place.")}</p>`:""}<div class="end"><button class="primary">${tr("Add it")}</button></div></form>`;
  if(at) d.querySelector(`[data-give=${at}]`)?.focus();
}
document.addEventListener("input",e=>{if(given&&e.target.name==="given") given.name=e.target.value;});
document.addEventListener("change",e=>{const k=e.target.dataset?.give; if(!given||!k) return; given[k]=e.target.value; if(k==="who") given.look=""; paintGiven();});
async function giveGo(){
  const form=$("#give"), g=given, who=g.all.find(x=>x.id===g.who), side=who.kind==="person"&&g.role, f=new FormData(), b=form.querySelector(".primary"); b.disabled=true;
  f.append("file",g.file); if(side){f.append("role",g.role); f.append("look",g.look);} else f.append("name",g.name.trim());
  try{const had=who.looks.map(l=>l.id), got=await api(`/library/${who.id}/photos`,f); await loadKept(); if(page==="library") paintKept(); if(given!==g) return; await closed(); openEntry(got.id); if(side) E.side=`${g.look}:${g.role}`; if(!side||g.look) E.open=side?g.look:got.looks.find(l=>!had.includes(l.id))?.id||""; paintEntry(); $("#dialog .lookopen")?.scrollIntoView({block:"nearest"});}
  catch(x){b.disabled=false; oops(x);}
}

"use strict";
// What happened to somebody stays with them: a cut, sweat, a torn shirt begins in one scene, changes in later ones and is over in another (backend/marks.py).
// A cast member keeps its marks: [{id, stays, steps: [{scene, words, look}]}]; a step without words and look is the end. What holds in a scene is worked out here too, so that the storyboard shows it before it is saved.
const stepsOf=m=>m.steps.map(x=>({...x,n:F.scenes.findIndex(s=>s.id===x.scene)})).filter(x=>x.n>=0).sort((a,b)=>a.n-b.n);
const holding=(c,i)=>(c.marks||[]).map(m=>{const x=stepsOf(m).filter(x=>x.n<=i).at(-1); return x&&(x.words||x.look)?{...x,id:m.id}:null;}).filter(Boolean);
const lookName=(c,id)=>c.looks?.find(l=>l.id===id)?.name||"", stepSays=(c,x)=>[x.words,lookName(c,x.look)].filter(Boolean).join(", ");
const stayed=s=>{const i=F.scenes.indexOf(s); return F.cast.filter(c=>c.marks?.length&&s.cast.includes(c.id)).map(c=>({c,has:holding(c,i),off:!!s.unmarked?.includes(c.id)})).filter(x=>x.has.length);};
const stayLook=(s,c)=>stayed(s).filter(x=>x.c===c&&!x.off).flatMap(x=>x.has).filter(x=>x.look).sort((a,b)=>a.n-b.n).at(-1)?.look||"";  // of two looks the later one, as marks.settle has it

// ---- on the card, in the scene and under Cast ----
const staysCard=s=>stayed(s).filter(x=>!x.off).map(({c,has})=>{const text=has.map(x=>stepSays(c,x)).join("; "), fresh=has.some(x=>x.scene===s.id);
  return `<span class="stays${fresh?" fresh":""}" title="${esc(nameless(c)+": "+text)}">${icon("plaster")}<span><b>${esc(nameless(c))}</b>${fresh?` <em>${tr("new")}</em>`:""} ${esc(text)}</span></span>`;}).join("");
const stayRow=(c,m,text,small)=>`<button type="button" class="mine stay" data-act="stay" data-id="${c.id}" data-v="${m}" data-k="stay${c.id}${m}">${icon("plaster")}<span>${esc(text)}<small>${esc(small)}</small></span>${icon("pen")}</button>`;
const staysHere=s=>{const all=stayed(s); return !s.cast.length?"":`<span class="lab">${tr("What happened to them")}</span>`
  +all.map(({c,has,off})=>(off?"":has.map(x=>stayRow(c,x.id,`${nameless(c)}: ${stepSays(c,x)}`,x.scene===s.id?tr("Begins in this scene"):tr("Since scene {n}",{n:x.n+1}))).join(""))
    +check(`data-free="${c.id}" data-k="free${c.id}"`,off,tr("Before it happened to {name}",{name:esc(nameless(c))}),tr("Nothing of it shows in this scene. For a memory, for example."))).join("")
  +`<div class="tools"><button type="button" data-act="stay" data-id="" data-v="" data-k="stayadd">${icon("plus")}${tr("Something happens here that stays")}</button></div>`;};
const staysMember=c=>`<span class="lab">${tr("What happened stays")}</span>`+(c.marks||[]).map(m=>{const x=stepsOf(m); return x.length?stayRow(c,m.id,x.map(x=>`${x.n+1}: ${stepSays(c,x)||tr("over")}`).join(" → "),m.stays?tr("By scene. It goes on in the next episode"):tr("By scene")):"";}).join("")
  +(F.scenes.length?`<div class="tools"><button type="button" data-act="stay" data-id="${c.id}" data-v="" data-k="stayadd${c.id}">${icon("plus")}${tr("Add a wound, dirt, a tear…")}</button></div>`:"");
const staysFind=()=>F.mode==="edit"||!F.cast.some(c=>c.name.trim())||!F.scenes.some(s=>s.visual)?"":`<button type="button" class="full" data-act="stayfind" data-k="stayfind">${icon("spark")}${tr("Let the writer find what stays")}</button><p class="dust small">${tr("A cut, sweat or a torn shirt then shows in every scene after it, until it is over. You can change all of it.")}</p>`;
document.addEventListener("input",e=>{const id=e.target.dataset?.free; if(id) change(()=>{const s=scene(), off=(s.unmarked||[]).filter(x=>x!==id); s.unmarked=e.target.checked?[...off,id]:off;});});

// ---- the dialog: one of them, from scene to scene ----
let STAY=null;                       // {fid, who:[ids to choose from], c, id, stays, steps:[{scene,words,look,over}], course:[what a ready one becomes later]}
const readyName=r=>r.names?.[SPEAKS.lang]||r.name;
function stayDialog(cid,mid){
  const s=scene(), who=cid?[cid]:F.cast.filter(c=>s.cast.includes(c.id)).map(c=>c.id), c=F.cast.find(c=>c.id===who[0]), m=c.marks?.find(m=>m.id===mid), d=$("#dialog"), first=s||F.scenes.find(s=>s.cast.includes(c.id))||F.scenes[0];
  STAY={fid:F.fid,who,c:c.id,id:m?.id||"",stays:m?m.stays:false,steps:m?stepsOf(m).map(({scene,words,look})=>({scene,words,look,over:!words&&!look})):[{scene:first.id,words:"",look:"",over:false}],course:[]};
  d.className="staying"; d.innerHTML=""; d._html=null; d.returnValue=""; stayPaint();
  d.oninput=e=>{const {stay,n}=e.target.dataset; if(!stay) return; if(stay==="stays") STAY.stays=e.target.checked; else STAY.steps[n][stay]=e.target.value; stayCheck();};
  d.onclose=()=>{const x=STAY; STAY=null; d.oninput=null; d.className=""; if(d.returnValue==="yes"&&F?.fid===x.fid&&!busy()) stayKeep(x);};
  d.showModal(); d.querySelector("[data-stay=words]")?.focus();
}
function stayPaint(){
  const c=F.cast.find(c=>c.id===STAY.c), {steps}=STAY, ready=O.marks_ready.filter(r=>r.kind===c.kind), one=(attrs,label,ctl)=>ctl.replace(/^<(\w+)/,`<$1 ${attrs} aria-label="${label}"`);
  const row=(x,n)=>`<li>${one(`data-stay="scene" data-n="${n}" data-k="from${n}"`,tr("From scene"),`<select>${F.scenes.map((s,i)=>opt(s.id,`${tr("Scene")} ${i+1}${s.visual?": "+s.visual.slice(0,50):""}`,x.scene)).join("")}</select>`)}
    ${x.over?`<span class="over">${tr("From here on it is over")}</span>`:one(`data-stay="words" data-n="${n}" data-k="words${n}"`,tr("What we see"),`<textarea rows="2" maxlength="200" placeholder="${esc(tr("What, where on the body, how bad"))}">${esc(x.words)}</textarea>`)}
    ${n?`<button type="button" class="icon quiet" data-act="stepdrop" data-v="${n}" data-k="off${n}" aria-label="${tr("Remove")}" title="${tr("Remove")}">${icon("x")}</button>`:"<span></span>"}
    ${x.over||!c.looks?.length?"":one(`data-stay="look" data-n="${n}" data-k="look${n}" class="shows"`,tr("Shown with the look"),`<select>${opt("",tr("Only in words"),x.look)}${c.looks.map(l=>opt(l.id,tr("Shown with the look: {name}",{name:l.name}),x.look)).join("")}</select>`)}</li>`;
  put($("#dialog"),`<h2>${tr("What happened stays")}</h2><p class="dust">${tr("It shows in every scene from here on, until it changes or is over.")}</p><form method="dialog">
    ${STAY.who.length>1&&!STAY.id?`<div class="chips" role="group" aria-label="${tr("Who or what")}">${STAY.who.map(id=>F.cast.find(c=>c.id===id)).map(x=>chip("staywho",x.id,x===c,mini(x),nameless(x))).join("")}</div>`:`<p><b>${esc(nameless(c))}</b></p>`}
    ${!STAY.id&&ready.length?`<div class="chips" role="group" aria-label="${tr("Ready ones")}">${ready.map((r,n)=>`<button type="button" class="chip" data-act="stayready" data-v="${n}" data-k="ready${n}" aria-pressed="${steps[0].words===r.steps[0]}">${esc(readyName(r))}</button>`).join("")}</div>`:""}
    <ol class="steps">${steps.map(row).join("")}</ol>
    <div class="tools"><button type="button" data-act="stepadd" data-v="" data-k="stepadd">${icon("plus")}${tr("It looks different later")}</button><button type="button" data-act="stepadd" data-v="over" data-k="stepover">${icon("check")}${tr("It is over later")}</button></div>
    ${check(`data-stay="stays" data-k="stays"`,STAY.stays,tr("It goes on in the next episode"),tr("For what does not heal in a few days, in a series."))}
    <div class="end">${STAY.id?`<button type="button" class="quiet" data-act="staydrop" data-k="staydrop">${icon("trash")}${tr("Delete")}</button>`:""}<button type="button" data-act="stayshut" data-k="stayshut">${tr("Cancel")}</button><button class="primary" value="yes" data-k="stayyes">${tr("Use it")}</button></div></form>`); stayCheck();
}
function stayCheck(){ // the browser says what is missing, at the field itself
  const at=STAY.steps.map(x=>x.scene);
  document.querySelectorAll("#dialog [data-stay=scene]").forEach((el,n)=>el.setCustomValidity(at.indexOf(at[n])<n?tr("Another step begins in this scene already."):""));
  document.querySelectorAll("#dialog [data-stay=words]").forEach(el=>{const x=STAY.steps[el.dataset.n]; el.setCustomValidity(x.words.trim()||x.look?"":tr("Say what we see."));});
}
function stayKeep(x){
  change(()=>{const c=F.cast.find(c=>c.id===x.c), mark={id:x.id||newId(),stays:x.stays,steps:x.steps.map(({scene,words,look,over})=>({scene,words:over?"":words.trim(),look:over?"":look}))}; if(!c) return;
    c.marks=x.id?c.marks.map(m=>m.id===x.id?mark:m):[...(c.marks||[]),mark];});
}
async function stayFind(){
  if(atWork()) return; const {fid}=F, now=c=>JSON.stringify(c.marks||[]); let got, was; thinking={fid,text:tr("The writer is looking for what stays…")}; paint();
  try{await settle(); was=new Map(F.cast.map(c=>[c.id,now(c)])); got=await jobDone(await api(`/film/${fid}/stays`,{}));}catch(e){oops(e);}
  thinking=null; if(page==="film") paint(); if(!got) return;
  if(page!=="film"||F.fid!==fid) return toast(tr("The writer is ready, but you left the film. Nothing was changed."));
  if(busy()) return toast(tr("The film is rendering now, so nothing was changed. Ask again when it is done."));
  const fresh=F.cast.filter(c=>got.marks[c.id]&&now(c)===was.get(c.id)&&JSON.stringify(got.marks[c.id])!==now(c)); if(!fresh.length) return toast(tr("The writer found nothing new that stays."));  // what was changed by hand meanwhile stays
  change(()=>{for(const c of fresh) c.marks=got.marks[c.id]; for(const s of F.scenes) s.unmarked=[...new Set([...(s.unmarked||[]),...(got.unmarked[s.id]||[]).filter(id=>fresh.some(c=>c.id===id))])];});
  toast(tr("Found for {names}. The storyboard shows it.",{names:new Intl.ListFormat(SPEAKS.lang).format(fresh.map(nameless))}),"undo",tr("Undo"));
}
const stayActs={
  stay:b=>stayDialog(b.dataset.id,b.dataset.v), stayfind:stayFind, stayshut:()=>$("#dialog").close(),
  staywho:b=>{const kind=id=>F.cast.find(c=>c.id===id).kind, other=kind(STAY.c)!==kind(b.dataset.id); STAY.c=b.dataset.id; for(const x of STAY.steps) x.look=""; if(other&&STAY.course.length){STAY.course=[]; STAY.steps=[{...STAY.steps[0],words:""}];} stayPaint();},
  stayready:b=>{const r=O.marks_ready.filter(r=>r.kind===F.cast.find(c=>c.id===STAY.c).kind)[b.dataset.v]; STAY.steps=[{...STAY.steps[0],words:r.steps[0]}]; STAY.course=r.steps.slice(1); STAY.stays=r.stays; stayPaint();},
  stepadd:b=>{const {steps,course}=STAY, over=b.dataset.v==="over", last=Math.max(...steps.map(x=>F.scenes.findIndex(s=>s.id===x.scene))), later=F.scenes.slice(last+1); if(!later.length) return toast(tr("There is no scene after the last step."));
    steps.push({scene:(later.find(s=>s.cast.includes(STAY.c))||later[0]).id,words:over?"":course.shift()||"",look:"",over}); stayPaint(); $(`#dialog [data-k="from${steps.length-1}"]`).focus();},
  stepdrop:b=>{STAY.steps.splice(b.dataset.v,1); stayPaint(); $("#dialog [data-k=stepadd]").focus();},
  staydrop:()=>{const {c,id}=STAY; $("#dialog").close(); change(()=>{const x=F.cast.find(x=>x.id===c); x.marks=x.marks.filter(m=>m.id!==id);}); toast(tr("Deleted."),"undo",tr("Undo"));},
};

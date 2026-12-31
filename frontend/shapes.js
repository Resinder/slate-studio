"use strict";
// ================= the film in the shapes of other platforms: what each scene shows there, seen before a version is made, and moved by hand =================
// A shot has one place in each shape: the crops of the scene that begins it, else where the server finds its faces (export.placed).
let SEE=null;                                              // {shape: 9x16, id: the scene, fit: all of the picture is seen, r: its width / height, auto: {shape and scene: place}, now: where the picture is while it is moved} while the window is open
const seeShapes=()=>Object.values(Object.values(O.platforms).filter(p=>!alike(p)).reduce((all,p)=>{(all[p.shape]??={shape:p.shape,w:p.w,h:p.h,names:[]}).names.push(p.name); return all;},{}));
const seeScene=()=>F.scenes.find(s=>s.id===SEE.id);
const seeHead=s=>{let i=F.scenes.indexOf(s); while(i>0&&F.scenes[i].continues) i--; return F.scenes[i];};
const seePlace=s=>{const h=seeHead(s); return SEE.now&&seeHead(seeScene())===h?SEE.now:h.crops?.[SEE.shape]||SEE.auto[SEE.shape+h.id]||[.5,.5];};
const seeButton=()=>F.file&&F.built&&!busy()&&seeShapes().length?`<button type="button" class="wide intime" data-act="shapesee" data-k="shapesee" aria-haspopup="dialog">${icon("frame")}${tr("How it looks in other shapes")}</button>`:"";
function seeOpen(b){
  const back=!!b.closest("dialog"); if(!F.built||busy()) return toast(tr("Update the film first, then you see it in other shapes.")); if(rolling) roll(false);
  const all=seeShapes(), want=back&&EX.to.map(k=>O.platforms[k].shape).find(k=>all.some(x=>x.shape===k)), s=!back&&scene()||F.scenes[Math.max(0,starts().findLastIndex(a=>a<=T+.001))], d=$("#dialog");
  const f=SEE={shape:want||all[0].shape,id:s.id,fit:back&&EX.look==="fit",r:0,auto:{},now:null};
  d.className="export insee"; d._html=null; d.innerHTML=`<div class="shead">${back?`<button type="button" class="icon quiet" data-act="seeback" aria-label="${tr("Back to Export")}">${icon("left")}</button>`:""}<h2>${tr("How it looks in other shapes")}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div>
    <div class="shapes" id="seeshapes" role="group" aria-label="${tr("Shapes")}"></div>
    <div class="layfield"><div class="lay${f.fit?" whole":""}" hidden><img alt="" draggable="false"><img alt="${tr("All of the picture")}" draggable="false"><button type="button" class="part" aria-describedby="seehint"><span class="words"></span></button></div></div>
    <div class="seesay"><p class="dust small" id="seehint" role="status">${tr("Loading…")}</p>${f.fit?"":`<button type="button" data-act="seeauto" disabled>${tr("Place it by itself again")}</button>`}</div>
    <div id="seestrip" role="group" aria-label="${tr("Scenes")}"></div>`;
  const [behind,img]=d.querySelectorAll(".lay img");
  img.onload=()=>{if(SEE!==f) return; behind.src=img.src; f.r=img.naturalWidth/img.naturalHeight; d.querySelector(".lay").hidden=false; seePaint();};
  img.onerror=()=>{if(SEE===f) $("#seehint").textContent=tr("This picture cannot be shown. Is the file still there?");};
  d.onclose=()=>{seeKeep(); SEE=null; d.className=""; d.innerHTML=""; d.onclose=null;}; if(!d.open) d.showModal(); seeLook(); seeAuto();
}
function seeLook(){ // another scene or shape: its picture and its words, at the play head when that stands in it, else in its middle: at the start words are not there yet
  const s=seeScene(), i=F.scenes.indexOf(s), t=plays(s), len=span(s,i), o=T-starts()[i], at=o>.05&&o<=len?o:len/2, d=$("#dialog"), img=d.querySelectorAll(".lay img")[1], src=`/film/${F.fid}/seen/${s.id}?at=${(first(t,i)+at).toFixed(2)}&v=${encodeURIComponent(t.clip)}`;
  if(img.getAttribute("src")!==src) img.src=src; d.querySelector(".words").style.backgroundImage=`url("/film/${F.fid}/letters?shape=${SEE.shape}&at=${(starts()[i]+at).toFixed(2)}&v=${encodeURIComponent(F.file)}")`; seePaint();
}
async function seeAuto(){ // where the faces are, shot by shot, the one that is open first
  const f=SEE, {shape}=f; if(f.fit) return;
  for(const {id} of new Set([seeScene(),...F.scenes].map(seeHead))){
    if(f.auto[shape+id]) continue; let at=[.5,.5]; try{({at}=await api(`/film/${F.fid}/place/${id}?shape=${shape}`));}catch{} // no answer: the middle, as the server does without faces
    if(SEE!==f) return; f.auto[shape+id]=at; if(f.shape!==shape) return; seePaint();
  }
}
function seePart(){ // what the version shows, in parts of the picture
  const {w,h}=seeShapes().find(x=>x.shape===SEE.shape), a=w/h; if(SEE.fit) return {ar:a,x:0,y:0,w:1,h:1,free:false};
  const r=SEE.r||F.size[0]/F.size[1], pw=Math.min(1,a/r), ph=Math.min(1,r/a), [x,y]=seePlace(seeScene()); return {ar:r,x:x*(1-pw),y:y*(1-ph),w:pw,h:ph,free:true};
}
function seePaint(){
  const d=$("#dialog"), {ar,x,y,w,h,free}=seePart(), box=d.querySelector(".lay"), part=d.querySelector(".part"), s=seeScene(), own=!!(SEE.now||seeHead(s).crops?.[SEE.shape]);
  put($("#seeshapes"),seeShapes().map(p=>{const u=20/Math.max(p.w,p.h); return `<button type="button" data-act="seeshape" data-v="${p.shape}" data-k="see${p.shape}" aria-pressed="${p.shape===SEE.shape}"><i style="width:${p.w*u}px;height:${p.h*u}px"></i>${esc(p.names.join(", "))}</button>`;}).join(""));
  box.parentElement.style.setProperty("--ar",ar); box.classList.toggle("free",free); part.style.cssText=`left:${x*100}%;top:${y*100}%;width:${w*100}%;height:${h*100}%`; part.disabled=!free;
  part.ariaLabel=free?tr("The part that is seen: {x}% from the left, {y}% from the top",{x:Math.round(x*100),y:Math.round(y*100)}):tr("The part that is seen");
  put($("#seestrip"),F.scenes.map((s,i)=>{
    const at=seePlace(s).map(v=>v*100+"%").join(" "), hand=!SEE.fit&&!!seeHead(s).crops?.[SEE.shape], name=tr("Scene {n}",{n:i+1});
    return `${i&&s.continues?"":`${i?"</span>":""}<span class="seeshot${hand?" byhand":""}">`}<button type="button" data-act="seescene" data-id="${s.id}" data-k="see${s.id}" aria-pressed="${s.id===SEE.id}" aria-label="${hand?tr("{scene}, moved by you",{scene:name}):name}" style="aspect-ratio:${SEE.shape.replace("x","/")}">${thumb(s)?`<img src="${url(thumb(s))}" alt="" loading="lazy" style="object-fit:${SEE.fit?"contain":"cover"};object-position:${at}">`:""}</button>`;
  }).join("")+"</span>");
  if(!SEE.r) return; const joined=F.scenes.filter(x=>seeHead(x)===seeHead(s)).length>1, hint=$("#seehint"), again=d.querySelector("[data-act=seeauto]");
  const say=SEE.fit?tr("All of it is seen, before a blurred copy of itself."):!own?tr("The version shows the bright part. Drag it, or use the arrow keys."):joined?tr("You moved it here. The scenes of this shot move together."):tr("You moved it here.");
  if(hint.textContent!==say) hint.textContent=say; if(again) again.disabled=!own;
}
function seePut(x,y){ // the left and upper edge of what is seen
  const {w,h}=seePart(), [wx,wy]=seePlace(seeScene()), to=(at,size,was)=>size<.999?cap3(Math.max(0,Math.min(1,at/(1-size)))):was; SEE.now=[to(x,w,wx),to(y,h,wy)]; seePaint();
}
function seeKeep(){ // the hand is off it: one step that can be undone
  if(!SEE?.now) return; const at=SEE.now, h=seeHead(seeScene()), {shape}=SEE; SEE.now=null; if(String(h.crops?.[shape])!==String(at)) change(()=>{h.crops={...h.crops,[shape]:at};}); seePaint();
}
document.addEventListener("pointerdown",e=>{
  const box=SEE?.r&&!e.button&&e.target.closest?.(".lay.free"); if(!box) return; const f=SEE, all=box.getBoundingClientRect(), at=m=>[(m.clientX-all.left)/all.width,(m.clientY-all.top)/all.height], {x,y,w,h}=seePart(), [px,py]=at(e);
  const inside=px>=x&&px<=x+w&&py>=y&&py<=y+h, [dx,dy]=inside?[px-x,py-y]:[w/2,h/2], to=m=>{if(SEE!==f) return; const [a,b]=at(m); seePut(a-dx,b-dy);};  // beside it: it comes there
  e.preventDefault(); box.querySelector(".part").focus({preventScroll:true}); if(!inside) to(e); box.setPointerCapture(e.pointerId); box.onpointermove=to; box.onpointerup=box.onpointercancel=()=>{box.onpointermove=null; seeKeep();};
});
document.addEventListener("keydown",e=>{
  const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]; if(!by||!SEE?.r||!e.target.matches?.(".part")) return; e.preventDefault(); const {x,y}=seePart(), far=e.shiftKey?.1:.02; seePut(x+by[0]*far,y+by[1]*far);
});
for(const kind of ["keyup","focusout"]) document.addEventListener(kind,e=>{if(SEE?.now&&e.target.matches?.(".part")) seeKeep();});
const seeActs={
  shapesee:seeOpen, seeshape:b=>{SEE.shape=b.dataset.v; seeLook(); seeAuto();}, seescene:b=>{SEE.id=b.dataset.id; seeLook();},
  seeauto:()=>{const h=seeHead(seeScene()), {[SEE.shape]:_,...rest}=h.crops||{}; change(()=>{h.crops=rest;}); seePaint(); $("#dialog .part").focus();},
  seeback:async()=>{const d=$("#dialog"); seeKeep(); SEE=null; try{await settle();}catch(e){oops(e);} if(!d.open) return; d.className="export"; d.onclose=()=>{d.innerHTML="";}; paintExport(); $("#dialog [data-act=shapesee]")?.focus();},
};

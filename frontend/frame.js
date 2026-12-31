"use strict";
// How a photo or video of the user's own lies in the frame: turned, mirrored, and which part of it is seen. planner.lying says what is kept; film.py cuts it (placing) and shows all of it (uncut).
let framed=null;                                           // {id, photo, r: width / height of the file, z: how much closer it is seen, fit, turn, mirror, aim, was, whole: all of it is seen} while the window is open
const layOf=x=>({turn:x?.turn||0,mirror:!!x?.mirror,aim:x?.aim||null});
const photoLies=s=>layOf(s.photo&&s.own?s.placed?.[s.image]:null);
const frameButton=s=>swaps(s)&&(s.photo||s.state!=="new")?`<button type="button" class="wide intime" data-act="frame" data-k="frame" aria-haspopup="dialog"${busy()?" disabled":""}>${icon("turn")}${tr("Turn, mirror, choose the part")}</button>`:"";
function frameOpen(){
  const s=scene(), i=F.scenes.indexOf(s), t=s&&plays(s); if(!swaps(s)||busy()) return; if(rolling) roll(false);
  const own=!s.photo&&t, up=own&&t.better&&"fit" in t.better?t.better:null, lies=own?{...layOf(t),aim:(up||t).aim||null}:photoLies(s);  // "upright" keeps what was before it, see film.py by_user
  const o=T-starts()[i], len=span(s,i), at=own?first(t,i)+(o>=0&&o<=len?o:len/2):0, src=own?`/film/${F.fid}/uncut/${s.id}?at=${at.toFixed(2)}&v=${encodeURIComponent(t.clip)}`:url(s.image);
  const f=framed={id:s.id,photo:!own,r:0,z:1+(s.closer||0)/100,fit:(own?up?up.fit?.[0]:t.fit:s.fit)||"",...lies}; f.was=frameSays(f);
  const d=$("#dialog"); d.className="time lying"; d._html=null;
  d.innerHTML=`<h2>${tr("What the film shows of it")}</h2><form method="dialog"><div class="layfield"><div class="lay" hidden><img alt="" draggable="false"><img alt="${tr("All of the picture")}" draggable="false"><button type="button" class="part" data-k="part" aria-describedby="framehint"></button></div></div>
    <p class="dust small" id="framehint" role="status">${tr("Loading…")}</p>
    <div class="btnrow"><button type="button" data-act="frameturn" data-k="frameturn">${icon("turn")}${tr("Turn")}</button><button type="button" data-act="framemirror" data-k="framemirror">${icon("mirror")}${tr("Mirror")}</button></div>
    <div id="framefit"></div><p class="note small" id="frameback" hidden>${tr("Writing in the picture reads backwards now.")}</p>${up?`<p class="note small">${tr("The clip follows the faces now. What you choose here takes the place of that.")}</p>`:""}
    <div class="end"><button type="button" class="quiet" data-act="frameplain" data-k="frameplain" hidden>${tr("As the file came")}</button><button value="">${tr("Cancel")}</button><button class="primary" value="yes" id="framego" disabled>${tr("Use this")}</button></div></form>`;
  const [back,img]=d.querySelectorAll(".lay img");
  img.onload=()=>{if(framed!==f) return; f.r=img.naturalWidth/img.naturalHeight; back.src=img.src; d.querySelector(".lay").hidden=false; framePaint();};
  img.onerror=()=>{if(framed===f) $("#framehint").textContent=tr("This picture cannot be shown. Is the file still there?");}; img.src=src;
  d.returnValue=""; d.onclose=()=>{framed=null; d.className=""; d.innerHTML=""; if(d.returnValue==="yes") frameUse(f);}; d.showModal();
}
const frameSays=({fit,turn,mirror,aim})=>JSON.stringify({fit,turn,mirror,aim});
function frameUse(f){
  if(!f.photo) return render("place",f.id,frameSays(f)); const s=F.scenes.find(s=>s.id===f.id); if(!s) return;
  change(()=>{s.fit=f.fit; s.whole=f.whole; s.placed={...s.placed,[s.image]:{...(f.turn?{turn:f.turn}:{}),...(f.mirror?{mirror:true}:{}),...(f.aim?{aim:f.aim}:{})}}; if(s.state==="ok") s.state="stale";});
}
// Where the film's frame stands on the picture as it lies now, in parts of it. When all of it is shown: on the picture with its blurred copy. As film.py cuts it.
function framePart(){
  const f=framed, film=F.size[0]/F.size[1], r=f.turn%2?1/f.r:f.r, whole=f.fit?f.fit==="whole":F.mode==="edit"&&Math.max(r/film,film/r)>1.5, w0=whole?1:Math.min(1,film/r), h0=whole?1:Math.min(1,r/film), w=w0/f.z, h=h0/f.z;
  const [x,y]=!whole&&f.aim?[f.aim[0]*(1-w),f.aim[1]*(1-h)]:[.5*(1-w),.5*(1-h0)+.4*(h0-h)]; return {ar:whole?film:r,whole,x,y,w,h,free:!whole&&(w<.999||h<.999)};
}
function framePaint(){
  const f=framed, d=$("#dialog"), {ar,whole,x,y,w,h,free}=framePart(), box=d.querySelector(".lay"), part=d.querySelector(".part"), odd=f.turn%2;
  f.whole=whole; box.style.setProperty("--ar",ar); box.classList.toggle("whole",whole); box.classList.toggle("free",free);
  for(const img of box.querySelectorAll("img")) img.style.cssText=`width:${odd?"100cqh":"100cqw"};height:${odd?"100cqw":"100cqh"};transform:${f.mirror?"scaleX(-1) ":""}rotate(${f.turn*90}deg)`;
  part.style.cssText=`left:${x*100}%;top:${y*100}%;width:${w*100}%;height:${h*100}%`; part.disabled=!free; part.ariaLabel=free?tr("The part that is seen: {x}% from the left, {y}% from the top",{x:Math.round(x*100),y:Math.round(y*100)}):tr("The part that is seen");
  put($("#framefit"),inFrame(whole,"framefit"));
  const say=free?tr("The bright part is what the film shows. Drag it, or use the arrow keys."):whole?tr("All of it is seen, before a blurred copy of itself."):tr("It has the shape of the film, so all of it is seen. With “Closer” you can choose a part."), hint=$("#framehint"); if(hint.textContent!==say) hint.textContent=say;
  d.querySelector("[data-act=framemirror]").ariaPressed=f.mirror; $("#frameback").hidden=!f.mirror; $("#framego").disabled=frameSays(f)===f.was; d.querySelector("[data-act=frameplain]").hidden=!f.turn&&!f.mirror&&!f.aim;
}
function frameMove(x,y){ // the left and upper edge of what is seen
  const f=framed, {w,h}=framePart(), to=(at,size,was=.5)=>size<.999?cap3(Math.max(0,Math.min(1,at/(1-size)))):was; f.aim=[to(x,w,f.aim?.[0]),to(y,h,f.aim?.[1])]; f.fit="fill"; framePaint();
}
document.addEventListener("pointerdown",e=>{
  const box=framed?.r&&!e.button&&e.target.closest?.(".lay.free"); if(!box) return; const f=framed, all=box.getBoundingClientRect(), at=m=>[(m.clientX-all.left)/all.width,(m.clientY-all.top)/all.height], {x,y,w,h}=framePart(), [px,py]=at(e);
  const inside=px>=x&&px<=x+w&&py>=y&&py<=y+h, [dx,dy]=inside?[px-x,py-y]:[w/2,h/2], to=m=>{if(framed!==f) return; const [a,b]=at(m); frameMove(a-dx,b-dy);};  // beside it: it comes there
  e.preventDefault(); box.querySelector(".part").focus({preventScroll:true}); if(!inside) to(e); box.setPointerCapture(e.pointerId); box.onpointermove=to; box.onpointerup=box.onpointercancel=()=>{box.onpointermove=null;};
});
document.addEventListener("keydown",e=>{
  const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]; if(!by||!framed?.r||!e.target.matches?.(".part")) return; e.preventDefault(); const {x,y}=framePart(), far=e.shiftKey?.1:.02; frameMove(x+by[0]*far,y+by[1]*far);
});
const frameActs={
  frame:frameOpen, framefit:b=>{if(framed.r){framed.fit=b.dataset.v; framePaint();}},
  frameturn:()=>{const f=framed; if(!f.r) return; f.turn=(f.turn+(f.mirror?3:1))%4; if(f.aim) f.aim=[cap3(1-f.aim[1]),f.aim[0]]; framePaint();},  // clockwise as it is seen: the mirror comes after the turn
  framemirror:()=>{const f=framed; if(!f.r) return; f.mirror=!f.mirror; if(f.aim) f.aim=[cap3(1-f.aim[0]),f.aim[1]]; framePaint();},
  frameplain:()=>{Object.assign(framed,layOf()); framePaint(); $("#dialog [data-act=frameturn]").focus();},
};
// how a photo that is not rendered yet lies in the frame, as CSS for its picture
function lieStyle(s,whole){
  const {turn,mirror,aim}=photoLies(s); let [x,y]=!whole&&aim||[.5,.5]; if(mirror) x=1-x; for(let n=0;n<turn;n++) [x,y]=[y,1-x];  // back to the file as it came
  return `object-position:${x*100}% ${y*100}%`+(turn||mirror?`;inset:50% auto auto 50%;translate:-50% -50%;transform:${mirror?"scaleX(-1) ":""}rotate(${turn*90}deg)`:"")+(turn%2?";width:100cqh;height:100cqw":"");
}

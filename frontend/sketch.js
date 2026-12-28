"use strict";
// How a scene's picture is composed, drawn by hand: a few strokes, or the lines of a photo or a comic panel under them (backend/layout.py). A dialog of its own.
// Everybody has a colour; the server reads from the drawing itself who is where. What is saved is one picture, so a sketch that is opened again is a sheet to go on with.
const INKS=["#3c78c8","#d76e46","#46a55f","#aa50a0"], INK="#3a3a3a";  // stage.COLOURS; all else is grey
let SK=null;                                 // {s, sheet, photo:{img,people}, whole, who:[id], strokes:[{c,r,at}], pen, size, x, y}: places are parts of the frame, r and size parts of its longer side. c: a number of INKS, "ink" or "off"
const sketchpad=document.createElement("dialog"); sketchpad.id="sketching"; document.body.append(sketchpad);
const skp=q=>sketchpad.querySelector(q);
const sketchOf=s=>s.sketch&&!s.unsketch?s.sketch:null;
const mayStand=s=>F.cast.filter(c=>c.kind==="person"&&s.cast.includes(c.id)).map(c=>c.id);
const inkName=n=>{const c=F.cast.find(c=>c.id===SK.who[n]); return c?nameless(c):tr("Somebody");};

// ---- in the scene's panel ----
const sketchCard=s=>{const x=sketchOf(s); return `<button type="button" class="choice big" data-act="sketch" data-k="sketch" aria-haspopup="dialog"><span class="ex">${x?`<img src="${url(x.image)}" alt="">`:icon("pen")}</span><span class="txt"><small>${tr("Your sketch")}</small>${x?tr("The picture is composed like this"):tr("Draw it roughly, or use a photo or a comic panel")}</span></button>`
  +(x?`<div class="tools">${`<button type="button" data-act="sketchstage" data-k="sketchstage">${icon("person")}${tr("Place the people as in it")}</button>`}<button type="button" class="quiet" data-act="unsketch" data-k="unsketch">${icon("x")}${tr("Remove the sketch")}</button></div>`:"");};

// ---- the dialog ----
async function sketchOpen(){
  const s=scene(), was=sketchOf(s), who=was?[...was.who]:mayStand(s).slice(0,INKS.length); while(who.length<INKS.length) who.push("");
  if(was) for(const id of mayStand(s)) if(!who.includes(id)){const free=who.indexOf(""); if(free>=0&&!was.found.some(p=>p.colour===free)) who[free]=id;}
  const mine=SK={s:s.id,fid:F.fid,sheet:null,had:was?.found||[],photo:null,whole:false,who,strokes:[],pen:who[0]?0:"ink",size:.012,x:.5,y:.5,busy:false};
  sketchpad.innerHTML=`<div class="shead"><h2 id="sketchname">${tr("Sketch the picture")}</h2><button type="button" class="icon quiet" data-s="close" aria-label="${tr("Close")}">${icon("x")}</button></div>
    <p class="dust small" id="sketchhint">${tr("Draw roughly where everything is. Stick figures are enough. Give each person their own colour, and draw the place and the things in grey.")}<span class="sr"> ${tr("With the keyboard: the arrows move the pen, Space makes a dot, Shift and an arrow draws a line.")}</span></p>
    <div class="easel paper"><canvas tabindex="0" role="application" aria-label="${tr("Your sketch")}" aria-describedby="sketchhint"></canvas><i hidden></i></div>
    <div id="inks" class="chips" role="group" aria-label="${tr("Draw with")}"></div>
    <div class="easelbar">${slide(`name="size"`,tr("Pen"),1.2,.4,12,.4,"%")}<button type="button" class="quiet" data-s="undo">${icon("undo")}${tr("Undo")}</button><button type="button" class="quiet" data-s="clear">${icon("x")}${tr("Clear the sheet")}</button></div>
    <div class="tools"><button type="button" data-s="photo">${icon("picture")}${tr("Lay a photo or a comic panel under it")}</button><input type="file" accept="${ACCEPT.image}" aria-label="${tr("A photo or a comic panel")}" hidden></div>
    <div id="panelsays"></div><p class="dust small easelsays" role="status"></p>
    <div class="end drawnend"></div>
    <div class="end leaveend" hidden><button type="button" data-s="stay">${tr("Keep drawing")}</button><button type="button" class="stop" data-s="leave">${tr("Close without it")}</button></div>`;
  const c=skp("canvas"), [w,h]=F.size, k=1280/Math.max(w,h); c.width=Math.round(w*k); c.height=Math.round(h*k); skp(".easel").style.setProperty("--shape",w/h);
  skp("input[type=file]").onchange=e=>{const f=e.target.files[0]; e.target.value=""; if(f) sketchPhoto(f);};
  if(was){const img=new Image(); img.src=url(was.image); try{await img.decode(); if(SK===mine) mine.sheet=img;}catch{if(SK===mine) toast(tr("The sketch from before cannot be shown."));}}
  if(SK!==mine) return; sketchPaint(); sketchForm(); sketchpad.showModal(); c.focus();
}
const laidAt=(img,whole,c)=>{const k=(whole?Math.min:Math.max)(c.width/img.naturalWidth,c.height/img.naturalHeight), w=img.naturalWidth*k, h=img.naturalHeight*k; return [(c.width-w)/2,(c.height-h)/2,w,h];};
function foundNow(){ // whom the pose reader saw, in shares of the frame
  const p=SK.photo, c=skp("canvas"); if(!p) return SK.had; const [x,y,w,h]=laidAt(p.img,SK.whole,c);
  return p.people.map(f=>({...f,x:(x+f.x*w)/c.width,y:(y+f.y*h)/c.height,size:f.size*h/c.height,joints:f.joints.map(j=>j&&[(x+j[0]*w)/c.width,(y+j[1]*h)/c.height])})).filter(f=>f.x>-.1&&f.x<1.1&&f.y>-.3&&f.y<1.1);
}
function sketchPaint(){
  const c=skp("canvas"), g=c.getContext("2d"), {width:w,height:h}=c, long=Math.max(w,h); g.globalCompositeOperation="source-over"; g.fillStyle="#fff"; g.fillRect(0,0,w,h);
  if(SK.sheet) g.drawImage(SK.sheet,...laidAt(SK.sheet,true,c));
  if(SK.photo){
    g.drawImage(SK.photo.img,...laidAt(SK.photo.img,SK.whole,c)); g.globalCompositeOperation="lighten";  // black lines take the colour, white paper stays white
    for(const f of foundNow()){ // along the body: the chest, then arms and legs, and the head
      const m=f.size*h, at=n=>f.joints[n]&&[f.joints[n][0]*w,f.joints[n][1]*h], way=(ns,wide)=>{const ps=ns.map(at).filter(Boolean); if(ps.length<2) return; g.lineWidth=wide*m; g.beginPath(); ps.forEach(p=>g.lineTo(...p)); g.stroke();}; g.lineCap=g.lineJoin="round"; g.strokeStyle=g.fillStyle=INKS[f.colour];
      g.beginPath(); [1,2,8,7].map(at).filter(Boolean).forEach(p=>g.lineTo(...p)); g.closePath(); g.lineWidth=.2*m; g.fill(); g.stroke(); way([1,3,5],.2); way([2,4,6],.2); way([7,9,11],.26); way([8,10,12],.26);
      for(const [n,r] of [[0,.19],[5,.15],[6,.15],[11,.17],[12,.17]]) if(at(n)){g.beginPath(); g.arc(...at(n),r*m,0,7); g.fill();}
    }
    g.globalCompositeOperation="source-over";
  }
  g.lineCap=g.lineJoin="round";
  for(const s of SK.strokes){g.strokeStyle=s.c==="off"?"#fff":INKS[s.c]||INK; g.lineWidth=Math.max(2,s.r*long*(s.c==="off"?4:1)); g.beginPath(); s.at.forEach(([x,y],i)=>i?g.lineTo(x*w,y*h):g.moveTo(x*w,y*h)); g.lineTo(s.at.at(-1)[0]*w+.01,s.at.at(-1)[1]*h); g.stroke();}
}
const inksShown=()=>{const n=SK.who.filter(Boolean).length, used=new Set([...foundNow().map(f=>f.colour),...SK.strokes.map(s=>s.c)]); return INKS.map((_,i)=>i).filter(i=>SK.who[i]||used.has(i)||i===SK.who.findIndex((w,j)=>!w&&!used.has(j)));};
const sketchBare=()=>!SK.sheet&&!SK.photo&&!SK.strokes.some(s=>s.c!=="off");
const sketchFolk=()=>foundNow().length||SK.sheet||SK.strokes.some(s=>typeof s.c==="number");
function sketchForm(){
  const pen=(v,name,look)=>`<button type="button" class="chip" data-s="pen" data-v="${v}" data-k="pen${v}" aria-pressed="${v===SK.pen}">${look}${esc(name)}</button>`, dot=c=>`<i class="dot" style="background:${c}"></i>`;
  put(skp("#inks"),inksShown().map(n=>pen(n,inkName(n),dot(INKS[n]))).join("")+pen("ink",tr("Place and things"),dot(INK))+pen("off",tr("Eraser"),icon("x")));
  const found=SK.photo?foundNow().slice().sort((a,b)=>a.x-b.x):[];
  put(skp("#panelsays"),SK.photo?`<div class="tools"><button type="button" data-s="whole" aria-pressed="${SK.whole}">${tr("Show all of it")}</button><button type="button" class="quiet" data-s="unphoto">${icon("x")}${tr("Remove the photo")}</button></div>`
    +`<p class="note small">${tr("The things in it come along too, such as a street or a lamp. Go over them with the eraser if they do not belong in your picture.")}</p>`
    +(can("pose")?found.length?`<div class="foundin">${found.map((f,i)=>field(found.length>1?tr("Person {n} from the left",{n:i+1}):tr("The person in it"),`<select data-found="${f.colour}">${INKS.map((_,n)=>n).filter(n=>SK.who[n]||n===f.colour).map(n=>opt(String(n),inkName(n),String(f.colour))).join("")}</select>`)).join("")}</div>`:`<p class="note small">${tr("Nobody was found in it. Draw over the people, each in their own colour.")}</p>`:needs(tr("Finding the people in a photo"),tr("the pose reader"))):"");
  const bare=sketchBare(); put(skp(".drawnend"),`${sketchFolk()?`<button type="button" data-s="only"${bare||SK.busy?" disabled":""}>${tr("Only the sketch")}</button><button type="button" class="primary" data-s="place"${bare||SK.busy?" disabled":""}>${icon("person")}${tr("Use it and place the people")}</button>`:`<button type="button" class="primary" data-s="only"${bare||SK.busy?" disabled":""}>${icon("check")}${tr("Use it")}</button>`}`);
  skp("[data-s=undo]").disabled=!SK.strokes.length; skp("[data-s=clear]").disabled=bare; skp("[data-s=photo]").disabled=SK.busy;
}
function sketchSays(t){skp(".easelsays").textContent=t;}
async function sketchPhoto(file){
  const mine=SK; if(mine.busy) return; mine.busy=true; sketchForm(); sketchSays(tr("Reading the photo…"));
  try{
    const fd=new FormData(); fd.set("file",file); const got=await api("/sketch/photo",fd), img=new Image(); img.src=got.image; await img.decode(); if(SK!==mine) return;
    const left=got.people.slice(0,INKS.length).sort((a,b)=>a.x-b.x), named=INKS.map((_,n)=>n).sort((a,b)=>!SK.who[a]-!SK.who[b]||a-b); mine.photo={img,people:left.map((f,i)=>({...f,colour:named[i]}))}; mine.sheet=null; mine.had=[];  // a guess, from left to right; it can be chosen
  }catch(e){if(SK===mine) oops(e);}finally{mine.busy=false; if(SK===mine){sketchSays(""); sketchPaint(); sketchForm();}}
}
const sketchPicture=()=>new Promise(ok=>skp("canvas").toBlob(ok,"image/png"));
async function sketchUse(place){
  const mine=SK, s=F.scenes.find(s=>s.id===mine.s); if(!s||mine.busy||sketchBare()) return; mine.busy=true; sketchForm(); sketchSays(tr("Adding your sketch…"));
  const said=JSON.stringify({who:mine.who,found:foundNow().map(({joints,...f})=>f)});
  try{
    const file=await sketchPicture(); await settle(); const fd=new FormData(); fd.set("file",file,"sketch.png"); fd.set("use","sketch"); fd.set("scene",mine.s); fd.set("said",said);
    const v=await api(`/film/${mine.fid}/upload`,fd); if(F?.fid!==mine.fid) return; took(v,tr("The picture is composed as in your sketch.")); if(SK!==mine) return; sketchpad.close();
    if(place) await sketchPlace(file,said);
  }catch(e){if(SK===mine){mine.busy=false; sketchForm(); sketchSays("");} oops(e);}
}
async function sketchPlace(file,said){ // a proposal: the stage opens with it, and nothing is placed before it is used
  const s=scene(), fid=F.fid, fd=new FormData(); if(!s) return; fd.set("file",file,"sketch.png"); fd.set("said",said); fd.set("scene",JSON.stringify(words(s))); fd.set("w",F.size[0]); fd.set("h",F.size[1]);
  try{const got=await api("/sketch/stage",fd); if(F?.fid===fid&&scene()===s) stageDialog(false,got);}catch(e){oops(e);}
}
function sketchLeave(e){
  if(!SK.strokes.length&&!SK.photo) return sketchpad.close(); e.preventDefault(); if(!skp(".leaveend").hidden) return;
  skp(".drawnend").hidden=true; skp(".leaveend").hidden=false; sketchSays(tr("What you drew is not used yet.")); skp("[data-s=stay]").focus();
}
const sketchDoes={
  close:(b,e)=>sketchLeave(e), leave:()=>sketchpad.close(), stay:()=>{skp(".leaveend").hidden=true; skp(".drawnend").hidden=false; sketchSays(""); skp("canvas").focus();},
  pen:b=>{SK.pen=b.dataset.v==="ink"||b.dataset.v==="off"?b.dataset.v:+b.dataset.v; sketchForm();},
  undo:()=>{SK.strokes.pop(); sketchPaint(); sketchForm(); if(!SK.strokes.length) skp("canvas").focus();},
  clear:()=>{SK.strokes=[]; SK.sheet=SK.photo=null; SK.had=[]; sketchPaint(); sketchForm(); skp("canvas").focus();},
  photo:()=>skp("input[type=file]").click(), unphoto:()=>{SK.photo=null; sketchPaint(); sketchForm(); skp("[data-s=photo]").focus();},
  whole:()=>{SK.whole=!SK.whole; sketchPaint(); sketchForm(); skp("[data-s=whole]").focus();}, only:()=>sketchUse(false), place:()=>sketchUse(true),
};
sketchpad.addEventListener("click",e=>{const b=e.target.closest("[data-s]"); if(b) sketchDoes[b.dataset.s](b,e);});
sketchpad.addEventListener("cancel",sketchLeave);
sketchpad.addEventListener("close",()=>{SK=null; sketchpad.innerHTML="";});
window.addEventListener("hashchange",()=>sketchpad.close());
function sketchNib(){const c=skp("canvas"), r=skp(".easel i"), d=Math.max(6,SK.size*Math.max(c.clientWidth,c.clientHeight)*(SK.pen==="off"?4:1)); r.hidden=false; Object.assign(r.style,{width:d+"px",height:d+"px",left:SK.x*c.clientWidth+"px",top:SK.y*c.clientHeight+"px"});}
const onSketch=e=>{const r=skp("canvas").getBoundingClientRect(); return [(e.clientX-r.x)/r.width,(e.clientY-r.y)/r.height];};
sketchpad.addEventListener("pointerdown",e=>{
  const c=skp("canvas"); if(e.target!==c||e.button||!e.isPrimary||SK.busy) return; c.setPointerCapture(e.pointerId); [SK.x,SK.y]=onSketch(e); SK.strokes.push(SK.now={c:SK.pen,r:SK.size,at:[[SK.x,SK.y]]}); sketchPaint(); sketchNib();
});
sketchpad.addEventListener("pointermove",e=>{
  if(!SK||!e.isPrimary||e.target!==skp("canvas")) return; [SK.x,SK.y]=onSketch(e); sketchNib(); if(!SK.now) return;
  const all=e.getCoalescedEvents?.()||[]; SK.now.at.push(...(all.length?all:[e]).map(onSketch)); sketchPaint();
});
for(const k of ["pointerup","pointercancel"]) sketchpad.addEventListener(k,()=>{if(SK?.now){SK.now=null; sketchForm();}});
sketchpad.addEventListener("pointerout",e=>{if(SK&&!SK.now&&e.target===skp("canvas")) skp(".easel i").hidden=true;});
sketchpad.addEventListener("input",e=>{if(e.target.name!=="size") return; SK.size=e.target.value/100; e.target.previousElementSibling.textContent=e.target.value+"%";});
sketchpad.addEventListener("change",e=>{ // who somebody in the photo is: two of them change places
  const from=+e.target.dataset.found, to=+e.target.value; if(!SK?.photo||e.target.dataset.found===undefined) return;
  for(const f of SK.photo.people) f.colour=f.colour===from?to:f.colour===to?from:f.colour; sketchPaint(); sketchForm(); skp(`[data-found="${to}"]`)?.focus();
});
const sketchFile=(e,list)=>{e.stopPropagation(); const f=[...list||[]].find(f=>f.type.startsWith("image/")); if(f){e.preventDefault(); sketchPhoto(f);}};
sketchpad.addEventListener("paste",e=>sketchFile(e,e.clipboardData?.files));  // not for the page behind it, and neither are the keys
sketchpad.addEventListener("dragover",e=>{if(e.dataTransfer.types.includes("Files")){e.preventDefault(); e.stopPropagation();}});
sketchpad.addEventListener("drop",e=>{e.preventDefault(); sketchFile(e,e.dataTransfer.files);});
sketchpad.addEventListener("keydown",e=>{
  e.stopPropagation(); if(e.key==="Escape"){e.preventDefault(); return sketchLeave(e);} const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key], c=skp("canvas");
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"){e.preventDefault(); if(SK.strokes.length) sketchDoes.undo(); return;}
  if(e.target!==c||SK.busy||!by&&e.key!==" ") return; e.preventDefault(); const from=[SK.x,SK.y], step=.02*Math.max(c.width,c.height), to=v=>Math.max(0,Math.min(1,v));
  if(by){SK.x=to(SK.x+by[0]*step/c.width); SK.y=to(SK.y+by[1]*step/c.height);} if(!by||e.shiftKey){SK.strokes.push({c:SK.pen,r:SK.size,at:[from,[SK.x,SK.y]]}); sketchPaint(); sketchForm();} sketchNib();
});

const sketchActs={
  sketch:sketchOpen,
  sketchstage:async()=>{const x=sketchOf(scene()); try{await sketchPlace(await(await fetch(url(x.image))).blob(),JSON.stringify(x));}catch(e){oops(e);}},
  unsketch:()=>change(()=>{const s=scene(); s.sketch=null; s.unsketch=true;}),
};

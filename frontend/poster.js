"use strict";
// The poster room's result: one design, shown in every size, open for changes. The server lays it out (backend/poster.py); every change goes to /poster/<id> and comes back drawn.
// A post to swipe through is one design with further pictures (bill.pages): words, layout and picture belong to the one on show, everything else to all.
// One size may have a layout and a place of the picture for itself (alone, by size): placing() is what the size on show has. The room and its form are in quick.js.
let bill=null, billSize="portrait", billWant="", billPast=[], billStep=0;   // the open poster, the size on show, earlier states of it, when the last change began
let billTimer=0, billBusy=false, billAgain=false;                           // a change waits to be saved; a draft is being drawn; it has changed meanwhile
let billPage="";                                                            // the picture of the post on show, by its key; "" is the first
const BILLWORDS=[["head","Headline",160],["text","Text",400],["call","Button",40],["small","Small print",160]], DESIGN=["head","text","call","small","style","font","textfont","upper","side","at","zoom","logo","sizes","bleed","ground","ink","accent","alone","pages","qr"], PLACED=["style","side","at","zoom"], LEAF=["head","text","call","small",...PLACED,"alone"];
const leaf=()=>bill.pages.find(p=>p.p===billPage)||bill, placing=()=>leaf().alone[billSize]||leaf(), billHas=k=>(k==="logo"?bill:leaf()).has.includes(k);
const billFile=(size,w,p=billPage)=>`/poster/${bill.id}/${size}.jpg?w=${w}&page=${p}&v=${bill.v}`, design=(b=bill)=>Object.fromEntries(DESIGN.map(k=>[k,structuredClone(b[k])])), billMark=()=>billPast.push([design(),billPage]);
// A size by its key, as poster.sized on the server: one of the ready ones, or one of the user's own (1000x500px, 210x100mm).
const SIZED={square:tr("Square post"),portrait:tr("Portrait post"),story:tr("Story"),wide:tr("Wide screen"),link:tr("Link preview"),print:tr("Print, A4"),thumb:tr("YouTube cover"),header:tr("Page header"),a4wide:tr("Print, A4 lying"),a3:tr("Print, A3"),a5:tr("Flyer, A5"),card:tr("Business card"),banner:tr("Banner")};
function shapeOf(id){
  const s=O.poster_sizes.find(s=>s.id===id); if(s) return {...s,name:SIZED[id]||s.name};
  const [,w,h,unit]=/^(\d+)x(\d+)(px|mm)$/.exec(id), mm=unit==="mm"; return {id,name:tr("Own size"),own:true,w:mm?w*10:+w,h:mm?h*10:+h,mm:mm?[+w,+h]:null};
}
const sizeSays=s=>s.mm?`${s.mm[0]} × ${s.mm[1]} mm`:`${s.w} × ${s.h}`;
// what is wrong with a size of one's own, or "": the bounds are those of poster.sized, which has the last word
function sizeWrong(w,h,unit){
  const [least,most]=O.poster_own[unit], long=Math.max(w,h), short=Math.min(w,h);
  return !(Number.isInteger(w)&&Number.isInteger(h)&&short>=least&&long<=most)?tr("A side is {least} to {most} {unit}, in whole numbers.",{least,most,unit}):long>O.poster_own.aspect*short?tr("The longer side can be at most {n} times the shorter one: the words would not fit otherwise.",{n:O.poster_own.aspect}):unit==="px"&&w*h>O.poster_own.pixels?tr("This is too large: {n} million pixels at most. For print, give the size in mm.",{n:O.poster_own.pixels/1e6}):"";
}
async function showPoster(x){
  billWant=x?.id||""; if(billTimer&&bill?.id!==x?.id) savePoster(bill); if(!x){if(bill){bill=null; put($("#edit"),"");} return;}
  if(bill?.id===x.id&&$("#edit").firstChild&&(billTimer||bill.v>=x.at)) return;  // newer in the library: another picture has arrived
  let b; try{b=await api("/poster/"+x.id);}catch(e){if(billWant===x.id){bill=null; put($("#edit"),""); oops(e);} return;}
  if(page==="quick"&&billWant===x.id){if(bill?.id!==x.id){billPast=[]; billPage="";} bill=b; paintPoster();}
}
function paintPoster(){
  if(!bill.pages.some(p=>p.p===billPage)) billPage="";
  if(!bill.sizes.includes(billSize)) billSize=bill.sizes.includes("portrait")?"portrait":bill.sizes[0];
  const l=leaf(), all=["",...bill.pages.map(p=>p.p)], at=all.indexOf(billPage), many=all.length>1; $("#edit")._html="";  // the fields may hold something else than what was painted
  const x=library.find(x=>x.id===bill.id), name=saveAs(x).replace(/\.\w+$/,"");
  put($("#edit"),`<figure class="made"><div class="bill" tabindex="0" role="group" aria-label="The poster. The arrow keys move the picture."><img alt="${esc(x.title)}" draggable="false"></div><figcaption>
      ${many?`<div class="sizes leaves" role="group" aria-label="Pictures to swipe through">${all.map((p,i)=>`<button type="button" data-act="leaf" data-v="${p}" data-k="lf${p}" aria-label="Picture ${i+1}"><img alt=""><b>${i+1}</b></button>`).join("")}${all.length<10?`<button type="button" class="leafplus" data-act="leafadd" data-k="leafadd" aria-label="Add a picture">${icon("plus")}<b>Add</b></button>`:""}</div>`
        :`<div class="btnrow leafadd"><button type="button" data-act="leafadd">${icon("plus")}Add a picture to swipe to</button></div>`}
      ${at?`<div class="btnrow">${[[-1,"left","Earlier",at<2],[1,"right","Later",at>all.length-2]].map(([v,i,n,off])=>`<button type="button" class="quiet" data-act="leafmove" data-v="${v}" data-k="lm${v}"${off?" disabled":""}>${icon(i)}${n}</button>`).join("")}<button type="button" class="quiet" data-act="leafdrop">${icon("x")}Remove picture ${at+1}</button></div>`:""}
      <div class="sizes" role="group" aria-label="Size">${bill.sizes.map(shapeOf).map(s=>`<button type="button" data-act="billsize" data-v="${s.id}" data-k="bs${s.id}"><img alt="" style="aspect-ratio:${s.w}/${s.h}"><b>${s.name}</b><small>${sizeSays(s)}</small><small class="apart" hidden>${tr("By itself")}</small></button>`).join("")}<button type="button" class="leafplus" data-act="billsizes" data-k="billsizes" aria-haspopup="dialog">${icon("plus")}<b>${tr("More sizes")}</b></button></div><div id="billalone"></div>
      <div class="btnrow"><a class="btn" href="/poster/${bill.id}.zip" download title="${many?"Every picture in the sizes to swipe through, the first one in all chosen sizes, and PDFs with all of them":"The chosen sizes as PNG, and those for print also as PDF"}">${icon("download")}Download all${many?"":" sizes"}</a><a class="btn" id="billone" data-name="${esc(name)}">This size</a>${bill.sizes.some(k=>shapeOf(k).mm)?`<a class="btn" id="billpdf" data-name="${esc(name)}"></a>`:""}${many?`<a class="btn" href="/poster/${bill.id}/portrait.pdf" download="${esc(name)} to swipe.pdf" title="All pictures as one document. LinkedIn shows it as a post to swipe through.">PDF for LinkedIn</a>`:""}<button type="button" class="quiet" data-act="billundo">${icon("undo")}Undo</button>${moreActs(x)}</div>${bill.sizes.some(k=>shapeOf(k).mm)?check(`data-b="bleed"`,bill.bleed,tr("For a print shop: 3 mm bleed and cut marks"),tr("The PDF has the real size in mm. Its colours are RGB, not CMYK: ask the print shop whether it takes that.")):""}${madeLine(x)}</figcaption></figure>
    ${many?`<p class="note">Words, layout and picture are those of picture ${at+1}. Brand, colours, font and logo are the same on all.</p>`:""}
    <div class="setting"><div>${BILLWORDS.map(([k,n,most])=>field(n,k==="head"||k==="text"?`<textarea data-b="${k}" rows="${k==="head"?2:3}" maxlength="${most}">${esc(l[k])}</textarea>`:`<input type="text" data-b="${k}" maxlength="${most}" value="${esc(l[k])}">`)).join("")}${field(tr("QR code to"),`<input type="text" data-b="qr" maxlength="300" value="${esc(bill.qr)}" placeholder="${tr("A web address or any text")}">`)}
        <div class="tools">${billHas("picture")?paintButton("paintbill","","Paint over a part of the picture"):""}${l.back?`<button type="button" data-act="billback" data-k="billback">${icon("redo")}${tr("Bring back the picture before")}</button>`:""}</div><details><summary>${billHas("picture")?"Another picture":"Add a picture"}</summary>${field("What should it show?",`<textarea class="billwords" rows="2" placeholder="A cup of coffee on a wet stone table"></textarea>`)}<button type="button" data-act="billdraw">${icon("spark")}Draw it</button>
          <div class="field own"><span class="lab">Or your own</span>${drop("billpic","A picture: drop or paste it, or click",ACCEPT.image,` data-b="picture"`)}</div>${can("references")?check(`id="billnew"`,false,"Put what it shows into a new picture"):""}</details>
        <details${billHas("logo")?" open":""}><summary>Logo</summary>${billHas("logo")?check(`data-b="logo"`,bill.logo,"Show the logo"):""}${drop("billlogo",billHas("logo")?"Another logo: drop or paste it, or click":"Your logo: drop or paste it, or click",ACCEPT.image,` data-b="sign"`)}<button type="button" class="quiet" data-act="ourlogo" data-to="bill">${icon("logo")}Take one you made here</button></details></div>
      <div><div id="billlook"></div></div></div>`);
  tellPoster(); posterRows(); const on=$("#edit .leaves [aria-pressed=true]"); if(on) on.parentNode.scrollLeft=on.offsetLeft-on.parentNode.offsetLeft-60;
}
function posterRows(){ // what depends on the other choices
  const l=leaf(), its=placing(), styles=Object.entries(O.poster_styles).filter(([k])=>k==="words"||billHas(k==="cut"?"cut":"picture")), same=p=>["ground","ink","accent"].every(k=>p[k]===bill[k]);
  put($("#billlook"),`<span class="lab">Brand</span>${brandChips("billbrand","")}<span class="lab">Layout</span>${chips("billstyle","Layout",styles,its.style)}${billHas("picture")&&!billHas("cut")&&!can("cutout")?needs("The layout “Cut out”","the Cut-out model"):""}
    <span class="lab">Where the words stand</span>${chips("billside","Where the words stand",Object.entries(O.poster_sides),its.side)}
    ${its.style==="words"?"":`${slide(`data-b="zoom"`,"Size of the picture",its.zoom,.4,3,.05,"×")}${its.at||its.zoom!==1?`<button type="button" class="quiet" data-act="billreset">${icon("redo")}Place the picture by itself</button>`:""}`}
    <span class="lab">Colours</span><div class="chips hues" role="group" aria-label="Colours that go with the picture">${bill.palettes.map((p,i)=>`<button type="button" data-act="billset" data-n="${i}" data-k="bp${i}" aria-pressed="${same(p)}" aria-label="Set ${i+1}" style="background:${p.ground};color:${p.ink}"><b>Aa</b><i style="background:${p.accent}"></i></button>`).join("")}</div>
    <div class="spots">${[["ground",tr("Ground")],["ink",tr("Words")],["accent",tr("Button")]].map(([k,n])=>hue(n,"bc"+k,`data-b="${k}"`,bill[k])).join("")}</div>${hardNote("bcground bcink",bill.ground,bill.ink)}
    ${fontPick("billfont",bill.font,l.head.split("\n")[0])}${fontPick("billtextfont",bill.textfont,(l.text||l.small).split("\n")[0],{label:tr("Font of the smaller words"),none:tr("Chosen by itself"),fold:true})}${check(`data-b="upper"`,bill.upper,"Capitals only")}`);
}
function tellAlone(){ // which sizes are laid out by themselves, and the switch for the one on show
  const {alone}=leaf(); $("#edit").querySelectorAll("[data-act=billsize]").forEach(b=>{b.querySelector(".apart").hidden=!alone[b.dataset.v];});
  put($("#billalone"),bill.sizes.length<2?"":`<span class="lab">${tr("Layout and picture in “{size}”",{size:shapeOf(billSize).own?sizeSays(shapeOf(billSize)):shapeOf(billSize).name})}</span>${chips("billalone",tr("Layout and picture in this size"),[["",tr("As the others")],["1",tr("Only this size")]],alone[billSize]?"1":"")}`);
}
function tellPoster(){ // everything that shows the design as it is saved
  const e=$("#edit"), p=e?.querySelector(".bill"); if(!p) return; const s=shapeOf(billSize), one=$("#billone"), paper=$("#billpdf"), to=paper&&(s.mm?s:shapeOf(bill.sizes.find(k=>shapeOf(k).mm)));
  p.style.setProperty("--shape",s.w/s.h); p.firstChild.src=billFile(billSize,Math.min(s.w,s.w>s.h?1200:800)); p.classList.toggle("still",placing().style==="words"||!billHas("picture"));
  e.querySelectorAll("[data-act=billsize]").forEach(b=>{b.firstChild.src=billFile(b.dataset.v,240); b.setAttribute("aria-pressed",b.dataset.v===billSize);});
  e.querySelectorAll("[data-act=leaf]").forEach(b=>{const i=b.firstChild; i.style.aspectRatio=s.w/s.h; i.src=billFile(billSize,240,b.dataset.v); b.setAttribute("aria-pressed",b.dataset.v===billPage);}); const at=bill.pages.findIndex(p=>p.p===billPage)+1;
  one.href=`/poster/${bill.id}/${billSize}.png?page=${billPage}&v=${bill.v}`; one.download=`${one.dataset.name} ${s.own?s.id:s.name}${bill.pages.length?" "+(at+1):""}.png`; e.querySelector("[data-act=billundo]").disabled=!billPast.length; tellAlone();
  if(paper){paper.textContent=tr("PDF to print: {size}",{size:to.own?sizeSays(to):to.name}); paper.href=`/poster/${bill.id}/${to.id}.pdf?v=${bill.v}`; paper.download=`${paper.dataset.name} ${to.own?to.id:to.name}.pdf`;}
}
function posterSet(change){
  if(performance.now()-billStep>700) billMark(); billStep=performance.now();  // one drag is one step back
  if(change.style&&(change.style==="cut")!==(placing().style==="cut")) Object.assign(change,{at:null,zoom:1});  // cut out, the place of the subject is meant, else that of the whole picture
  for(const k in change) (PLACED.includes(k)?placing():LEAF.includes(k)?leaf():bill)[k]=change[k]; draftPoster(); const b=bill; clearTimeout(billTimer); billTimer=setTimeout(()=>savePoster(b),350);
}
async function draftPoster(){ // shown at once, small and not saved
  if(billBusy){billAgain=true; return;} billBusy=true; const p=$("#edit .bill").firstChild;
  do{billAgain=false; p.src=billFile(billSize,480)+"&draft="+encodeURIComponent(JSON.stringify({...design(),...Object.fromEntries(LEAF.map(k=>[k,leaf()[k]])),pages:[]})); await p.decode().catch(()=>{});}while(billAgain&&bill&&p.isConnected);
  billBusy=false;
}
let billLeft=null;                                                            // could not be saved while Slate was away
async function savePoster(b){
  clearTimeout(billTimer); billTimer=0;
  try{const got=await api("/poster/"+b.id,design(b)); if(billLeft?.id===b.id) billLeft=null; b.v=got.v; if(bill===b&&!billTimer){tellPoster(); paintLibrary();}}catch(e){if(!e.status) billLeft=b; oops(e);}
}
async function setLeaves(pages,to){ // a picture more or less, or another order
  billMark(); billStep=0; bill.pages=pages; billPage=to; const b=bill; await savePoster(b); if(bill!==b||billPage!==to) return;
  paintPoster(); if(!$("#edit").contains(document.activeElement)||document.activeElement.disabled) $("#edit [data-act=leaf][aria-pressed=true]")?.focus();
}
function posterTyped(k,v,el){
  if(el.type==="file") return; posterSet({[k]:v});
  if(k==="head"||k==="upper"||el.type==="hidden"||k==="zoom"){clearTimeout(posterTyped.t); posterTyped.t=setTimeout(()=>bill&&$("#billlook")&&posterRows(),400);}
}
async function posterTook(what,file){ // a picture or a logo of the user's
  const was=bill, {id}=was, fd=new FormData(); fd.set("file",file); if(what==="picture"){fd.set("keep",!$("#billnew")?.checked); fd.set("page",billPage);}
  try{if(billTimer) await savePoster(bill); const got=await api(`/poster/${id}/${what==="picture"?"picture":"logo"}`,fd); if(what==="picture") return posterJob(was); if(bill?.id===id){bill=got; paintPoster(); paintLibrary();}}catch(e){oops(e); if(bill?.id===id) paintPoster();}
}
function posterJob({id,head}){ordered({id,kind:"poster",title:head.split("\n")[0]||"Poster"}); if(innerWidth<=900&&bill?.id===id) $("#orders").scrollIntoView({block:"center"});}  // not the open one: the user may have left meanwhile

// ---- the picture is moved on the poster itself ----
function movePicture(dx,dy,from){ // by parts of what is on show
  const l=placing(), cut=l.style==="cut", s=shapeOf(billSize), most=Math.max(s.w,s.h)*l.zoom, [x,y]=from||l.at||(cut?[.5,.5]:leaf().focus), to=v=>Math.max(0,Math.min(1,v));
  posterSet({at:cut?[to(x+dx),to(y+dy)]:[to(x-dx*s.w/most),to(y-dy*s.h/most)]});
}
const movable=e=>{const p=e.target.closest?.(".bill:not(.still)"); return bill&&p;};
document.addEventListener("pointerdown",e=>{
  const p=movable(e); if(!p||e.button) return; const box=p.firstChild.getBoundingClientRect(), l=placing(), from=l.at||(l.style==="cut"?[.5,.5]:leaf().focus), start=[e.clientX,e.clientY], was=bill; let moved=false;
  p.setPointerCapture(e.pointerId); p.onpointermove=m=>{if(bill!==was||!moved&&Math.hypot(m.clientX-start[0],m.clientY-start[1])<4) return; moved=true; p.classList.add("held"); movePicture((m.clientX-start[0])/box.width,(m.clientY-start[1])/box.height,from);};
  p.onpointerup=p.onpointercancel=()=>{p.onpointermove=null; p.classList.remove("held"); if(moved&&bill===was) posterRows();};
});
document.addEventListener("keydown",e=>{const by={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]; if(!by||!movable(e)) return; e.preventDefault(); movePicture(by[0]*.02,by[1]*.02);});
// ---- which sizes: of the open poster, or of a brand for its next posters. sizing: {sizes, done, wrong} while the dialog is open ----
let sizing=null;
function chooseSizes(sizes,done,about){
  const d=$("#dialog"); sizing={sizes:[...sizes],done,about,wrong:""}; d.className="export sizing"; d._html=""; d.onclose=()=>{sizing=null; d._html=""; d.innerHTML="";}; paintSizes(); d.showModal();
}
function paintSizes(){
  const {sizes,about,wrong}=sizing, own=sizes.map(shapeOf).filter(s=>s.own), has=k=>$("#ownsize")?.elements[k].value||"", group=(name,list)=>`<h3>${name}</h3>${chips("sizepick",name,list.map(s=>[s.id,`${s.name} <small>${sizeSays(s)}</small>`]),sizes)}`, all=O.poster_sizes.map(s=>shapeOf(s.id));
  put($("#dialog"),`<div class="shead"><h2>${tr("Sizes")}</h2><form method="dialog"><button class="icon quiet" data-k="sizesoff" aria-label="${tr("Close")}">${icon("x")}</button></form></div><p class="dust">${about}</p>
    ${group(tr("For the screen"),all.filter(s=>!s.mm))}${group(tr("For print"),all.filter(s=>s.mm))}${own.length?group(tr("Your own sizes"),own):""}
    <h3>${tr("A size of your own")}</h3><form id="ownsize" novalidate>${field(tr("Width"),`<input type="number" name="w" inputmode="numeric" min="1" step="1" data-k="ownw" value="${esc(has("w"))}">`)}${field(tr("Height"),`<input type="number" name="h" inputmode="numeric" min="1" step="1" data-k="ownh" value="${esc(has("h"))}">`)}${field(tr("Unit"),`<select name="unit" data-k="ownunit">${opt("px",tr("pixels"),has("unit"))}${opt("mm","mm",has("unit"))}</select>`)}<button data-k="ownadd">${icon("plus")}${tr("Add")}</button></form>
    <div role="alert">${wrong?`<p class="note warn">${esc(wrong)}</p>`:""}</div><p class="dust small">${tr("Print sizes have 300 dots per inch. What is larger than A3 has fewer, because it is seen from further away.")}</p>
    <div class="end"><button type="button" class="primary" data-act="sizesdone" data-k="sizesdone">${tr("Use these sizes")}</button></div>`);
}
function sizeAdd(f){
  const w=+f.elements.w.value, h=+f.elements.h.value, unit=f.elements.unit.value, id=`${w}x${h}${unit}`; sizing.wrong=sizeWrong(w,h,unit)||sizeMany(id);
  if(!sizing.wrong){if(!sizing.sizes.includes(id)) sizing.sizes.push(id); f.elements.w.value=f.elements.h.value="";} paintSizes(); if(!sizing.wrong) $("[data-k=ownw]").focus();
}
const sizeMany=id=>!sizing.sizes.includes(id)&&sizing.sizes.length>=O.poster_own.sizes?tr("{n} sizes at most. Take one out first.",{n:O.poster_own.sizes}):"";
// ---- another one in the same design: new words, a new picture (POST /poster/<id>/another) ----
async function likeThis(id,topic=""){
  let b; try{if(billTimer&&bill?.id===id) await savePoster(bill); b=await api("/poster/"+id);}catch(e){return oops(e);}
  const d=$("#dialog"), lacks=H?.writer?penLess(H.writer):"", n=b.pages.length+1; if(d.open) await closed(); d.className="export another"; d.onclose=()=>{d.innerHTML=""; d.oninput=null;};
  d.innerHTML=`<div class="shead"><h2>${tr("Another like this")}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div>
    <div class="like"><img src="/poster/${id}/portrait.jpg?w=240&v=${b.v}" alt=""><p class="dust">${n>1?tr("Layout, colours, font, sizes and logo stay, and so do the {n} pictures to swipe through. The words and what they show are new. This post stays as it is.",{n}):tr("Layout, colours, font, sizes and logo stay. The words and the picture are new. This poster stays as it is.")}</p></div>
    <form id="another" data-id="${id}">${check(`name="write"`,!lacks,tr("The writer writes the words"),(lacks?lacks+" ":"")+tr("It fills the same fields. Off: they are empty, and you fill them in."))}
      <div class="forwords">${field(tr("What is the new one for?"),`<textarea name="topic" rows="3" maxlength="2000">${esc(topic)}</textarea>`)}</div>
      ${b.small.trim()?field(tr("Small print"),`<input type="text" name="small" maxlength="160" value="${esc(b.small)}">`):""}
      ${[b,...b.pages].some(p=>[p,...Object.values(p.alone)].some(a=>a.style!=="words"))?`${field(tr("What should the picture show?"),`<input type="text" name="picture" maxlength="300">`)}<div class="field"><span class="lab">${tr("Or your own picture")}</span>${drop("file",noMouse?tr("Choose a picture"):tr("A picture: drop or paste it, or click"),ACCEPT.image)}</div>`:""}
      <div class="end"><button class="primary">${tr("Make it")}</button></div></form>`;
  const f=$("#another"), {write,picture}=f.elements, look=()=>{f.elements.topic.required=write.checked; f.querySelector(".forwords").hidden=!write.checked; if(picture) picture.placeholder=write.checked?tr("Automatic"):tr("Leave empty to keep the picture");};
  d.oninput=look; look(); d.showModal(); (write.checked?f.elements.topic:picture||write).focus();
}
async function anotherGo(f){
  const fd=new FormData(f), write=fd.has("write"), b=f.querySelector(".primary"); fd.set("write",write); if(!write) fd.delete("topic"); if(!fd.get("file")?.size) fd.delete("file");
  b.disabled=true; try{const {job_id:id}=await api(`/poster/${f.dataset.id}/another`,fd); ordered({id,kind:"poster",title:(fd.get("topic")||tr("Poster")).slice(0,80)}); gather(id); if(f.isConnected) await closed(); go("#/make/poster");}catch(e){oops(e); b.disabled=false;}
}
// "Your look": the design a brand goes on with, its newest favourite or else its last one. It stands in the form as soon as a brand is chosen.
function paintLook(){
  const el=$("#yourlook"); if(!el) return; const brand=$("#quick [name=brand]").value, all=brand?library.filter(x=>x.kind==="poster"&&x.brand===brand).map(clipWork):[], x=all.find(x=>x.starred)||all[0];
  put(el,x?`<button type="button" data-act="likethis" data-id="${x.id}" data-k="yourlook" aria-haspopup="dialog"><img src="/poster/${x.id}/portrait.jpg?w=240&v=${x.at}" alt=""><span><b>${tr("Your look")}</b><small>${tr("Another like “{title}”",{title:esc(x.title)})}</small></span></button>`:"");
}
document.addEventListener("change",e=>{if(e.target.name==="brand"&&e.target.form?.id==="quick") paintLook();});
const posterActs={
  likethis:b=>likeThis(b.dataset.id,b.closest("#quick")?Q.topic:""),
  billsize:b=>{billSize=b.dataset.v; billStep=0; tellPoster(); posterRows();},
  billsizes:()=>{const was=bill; chooseSizes(bill.sizes,async sizes=>{if(bill!==was||sizes.join()===bill.sizes.join()) return; const more=sizes.filter(k=>!bill.sizes.includes(k)); billMark(); billStep=0; bill.sizes=sizes; if(more.length) billSize=more.at(-1); await savePoster(was); if(bill===was) paintPoster();},tr("This poster is shown and downloaded in the sizes you choose."));},
  billalone:b=>{const l=leaf(), {[billSize]:was,...alone}=l.alone; if(!b.dataset.v===!was) return; billStep=0; posterSet({alone:was?alone:{...alone,[billSize]:Object.fromEntries(PLACED.map(k=>[k,structuredClone(l[k])]))}}); billStep=0; tellAlone(); posterRows();},
  sizepick:b=>{const k=b.dataset.v, on=sizing.sizes.includes(k); sizing.wrong=on?"":sizeMany(k); if(!sizing.wrong) sizing.sizes=on?sizing.sizes.filter(x=>x!==k):[...sizing.sizes,k]; paintSizes(); if(!$("#dialog").contains(document.activeElement)) $("[data-k=ownw]").focus();},
  sizesdone:async()=>{const {sizes,done}=sizing; if(!sizes.length&&bill&&page==="quick"){sizing.wrong=tr("Choose at least one size."); return paintSizes();} await closed(); done(sizes);},
  billstyle:b=>{posterSet({style:b.dataset.v}); posterRows();}, billside:b=>{posterSet({side:b.dataset.v}); posterRows();}, billfont:b=>{posterSet({font:b.dataset.v}); posterRows();}, billtextfont:b=>{posterSet({textfont:b.dataset.v}); posterRows();},
  billset:b=>{const {ground,ink,accent}=bill.palettes[b.dataset.n]; posterSet({ground,ink,accent}); posterRows();}, billreset:()=>{posterSet({at:null,zoom:1}); posterRows();},
  leaf:b=>{billPage=b.dataset.v; billStep=0; paintPoster(); if(billTimer) savePoster(bill);},
  leafadd:async()=>{const p=[...crypto.getRandomValues(new Uint8Array(3))].map(x=>x.toString(16).padStart(2,"0")).join(""), at=bill.pages.findIndex(x=>x.p===billPage)+1;
    await setLeaves(bill.pages.toSpliced(at,0,{p,head:"",text:"",call:"",small:"",style:"words",side:"",at:null,zoom:1,alone:{},has:bill.has,focus:bill.focus}),p); if(billPage===p) $("#edit [data-b=head]")?.focus();},
  leafmove:b=>{const all=[...bill.pages], at=all.findIndex(x=>x.p===billPage), [x]=all.splice(at,1); all.splice(at+ +b.dataset.v,0,x); setLeaves(all,billPage);},
  leafdrop:()=>{const at=bill.pages.findIndex(x=>x.p===billPage); setLeaves(bill.pages.toSpliced(at,1),bill.pages[at-1]?.p||"");},
  billundo:()=>{const [was,on]=billPast.pop(), now=bill.pages; Object.assign(bill,was); billPage=on; billStep=0;
    for(const p of bill.pages){const n=now.find(n=>n.p===p.p); if(n) Object.assign(p,{has:n.has,focus:n.focus,back:n.back,pic:n.pic});}  // a picture drawn since then stays
    paintPoster(); $("#edit [data-act=billundo]").focus(); savePoster(bill);},
  billback:async b=>{const id=bill.id, fd={page:billPage}; b.disabled=true; try{if(billTimer) await savePoster(bill); const got=await api(`/poster/${id}/back`,fd); if(bill?.id===id){bill=got; paintPoster(); paintLibrary(); $("#edit [data-act=billback]")?.focus();}}catch(e){oops(e); b.disabled=false;}},
  billdraw:async b=>{const el=$("#edit .billwords"), words=el.value.trim(); if(!words){toast("Say what the picture should show."); return el.focus();}
    const was=bill, fd=new FormData(); fd.set("picture",words); fd.set("page",billPage); b.disabled=true; try{if(billTimer) await savePoster(was); await api(`/poster/${was.id}/picture`,fd); posterJob(was);}catch(e){oops(e);} b.disabled=false;},
};

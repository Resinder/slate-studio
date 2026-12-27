"use strict";
// Brands: logos, colours, letterings, a line, a voice and music that films, ads and posters share, and what the writer should know. The page with all of them, the page of one, and the choice that
// puts one on a film or a poster; below a brand is what was made with it. A new one can come from the company’s own web page. The server draws both samples (backend/brands.py); every change saves itself.
let kitPage=null;                       // that page in the dialog: {url, reading, got: what POST /brands/page answered, pics: the logos as pictures, pick, name, line, about}
let kit=null, kitNext={}, kitTimer=0, kitSaving=Promise.resolve(), kitAway=false;  // the open brand; its changes that wait to be saved; the savings, one after another; Slate did not answer the last one
let kitPast=[], kitStep=0;              // earlier states of it, for Undo; when the last change began
const KITKEYS=["name","line","about","music","ground","ink","accent","extra","font","textfont","sizes"], EXTRAHUES=5;  // what a step back brings back, besides logos and voice; how many colours without a role (EXTRA in brands.py)
const brandList=()=>M.brands||[], brandPic=(b,name,w)=>`/brands/${b.id}/${name}.jpg?w=${w}&v=${b.at}`;
const swatch=b=>`<span class="swatch" aria-hidden="true">${[b.ground,b.ink,b.accent,...b.extra||[]].map(c=>`<i style="background:${esc(c)}"></i>`).join("")}</span>`;
const brandOptions=cur=>opt("","No brand",cur)+brandList().map(b=>opt(b.id,b.name,cur)).join("");
const brandChips=(act,cur)=>`<div class="chips" role="group" aria-label="Brand">${brandList().map(b=>`<button type="button" class="chip" data-act="${act}" data-v="${b.id}" data-k="${act}${b.id}" aria-pressed="${b.id===cur}">${swatch(b)}${esc(b.name)}</button>`).join("")}<a class="btn quiet chip" href="#/brands">${brandList().length?"Change brands":icon("plus")+"Make a brand"}</a></div>`;
const keepBrand=b=>{M.brands=[b,...brandList().filter(x=>x.id!==b.id)];};

async function brandsPage(id=""){
  page="brands"; kit=null; kitPast=[]; kitStep=0; document.title="Brands · Slate Studio"; app.innerHTML=`<div class="page" id="brands"><p class="dust">Opening…</p></div>`;
  const here=location.hash; let all; try{[{items:all}]=await Promise.all([api("/brands"),loadKept()]);}catch(e){return location.hash===here&&failed($("#brands"),e);} if(location.hash!==here) return;
  M.brands=all; kit=all.find(b=>b.id===id)||null; if(kit){paintBrand(); return loadWork().then(brandMade,oops);}
  if(id){toast("This brand is not there any more."); return go("#/brands");}
  paintBrands(); loadWork().then(()=>{if(page==="brands"&&!kit) paintBrands();},()=>{});  // how many works each has comes a moment later
}
function paintBrands(){
  const all=inTurn(M.brands,ORDERS,"brands"), uses=b=>{const n=work.filter(x=>x.brand===b.id).length; return n?`<p class="dust small">Used in ${n===1?"1 work":n+" works"}</p>`:"";};
  put($("#brands"),`<div class="mhead"><h1>${tr("Brands")}</h1><div class="btnrow">${binButton()}<button type="button" data-act="brandsite" aria-haspopup="dialog">${icon("globe")}From your website</button><button type="button" class="${all.length?"primary":""}" data-act="brandnew">${icon("plus")}New brand</button></div></div>
    <p class="dust lead">Your logo, colours, font, line, voice and music in one place. Choose the brand when you start an ad, a film or a poster, and all of them match.</p>`
    +(all.length?`${all.length>1?`<div class="fitshead"><span class="dust small">${all.length} brands</span><span class="selects">${siftBox("brands",all.length,"your brands",".grid>.tile")}${orderPick("brands",ORDERS)}</span></div>`:""}<div class="grid">${all.map(b=>`<article class="tile"><a href="#/brands/${b.id}"><span class="pic"><img src="${brandPic(b,"card",640)}" alt="" loading="lazy"></span><h2>${esc(b.name)}</h2>${swatch(b)}${uses(b)}</a>${keptDots("brands",b)}</article>`).join("")}</div>`
      :`<div class="empty">${icon("look")}<h2>No brand yet</h2><p>Start with a name, or let Slate Studio read the name and the logo from your website. It takes the colours from the logo.</p><button type="button" class="primary" data-act="brandnew">${icon("plus")}Make the first one</button></div>`)); sift("brands");
}
document.addEventListener("change",e=>{const l=e.target.dataset.list; if(e.target.dataset.r==="name"&&!e.target.value.trim()){e.target.value=e.target.defaultValue; brandTyped("name",e.target.value,e.target);}  // a brand needs a name
  if(l==="brands"){relist(l,e.target.value); paintBrands();} else if(l==="flows"){relist(l,e.target.value); paintFlows();}});
function paintBrand(){
  const b=kit;
  put($("#brands"),`<a class="btn quiet" href="#/brands">${icon("left")}All brands</a><div class="mhead"><h1 id="brandname">${esc(b.name)}</h1><button type="button" class="quiet" data-act="brandundo" data-k="brandundo">${icon("undo")}${tr("Undo")}</button></div>
    <div class="brandset"><div class="brandsees"><figure><img data-sees="card" alt="The end card of an ad in this brand"><figcaption>End card of a film or an ad</figcaption></figure><figure><img data-sees="poster" alt="A poster in this brand"><figcaption>Poster</figcaption></figure>
        <div class="btnrow"><button type="button" class="primary" data-act="brandad">${icon("ad")}Write an ad with it</button><button type="button" data-act="brandposter">${icon("poster")}Make a poster with it</button></div></div>
      <div>${field("Name",`<input type="text" data-r="name" maxlength="60" value="${esc(b.name)}">`)}${field("Line under the logo",`<input type="text" data-r="line" maxlength="80" value="${esc(b.line)}" placeholder="A slogan or your address: yourshop.com">`)}
        ${field("What the writer should know",`<textarea data-r="about" rows="3" maxlength="800" placeholder="What you sell and to whom, what is true about it, how you talk, words you never use">${esc(b.about)}</textarea><p class="dust small">For the scripts, posters and posts of this brand.</p>`)}
        <div class="field"><span class="lab">${tr("Logos")}</span>${b.logos.map(signRow).join("")}${drop("brandlogo",b.logo?"Another logo: drop or paste it, or click":"Your logo: drop or paste it, or click",ACCEPT.image,` data-r="logo"`)}
          <p class="dust small">${tr("Up to four: a wide and a square one, each for a light and for a dark ground. The one that fits is taken by itself. A new one takes the place of the one of its kind.")}</p><button type="button" class="quiet" data-act="ourlogo" data-to="brand">${icon("logo")}Take one you made here</button></div>
        <div id="brandlook"></div>${brandSound()}<button type="button" class="quiet" data-act="branddrop">${icon("trash")}Delete this brand</button></div></div><section id="brandmade"></section>`);
  tellBrand(); brandRows(); brandMade();
}
function signRow(l){
  const name=l.wide?tr("Wide"):tr("Square");
  return `<div class="mine sign"><img alt="${tr("Logo")}: ${name}" src="/brands/${kit.id}/${esc(l.file)}" class="${l.dark?"ondark":""}"><span>${name}</span><button type="button" class="chip" data-act="signdark" data-v="${esc(l.file)}" data-k="sd${esc(l.file)}" aria-pressed="${l.dark}">${tr("For a dark ground")}</button><button type="button" class="quiet" data-act="signdrop" data-v="${esc(l.file)}" aria-label="${l.wide?tr("Remove the wide logo"):tr("Remove the square logo")}">${tr("Remove")}</button></div>`;
}
function brandMade(){ // shortcut: a render that ends while this page is open shows when the page is opened again
  const list=kit?work.filter(x=>x.brand===kit.id):[], box=$("#brandmade"); if(!box) return;
  put(box,list.length?`<div class="shelf"><h2>Made with this brand</h2>${list.length>8?`<button type="button" class="quiet" data-act="brandall">See all ${list.length}</button>`:""}</div><div class="grid">${list.slice(0,8).map(x=>workTile(x)).join("")}</div>`:"");
}
function brandSound(){ // the voice is a copy, so it stays when the entry in the library goes
  const v=kit.voice;
  return `<div class="field"><label for="brandvoice">Voice</label>${v?`<div class="mine">${listen(v.wav,"Listen to the voice")}<span>${esc(v.name)}</span><button type="button" class="quiet" data-act="brandunvoice">Remove</button></div>`:""}
    ${M.voices.length?`<select id="brandvoice" data-r="voice" data-k="brandvoice">${opt("",v?"Take another one from the library":"Choose one from the library","")}${M.voices.map(x=>opt(x.id,x.name,"")).join("")}</select>`:""}<p class="dust small">${M.voices.length?"The narrator of your films and ads.":`The narrator of your films and ads. Record or upload one in the <a href="#/library">library</a> first.`}</p></div>
    ${field("Music in words",`<input type="text" data-r="music" maxlength="200" value="${esc(kit.music)}" placeholder="for example: warm acoustic guitar, light percussion">`)}`;
}
const signsNow=()=>kit.logos.map(({file,dark})=>({file,dark}));
const brandState=()=>({...Object.fromEntries(KITKEYS.map(k=>[k,structuredClone(kit[k])])),logos:signsNow(),voice:kit.voice?kit.voice.wav.split("/").pop():""});
function brandMark(alone=false){ // before a change; typing, or one drag, is one step back. alone: a step of its own
  if(alone||performance.now()-kitStep>700) kitPast.push(brandState()); kitStep=alone?0:performance.now(); tellUndo();
}
function tellUndo(){const b=$("[data-act=brandundo]"); if(b) b.disabled=!kitPast.length;}
function brandChange(change,send){ // what the server has to answer first, after all that waits. Says whether it did
  const {id}=kit; brandSave();
  return kitSaving=kitSaving.then(async()=>{let done=false; try{const b=await(send?send():api("/brands/"+id,change)); done=true; keepBrand(b); if(kit?.id===id) kit={...b,...kitNext};}catch(e){oops(e);} if(kit?.id===id){$("#brands")._html=""; paintBrand();} return done;});  // also empties the field for a file
}
async function brandStep(change,send){brandMark(true); const step=kitPast.at(-1), done=await brandChange(change,send); if(!done){kitPast=kitPast.filter(x=>x!==step); tellUndo();} return done;}
function brandRows(){ // what depends on the logo, the colours and the name
  tellUndo(); const b=kit, same=p=>["ground","ink","accent"].every(k=>p[k]===b[k]);
  put($("#brandlook"),`<span class="lab">Colours</span>${b.palettes.length?`<div class="chips hues" role="group" aria-label="Colours that go with the logo">${b.palettes.map((p,i)=>`<button type="button" data-act="brandhues" data-n="${i}" data-k="rh${i}" aria-pressed="${same(p)}" aria-label="Set ${i+1}" style="background:${esc(p.ground)};color:${esc(p.ink)}"><b>Aa</b><i style="background:${esc(p.accent)}"></i></button>`).join("")}</div>`:""}
    <div class="spots">${[["ground",tr("Ground")],["ink",tr("Words")],["accent",tr("Accent")]].map(([k,n])=>hue(n,"rc"+k,`data-r="${k}"`,b[k])).join("")}</div>
    <span class="lab">${tr("More colours")}</span><div class="spots spare">${b.extra.map((c,i)=>`<div class="spot">${hue(tr("Colour {n}",{n:i+4}),"re"+i,`data-r="extra" data-n="${i}"`,c)}<button type="button" class="icon quiet" data-act="huedrop" data-n="${i}" data-k="rx${i}" aria-label="${tr("Remove colour {n}",{n:i+4})}">${icon("x")}</button></div>`).join("")}${b.extra.length<EXTRAHUES?`<button type="button" class="quiet" data-act="hueadd" data-k="hueadd">${icon("plus")}${tr("Add a colour")}</button>`:""}</div><p class="dust small">${tr("They stand ready in every colour field.")}</p>${hardNote("rcground rcink",b.ground,b.ink)}
    ${fontPick("brandfont",b.font,b.name,{label:tr("Font of the headlines"),fold:true})}${fontPick("brandtextfont",b.textfont,b.line||b.name,{label:tr("Font of the smaller words"),none:tr("Chosen by itself"),fold:true})}${b.lacks?`<p class="note warn">This font does not have all the letters of your name or line. Choose another one, or those words are left out.</p>`:""}
    <span class="lab">${tr("Sizes of its posters")}</span><p class="dust small">${b.sizes.length?b.sizes.map(shapeOf).map(s=>s.own?sizeSays(s):s.name).join(" · "):tr("The usual six. Choose others, and new posters of this brand come in them.")}</p><button type="button" data-act="brandsizes" data-k="brandsizes" aria-haspopup="dialog">${tr("Choose sizes")}</button>`);
}
function tellBrand(){document.querySelectorAll("[data-sees]").forEach(i=>{i.src=brandPic(kit,i.dataset.sees,i.dataset.sees==="card"?960:640);});}
function brandSet(change){brandMark(); Object.assign(kit,change); Object.assign(kitNext,change); clearTimeout(kitTimer); kitTimer=setTimeout(brandSave,400);}
function brandSave(){ // in their order; what could not be saved is sent again with the next change
  clearTimeout(kitTimer); const {id}=kit||{};
  return kitSaving=kitSaving.then(async()=>{
    const sent=kitNext; if(!id||!Object.keys(sent).length) return; kitNext={};
    try{kitAway=false; const b=await api("/brands/"+id,sent); keepBrand(b); if(kit?.id===id){kit={...b,...kitNext}; tellBrand(); brandRows();}}
    catch(e){kitAway=!e.status; if(kit?.id===id) kitNext={...sent,...kitNext}; oops(e);}
  });
}
async function brandLeave(){ // called before another page opens; false: stay, or the change would be lost
  await brandSave(); if(kitAway&&Object.keys(kitNext).length){location.hash="#/brands/"+kit.id; return false;}
  kit=null; kitNext={}; return true;
}
function brandTyped(k,v,el){
  if(el.type==="file") return; if(k==="name"){$("#brandname").textContent=v; if(!v.trim()){delete kitNext.name; return;}}  // it needs one: the last one stays
  if(k==="voice") return v&&brandStep({voice:v});
  if(k==="extra") v=kit.extra.map((c,i)=>i===+el.dataset.n?v:c);
  brandSet({[k]:v});
}
function brandTook(file){const {id}=kit, fd=new FormData(); fd.set("file",file); return brandStep(null,()=>api(`/brands/${id}/logo`,fd));}
function siteDialog(){
  const d=$("#dialog"); kitPage={url:"",reading:false,got:null,pics:[],pick:0,name:"",line:"",about:""}; d.className="frompage"; d._html=""; d.onclose=()=>{kitPage=null; d._html=""; d.innerHTML=""; $("[data-act=brandsite]")?.focus();}; paintSite(); d.showModal(); $("#siteurl").focus();
}
function paintSite(){
  const {url,reading,got,pics,pick}=kitPage;
  put($("#dialog"),`<div class="shead"><h2>A brand from your website</h2><form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div><form id="siteform">
    <div class="field"><label for="siteurl">Address of your website</label><div class="pageurl"><input id="siteurl" type="text" inputmode="url" autocomplete="off" spellcheck="false" placeholder="yourshop.com" data-k="url" value="${esc(url)}" required${reading?" disabled":""}><button${got?"":' class="primary"'} data-k="read" type="${got?"button":"submit"}" data-act="readsite"${reading?" disabled":""}>${reading?"Reading…":got?"Read again":"Read the website"}</button></div></div>
    ${got?`${pics.length?`<h3 id="signs">Which one is your logo?</h3><div class="pagepics signs" role="group" aria-labelledby="signs">${pics.map((p,i)=>`<button type="button" data-act="sitepic" data-i="${i}" data-k="s${i}" aria-pressed="${i===pick}" aria-label="Logo ${i+1}"><img src="${esc(p)}" alt=""></button>`).join("")}</div>`:`<p class="note">There is no logo on this page that can be used. You can add it in a moment.</p>`}
      ${field("Name",`<input type="text" name="called" maxlength="60" value="${esc(kitPage.name)}" required>`)}${field("Line under the logo",`<input type="text" name="line" maxlength="80" value="${esc(kitPage.line)}">`)}${field("What the writer should know",`<textarea name="about" rows="3" maxlength="800" placeholder="What you sell and to whom, how you talk">${esc(kitPage.about)}</textarea>`)}
      <div class="end"><button class="primary" data-k="use">${pics.length&&pick<0?"Make it without a logo":"Make the brand"}</button></div>`
      :`<p class="dust small">Slate Studio takes the name, the logo, the colours from the logo and what the page says about you. You can change all of it. Use only a brand that is yours, or that you work for.</p>`}</form>`);
}
async function readSite(){
  const mine=kitPage; if(!mine||mine.reading) return; mine.url=$("#siteurl").value.trim(); if(!mine.url) return $("#siteurl").focus();
  Object.assign(mine,{reading:true,got:null}); paintSite();
  try{const got=await api("/brands/page",{url:mine.url}), pics=[];
    for(const l of got.logos){if(l.startsWith("data:")) pics.push(l); else try{const b=await drawSvg(l); pics.push(await new Promise(ok=>{const r=new FileReader(); r.onload=()=>ok(r.result); r.readAsDataURL(b);}));}catch{}}  // one that cannot be drawn is left out
    Object.assign(mine,{got,pics:[...new Set(pics)],url:got.url,name:got.name,line:got.line,about:got.about}); mine.pick=mine.pics.length?0:-1;}
  catch(e){oops(e);}
  mine.reading=false; if(kitPage===mine){paintSite(); (mine.got?$("[data-act=sitepic]")||$("#siteform [name=called]"):$("#siteurl")).focus();}
}
async function useSite(){
  const mine=kitPage; if(!mine.got||document.activeElement.id==="siteurl") return readSite();  // Enter in the address reads it again
  const {called,line,about}=$("#siteform").elements, fd=new FormData(), b=$("#siteform .end button"); fd.set("name",called.value); fd.set("line",line.value); fd.set("about",about.value); fd.set("hue",mine.got.hue); b.disabled=true;
  try{if(mine.pick>=0) fd.set("file",await(await fetch(mine.pics[mine.pick])).blob(),"logo.png"); const x=await api("/brands",fd); keepBrand(x); if(kitPage===mine) $("#dialog").close(); go("#/brands/"+x.id);}
  catch(e){b.disabled=false; oops(e);}
}
const brandActs={
  brandsite:siteDialog, readsite:readSite,
  sitepic:b=>{const i=+b.dataset.i, {called,line,about}=$("#siteform").elements; Object.assign(kitPage,{pick:kitPage.pick===i?-1:i,name:called.value,line:line.value,about:about.value}); paintSite();},
  brandnew:async()=>{const name=await askText("New brand","What is it called?","Make it",false,""); if(!name) return; const fd=new FormData(); fd.set("name",name); try{const b=await api("/brands",fd); go("#/brands/"+b.id);}catch(e){oops(e);}},
  brandfont:b=>{brandSet({font:b.dataset.v}); brandRows();}, brandtextfont:b=>{brandSet({textfont:b.dataset.v}); brandRows();},
  hueadd:()=>{brandSet({extra:[...kit.extra,kit.accent]}); brandRows(); $(`[data-k=re${kit.extra.length-1}]`).click();},
  huedrop:b=>{brandSet({extra:kit.extra.filter((c,i)=>i!==+b.dataset.n)}); brandRows(); $("[data-k=hueadd]").focus();},
  brandundo:async()=>{const was=kitPast.pop(); if(!was) return; kitStep=0; clearTimeout(kitTimer); kitNext={}; tellUndo(); if(!await brandChange(was)&&kit) kitPast.push(was); tellUndo(); const b=$("[data-act=brandundo]"); (b?.disabled?$("#brands a"):b)?.focus();}, brandhues:b=>{const {ground,ink,accent}=kit.palettes[b.dataset.n]; brandSet({ground,ink,accent}); brandRows();},
  signdrop:b=>brandStep({logos:signsNow().filter(l=>l.file!==b.dataset.v)}).then(()=>$("[data-r=logo]")?.focus()),
  signdark:b=>{const {wide,dark}=kit.logos.find(l=>l.file===b.dataset.v); return brandStep({logos:kit.logos.map(l=>({file:l.file,dark:l.file===b.dataset.v?!dark:l.wide===wide?dark:l.dark}))}).then(()=>$(`[data-k="${b.dataset.k}"]`)?.focus());},  // the other one of its shape takes its place
  brandunvoice:()=>{if(playing===kit.voice.wav) hear(playing); return brandStep({voice:""});},
  brandsizes:()=>{const {id}=kit; chooseSizes(kit.sizes,sizes=>{if(kit?.id===id){brandSet({sizes}); brandRows();}},tr("New posters of this brand come in these sizes. With none chosen they come in the usual six."));},
  branddrop:async()=>{const {id,name}=kit; await brandSave();  // Undo brings the last change back too
    try{await dropKept("brands",id,name);}catch(e){return oops(e);} kitNext={}; kit=null; go("#/brands");},
  brandad:()=>{DRAFT.brand=kit.id; go("#/make/ad");}, brandposter:()=>{LEFT.poster={...LEFT.poster,brand:kit.id}; go("#/make/poster");},
  brandall:()=>{wearing=kit.id; showing=seeking=inProject=""; go("#/work");},
  // from the logo room, on the open film and on the open poster
  logobrand:async b=>{b.disabled=true; const fd=new FormData(); fd.set("made",L.id); try{await saveLogo(); const x=await api("/brands",fd); keepBrand(x); go("#/brands/"+x.id);}catch(e){oops(e); b.disabled=false;}},
  filmbrand:async b=>{if(busy()) return; const fid=F.fid, brand=b.dataset.v; try{await settle(); const v=await api(`/film/${fid}/brand`,{brand}); if(F?.fid===fid) took(v,"The film wears the brand now.");}catch(e){oops(e);}},
  billbrand:async b=>{const {id}=bill, brand=b.dataset.v; try{if(billTimer) await savePoster(bill); if(bill?.id!==id) return; billMark(); billStep=0; const got=await api(`/poster/${id}/brand`,{brand}); if(bill?.id===id){bill=got; const x=library.find(x=>x.id===id); if(x) x.brand=brand; paintPoster(); paintLibrary();}}catch(e){oops(e);}},
};

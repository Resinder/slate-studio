"use strict";
// The dubbing room: #/make/dub starts one and lists them all; #/make/dub/<id> is one of them: its video or recording, its lines to correct, and the new one.
let dub=null, dubNew={lines:{},names:{}}, dubSaving=Promise.resolve(), dubSoon=0, dubEnd=0;  // dubNew: typed, but not saved yet
const dubVoice=new Audio(), tongue=k=>O.langs[k]||k, tongues=(cur,none)=>opt("",none,cur)+langs(cur);
// several languages at once, as in a form: name="to" for each that is chosen. without: those that are there already
const tongueChips=(label,without=[])=>`<fieldset class="tongues"><legend class="lab">${label}</legend><div class="chips">${Object.keys(O.langs).filter(k=>!without.includes(k)).map(k=>`<label class="chip"><input type="checkbox" name="to" value="${k}">${esc(tongue(k))}</label>`).join("")}</div></fieldset>`;
const tonguesIn=el=>[...el.querySelectorAll(".tongues :checked")].map(i=>i.value), tongueList=all=>new Intl.ListFormat(SPEAKS.lang).format(all);
const dubThing=()=>dub.sound?"recording":"video";
const headcount=n=>`<input type="number" name="people" data-auto="1" min="1" max="20" placeholder="Find out"${n?` value="${n}"`:""}>`;

// ---- all of them ----
const SHOWN=["en","tr","es","ja"];  // the languages of frontend/examples/dub; the first is the original
const dubShown=()=>`<section id="dubshown"><div class="shelf"><h2>Hear an example</h2></div><video controls playsinline preload="none" poster="/static/examples/dub/news.webp" src="/static/examples/dub/en.mp4" aria-label="A cat reads the news"></video>
    <div class="seg" role="group" aria-label="Language of the example">${SHOWN.map((k,i)=>`<button type="button" data-act="dubtry" data-v="${k}" aria-pressed="${!i}">${esc(tongue(k))}</button>`).join("")}</div>
    <p class="note small">Slate Studio made the whole sketch in English, also the voices: they belong to nobody. Then it dubbed it. Listen how both voices stay the same, and the music too.</p></section>`;
function dubsPage(){
  page="dubs"; document.title="Dubbing · Slate Studio";
  app.innerHTML=`<div class="page quick"><form id="dubform"><h1>${tr("Dubbing")}</h1>${can("dub")?"":needs("Listening","the Dubbing models")}${can("speech")?"":needs("Speaking","VoxCPM2")}
    <div class="field"><span class="lab">Your file</span>${drop("file","A video, a podcast, a radio spot: drop or paste it, or click",ACCEPT.sound," required")}</div>
    ${tongueChips(tr("New languages"))}<p class="dust small">${tr("Choose one or several. Slate Studio listens only once, and each language becomes a dub of its own.")}</p>
    <div class="pair">${field("Spoken now",`<select name="lang">${tongues("","Find out")}</select>`)}${field("How many people speak",headcount(0))}</div>
    ${check(`name="sure" value="true" required`,false,"I may use these voices","They are copied to say the new words. Ask the people who speak.")}
    <p class="note small">You correct the words before anybody says them. Music and noises stay, but singing counts as a voice and is lost under the new lines.</p>
    <div class="send"><button class="primary submit">Listen and translate</button></div></form><div><div id="dublist"></div>${dubShown()}</div></div>`;
  paintDubs(); unpack();
}
const dubHow=d=>d.ready&&d.step===null&&!d.error?`In ${esc(tongue(d.to))}`:`${esc(tongue(d.to))}: `+(d.step!==null?`<span class="live">${esc(d.step)}</span>`:d.error?`<span class="err">Stopped with an error</span>`:d.lines?`${d.lines===1?"one line":d.lines+" lines"} to check`:"not listened to yet");
async function paintDubs(){
  clearTimeout(pollTimer); let all; try{all=(await api("/dubs")).items;}catch(e){if(page==="dubs"){if($("#dublist .tile")) pollTimer=setTimeout(paintDubs,4000); else failed($("#dublist"),e);} return;} if(page!=="dubs") return;
  put($("#dublist"),all.length?`<div class="shelf"><h2>Your dubs</h2><span class="dust small">${all.length}</span></div>${tilesOf(all.map(dubWork))}`
    :`<div class="empty">${icon("voice")}<h2>No dubs yet</h2><p>Slate Studio writes down who says what, translates it, and says it again in their own voices. The sounds behind them stay as they are.</p></div>`);
  if(all.some(d=>d.step!==null)) pollTimer=setTimeout(paintDubs,2000);
}
async function dubGo(form){
  const fd=new FormData(form), b=form.querySelector(".submit"), name=b.textContent; if(!fd.get("people")) fd.delete("people");
  if(!fd.get("to")){toast(tr("Choose a new language first.")); return form.querySelector(".tongues input").focus();}
  b.disabled=true; b.textContent="Sending the file…";  // a large file takes a while to arrive
  try{const {id,also}=await api("/dub",fd); [id,...also.map(x=>x.id)].forEach(gather); if(page==="dubs") location.hash="#/make/dub/"+id; else toast("Your file has arrived. You find it under Dubbing.");}catch(e){oops(e); b.disabled=false; b.textContent=name;}
}

// ---- one of them ----
async function dubPage(id){
  page="dub"; dub=null; dubNew={lines:{},names:{}}; app.innerHTML=`<p class="page dust">Opening…</p>`;
  let d; try{d=await api("/dub/"+id);}catch(e){if(location.hash!=="#/make/dub/"+id) return; if(e.status===404){oops(e); location.hash="#/make/dub";} else{app.innerHTML=`<div class="page"></div>`; failed(app.firstChild,e,["#/make/dub","All dubs"]);} return;}
  if(location.hash!=="#/make/dub/"+id) return;
  dub=d;
  app.innerHTML=`<div class="page quick"><div class="dubside"><div><a class="btn quiet" href="#/make/dub">${icon("left")}All dubs</a><div class="flowname" id="dubname"></div><p class="dust" id="dubwhat"></p><div id="dubkin"></div></div>
    <div id="dubnow"></div><div id="dubtabs"></div><${d.sound?"audio":"video"} id="dubplay" aria-label="The dubbed ${dubThing()}" controls playsinline preload="metadata"></${d.sound?"audio":"video"}><fieldset id="dubmore"></fieldset></div><fieldset id="dublines"></fieldset></div>`;
  paintDubName(); const v=$("#dubplay"); v.ontimeupdate=()=>{if(dubEnd&&v.currentTime>=dubEnd) v.pause();}; v.onpause=()=>{dubEnd=0;};
  dubShow(!!d.file); paintDub(); if(d.step!==null) pollTimer=setTimeout(dubPoll,1500);
}
const paintDubName=()=>{document.title=`${dub.title} · Slate Studio`; put($("#dubname"),`<h1>${esc(dub.title)}</h1>${penButton(dub)}`);};
function dubShow(made){ // the new video or the original, at the same moment
  const v=$("#dubplay"), src=made?`${url(dub.file)}?v=${dub.at}`:url(dub.src), at=v.currentTime; if(v.getAttribute("src")!==src){v.src=src; v.currentTime=at;}
  put($("#dubtabs"),dub.file?`<div class="seg" role="group" aria-label="Which one to play">${[["","Original"],["1","Dubbed"]].map(([k,n])=>`<button type="button" data-act="dubshow" data-v="${k}" data-k="show${k}" aria-pressed="${!!k===made}">${n}</button>`).join("")}</div>`:"");
}
const dubSays=l=>!l.said?"":!l.wav?"Not spoken yet":!l.fresh?"Changed, will be spoken again":esc(l.note);
function dubRow(l,i){
  const k=x=>`data-k="${x}${l.id}"`, words=(f,label,hint)=>`<textarea data-dub="${f}" ${k(f)} maxlength="1000" aria-label="${esc(label)}, line ${i+1}" placeholder="${hint}">${esc(l[f])}</textarea>`;
  const does=(act,ic,label,v="")=>`<button type="button" class="quiet" data-act="${act}" data-v="${v}" ${k(act+v)} aria-label="${label}, line ${i+1}">${icon(ic)}${label}</button>`;
  const time=(f,label)=>`<label>${label}<input type="number" data-dub="${f}" ${k(f)} min="0" max="${dub.seconds}" step=".01" value="${l[f]}" aria-label="${label==="to"?"Ends":"Begins"} at second, line ${i+1}"></label>`;
  const shape=(what,ic,label,hint)=>`<button type="button" class="icon quiet" data-act="dubcut" data-v="${what}" ${k(what)} aria-label="${label}, line ${i+1}" title="${hint}">${icon(ic)}</button>`;
  return `<li data-id="${l.id}"><div class="dubhead"><select data-dub="who" ${k("who")} aria-label="Who says line ${i+1}">${dub.speakers.map(s=>opt(s.id,s.name,l.who)).join("")}${opt("new","Somebody else",l.who)}</select>${time("start","from")}${time("end","to")}<span class="dust">s</span><span class="small says">${dubSays(l)}</span>
    <span class="shapers">${shape("split","split","Split","Split this line where the cursor is in the original text, or near its middle")}${i<dub.lines.length-1?shape("join","join","Join with the next","Join with the next line"):""}${shape("drop","x","Remove","Remove this line: the original voice stays here")}</span></div>
    <div class="pair"><div>${words("text",tongue(dub.lang),"")}${does("dubhear","play","Original")}${does("dubmake","redo","Translate again","translate")}</div>
    <div>${words("said",tongue(dub.to),"Empty: the original voice stays here.")}${l.wav?does("dubsaid","play","New voice"):""}${l.said?does("dubmake","voice",l.wav?"Say it again":"Say it","say"):""}</div></div></li>`;
}
function paintDub(){
  const d=dub, busy=d.step!==null, ls=d.lines, newTongues=Object.keys(O.langs).filter(k=>k!==d.to&&!d.also.some(x=>x.to===k));
  $("#dubwhat").textContent=`${d.lang?`${tongue(d.lang)} to `:"To "}${tongue(d.to)}, ${clock(d.seconds)}`; paintDubNow();
  put($("#dubmore"),!ls.length?"":`<div class="btnrow"><button type="button" data-act="dubadd" title="At the moment where the player stands">${icon("plus")}Add a line here</button>${namesButton()}</div><h2>Who speaks</h2>${d.speakers.map(s=>`<input type="text" data-dub="name" data-who="${s.id}" data-k="${s.id}" maxlength="60" aria-label="Name of ${esc(s.name)}" value="${esc(s.name)}">`).join("")}
    <details><summary>Subtitles</summary><p class="dust small">What is said, as an SRT file for YouTube or a player.</p><div class="btnrow">${[["said",d.to],["text",d.lang]].filter(([f])=>ls.some(l=>l[f])).map(([f,t])=>`<a class="btn" data-dubsubs="${f}" href="/dub/${d.id}/subtitles.srt?of=${f}" download="${esc(`${d.title} (${tongue(t)}).srt`)}">${icon("download")}${esc(tongue(t))}</a>`).join("")}</div></details>
    <details><summary>${tr("More languages")}</summary>${newTongues.length?`${tongueChips(tr("New languages"),[d.to,...d.also.map(x=>x.to)])}<p class="dust small">${tr("Each becomes a dub of its own, from the lines you see here. This one stays as it is.")}</p><button type="button" data-act="dubmore">${icon("globe")}${tr("Add these languages")}</button>`:""}<button type="button" class="quiet" data-act="dubturn">Translate all lines again</button></details>
    <details><summary>Heard wrong?</summary><div class="pair">${field("Spoken now",`<select name="lang">${tongues(d.lang,"Find out")}</select>`)}${field("How many people speak",headcount(d.people))}</div><button type="button" data-act="dublisten">Listen again from the beginning</button></details>${d.file?madeLine(d):""}`);
  put($("#dublines"),ls.length?`<ol>${ls.map(dubRow).join("")}</ol>`:busy?`<div class="empty">${icon("voice")}<h2>Slate Studio is listening</h2><p>The lines appear here. You can close this page meanwhile.</p></div>`:"");
  $("#dubmore").disabled=$("#dublines").disabled=busy;
}
// the same video in other languages, and those that still say what stood in the original before it was corrected
const dubBehind=()=>[...dub.also,dub].filter(x=>x.behind);
function paintDubKin(){
  const late=dubBehind(); put($("#dubkin"),(dub.also.length?`<p class="small">${tr("Also in {langs}",{langs:tongueList(dub.also.map(x=>`<a href="#/make/dub/${x.id}">${esc(tongue(x.to))}</a>`))})}</p>`:"")
    +(late.length&&dub.step===null?`<div class="note">${tr("The original was corrected since it was translated into {langs}. What you corrected there by hand stays.",{langs:tongueList(late.map(x=>esc(tongue(x.to))))})}<br><button type="button" data-act="dubfollow" data-k="dubfollow">${icon("redo")}${tr("Translate these lines again")}</button></div>`:""));
}
function paintDubNow(){
  paintDubKin();
  const d=dub, ls=d.lines, todo=ls.filter(l=>l.said&&!l.fresh).length, big=(what,name)=>`<button class="primary" data-act="dubmake" data-v="${what}">${name}</button>`;
  put($("#dubnow"),d.step!==null?`<div class="now"><span class="live">Working</span><span>${esc(d.step)}</span><span class="grow"></span><button class="stop" data-act="dubhalt">Stop</button></div>`
    :(d.error?`<div class="fail" role="alert">${esc(d.error)}</div>`:"")+(!ls.length?big("listen","Listen to it"):!ls.some(l=>l.said)?big("translate","Translate the lines")
    :d.ready?`<a class="btn primary" href="${url(d.file)}" download="${esc(`${d.title} (${tongue(d.to)})${d.file.slice(d.file.lastIndexOf("."))}`)}">${icon("download")}Download the ${dubThing()}</a>`
    :big("all",`Make the ${dubThing()}${d.file?" again":""}`)+`<p class="dust small">${todo?`Read the lines first. ${todo===1?"One is":todo+" are"} still to be spoken.`:"All lines are spoken."}</p>${d.file?`<a class="btn quiet" href="${url(d.file)}" download="${esc(d.title+d.file.slice(d.file.lastIndexOf(".")))}">${icon("download")}Download the ${dubThing()} from before</a>`:""}`));
}
async function dubPoll(){
  clearTimeout(pollTimer); const id=dub.id, had=dub.at; let d=null; try{d=await api("/dub/"+id);}catch(e){if(e.status===404) location.hash="#/make/dub";}
  if(page!=="dub"||dub?.id!==id) return;
  if(d){dub=d; paintDub(); if(d.step===null){if(d.file&&d.at!==had) dubShow(true); if(!d.error) aloud("Ready.");}}
  if(dub.step!==null) pollTimer=setTimeout(dubPoll,1500);
}
async function dubStart(body){
  try{await dubSave(); const d=await api(`/dub/${dub.id}/make`,body); if(page!=="dub"||dub.id!==d.id) return; dub=d; paintDub(); clearTimeout(pollTimer); pollTimer=setTimeout(dubPoll,700);}catch(e){oops(e);}
}

// ---- typing: saved after a moment, and before anything else happens ----
const dubOpen=()=>Object.keys(dubNew.lines).length+Object.keys(dubNew.names).length>0;
const dubLine=el=>dub.lines.find(l=>l.id===el.closest("li").dataset.id);
function dubTyped(el){
  const k=el.dataset.dub, time=k==="start"||k==="end", v=time?+el.value:el.value;
  if(k==="name"){if(!v.trim()) return; const id=el.dataset.who; dub.speakers.find(s=>s.id===id).name=dubNew.names[id]=v; document.querySelectorAll(`#dublines option[value="${id}"]`).forEach(o=>o.textContent=v);}
  else{const l=dubLine(el), t={...l,[k]:v}; if(time&&(!el.value||!el.checkValidity()||t.start>=t.end)) return; l[k]=v; (dubNew.lines[l.id]??={})[k]=v;}
  clearTimeout(dubSoon); dubSoon=setTimeout(()=>dubSave().catch(oops),600);
}
function dubLeft(el){ // what cannot be goes back to what it was
  const k=el.dataset.dub;
  if(k==="name") el.value=dub.speakers.find(s=>s.id===el.dataset.who).name;
  else if((k==="start"||k==="end")&&(!el.value||+el.value!==dubLine(el)[k])){el.value=dubLine(el)[k]; toast("A line has to end after it begins, and before the end of the whole.");}
}
const dubSave=()=>dubSaving=dubSaving.catch(()=>{}).then(async()=>{
  clearTimeout(dubSoon); if(!dubOpen()) return; const sent=dubNew, id=dub.id; dubNew={lines:{},names:{}}; let d;
  try{d=await api("/dub/"+id,{lines:Object.entries(sent.lines).map(([id,l])=>({id,...l})),names:sent.names});}
  catch(e){if(e.status!==404){for(const i in dubNew.lines) sent.lines[i]={...sent.lines[i],...dubNew.lines[i]}; Object.assign(sent.names,dubNew.names); dubNew=sent;} throw e;}  // nothing typed is lost: it goes with the next try
  if(page!=="dub"||dub?.id!==id||dubOpen()) return;
  const moved=d.lines.some((l,i)=>l.id!==dub.lines[i]?.id)||d.speakers.length!==dub.speakers.length, many=d.lines.some((l,i)=>!l.said!==!$(`#dublines li[data-id="${l.id}"] [data-v=say]`)); dub=d; paintDubNow();
  if(moved||many&&!$("#dublines").contains(document.activeElement)) return paintDub();
  d.lines.forEach(l=>{$(`#dublines li[data-id="${l.id}"] .says`).innerHTML=dubSays(l);}); $("#dublines")._html=null;  // only this: somebody types here
});
async function dubCut(what,line,at=0){ // the server splits, joins, takes out or adds, and tells all lines
  try{await dubSave(); const id=dub.id, had=dub.lines.map(l=>l.id), d=await api(`/dub/${id}/lines`,{what,line,at}); if(page!=="dub"||dub?.id!==id||dubOpen()) return;
    dub=d; paintDub(); const next=d.lines.find(l=>!had.includes(l.id)); if(next&&what!=="undo"){const el=$(`#dublines li[data-id="${next.id}"]`); el.scrollIntoView({block:"nearest"}); el.querySelector("[data-dub=text]").focus({preventScroll:true});}
    if(what!=="undo") toast({split:"One line became two.",join:"Two lines became one.",drop:"The line is taken out. The original voice stays there.",add:"A new line. Write its words."}[what],"dubundo","Undo");}catch(e){oops(e);}
}
window.addEventListener("beforeunload",e=>{if(dubOpen()){dubSave().catch(()=>{}); e.preventDefault();}});

const dubActs={
  dubtry:b=>{const v=$("#dubshown video"), at=v.ended?0:v.currentTime, src=`/static/examples/dub/${b.dataset.v}.mp4`;  // the same moment, in another language
    for(const x of b.parentElement.children) x.setAttribute("aria-pressed",x===b); if(v.getAttribute("src")!==src){v.src=src; v.currentTime=at;} v.play().catch(()=>{});},
  dubshow:b=>dubShow(!!b.dataset.v), dubhalt:b=>{b.disabled=true; stopJob(dub.id).then(ok=>{b.disabled=ok;}).catch(oops);},
  dubhear:b=>{const l=dubLine(b), v=$("#dubplay"); dubVoice.pause(); v.pause(); dubShow(false); v.currentTime=l.start; v.play().then(()=>{dubEnd=l.end;}).catch(()=>toast(`Your browser cannot play this ${dubThing()}.`));},
  dubsaid:b=>{$("#dubplay").pause(); dubVoice.src=url(dubLine(b).wav); dubVoice.play().catch(oops);},
  dubmake:b=>dubStart({what:b.dataset.v,line:b.closest("li")?.dataset.id||"",...(b.dataset.v==="listen"?{lang:dub.lang,people:dub.people}:{})}),
  dubcut:b=>{const l=dubLine(b), t=b.closest("li").querySelector("[data-dub=text]"); dubCut(b.dataset.v,l.id,b.dataset.v==="split"&&t.selectionStart===t.selectionEnd?t.selectionStart:0);},
  dubadd:()=>dubCut("add","",$("#dubplay").currentTime||0), dubundo:()=>{$("#toast").hidden=true; if(page==="dub"&&dub) dubCut("undo","");},
  dubturn:async()=>{if(await ask("Translate all lines again?","The new translations replace the ones you see, also those you corrected.","Translate")) dubStart({what:"translate"});},
  dubmore:async b=>{const langs=tonguesIn($("#dubmore")), {id}=dub; if(!langs.length) return toast(tr("Choose a new language first.")); b.disabled=true;
    try{await dubSave(); const d=await api(`/dub/${id}/also`,{langs}); toast(tr("In the queue: {langs}. Each opens as its own dub.",{langs:tongueList(langs.map(k=>esc(tongue(k))))})); if(page==="dub"&&dub?.id===id){dub=d; paintDub();}}catch(e){oops(e);} b.disabled=false;},
  dubfollow:async b=>{ // each in its own dub; this one last, because the page then watches it
    b.disabled=true; const {id}=dub, late=dub.also.filter(x=>x.behind), here=dub.behind; let bad=null;
    try{await dubSave();}catch(e){b.disabled=false; return oops(e);}
    for(const x of late) try{await api(`/dub/${x.id}/make`,{what:"follow"}); x.behind=0;}catch(e){bad=e;}
    if(page!=="dub"||dub?.id!==id) return bad&&oops(bad); for(const x of late) if(!x.behind) dub.also.find(y=>y.id===x.id).behind=0;
    b.disabled=false; if(here) await dubStart({what:"follow"}); else paintDubKin();
    if(bad) oops(bad); else if(late.length) toast(tr("The lines are being translated again. Read them there, then make the new version."));},
  dublisten:async()=>{const lang=$("#dubmore [name=lang]").value, people=+$("#dubmore [name=people]").value||0;
    if(await ask("Listen again?","All lines are written down and translated anew. Your corrections are lost.","Listen again")) dubStart({what:"listen",lang,people});},
};

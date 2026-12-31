"use strict";
// A new film from a finished script: its words stay as they are, and the brief shows how it is divided into scenes while it is typed.
let SC={text:"",got:null,error:""}, scriptTimer=0, cutTurn=0;  // what POST /script said about this text; auto: the beats that begin a scene by themselves, hand: {beat: whether the user lets it begin one}, words: of each beat
try{const {words,hand}=JSON.parse(sessionStorage.getItem("slate.cuts")); Object.assign(SC,{words,hand:new Map(hand)});}catch{}  // the page was loaded again: app.js keeps the text
window.addEventListener("pagehide",()=>{try{sessionStorage.setItem("slate.cuts",JSON.stringify({words:SC.words||[],hand:[...SC.hand||[]]}));}catch{}});
const cutsOf=sc=>[...sc.words.keys()].filter(at=>sc.hand.get(at)??sc.auto.includes(at));
const ownCuts=()=>scriptOn()&&SC.text===DRAFT.synopsis&&SC.hand?.size?{cuts:cutsOf(SC)}:{};  // for the film
function keptCuts(was,words){ // the text was changed: the user's cuts before and after that place stay
  const old=was.words||[], hand=new Map(); let a=0, z=0; if(!was.hand?.size) return hand;
  while(a<Math.min(old.length,words.length)&&old[a]===words[a]) a++; while(z<Math.min(old.length,words.length)-a&&old.at(-1-z)===words.at(-1-z)) z++;
  for(const [at,on] of was.hand){const to=at<a?at:at>=old.length-z?at+words.length-old.length:old.length===words.length&&old.length-a-z===1?at:0; if(to>0) hand.set(to,on);} return hand;
}
const scriptOn=()=>DRAFT.exact&&!pics.length&&DRAFT.mode!=="edit";
const SCRIPT_HINT="Narrator: Every morning begins the same way.\n[A woman opens the blinds]\nAda (yawning): Not today.\n\nScreenplays, tables with picture and sound, and plain text for a narrator work too, also from a PDF, Word or Final Draft file.";
let LONG=null; try{LONG=JSON.parse(localStorage.getItem("slate.script"));}catch{}  // a script for several films: {title, parts: [{text, seen, scenes, seconds, made}]}, kept until each is written
const keepLong=v=>{LONG=v; try{v?localStorage.setItem("slate.script",JSON.stringify(v)):localStorage.removeItem("slate.script");}catch{}};  // a browser may refuse
const longAt=text=>LONG?LONG.parts.findIndex(p=>p.text.split("\n",1)[0]===text.split("\n",1)[0]):-1;  // the first line is the title, with the number of the part
const longName=()=>LONG.title?`“${LONG.title}”`:"Your script";
function longDone(text){const n=longAt(text); if(n<0) return; LONG.parts[n].made=true; keepLong(LONG.parts.every(p=>p.made)?null:LONG);}
function longParts(){
  const at=longAt(DRAFT.synopsis), all=LONG.parts, off=writing?" disabled":"";
  return `<details class="divided"${at<0||$("#cuts .divided")?.open?" open":""}><summary>${at<0?`${esc(longName())} is too long for one film. It makes ${all.length}.`:`Part ${at+1} of ${all.length} of ${esc(longName())}`}</summary>
    <p class="dust small">Every part becomes a film of its own. For the same faces in all of them, keep your people in the library and choose them with “From your library”.</p>
    <ol>${all.map((p,n)=>`<li><button type="button" class="quiet" data-act="scriptpart" data-n="${n}"${n===at?' aria-current="true"':""}${off}><b>${esc(p.seen||"Part "+(n+1))}</b><span class="dust small">${p.scenes} scene${p.scenes===1?"":"s"}, about ${clock(p.seconds)}${p.made?`<span class="ok">${icon("check")}Written</span>`:""}</span></button></li>`).join("")}</ol>
    ${at<0?"":`<button type="button" class="quiet" data-act="droplong"${off}>Forget the other parts</button>`}</details>`;
}
function longNext(){ // below an empty brief
  if(!LONG) return ""; const n=LONG.parts.findIndex(p=>!p.made); return `<button type="button" data-act="scriptpart" data-n="${n}">${icon("text")}<span>Go on with ${esc(longName())}: part ${n+1} of ${LONG.parts.length}</span></button>`;
}
const and=list=>new Intl.ListFormat("en").format(list);
function scriptCuts(){
  const {got,error}=SC, open=$("#cuts details:not(.divided)")?.open??true, off=writing?" disabled":""; if(!DRAFT.synopsis.trim()) return ""; if(error) return `<p class="note warn">${esc(error)}</p>`; if(!got) return "";
  if(got.parts) return LONG?longParts():""; const parts=longAt(DRAFT.synopsis)<0?"":longParts();
  const n=got.scenes.length, who=[...new Set(got.scenes.flatMap(s=>s.lines.map(l=>l.speaker)))], names=who.filter(Boolean), all=[...names.slice(0,4),...(names.length>4?[`${names.length-4} more`]:[]),...(who.includes("")?["a narrator"]:[])], talk=all.length?and(all)+(who.length>1?" speak":" speaks"):"nobody speaks";
  return parts+`<details${open?" open":""}><summary>${n} scene${n===1?"":"s"}, about ${clock(got.scenes.reduce((t,s)=>t+(s.seconds||4),0))}: ${esc(talk)}</summary><ol>${got.scenes.map((s,n)=>`<li>${s.joins?cutButton(s.beats[0].at,false,n,off):""}${s.beats.map((b,i)=>(i?cutButton(b.at,true,n,off):"")+beatLine(b)).join("")}</li>`).join("")}</ol></details>`;
}
const cutButton=(at,on,n,off)=>`<button type="button" class="quiet cutter" data-act="scriptcut" data-at="${at}" data-on="${on?1:""}" data-k="cut${at}"${off}>${icon(on?"split":"join")}${on?tr("Split here"):tr("Join with scene {n}",{n})}</button>`;
const beatLine=b=>b.kind==="say"?`<p><b>${esc(b.speaker||"Narrator")}</b>${b.how||b.off&&b.speaker?` <span class="dust">(${esc([b.how,b.off&&b.speaker?"not seen":""].filter(Boolean).join(", "))})</span>`:""} ${esc(b.words)}</p>`
  :`<p class="dust">${{text:"On the picture: ",sound:"Sound: ",music:"Music: "}[b.kind]||""}${esc(b.words)}</p>`;
function paintCuts(){const at=$("#cuts ol:not(.divided ol)")?.scrollTop; put($("#cuts"),scriptCuts()); const list=$("#cuts ol:not(.divided ol)"); if(list&&at) list.scrollTop=at;}
function scriptRead(){ // after a pause in typing
  clearTimeout(scriptTimer); if(!scriptOn()) return; if(!DRAFT.synopsis.trim()) return put($("#cuts"),""); if(SC.text===DRAFT.synopsis) return;
  scriptTimer=setTimeout(readScript,SC.text?400:0);
}
async function readScript(){
  const text=DRAFT.synopsis, was=SC, now={text,got:null,error:"",auto:[],words:[],hand:new Map()};
  try{
    now.got=await api("/script",{text}); now.auto=now.got.scenes.map(s=>s.beats[0].at); now.words=now.got.scenes.flatMap(s=>s.beats.map(b=>b.words)); now.hand=keptCuts(was,now.words);
    if(now.hand.size) try{now.got=await api("/script",{text,cuts:cutsOf(now)});}catch{now.hand.clear();}  // with them it has too many scenes now
  }catch(e){now.error=e.message;}
  if(DRAFT.synopsis===text){SC=now; if(now.got?.parts){const {title,parts}=now.got; keepLong({title,parts:parts.map(p=>({...p,made:LONG?.parts.some(o=>o.made&&o.text===p.text)}))});} paintCuts();} askQuality();
}
async function scriptTake(file){
  if(!file||writing) return; const fd=new FormData(); fd.set("file",file);
  try{const {text}=await api("/script/file",fd); clearPics(); DRAFT.exact=true; DRAFT.synopsis=text; if(page==="films"){paintBrief(); $("#synopsis").focus();}}catch(e){oops(e);}
}
const isScript=f=>/\.(txt|md|fountain|fdx|pdf|docx?|rtf)$/i.test(f.name);  // .doc and .rtf cannot be read: the server says what to do
const scriptActs={
  scriptcut:async b=>{const sc=SC, at=+b.dataset.at, on=!!b.dataset.on, had=new Map(sc.hand), mine=++cutTurn; if(sc.text!==DRAFT.synopsis) return;  // it is being read again
    if(sc.auto.includes(at)===on) sc.hand.delete(at); else sc.hand.set(at,on);
    try{const got=await api("/script",{text:sc.text,cuts:cutsOf(sc)}); if(SC===sc&&mine===cutTurn){sc.got=got; paintCuts();}}catch(e){if(mine===cutTurn) sc.hand=had; oops(e);}},
  scriptpart:b=>{const at=longAt(DRAFT.synopsis); if(at>=0){LONG.parts[at].text=DRAFT.synopsis; keepLong(LONG);}  // what was changed in it stays
    clearPics(); DRAFT.exact=true; DRAFT.synopsis=LONG.parts[b.dataset.n].text; paintBrief(); $("#synopsis").focus(); $("#synopsis").setSelectionRange(0,0); $("#synopsis").scrollTop=0;},
  droplong:async()=>{if(!await ask("Forget the other parts?","This part stays here, and so do the films that are written already. To divide the script again, open it again.","Forget them","Keep them")) return; keepLong(null); paintBrief(); $("#synopsis").focus();},
  exact:()=>{DRAFT.exact=!DRAFT.exact; paintBrief(); $("[data-act=exact]").focus();},
  openscript:()=>{const f=document.createElement("input"); Object.assign(f,{type:"file",accept:".pdf,.docx,.fdx,.fountain,.txt,.md,text/plain",onchange:()=>scriptTake(f.files[0])}); f.click();},
};

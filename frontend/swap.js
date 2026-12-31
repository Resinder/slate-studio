"use strict";
// Another file in the place of one of the user's own on the timeline. film.py, in_place: position, length, words, transition, speed, loudness and frame stay. The video before stays as a take.
const swaps=s=>!!(s&&(s.own&&s.photo||current(s)?.source));  // it shows a photo or video of theirs as it is
const fileIn=(s,t)=>t?.source||t?.photo||s.image, shows=x=>"wav" in x?x.base?.wav||x.wav:fileIn(x,current(x));  // pieces of one file, and copies of it, have this in common
const swapButton=()=>`<button type="button" class="wide" data-act="swapfile" data-k="swapfile"${busy()?" disabled":""} title="${tr("Place, length, words and settings stay")}">${icon("upload")}${tr("Another file in its place")}</button>`;
function swapUnder(e){ // the clip or sound that a file is held over, with Alt
  const el=e.altKey&&!busy()&&e.target.closest?.("#strip :is(.shot,.tone)"); return el&&(el.matches(".tone")||swaps(F.scenes.find(s=>s.id===el.dataset.id)))?el:null;
}
function askWhere(n){ // -> "one", "all", or "" when cancelled
  return new Promise(ok=>{const d=$("#dialog"); d.className=""; d._html=null;
    d.innerHTML=`<h2>${tr("This file is in the film {n} times",{n})}</h2><p>${tr("Pieces and copies of one clip show the same file.")}</p><form method="dialog" class="end"><button value="">${tr("Cancel")}</button><button value="one">${tr("Only here")}</button><button class="primary" value="all">${tr("In all {n}",{n})}</button></form>`;
    d.returnValue=""; d.onclose=()=>ok(d.returnValue); d.showModal();});
}
async function swapIn(files,id){
  const [file]=files, {fid}=F, find=()=>F.sounds.find(x=>x.id===id)||F.scenes.find(s=>s.id===id&&swaps(s)), x=find(), sound=x&&"wav" in x; if(!x||!file||busy()) return;
  if(files.length>1) return toast(tr("Choose one file: it goes in the place of one."));
  if(sound?!isSound(file)&&!isVideo(file):isSound(file)) return toast(sound?tr("In the place of a sound goes a sound, or a video that has one."):tr("In the place of a clip goes a picture or a video."));
  const others=(sound?F.sounds:F.scenes.filter(swaps)).filter(y=>y!==x&&shows(y)===shows(x)).map(y=>y.id), where=others.length?await askWhere(others.length+1):"one";
  if(where&&page==="film"&&F.fid===fid&&find()) upload([file],sound?"sound":"picture",id,-1,where==="all"?others:[]);
}
// what is replaced, as it is now: for reanchor() and toldSwap()
const beforeSwap=ids=>ids.flatMap(id=>{const x=F.sounds.find(x=>x.id===id), i=F.scenes.findIndex(s=>s.id===id), s=F.scenes[i]; return x?[{id,from:x.from,len:x.len}]:swaps(s)?[{id,from:ends(plays(s))[0],len:span(s,i),paced:!!current(s)?.pace}]:[];});
function reanchor(was,list){ // another picture lies there now: the sounds under it stay at their second
  for(const c of was.clips) if(list.some(b=>b.id===c.id)){const i=F.scenes.findIndex(s=>s.id===c.id), t=i>=0&&plays(F.scenes[i]); c.from=t?first(t,i):0;}
}
let lateStart=[];                                           // where the end of the new file is shown, and where the one before began
function toldSwap(list){ // says what is not as it was, because the new file is shorter
  lateStart=[]; let say="";
  for(const b of list){
    const x=F.sounds.find(x=>x.id===b.id), i=F.scenes.findIndex(s=>s.id===b.id), s=F.scenes[i], t=s&&plays(s); if(!x&&!s) continue;
    const from=x?x.from:ends(t)[0], len=x?x.len:span(s,i), name=x?x.name:clipName(i), left=x?x.sec-b.from:t?t.sec-b.from:0, lost=b.paced&&t&&!t.pace;
    if(!lost&&from<b.from-.05&&left>(x?SHORTEST:KEEP)+.05) lateStart.push(b);
    say||=lost?tr("{name}: the new file is too short for the changes of speed. They are gone.",{name}):len<b.len-.05?tr("{name}: the new file is shorter. It lasts {now} now, not {was}.",{name,now:secs(len),was:secs(b.len)}):lateStart.includes(b)?tr("{name}: the new file ends sooner, so what you use of it begins {time} earlier.",{name,time:secs(b.from-from)}):"";
  }
  if(lateStart.length) toast(say,"swapstart",tr("Same start, but shorter")); else toast(say||tr("The new file is in its place."),"undo",tr("Undo"));
}
function pickTake(n){ // a file of theirs in the place of another: the scene says which of the two it shows, as film.py does
  const s=scene(), t=s.takes[n], file=t.photo||t.source; change(()=>{
    s.take=n; if(s.state==="new") s.state="ok"; if(s.own&&file&&file!==(t.plain||t).clip){s.photo=!!t.photo; s.image=t.photo||t.image;}
  },fileIn(s,current(s))===fileIn(s,t)?[]:[s]);
}
const swapActs={
  swapfile:()=>{const x=heldTone(); if(x) choose("swaptone",x.id); else if(swaps(scene())) choose("swap",sel);},
  swapstart:()=>{ // where the one before began, up to where the new file ends
    $("#toast").hidden=true; if(page!=="film"||busy()) return; const list=lateStart; lateStart=[];
    change(()=>{for(const b of list){const x=F.sounds.find(x=>x.id===b.id), s=F.scenes.find(s=>s.id===b.id); if(x){x.from=b.from; x.len=cap3(x.sec-b.from);} else if(s&&plays(s)) setEnds(s,b.from,0);}},list);
  },
};

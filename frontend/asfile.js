"use strict";
// ================= the finished film as another file: small enough to send, only its sound, a few seconds as a GIF, or as loud as television asks for (asfile.py) =================
const AF={kind:"small",small:"mb16",sound:"mp3",tv:"tv23",at:0,len:3,of:"",got:null};  // the last choice; at, len: the seconds of the GIF; got: what this film (of: its file) can become, null until the answer is there
const afIs=k=>/^(mb\d+|tv\d+|mp3|wav|gif)$/.test(k), afTo=()=>AF.kind==="gif"?"gif":AF[AF.kind];
const afName=k=>k.startsWith("mb")?k.slice(2)+" MB":k.startsWith("tv")?tr("Television, {n} LUFS",{n:"−"+k.slice(2)}):k.toUpperCase();
const afLine=x=>(x.part?tr("From {at}, {n} seconds",{at:clock(x.part[0]),n:x.part[1]})+" · ":"")+gb(x.size);
const afMost=()=>Math.floor(Math.min(6,AF.got.sec)*10)/10, afLast=()=>Math.max(0,Math.floor((AF.got.sec-AF.len)*10)/10);
const afPart=()=>fold("file",tr("As another file"),tr("Small, sound, GIF, television"),`<div class="asfile" data-asfile></div>`);
document.addEventListener("toggle",e=>{const box=e.target.open&&e.target.querySelector?.("[data-asfile]"); if(box) afLoad(box);},true);
async function afLoad(box){
  const {fid,file}=F; if(AF.of!==file) Object.assign(AF,{of:file,got:null}); afPaint(box); if(AF.got) return;
  let got; try{got=await api(`/film/${fid}/asfile`);}catch(e){if(box.isConnected) put(box,`<p class="note warn">${esc(e.message)}</p>`); return;}
  if(AF.of!==file) return; AF.got=got; AF.len=Math.min(AF.len,afMost()); AF.at=cap3(Math.min(Math.floor(T*10)/10,afLast())); if(box.isConnected) afPaint(box);
}
function afPaint(box=$("#dialog [data-asfile]")){
  if(!AF.got) return put(box,`<p class="dust small" role="status">${tr("Loading…")}</p>`);
  const {kind,got}=AF, warn=t=>`<p class="note warn" role="status">${t}</p>`, say=t=>`<p class="dust small" role="status">${t}</p>`, mute=kind!=="small"&&kind!=="gif"&&!got.sound, p=got.small[AF.small], here=kind==="small"&&p?.as_is, off=!F.built||busy()||mute||kind==="small"&&!p;
  const body={
    small:()=>chips("afpick",tr("Largest size"),Object.keys(got.small).map(k=>[k,afName(k)]),AF.small)
      +(!p?warn(tr("The film is too long for {size}.",{size:afName(AF.small)})):p.poor?warn(tr("The film is long for {size}. The picture shrinks to {w}×{h} and will not look good.",{size:afName(AF.small),w:p.w,h:p.h}))
        :say((p.as_is?tr("The film is small enough already."):p.w===F.size[0]?tr("The picture keeps its size, {w}×{h}.",{w:p.w,h:p.h}):tr("The picture shrinks to {w}×{h}.",{w:p.w,h:p.h}))+" "+tr("WhatsApp takes 16 MB, most e-mail 25 MB."))),
    sound:()=>chips("afpick",tr("Kind of sound file"),[["mp3","MP3"],["wav","WAV"]],AF.sound)+say(AF.sound==="mp3"?tr("Small, for a podcast or a page."):tr("Large, for a radio station or another program.")),
    gif:()=>`<div class="gifshow"><video src="${url(F.file)}#t=${AF.at}" muted playsinline ${calm.matches?`preload="metadata"`:"autoplay"} aria-label="${tr("The seconds you chose")}"></video><button type="button" class="icon" data-act="afplay" data-k="afplay" aria-label="${tr("Play or pause")}">${icon(calm.matches?"play":"pause")}</button></div>`
      +slide('data-gif="at"',tr("Starts at"),AF.at,0,afLast(),.1," s")+slide('data-gif="len"',tr("Length"),AF.len,.5,afMost(),.1," s")+say(tr("It repeats by itself and has no sound.")),
    tv:()=>chips("afpick",tr("Where it is shown"),[["tv23",tr("Europe, −23 LUFS")],["tv24",tr("USA, −24 LUFS")]],AF.tv)+say(tr("The picture stays as it is. The sound gets the level broadcasters ask for.")),
  }[kind]();
  put(box,chips("afkind",tr("Kind of file"),[["small",tr("Small to send")],["sound",tr("Only the sound")],["gif","GIF"],["tv",tr("For television")]],kind)+(mute?warn(tr("This film has no sound.")):body)
    +(here?`<a class="btn" href="${url(F.file)}" download="${esc(F.title)}.mp4" data-k="afmake">${icon("download")}${tr("Download")}</a>`:`<button type="button" data-act="afmake" data-k="afmake"${off?" disabled":""}>${tr("Make this file")}</button>`));
  const film=box.querySelector("video"); if(!film) return;
  film.ontimeupdate=()=>{if(!film.paused&&(film.currentTime>=AF.at+AF.len||film.currentTime<AF.at-.3)) film.currentTime=AF.at;};
  film.onended=()=>{film.currentTime=AF.at; afRun(film);}; film.onplay=film.onpause=()=>{const b=box.querySelector("[data-act=afplay]"); if(b&&!film.ended) b.innerHTML=icon(film.paused?"play":"pause");};
}
const afRun=film=>film.play().catch(()=>{});  // closed meanwhile, or this browser cannot play it: the seconds can still be chosen
document.addEventListener("input",e=>{
  const k=e.target.dataset?.gif, box=k&&e.target.closest("[data-asfile]"); if(!box) return; AF[k]=+e.target.value;
  if(k==="len"){const at=box.querySelector("[data-gif=at]"); AF.at=Math.min(AF.at,afLast()); at.max=afLast(); at.value=AF.at; at.previousElementSibling.value=AF.at+" s";}
  box.querySelector("video").currentTime=AF.at;
});
const afActs={
  afkind:b=>{AF.kind=b.dataset.v; afPaint();}, afpick:b=>{AF[AF.kind]=b.dataset.v; afPaint();},
  afplay:b=>{const film=b.parentElement.querySelector("video"); if(film.paused) afRun(film); else film.pause();},
  afmake:()=>startExport("export",{to:[afTo()],...(AF.kind==="gif"?{part:[AF.at,AF.len]}:{})}),
};

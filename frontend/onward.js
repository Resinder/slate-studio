"use strict";
// One thing is different from the open scene on, or in all scenes: how somebody or something looks, who or what is there in its place, or a voice (backend/onward.py).
// The server says what would be made again before anything is changed.
const TELLER="narrator";
let ON=null;                         // the open dialog: {fid, scene, member, what, to: null until something is chosen, every, plan, reading, drawing, words: for a new look, fit: the writer goes over the words}
const onwardWho=()=>F.cast.find(c=>c.id===ON.member), onwardEntry=()=>kept.find(e=>e.id===onwardWho()?.saved), onwardName=()=>ON.member===TELLER?tr("The narrator"):nameless(onwardWho());
const onwardButton=(s,voice)=>voice||s.cast.length?`<button type="button" class="full" data-act="onward" data-voice="${voice||""}" data-k="onward${voice?"voice":""}" aria-haspopup="dialog">${icon("follow")}${tr("Change from here on")}</button>`:"";
const otherVoice=s=>{const v=s.voiced?.[s.speaker||F.settings.told_by||TELLER]; return v?`<p class="note small">${tr("From an earlier change on, this is said in the voice “{name}”.",{name:esc(v.name)})}</p>`:"";};
const onwardWhats=c=>!c?[["voice",tr("The voice")]]:[["look",c.kind==="person"?tr("How they look"):c.kind==="place"?tr("Light or view"):tr("How it looks")],["who",c.kind==="person"?tr("Somebody else"):c.kind==="place"?tr("Another place"):tr("Another thing")],...(c.kind==="person"&&F.settings.narrate?[["voice",tr("The voice")]]:[])];
function onwardChoices(){            // [{id, name, pic, sound}], what it can become
  const c=onwardWho(), e=onwardEntry();
  if(ON.what==="voice") return [{id:"",name:tr("The usual voice")},...ownFirst(kept).filter(speaksUp).map(e=>({id:e.id,name:e.name,pic:e.small||e.image,sound:e.sample.wav}))];
  if(ON.what==="look"){const mine=c.looks||[]; return [{id:"",name:tr("As usual"),pic:c.image},...mine.map(l=>({id:l.id,name:l.name,pic:l.file})),...(e?.looks||[]).filter(l=>l.file&&!mine.some(m=>m.id===l.id)).map(l=>({id:l.id,name:l.name,pic:l.small||l.file}))];}
  return [...F.cast.filter(x=>x!==c&&x.kind===c.kind&&x.name).map(x=>({id:x.id,name:x.name,pic:x.image})),...ownFirst(kept).filter(x=>x.kind===c.kind&&!F.cast.some(m=>m.saved===x.id)).map(x=>({id:x.id,name:x.name,pic:x.small||x.image,more:tr("From your library")}))];
}
function onwardRow(r){
  const i=F.scenes.findIndex(s=>s.id===r.id), s=F.scenes[i], pic=thumb(s), name=onwardName();
  const stays={video:tr("Shows a video of your own and stays as it is"),picture:tr("Shows a picture of your own and stays as it is"),recording:tr("Is your own recording and stays as it is"),both:tr("Both are in this scene, so it stays as it is")}[r.why];
  const made=[r.again==="picture"?tr("Drawn and filmed again"):r.again?tr("Filmed again"):"",r.lines?tr("Spoken again"):""].filter(Boolean).join(". ");
  return `<li><span class="face">${pic?`<img src="${url(pic)}" alt="" loading="lazy">`:icon("picture")}</span><span><b>${F.mode==="edit"?tr("Clip {n}",{n:i+1}):tr("Scene {n}",{n:i+1})}</b><small class="dust">${stays||made||(r.same?tr("Is like this already"):r.new?tr("Not made yet, so nothing is lost"):tr("Nothing is made again"))}${r.cut?`. ${tr("It begins with a cut then, because nobody changes in the middle of a shot")}`:""}</small></span></li>`;
}
const inAbout=s=>s<60?tr("less than a minute"):s<5400?tr("about {n} minutes",{n:Math.round(s/60)}):tr("about {n} hours",{n:(s/3600).toFixed(1)});
const onwardWorks=()=>ON.plan?.scenes.filter(r=>!r.why&&!r.same).length||0;
function onwardPlan(){
  const {plan,reading,to}=ON; if(to===null) return `<p class="dust small">${tr("Choose first. Then you see here what would be made again, and how long it takes.")}</p>`;
  if(reading||!plan) return `<p class="dust small">${tr("Looking at the scenes…")}</p>`;
  const again=plan.scenes.filter(r=>r.again).length, lines=plan.scenes.reduce((n,r)=>n+r.lines,0);
  if(!plan.scenes.length) return `<p class="note small">${ON.what==="voice"?tr("{name} says nothing there.",{name:esc(onwardName())}):tr("{name} is in none of these scenes.",{name:esc(onwardName())})}</p>`;
  return `<p>${[again?again===1?tr("1 scene is made again."):tr("{n} scenes are made again.",{n:again}):"",lines?lines===1?tr("1 line is spoken again."):tr("{n} lines are spoken again.",{n:lines}):"",again||lines?`<b>${tr("That takes {time}.",{time:inAbout(plan.sec)+unmeasured(plan.guessed)})}</b>`:tr("Nothing has to be made again.")].filter(Boolean).join(" ")}</p><ul class="onrows" tabindex="0" aria-label="${tr("What would happen in each scene")}">${plan.scenes.map(onwardRow).join("")}</ul>`;
}
function paintOnward(){
  const d=$("#dialog"); if(!ON||!d.open&&d.className!=="onward") return;
  const c=onwardWho(), s=F.scenes.find(s=>s.id===ON.scene), at=F.scenes.indexOf(s), who=F.cast.filter(x=>s.cast.includes(x.id)||x.id===ON.member), whats=onwardWhats(c), list=onwardChoices(), n=onwardWorks(), off=ON.drawing?" disabled":"";
  const top=d.scrollTop, inner=d.querySelector(".onpicks")?.scrollTop, rows=d.querySelector(".onrows")?.scrollTop, voice=ON.what==="voice", draws=ON.what==="look"&&can("references");
  put(d,`<div class="shead"><h2>${tr("Change from here on")}</h2><form method="dialog"><button class="icon quiet" aria-label="${tr("Close")}">${icon("x")}</button></form></div>
    <span class="lab">${tr("Who or what changes")}</span><div class="chips" role="group" aria-label="${tr("Who or what changes")}">${who.map(x=>chip("onwho",x.id,x.id===ON.member,mini(x),nameless(x))).join("")}${F.settings.narrate&&!F.settings.told_by?chip("onwho",TELLER,ON.member===TELLER,"",tr("The narrator")):""}</div>
    ${whats.length>1?`<div class="seg" role="group" aria-label="${tr("What changes")}">${whats.map(([v,name])=>`<button type="button" data-act="onwhat" data-v="${v}" data-k="onwhat${v}" aria-pressed="${ON.what===v}"${off}>${name}</button>`).join("")}</div>`:""}
    ${siftBox("onward",list.length,"these",".onpicks>li")}
    ${list.length?`<ul class="onpicks" aria-label="${tr("What it becomes")}">${list.map((x,i)=>`<li><button type="button" class="who" data-act="onto" data-id="${x.id}" data-k="onto${x.id}" aria-pressed="${ON.to===x.id}"${off}><span class="face">${x.pic?`<img src="${esc(url(x.pic))}" alt="" loading="lazy">`:icon(voice?"voice":c.kind)}</span><span><b>${esc(x.name)}</b>${x.more?`<small class="dust">${x.more}</small>`:""}</span></button>${x.sound?listen(x.sound,tr("Hear {name}",{name:esc(x.name)})):""}</li>`).join("")}</ul>`:`<p class="note small">${tr("There is nothing else of this kind. Add it under Cast or in the library first.")}</p>`}
    ${voice&&list.length<2?`<p class="note small">${tr("There is no voice in your library yet. Make one in the voice studio.")}</p>`:""}
    ${!draws?"":!c.image?`<p class="note small">${tr("For a new look, they need a picture first: draw it under Cast.")}</p>`:`<form id="onnew">${field(tr("Or something new, in your own words"),`<input type="text" name="words" maxlength="500" data-k="onwords" value="${esc(ON.words)}" placeholder="${{person:tr("a red coat, short hair"),place:tr("at night, in the rain"),object:tr("broken in two")}[c.kind]}"${off}>`)}<button data-k="ondraw"${off}>${icon("spark")}${ON.drawing?esc(ON.drawing):tr("Draw it")}</button></form>`}
    <div class="seg" role="group" aria-label="${tr("In which scenes")}">${[["",F.mode==="edit"?tr("From clip {n} on",{n:at+1}):tr("From scene {n} on",{n:at+1})],["1",tr("In all scenes")]].map(([v,name])=>`<button type="button" data-act="onrange" data-v="${v}" data-k="onrange${v}" aria-pressed="${ON.every===!!v}">${name}</button>`).join("")}</div>
    <div class="onplan" role="status">${onwardPlan()}</div>
    ${voice||!n?"":check(`data-act="onfit" data-k="onfit"`,ON.fit,tr("The writer also goes over the words of these scenes"),tr("For when they still tell of what was there before, such as “in his grey coat”."))}
    <p class="dust small">${busy()?tr("The film is being made now. You can change it when that is done."):tr("It is made again when you update the film. Until then you can undo it.")}</p>
    <div class="end"><button type="button" data-act="shut">${tr("Cancel")}</button><button type="button" class="primary" data-act="ongo" data-k="ongo"${n&&!ON.reading&&!ON.drawing&&!busy()?"":" disabled"}>${n>1?tr("Change {n} scenes",{n}):tr("Change it")}</button></div>`);
  sift("onward"); d.scrollTop=top; if(inner) d.querySelector(".onpicks").scrollTop=inner; if(rows&&d.querySelector(".onrows")) d.querySelector(".onrows").scrollTop=rows;
}
const onwardAsked=(mine,go)=>({what:mine.what,member:mine.member,to:mine.to,scene:mine.scene,every:mine.every,go});
async function readOnward(){          // the newest question wins
  const mine=ON, turn=mine.turn=(mine.turn||0)+1; mine.plan=null; mine.reading=mine.to!==null; paintOnward(); if(!mine.reading) return;
  let plan; try{await settle(); plan=await api(`/film/${mine.fid}/onward`,onwardAsked(mine,false));}catch(e){if(ON===mine&&mine.turn===turn){mine.to=null; oops(e);}}
  if(ON!==mine||mine.turn!==turn) return; mine.reading=false; mine.plan=plan; paintOnward();
}
async function openOnward(voice){
  const s=scene(), {fid}=F, teller=s.speaker||F.settings.told_by||TELLER; try{await settle(); await loadKept();}catch(e){return oops(e);} if(F?.fid!==fid||!scene()) return;
  sifts.onward=""; ON={fid,scene:s.id,member:voice?teller:s.cast[0],what:voice?"voice":"look",to:null,every:false,plan:null,words:"",fit:false};
  const d=$("#dialog"), mine=ON; d.className="onward"; d._html=null; d.onclose=()=>{if(ON===mine) ON=null; d._html=null; d.innerHTML=""; $(`[data-k="onward${voice?"voice":""}"]`)?.focus();};
  paintOnward(); d.showModal(); d.querySelector("[aria-pressed=true]")?.focus();
}
async function drawOnward(){          // a new look is kept in the library, like every other
  const mine=ON, c=onwardWho(), {fid}=mine; mine.words=$("#onnew [name=words]").value.trim(); if(!mine.words) return $("#onnew [name=words]").focus(); if(mine.drawing) return;
  mine.drawing=tr("Drawing…"); paintOnward();
  try{
    let id=onwardEntry()?.id; if(!id){const v=await api(`/film/${fid}/keep`,{member:c.id}); id=v.cast.find(x=>x.id===c.id).saved; if(F?.fid===fid){F=v; paint();}}
    const e=await jobDone(await api(`/library/${id}/looks`,{words:mine.words})), had=onwardEntry()?.looks.map(l=>l.id)||[]; await loadKept();
    const l=e.looks.find(l=>!had.includes(l.id)&&l.file); if(ON!==mine) return toast(tr("The new look is in your library."));
    mine.drawing=""; mine.words=""; if(l) mine.to=l.id; await readOnward(); if(ON===mine) document.querySelector(`#dialog [data-k="onto${mine.to}"]`)?.scrollIntoView({block:"nearest"});
  }catch(e){mine.drawing=""; if(ON===mine) paintOnward(); oops(e);}
}
// The writer reads English best, whatever the film is written in
function onwardWish(mine,was,c,l){
  const no=mine.plan.scenes.filter(r=>!r.why).map(r=>F.scenes.findIndex(s=>s.id===r.id)+1).join(", ");
  return (mine.what==="who"?`In scenes ${no}, “${c.name}” (${c.look}) is there now in the place of “${was.name}” (${was.look}).`:`In scenes ${no}, “${was.name}” looks like this now: ${l?`${l.name}. ${l.look}`:was.look}.`)
    +` Where "visual", "action", "blocking" or "ending" of these scenes still describe it as it was before, change only those words. Leave everything else and all other scenes as they are.`;
}
async function goOnward(){
  const mine=ON, was=onwardWho(), had=new Set(F.cast.map(c=>c.id)), name=onwardName(), n=onwardWorks(); if(!n||mine.reading||busy()) return;
  $("[data-act=ongo]").disabled=true; let v; try{await settle(); v=await api(`/film/${mine.fid}/onward`,onwardAsked(mine,true));}catch(e){if(ON===mine) paintOnward(); return oops(e);}
  await closed(); if(F?.fid!==mine.fid) return; took(v,""); toast(n===1?tr("{name} is changed in 1 scene.",{name}):tr("{name} is changed in {n} scenes.",{name,n}),"undo",tr("Undo"));
  if(!mine.fit||mine.what==="voice") return;
  const c=v.cast.find(c=>c.id===mine.to||c.saved===mine.to)||v.cast.find(c=>!had.has(c.id)), l=v.cast.find(c=>c.id===mine.member)?.looks?.find(l=>l.id===mine.to);
  await askWriter(tr("The writer goes over the words…"),onwardWish(mine,was,c,l));
}
document.addEventListener("submit",e=>{if(e.target.id==="onnew"){e.preventDefault(); e.stopImmediatePropagation(); drawOnward();}},true);
document.addEventListener("input",e=>{if(ON&&e.target.dataset.k==="onwords") ON.words=e.target.value;});
const onwardActs={
  onward:b=>openOnward(!!b.dataset.voice), ongo:goOnward, onfit:b=>{ON.fit=b.checked;},
  onwho:b=>{const id=b.dataset.id; ON.member=id; sifts.onward=""; if(!onwardWhats(onwardWho()).some(([v])=>v===ON.what)) ON.what=onwardWhats(onwardWho())[0][0]; ON.to=null; readOnward();},
  onwhat:b=>{ON.what=b.dataset.v; ON.to=null; sifts.onward=""; readOnward();}, onto:b=>{ON.to=b.dataset.id; readOnward();}, onrange:b=>{ON.every=!!b.dataset.v; readOnward();},
};

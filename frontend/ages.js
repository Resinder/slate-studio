"use strict";
// The same person as a child and as a youth: an entry of its own for each, tied to the grown one (young in backend/library.py). A part of the form of a person, between the looks and the fields (library.js).
const AGE_WORDS={child:{tile:tr("As a child"),name:n=>tr("{name} as a child",{name:n})},youth:{tile:tr("As a youth"),name:n=>tr("{name} as a youth",{name:n})}};
const grownUp=e=>e.young&&e.kind==="person"?kept.find(g=>g.id===e.young.of&&g.kind==="person"):undefined;  // undefined too when that one was deleted
const agesOf=id=>Object.keys(AGE_WORDS).map(k=>kept.find(e=>e.kind==="person"&&e.young?.of===id&&e.young.as===k)).filter(Boolean);
const ageOld=(e,g)=>!!(e.young.pic&&e.image?.endsWith("/"+e.young.drawn)&&g.image&&!g.image.endsWith("/"+e.young.pic));  // drawn from a picture that the grown one no longer has
function besideGrown(list){ // in a list, a child stands right after who they are later
  const here=new Set(list.map(e=>e.id)), young=e=>{const g=grownUp(e); return g&&here.has(g.id);};
  return list.flatMap(e=>young(e)?[]:[e,...agesOf(e.id).filter(a=>here.has(a.id))]);
}
function agePart(){
  if(!E.id||E.kind!=="person") return ""; const grown=grownUp(E), g=grown||E, off=E.working?" disabled":"", busy=E.working==="age", have=agesOf(g.id), again=can("references"); if(!g.image&&!have.length) return "";
  const tile=(e,name)=>`<button type="button" class="open" data-act="ageopen" data-id="${e.id}" data-k="age${e.id}"${e.id===E.id?` aria-current="true"`:""}${off}>${keptPic(e)}<b>${name}</b>${e.id!==g.id&&ageOld(e,g)?`<span class="lookmark warn">${icon("redo")}${tr("Drawn from an earlier picture")}</span>`:""}</button>`;
  const empty=Object.keys(AGE_WORDS).filter(k=>!have.some(e=>e.young.as===k)), free=kept.filter(e=>e.kind==="person"&&e.id!==g.id&&!grownUp(e)&&!agesOf(e.id).length), k=!grown&&empty.includes(E.age)?E.age:"", [usual,low,high]=O.ages[k]||[];
  const made=k?`<div class="lookopen" role="group" aria-label="${AGE_WORDS[k].tile}">${again?`<p class="dust small">${tr("Drawn from the usual picture. Eyes, skin, marks and the colour of the hair stay. It gets a voice for its age.")}</p>
      ${field(tr("How old"),`<input type="number" data-age="years" min="${low}" max="${high}" step="1" value="${E.years||usual}">`)}
      <div class="tools"><button type="button" class="primary" data-act="agemake" data-k="agemake"${off}>${icon("spark")}${busy?tr("Drawing, then finding a voice…"):tr("Make it")}</button></div>`:needs("Drawing these","FLUX.2 klein")}
      ${free.length?`${field(tr("Or somebody who is in the library already"),`<select data-age="tie">${opt("",tr("Choose"),"")}${inTurn(free,ORDERS,"kept").map(e=>opt(e.id,e.name,"")).join("")}</select>`)}`:""}</div>`:"";
  const mine=grown?`<div class="lookopen" role="group" aria-label="${tr("Is this the same person?")}"><p class="dust small">${tr("Is this the same person? Only you can judge it: the face check cannot compare a child with an adult. Look through the fields too, and take out what came later, such as a scar.")}</p>${speaksUp(E)?"":`<p class="note small">${tr("There is no voice yet. Make one in the voice studio.")}</p>`}
      <div class="tools"><button type="button" class="quiet" data-act="ageuntie"${off}>${icon("x")}${tr("Not the same person")}</button>${again&&g.image?`<button type="button" data-act="ageagain" data-k="ageagain"${off}>${icon("redo")}${busy?tr("Drawing…"):tr("Draw again")}</button>`:""}</div></div>`:"";
  return `<section class="looks ages" aria-label="${tr("Other ages")}"><h3>${tr("Other ages")}</h3><p class="dust small">${tr("The same person years ago, with a picture and a voice of its own. The writer takes the right one when a scene is a memory.")}</p>
    <div class="lookgrid">${tile(g,tr("Today"))}${have.map(e=>tile(e,AGE_WORDS[e.young.as].tile)).join("")}${grown?"":empty.map(k=>`<button type="button" class="open" data-act="age" data-id="${k}" data-k="age${k}" aria-expanded="${E.age===k}"${off}><span class="pic">${icon("plus")}</span><b>${AGE_WORDS[k].tile}</b></button>`).join("")}</div>${made}${mine}</section>`;
}
const agesAgain=async()=>{await loadKept(); if(page==="library") paintKept();};
const showAge=(mine,id)=>{if(E===mine&&!E.touched){if(playing) hear(playing); openEntry(id);}};  // what is typed and not saved stays on the screen
const makeAge=(g,stage,more)=>working("age",async mine=>{let e; try{e=await jobDone(await api(`/library/${g.id}/ages`,{stage,...more}));}finally{await agesAgain();} mine.from=null; mine.age=""; showAge(mine,e.id); if(more.text&&!speaksUp(e)) toast(tr("The picture is there, but no voice could be made.")); else if(E?.id!==e.id) toast(tr("{name} is in your library.",{name:e.name}));});
document.addEventListener("input",e=>{if(E&&e.target.dataset?.age==="years") E.years=e.target.value;});
document.addEventListener("change",e=>{const el=e.target; if(!E||el.dataset?.age!=="tie"||!el.value) return; const entry=el.value, stage=E.age; working("tie",async mine=>{await api(`/library/${mine.id}/tie`,{entry,stage}); await agesAgain(); mine.age="";});});
const ageActs={
  age:b=>{const k=b.dataset.id; E.age=E.age===k&&b.closest(".lookgrid")?"":k; E.years=""; paintEntry(); $("#dialog .ages .lookopen")?.scrollIntoView({block:"nearest"});},
  ageopen:(b,e)=>{if(b.dataset.id===E.id) return; if(E.touched) return leaving(e); if(playing) hear(playing); openEntry(b.dataset.id);},
  agemake:()=>{const el=$("#dialog [data-age=years]"), stage=E.age; if(!el.reportValidity()) return; makeAge(E,stage,{years:+el.value,name:AGE_WORDS[stage].name(E.name),text:voiceSentence(inTurkish(E.name+E.look)?"tr":SPEAKS.lang)});},
  ageagain:()=>makeAge(grownUp(E),E.young.as,{}),
  ageuntie:()=>working("tie",async mine=>{await api(`/library/${mine.id}/tie`,undefined,"DELETE"); mine.young=null; await agesAgain();}),
};

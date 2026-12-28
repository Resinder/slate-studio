"use strict";
// Levels of reality (backend/levels.py): now, a memory, only imagined, and what the user adds. The film keeps them; a scene names one, and shows and sounds like it.
let levelOpen=null;                   // the level whose fields are open
const levelOf=s=>s?.level?F.levels.find(l=>l.id===s.level):undefined, toneOf=s=>levelOf(s)?.finish||F.settings.finish;
const levelHue=l=>`hsl(${(F.levels.indexOf(l)*137+265)%360} 75% 75%)`, levelName=l=>({Memory:tr("Memory"),Imagined:tr("Imagined")})[l.name]||l.name||tr("No name yet");  // the two that every film begins with, until they are renamed
const levelBadge=s=>{const l=levelOf(s), all=[l&&levelName(l),styleSaid(s)].filter(Boolean).join(", "); return all?`<span class="level" style="--of:${l?levelHue(l):"#fff"}" title="${esc(all)}">${esc(all)}</span>`:"";};
const levelTone=s=>{const k=levelOf(s)?.finish; if(k) hangLooks(); return worn(k)?` style="filter:${worn(k)}"`:"";};  // for a picture of the scene
const levelPick=s=>`<span class="lab">${tr("Level of reality")}</span><div class="chips" role="group" aria-label="${tr("Level of reality")}">${[{id:"",name:tr("Now")},...F.levels].map(l=>`<button type="button" class="chip" data-act="level" data-v="${l.id}" data-k="level${l.id}" aria-pressed="${(levelOf(s)?.id||"")===l.id}">${l.id?`<i class="dab" style="--of:${levelHue(l)}"></i>`:""}${esc(levelName(l))}</button>`).join("")}<button type="button" class="chip" data-act="levels" data-k="levels">${icon("pen")}${tr("Edit levels")}</button></div>`;
function levelsPart(){
  const card=l=>{const n=F.scenes.filter(s=>s.level===l.id).length, open=l.id===levelOpen, id=`data-id="${l.id}"`, look=lookOf(l.style);
    const does=[l.style&&(look?nameOf("look",look):tr("a style of its own")),l.finish&&O.finishes[l.finish].title,l.sound&&cap(l.sound)].filter(Boolean).join(", ");
    return `<article class="member${open?" open":""}"><button type="button" class="row" data-act="levelopen" ${id} data-k="lo${l.id}" aria-expanded="${open}"><i class="dab" style="--of:${levelHue(l)}"></i><span class="txt"><b>${esc(levelName(l))}</b><small>${does||tr("As the film")}. ${!n?tr("In no scene yet"):n===1?tr("In 1 scene"):tr("In {n} scenes",{n})}</small></span></button>`
      +(open?`<div class="body">${field(tr("Name"),`<input type="text" data-level="name" ${id} maxlength="40" value="${l.name?esc(levelName(l)):""}" placeholder="${tr("A dream")}">`)}
        ${choice("look",look).replace(`data-act="choose"`,`data-act="levellook" ${id}`).replace(`data-k="clook"`,`data-k="levellook"`).replace("Automatic",l.style?tr("Your own words"):tr("As the film"))}
        ${field(tr("How its scenes are drawn"),`<textarea data-level="style" ${id} maxlength="1000" placeholder="${tr("Empty: as the film. For example: soft watercolour, pale colours")}">${esc(l.style)}</textarea>`)}
        <p class="note small">${tr("Another style draws its scenes again. Tone and sound do not: update the film, and they are there.")}</p>
        <span class="lab">${tr("Tone")}</span>${finishTiles("levelfinish",l.finish,tr("As the film"),F.scenes.find(s=>s.level===l.id&&thumb(s)))}
        ${field(tr("How everything in it sounds"),`<select data-level="sound" ${id} data-k="levelsound">${opt("",tr("As the film"),l.sound)}${O.voice_effects.map(e=>opt(e,cap(e),l.sound)).join("")}</select>`)}
        ${l.sound?`<div class="mine">${listen(`/film/${F.fid}/level?sound=${encodeURIComponent(l.sound)}`,tr("Hear it"))}<span>${tr("Who speaks in the scene, the effects and the place. Who only tells the film stays clear, and the music as it is.")}</span></div>`:""}
        <div class="tools"><button type="button" data-act="levelcopy" ${id}>${icon("copy")}${tr("Make a copy")}</button><button type="button" class="quiet" data-act="levelout" ${id}>${icon("x")}${tr("Remove")}</button></div></div>`:"")+`</article>`;};
  return `<h3 id="levels">${tr("Levels of reality")}</h3><p class="dust small lead">${tr("A memory or a dream looks and sounds different from now. Say it once here; each scene says under Picture which level it is.")}</p><div class="cast">${F.levels.map(card).join("")}</div>`
    +(F.levels.length<12?`<div class="tools"><button type="button" data-act="leveladd" data-k="leveladd">${icon("plus")}${tr("Add a level")}</button></div>`:"");
}
const levelBy=b=>F.levels.find(l=>l.id===b.dataset.id);
function levelTyped(d,v){
  const l=levelBy({dataset:d}); l[d.level]=v; if(d.level==="name") $(`[data-k="lo${l.id}"] b`).textContent=levelName(l); ahead=true; paintStrip(); paintView(); dirty();
  if(d.level==="sound"){paintFields(); $("[data-level=sound]").focus();}
}
const newLevel=l=>{change(()=>{l.id=newId(); F.levels.push(l); levelOpen=l.id;}); $("#fields [data-level=name]").focus();};
const levelActs={
  level:b=>change(()=>held().forEach(id=>{F.scenes.find(s=>s.id===id).level=b.dataset.v;})),
  levels:()=>{levelOpen=levelOf(scene())?.id||F.levels[0]?.id||null; acts.panel({dataset:{v:"look"}}); $("#levels")?.scrollIntoView({block:"start"});},
  levelopen:b=>{levelOpen=levelOpen===b.dataset.id?null:b.dataset.id; paintFields(); $(`[data-k="lo${b.dataset.id}"]`)?.focus();},
  levellook:b=>{const l=levelBy(b); chooser("look",lookOf(l.style),v=>{change(()=>l.style=v?O.looks[v]:""); $("[data-k=levellook]")?.focus();});},
  levelfinish:b=>{const v=b.dataset.v; change(()=>F.levels.find(l=>l.id===levelOpen).finish=v); $(`#fields [data-act=levelfinish][data-v="${v}"]`)?.focus();},
  leveladd:()=>newLevel({name:"",style:"",finish:"",sound:""}),
  levelcopy:b=>{const l=levelBy(b); newLevel({...l,name:tr("{name}, copy",{name:levelName(l)}).slice(0,40)});},
  levelout:b=>{const l=levelBy(b); change(()=>{F.levels=F.levels.filter(x=>x!==l); F.scenes.forEach(s=>{if(s.level===l.id) s.level="";});}); toast(tr("{name} is gone. Its scenes are now.",{name:levelName(l)}),"undo",tr("Undo"));},
};

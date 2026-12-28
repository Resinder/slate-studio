"use strict";
// The style of one scene, and how it turns into another one (backend/levels.py): over several scenes, a step in each, or while one scene is seen. What is set here goes to every scene that is chosen.
let styleOpen=false;
const SHARES=[[0,tr("The first style")],[25,tr("A quarter of the other")],[50,tr("Half way")],[75,tr("Three quarters of the other")],[100,tr("The other style")]];
const turnsIn=s=>!!s.turn?.style&&s.turn.from<s.turn.until, inStyle=text=>lookOf(text)?nameOf("look",lookOf(text)):tr("a style of its own");
const styleSaid=s=>s.turn?.until?`${s.turn.from<s.turn.until?`${s.turn.from}–`:""}${s.turn.until}% ${inStyle(s.turn.style)}`:s.style?inStyle(s.style):"";  // for its card
const styledAll=()=>{const ids=new Set(held()); return F.scenes.filter(s=>ids.has(s.id));};
// one scene turns while it is seen; of several each is a step, and one that goes on from the shot before turns on from there
function spread(list,style,first=""){
  let was=0; list.forEach((s,k)=>{const until=list.length>1?Math.round(4*k/(list.length-1))*25:100; s.turn={style,from:list.length>1&&!(k&&goesOn(s))?until:was,until,first}; was=until;});
}
function stylePart(s){
  const n=held().length, t=s.turn?.style?s.turn:null, pick=(act,text,none)=>choice("look",lookOf(text)).replace(`data-act="choose"`,`data-act="${act}"`).replace(`data-k="clook"`,`data-k="${act}"`).replace("Automatic",text?tr("Your own words"):none);
  const shares=(k,label)=>field(label,`<select data-turn="${k}" data-k="turn${k}">${SHARES.map(([v,name])=>opt(v,name,t[k])).join("")}</select>`);
  const how=!turnsIn(s)?t?.until&&t.until<100?tr("Drawn in the first style, then once more wholly in the other, and the second is laid into the first as far as the share says. Place and people stay the same."):""
    :s.talks?tr("The lips move in this scene, so it stays in the style it begins in. Let it be one step: the same at the beginning and at the end.")
    :s.follow?tr("It is filmed twice, once in each style, and one goes over into the other evenly. That takes twice as long.")
    :tr("The video model goes from the first picture to the last one, and mostly turns near the end. For a slow turn, choose several scenes.");
  return `<details id="style"${styleOpen||s.style||t?" open":""}><summary>${tr("Style of this scene")}</summary>${n>1?`<p class="note small">${tr("For all {n} chosen scenes.",{n})}</p>`:""}${pick("scenelook",s.style||"",levelOf(s)?.style?tr("As its level"):tr("As the film"))}
    ${field(tr("How it is drawn"),`<textarea data-turn="style" maxlength="1000" placeholder="${tr("Empty: as the film. For example: soft watercolour, pale colours")}">${esc(s.style||"")}</textarea>`)}
    <span class="lab">${tr("Turns into another style")}</span>${!can("references")&&!t?needs("Turning into another style","FLUX.2 klein"):`${pick("turnlook",t?.style||"",tr("No"))}
    ${field(tr("The other style in words"),`<textarea data-turn="to" maxlength="1000" placeholder="${tr("Empty: it stays as it is")}">${esc(t?.style||"")}</textarea>`)}
    ${t?`<div class="pair">${shares("from",tr("At the beginning"))}${shares("until",tr("At the end"))}</div>
    ${!can("follow")&&!t.first?"":field(tr("What turns first"),`<select data-turn="first" data-k="turnfirst">${[["",tr("Everything together")],["place",tr("The place, then the people")],["people",tr("The people, then the place")]].map(([v,name])=>opt(v,name,t.first)).join("")}</select>`)}
    ${how?`<p class="note small">${how}</p>`:""}${!can("follow")&&!t.first?`<p class="dust small">${tr("To let the place or the people turn first, get SCAIL-2 on the Models page.")}</p>`:""}<div class="tools">${n>1?`<button type="button" data-act="turnspread" data-k="turnspread">${icon("copy")}${tr("Spread it over the {n} chosen scenes",{n})}</button>`:""}<button type="button" class="quiet" data-act="turnout">${icon("x")}${tr("Do not turn")}</button></div>`
      :n>1?"":`<p class="dust small">${tr("To turn slowly over several scenes, choose them all on the storyboard first.")}</p>`}`}</details>`;
}
function turnInto(style){const all=styledAll(); if(!style) all.forEach(s=>{s.turn={};}); else if(all.some(s=>s.turn?.style)) all.forEach(s=>{s.turn={...(s.turn?.style?s.turn:{from:0,until:0,first:""}),style};}); else spread(all,style);}
function styleTyped(k,v,el){
  const had=!!scene().turn?.style, at=el.selectionStart;
  if(k==="style") styledAll().forEach(s=>{s.style=v;});
  else if(k==="to") turnInto(v.trim()?v:"");
  else styledAll().forEach(s=>{const t=s.turn; if(!t?.style) return; const x={...t,[k]:k==="first"?v:+v}; if(x.from>x.until) x[k==="from"?"until":"from"]=x[k]; s.turn=x;});
  ahead=true; paintStrip(); paintView(); dirty();
  if(k!=="style"&&(k!=="to"||had!==!!v.trim())){styleOpen=true; paintFields(); const now=$(`#fields [data-turn=${k}]`); now?.focus(); if(k==="to") now?.setSelectionRange(at,at);}
}
document.addEventListener("toggle",e=>{if(e.target.id==="style") styleOpen=e.target.open;},true);
const styleActs={
  scenelook:()=>chooser("look",lookOf(scene().style),v=>{change(()=>styledAll().forEach(s=>{s.style=v?O.looks[v]:"";})); $("[data-k=scenelook]")?.focus();}),
  turnlook:()=>chooser("look",lookOf(scene().turn?.style),v=>{change(()=>turnInto(v?O.looks[v]:"")); $("[data-k=turnlook]")?.focus();}),
  turnspread:()=>{const {style,first}=scene().turn; change(()=>spread(styledAll(),style,first)); $("[data-k=turnspread]")?.focus();},
  turnout:()=>{styleOpen=true; change(()=>turnInto("")); $("[data-k=turnlook]")?.focus();},
};

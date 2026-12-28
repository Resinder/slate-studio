"use strict";
// Choosing what draws and animates: a picture model, a style add-on that works with it, a video model. The value stays in a hidden <select>, so a form, a film
// or a preset sees an ordinary field; what people see is a button with an example, and behind it all of them with theirs.
const asBrush=as=>flowsAs(as).map(x=>({...x,base:"",family:x.family||"workflow"}));  // without a family of its own no add-on goes with it
const BRUSHES={
  imgmodel:{name:"Picture model",ask:"Which model draws?",none:"auto",icon:"picture",plain:"Automatic",list:()=>M.image_models.map(id=>({id,name:M.image_titles[id]||id,...M.image_about?.[id]})).concat(asBrush("picture"))},
  vidmodel:{name:"Video model",ask:"Which model animates?",none:"auto",icon:"motion",plain:"Automatic",list:()=>(M.video_models||[]).map(id=>({id,name:M.video_titles[id]||id,...M.video_about?.[id]})).concat(asBrush("video"))},
  lora:{name:"Style add-on (LoRA)",ask:"Which style?",none:"",icon:"spark",plain:"No add-on",list:()=>M.loras},
};
const brushIn=(k,one)=>app.querySelector(one?`.brush [data-f=${k}]`:`.brush [name=${k}],.brush [data-s=${k}]`)  /* one: that of the open scene, where nothing chosen means as in the film */, brushNow=(k,v)=>BRUSHES[k].list().find(x=>x.id===v);
const goodAt=base=>{const g=goods(); return g[base]||g[{ZImageBase:"ZImageTurbo"}[base]||(base||"").replace(/-base$/,"")]||"";};
const matches=(lora,model)=>!lora?.family||(model?.family?lora.family===model.family:!lora.only);  // only: Auto has no model for it, just a workflow
const sample=(x,pic)=>icon(pic)+(x?.image?`<img src="${esc(x.image)}" alt="" loading="lazy" referrerpolicy="no-referrer">`:"");  // the icon stays behind it, in case the picture does not load
// What Automatic takes. The server says it, by the rules it draws and animates with: film.automatic for a film and its scenes, web/quick.py for a single clip. {name,why,lacks,others}
const ASKED={clip:null,film:null,n:0};
const autoOf=(k,one)=>(page==="film"?one?scene()?.auto:F.auto:page==="quick"?ASKED.clip:null)?.[k];
const BECAUSE={cast:()=>tr("it keeps your people, places and things the same"),stage:()=>tr("only this model can place people exactly"),sketch:()=>tr("only this model can follow a sketch"),refs:()=>tr("only this model can draw from your pictures"),addon:()=>tr("it works with your style add-on"),look:()=>tr("it fits the look of the film"),words:()=>tr("it follows whole sentences well"),
  climbs:()=>tr("it can take the camera up into the air"),lips:()=>tr("it moves the lips with the voice"),change:()=>tr("it changes your video as you say"),
  "it moves the lips with the voice":()=>tr("it moves the lips with the voice"),"it follows your video":()=>tr("it follows your video"),"it follows the moments you set on the stage":()=>tr("it follows the moments you set on the stage"),"it keeps people and places steady":()=>tr("it keeps people and places steady"),"it is the only video model here":()=>tr("it is the only video model here"),"it can take the camera up into the air, which Wan hardly does":()=>tr("it can take the camera up into the air"),
  "you chose it":()=>tr("you chose it"),"The camera can climb from a wide shot":()=>tr("The camera can climb from a wide shot"),"The camera hardly goes down with the models here":()=>tr("The camera hardly goes down with the models here"),"A last picture shows the camera where to arrive":()=>tr("A last picture shows the camera where to arrive")};
const because=why=>(why||"").split(". ").map(w=>BECAUSE[w]?.()??esc(w)).join(". ");  // film.filmed says it in sentences of its own
function tookName(x,lines){ // the name, and how many scenes, or spoken lines, get another one
  if(!x.name) return x.lacks?tr("{model} is missing",{model:esc(x.lacks)}):x.why==="addon"?tr("no model here works with the add-on"):tr("the writer chooses by your words");
  const [[other,n]=[],...rest]=x.others||[], all=rest.reduce((a,[,m])=>a+m,n), v={name:esc(x.name),other:esc(other||""),n:all};
  return !n?v.name:rest.length?lines?tr("{name}, {n} lines with others",v):tr("{name}, {n} scenes with others",v):all===1?lines?tr("{name}, 1 line with {other}",v):tr("{name}, 1 scene with {other}",v):lines?tr("{name}, {n} lines with {other}",v):tr("{name}, {n} scenes with {other}",v);
}
const autoName=x=>x?tr("Automatic: {name}",{name:tookName(x)}):tr("Automatic");
function brushName(k,v,one){
  const b=BRUSHES[k], x=brushNow(k,v), film=one&&!v?F.settings[k]:"", took=autoOf(k,one);
  return v===b.none&&!(one&&!v)?k==="lora"?b.plain:autoName(took):film==="auto"?took?tr("As in the film: Automatic, {name}",{name:tookName(took)}):tr("As in the film"):film?tr("As in the film: {name}",{name:esc(brushNow(k,film)?.name||film)}):esc(x?.name||(!v?"As in the film":v.startsWith("flow:")?"A workflow that is not here":v));
}
const lackNote=x=>x?.lacks?(x.name?tr("Your people would stay the same with {model}.",{model:esc(x.lacks)})+" ":"")+`<a href="#/models">${tr("Get {model} on the Models page",{model:esc(x.lacks)})}</a>`:"";
// under the button: why, for the whole film, and what is missing. A scene says it in a line of its own: drawnBy, filmedBy
function brushWhy(k,v,one){
  const x=k!=="lora"&&!one&&v==="auto"&&autoOf(k); if(!x) return "";
  const why=page==="film"&&x.name&&because(x.why), lack=lackNote(x); return why||lack?`<p class="note small">${why?cap(why)+". ":""}${lack}</p>`:"";
}
const drawnBy=s=>{const x=s?.auto?.imgmodel; return !x||(s.imgmodel||F.settings.imgmodel)!=="auto"?"":x.name?`<p class="note small">${tr("Drawn with {name}: {why}.",{name:esc(x.name),why:because(x.why)})} ${lackNote(x)}</p>`:`<p class="note small">${cap(tookName(x))}. ${lackNote(x)}</p>`;};
async function askAuto(){ // the newest answer wins
  const form=$("#quick"), clip=page==="quick"; if(!(clip&&form&&["video","image","voice"].includes(Q.kind))&&!(page==="films"&&$("#uses"))) return; const n=++ASKED.n; let got=null;
  try{
    if(clip){
      const el=form.elements, file=el.file?.files[0], on=k=>!!el[k]?.checked;
      got=await api("/automatic",{kind:Q.kind,topic:!(on("cutout")&&file&&!el.topic.value.trim()),refs:!!el.refs?.files.length,start:file?kindOf(file):"",restyle:on("restyle"),lips:on("lips"),voicetext:(Q.kind==="voice"?el.topic:el.voicetext)?.value.trim()||"",voice:el.voice?.value||"",how:el.how?.value||"",motion:Q.motion||"static",shot:Q.shot||"",lora:el.lora?.value||""});
    }else got=await api("/automatic/film",{settings:DRAFT.settings,cast:!!stars().length});
  }catch{}  // then it says only Automatic
  if(n!==ASKED.n) return; ASKED[clip?"clip":"film"]=got; if(clip) paintFaces(); else put($("#uses"),usesNow());
}
document.addEventListener("change",()=>{if(page==="quick"||page==="films") askAuto();});
let askSoon=0;
document.addEventListener("input",e=>{if(page==="quick"&&(e.target.name===(Q.kind==="voice"?"topic":"voicetext")||e.target.name==="how")){clearTimeout(askSoon); askSoon=setTimeout(askAuto,400);}});  // who speaks depends on the words
const spokenBy=x=>x&&!x.lacks?`<p class="note small">${tr("Spoken by {name}.",{name:esc(x.name)})}</p>`:"";  // the form says itself that the speech models are missing
function usesNow(){ // what will work on a new film, one line under it
  const x=ASKED.film; if(!x) return ""; const one=(name,y)=>`<span><b>${name}</b> ${tookName(y)}</span>`, w=H?.writer, two=x.people.name!==x.imgmodel.name&&x.people.name;
  return [w&&w.state==="ready"&&!w.error&&x.writer?`<span><b>${tr("Writer")}</b> ${esc(x.writer)}</span>`:"",two?`<span><b>${tr("Pictures")}</b> ${tr("{name}, or {other} when somebody comes back",{name:tookName(x.imgmodel),other:esc(two)})}</span>`:one(tr("Pictures"),x.imgmodel),x.vidmodel?one(tr("Video"),x.vidmodel):"",$("[data-d=voice]")?.value||brandList().find(b=>b.id===DRAFT.brand)?.voice?"":one(tr("Voice"),x.voice)].filter(Boolean).join("");
}
function brushFace(k,v,model,one){
  const b=BRUSHES[k], x=brushNow(k,v), off=k==="lora"&&v&&!matches(x,brushNow("imgmodel",model));
  return `<span class="ex">${sample(x,b.icon)}</span><span class="txt"><small${off?` class="warn"`:""}>${off?"Does not work with this picture model":b.name}</small><span class="named">${brushName(k,v,one)}</span></span>`;
}
// attrs: what the field is called there; model: the picture model that an add-on has to work with
const brush=(k,attrs,v,model="auto")=>`<div class="brush"><select hidden ${attrs}>${attrs.startsWith("data-f")?opt("","As in the film",v):""}${({lora:loras,vidmodel:animators}[k]||models)(v)}</select><button type="button" class="choice" data-act="brush" data-v="${k}" data-k="b${k}"${attrs.startsWith("data-f")?" data-one":""}>${brushFace(k,v,model,attrs.startsWith("data-f"))}</button><div class="brushwhy" role="status">${brushWhy(k,v,attrs.startsWith("data-f"))}</div></div>`;
function paintFaces(){const who=$("#quick .speaks"); if(who) put(who,spokenBy(ASKED.clip?.voice)); for(const k in BRUSHES) for(const one of [false,true]){const s=(!one||page==="film")&&brushIn(k,one); if(s){put(s.nextElementSibling,brushFace(k,s.value,one?undefined:brushIn("imgmodel")?.value,one)); put(s.parentElement.querySelector(".brushwhy"),brushWhy(k,s.value,one));}}}
function paintBrushes(){paintFaces(); askAuto();}
function takeBrush(what,one){ // one step, so that one undo takes back all of it
  if(one) return change(()=>Object.assign(scene(),what));
  if(page==="film") return change(()=>Object.assign(F.settings,what)); for(const k in what) brushIn(k).value=what[k]; paintBrushes();
}
function brushDialog(k,one){
  const b=BRUSHES[k], cur=brushIn(k,one).value, model=one?null:brushNow("imgmodel",brushIn("imgmodel").value), lora=one?null:brushNow("lora",brushIn("lora").value), d=$("#dialog"), took=autoOf(k,one);
  const all=b.list(), here=k==="lora"?all.filter(x=>matches(x,model)):all, away=all.length-here.length, first=(k==="lora"?model:brushNow(k,cur))?.base, order=[first,...Object.keys(goods())], at=x=>(order.indexOf(x)+1||99);
  const groups=Object.entries(Object.groupBy(here.sort((x,y)=>at(x)-at(y)||byName(x.base||"",y.base||"")||byName(x.name,y.name)).sort((x,y)=>!!x.as-!!y.as),x=>x.as?"flow":k==="lora"&&x.base||""));
  const kind=x=>x.as?"from ComfyUI":[baseName(x.base)!==x.name&&baseName(x.base),goodAt(x.base)].filter(Boolean).join(": ");
  const tile=x=>`<div class="tile"><button class="open" data-act="chosen" data-v="${esc(x.id)}" aria-pressed="${x.id===cur}"><span class="pic">${sample(x,x.as?"flow":b.icon)}</span><h3>${esc(x.name)}</h3>${k==="lora"?"":`<p class="dust small">${esc(cap(kind(x)))}</p>`}</button></div>`;
  const none=k==="lora"?"The model draws in its own way":took?tr("Slate Studio chooses. Now: {name}",{name:tookName(took)})+(took.name&&took.why&&because(took.why)?`. ${cap(because(took.why))}`:""):tr("Slate Studio chooses");
  sifts.brush=""; d.className="choices"; d.onclose=()=>{d.innerHTML=""; d.className="";};
  d.innerHTML=`<div class="shead"><h2>${b.ask}</h2>${siftBox("brush",all.length,{lora:"style add-ons",vidmodel:"video models"}[k]||"picture models","#dialog .rack .tile")}<form method="dialog"><button class="icon quiet" aria-label="Close">${icon("x")}</button></form></div>
    <div class="racks"><p class="dust sifted" role="status"></p>${one?`<button type="button" class="choice" data-act="chosen" data-v="" aria-pressed="${!cur}"><span class="ex">${icon("scenes")}</span><span class="txt">As in the film<small>${F.settings[k]==="auto"?autoName(F.auto?.[k]):esc(brushNow(k,F.settings[k])?.name||F.settings[k])}</small></span></button>`:""}<button type="button" class="choice" data-act="chosen" data-v="${b.none}" aria-pressed="${cur===b.none}"><span class="ex">${icon(k==="lora"?"x":"spark")}</span><span class="txt">${b.plain}<small>${none}</small></span></button>
    ${groups.map(([base,xs])=>`<section class="rack">${base==="flow"?"<h3>Your workflows</h3>":base?`<h3>For ${esc(baseName(base))} models</h3>`:""}<div class="grid">${xs.map(tile).join("")}</div></section>`).join("")}
    <div class="rackend">${away?`<p class="dust">${away} more ${away===1?"works":"work"} only with ${model?`other picture models than ${esc(model.name)}`:"a workflow of yours. Choose that as the picture model first"}.</p>${model?`<button type="button" data-act="brushall">Let Slate Studio choose the model</button>`:""}`:""}<button type="button" class="quiet" data-act="findbrush" data-v="${k}">${icon("search")}Find more ${{lora:"add-ons",vidmodel:"video models"}[k]||"picture models"}</button></div></div>`;
  chosen=v=>{
    if(!brushIn(k,one)) return; if(one){takeBrush({[k]:v},true); document.querySelector(`[data-k=b${k}][data-one]`)?.focus(); return;}
    const now=brushNow("imgmodel",v), had=brushNow("lora",brushIn("lora").value), off=k==="imgmodel"&&had&&!matches(had,now);
    takeBrush(off?{imgmodel:v,lora:""}:{[k]:v}); if(off) toast(`The style add-on ${had.name} does not work with ${now.name}, so it is off now.`);
    document.querySelector(`[data-k=b${k}]`)?.focus();
  };
  if(!d.open) d.showModal(); (d.querySelector("[aria-pressed=true]")||d.querySelector(".racks .choice")).focus();
}
const brushActs={
  brush:b=>brushDialog(b.dataset.v,"one" in b.dataset),
  brushall:()=>{takeBrush({imgmodel:"auto"}); brushDialog("lora");},
  findbrush:async b=>{
    const k=b.dataset.v, lora=k==="lora", now=brushIn("imgmodel")?.value, base=lora&&(brushNow("imgmodel",now)||brushNow("imgmodel",M.image_auto))?.base||"";
    await closed(); Object.assign(Z,{tab:"find",on:true,items:null,q:"",base,kind:{lora:"lora",vidmodel:"video"}[k]||"picture",site:"civitai"}); location.hash="#/models";
  },
};

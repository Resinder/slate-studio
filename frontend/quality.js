"use strict";
// The quality of a new film: one choice for its size, fine detail and sound effects. What each brings and how long it takes here, the server says (quality.py); a film with a preset keeps that one's settings unless another is chosen.
let grades=null, gradesN=0;  // the newest answer wins
const gradeNames=()=>[...(DRAFT.preset?[["",tr("As in the preset")]]:[]),["quick",tr("Quick look")],["good",tr("Good")],["best",tr("Best")]];
const TOO_SMALL={ram:()=>tr("Needs 32 GB of memory"),vram:()=>tr("Needs a graphics card with 16 GB")};
function gradeWords(x){ // what the chosen one brings
  if(!x) return ""; const lacks=x.size!=="None"&&DRAFT.quality?[!x.detail&&!can("detail")&&"SeedVR2",!x.sfx&&!can("effects")&&"Stable Audio 3"].filter(Boolean):[];
  const has=[x.id==="best"&&tr("animated in HD"),x.size!=="None"?tr("finished in {size}",{size:esc(x.size)}):tr("not enlarged"),x.detail&&tr("skin, hair and cloth drawn finely"),x.sfx?tr("with sound effects"):tr("without sound effects")].filter(Boolean).join(", ");
  return `${cap(has)}.${x.id==="quick"?" "+tr("To see whether the story works."):""}${x.guessed&&x.seconds?` ${tr("The time is a guess: this was not measured on this computer yet.")}`:""}${lacks.map(m=>` <a href="#/models">${tr("Get {model} on the Models page",{model:m})}</a>`).join("")}`;
}
function qualityRow(){
  const of=id=>grades?.find(x=>x.id===id), time=x=>x?.short?TOO_SMALL[x.short]():x?.seconds?about(x.seconds):"";
  return `<legend class="lab">${tr("Quality")}</legend>${gradeNames().map(([id,name])=>`<label><input type="radio" name="quality" value="${id}" data-k="quality${id}"${DRAFT.quality===id?" checked":""}${writing||of(id)?.short?" disabled":""}><b>${name}</b><small>${time(of(id))}</small></label>`).join("")}<p class="dust small" role="status">${gradeWords(of(DRAFT.quality))}</p>`;
}
const paintQuality=()=>put($("#quality"),qualityRow());
// how long each scene gets: the script says it, else what the writer is asked for (roughly). Nobody knows it of the user's videos
const sceneTimes=()=>pics.some(p=>isVideo(p.file))?[]:scriptOn()?(SC.text===DRAFT.synopsis&&SC.got?.scenes||[]).map(s=>s.seconds||4):Array(pics.length||Math.max(1,Math.min(O.max_scenes,+DRAFT.scenes||4))).fill(DRAFT.mode==="ad"?3:5);
async function askQuality(){
  if(page!=="films"||!$("#quality")) return; const n=++gradesN; let got=null;
  try{got=(await api("/quality",{settings:DRAFT.settings,mode:DRAFT.mode,seconds:sceneTimes()})).items;}catch{}  // then it shows only the names
  if(n!==gradesN) return; grades=got; if(got?.find(x=>x.id===DRAFT.quality)?.short) DRAFT.quality="good"; if($("#quality")) paintQuality();
}
document.addEventListener("change",e=>{if(page!=="films") return; if(e.target.name==="quality"){DRAFT.quality=e.target.value; paintQuality();} else askQuality();});

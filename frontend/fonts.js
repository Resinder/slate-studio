"use strict";
// ================= fonts: the one place where a lettering is chosen, the user's own ones first =================
// Every room uses fontPick(): act is the button of the room, which gets the chosen font as data-v. An own font is <family>_<face>, see typefaces.py; O.fonts has the families.
const FONTFILES=".ttf,.otf,.zip", isFont=f=>/\.(ttf|otf)$/i.test(f.name);
const faceOf=id=>{for(const f of O.fonts){const x=f.faces.find(x=>x.id===id); if(x) return {...x,name:f.name,family:f};} return null;};
const isOwnFont=id=>/^[0-9a-f]{12}_[0-9a-f]{8}$/.test(id||""), fontHere=id=>!isOwnFont(id)||!!faceOf(id);
const fontName=id=>{const x=faceOf(id); return x?x.family.faces.length>1?`${x.name} ${x.style}`:x.name:isOwnFont(id)?"":id;};
const fontFamily=id=>fontHere(id)?id:"Modern";  // what is drawn for one that is gone: USUAL in typefaces.py
const usualFace=f=>f.faces.reduce((a,b)=>(Math.abs(b.weight-400)+b.italic*900)<(Math.abs(a.weight-400)+a.italic*900)?b:a);
const letterList=s=>[...s].slice(0,8).join(" ")+([...s].length>8?" …":"");
const fontsOpen=new Set(), fontSets=new Map();  // the pickers that are unfolded; what each picker on the page was made with, to draw it again
// cur: the font now; text: what to write as a sample; none: the name of the choice without a font; fold: behind a line that shows the font now; lang: the language of the words; field: the name of a hidden input for a form; was: {font: its name} of one that is not here
function fontPick(act,cur,text,more={}){fontSets.set(act,{cur,text,more}); return `<div class="fontpick" data-fonts="${act}">${fontRows(act)}</div>`;}
function fontRows(act){
  const {cur,text,more:{label=tr("Font"),none="",fold=false,lang="",field:name="",was={}}}=fontSets.get(act), now=faceOf(cur), words=(text||"").trim().slice(0,18), pic=(id,n)=>`<img src="${lettersIn(id,words||n)}" alt="${esc(n)}" ${O.fonts.length>8?` loading="lazy"`:""} onerror="fontLacks(this)">`;
  const tile=(id,n,on)=>`<button type="button" data-act="${act}" data-v="${id}" data-k="${act}${id}" title="${esc(n)}" aria-pressed="${on}"${id&&!isOwnFont(id)&&!hasWords(n,sifts["fonts"+act]||"")?" hidden":""}><b hidden>${esc(n)}</b>${id?pic(id,n):`<span>${esc(n)}</span>`}</button>`;
  const own=O.fonts.map(f=>{const x=f.faces.find(x=>x.id===cur)||usualFace(f); return `<div class="ownfont"${hasWords(f.name,sifts["fonts"+act]||"")?"":" hidden"}>${tile(x.id,f.name,x.id===cur)}${keptDots("fonts",f).replace(`data-k="t${f.id}"`,`data-k="t${act}${f.id}"`)}</div>`;}).join("");
  const lacks=now&&(now.lacks[lang]||now.lacks.tr&&SPEAKS.lang==="tr"&&now.lacks.tr), gone=!fontHere(cur);
  const all=`${siftBox("fonts"+act,O.fonts.length,tr("your fonts"),".ownfont,.fonts>button")}<div class="fonts${O.fonts.length>8?" many":""}" role="group" aria-label="${label}">${none?tile("",none,!cur):""}${own}${O.lettering.map(f=>tile(f,f,f===cur)).join("")}</div>
    ${now&&now.family.faces.length>1?`<span class="lab">${tr("Weight")}</span><div class="chips" role="group" aria-label="${tr("Weight")}">${now.family.faces.map(x=>`<button type="button" class="chip" data-act="${act}" data-v="${x.id}" data-k="w${act}${x.id}" aria-pressed="${x.id===cur}">${esc(x.style)}</button>`).join("")}</div>`:""}
    <div class="fontadd"><button type="button" class="quiet" data-act="addfont" data-to="${act}" data-k="add${act}">${icon("upload")}${tr("Add a font")}</button><span class="dust small">${tr("TTF, OTF, or the ZIP that Google Fonts gives. Check that its licence covers what you use it for.")}</span></div>`;
  const notes=(gone?`<p class="note warn">${was[cur]?tr("The font “{name}” is not on this computer. The words are drawn in Modern until you add it here or choose another one.",{name:esc(was[cur])}):tr("This font is not here any more. The words are drawn in Modern until you bring it back or choose another one.")}</p>`:"")
    +(lacks?`<p class="note warn">${tr("Words with these letters do not look right in “{name}”, which lacks them: {letters}",{name:esc(now.name),letters:esc(letterList(lacks))})}</p>`:"");
  const hidden=name?`<input type="hidden" name="${name}" value="${esc(cur)}">`:"";
  return hidden+(fold?`<details data-fontfold="${act}"${fontsOpen.has(act)?" open":""}><summary><span>${label}</span>${cur&&!gone?pic(cur,fontName(cur)):`<b>${gone?"Modern":esc(none)}</b>`}</summary>${all}</details>`:`<span class="lab">${label}</span>${all}`)+notes;
}
function fontLacks(img){ // a built-in one without these letters is not offered; one of the user's own says so
  const b=img.parentElement, id=b.dataset.v; if(b.tagName!=="SUMMARY"&&!isOwnFont(id)&&b.getAttribute("aria-pressed")!=="true"){b.remove(); return;}
  const said=document.createElement(b.tagName==="SUMMARY"?"b":"span"); said.textContent=img.alt; if(b.tagName!=="SUMMARY"){const why=document.createElement("small"); why.textContent=tr("Lacks some of these letters"); said.append(why);} img.replaceWith(said);
}
function drawFonts(){document.querySelectorAll("[data-fonts]").forEach(e=>{if(fontSets.has(e.dataset.fonts)) put(e,fontRows(e.dataset.fonts));});}
async function fontsAgain(){O.fonts=(await api("/fonts")).items; drawFonts();}
async function addFonts(files,act=""){ // act: the picker that takes the first one at once
  const fd=new FormData(); files.forEach(f=>fd.append("files",f)); lasting(tr("Reading the font…"));
  try{
    const r=await api("/fonts",fd), n=r.came.length-r.had, one=r.came[0]; O.fonts=r.items; drawFonts();
    const x=one&&faceOf(one), left=r.left[0], bad=left?" "+tr("“{name}” was not added: {why}",{name:left.name,why:left.why})+(r.left.length>1?" "+tr("And {n} more.",{n:r.left.length-1}):""):"";
    const said=!one?"":n<1?tr("“{name}” is here already.",{name:x.name}):n===1?tr("“{name}” is added.",{name:x.name}):tr("{n} fonts are added.",{n});
    const poor=x?.lacks.tr&&(SPEAKS.lang==="tr"||page==="film"&&F?.settings.lang==="tr")?" "+tr("Turkish words will not look right in it, it lacks: {letters}",{letters:letterList(x.lacks.tr)}):"", alone=x?.variable&&n<2?" "+tr("This file holds many weights, and only its usual one is used. For the others add the ZIP or the files of the single weights."):"";
    toast((said+bad+poor+alone).trim()); if(poor||bad||alone) clearTimeout(toastTimer);
    if(one&&act&&document.querySelector(`[data-fonts=${act}]`)) acts[act]({dataset:{v:usualFace(x.family).id}});
  }catch(e){oops(e);}
}
document.addEventListener("toggle",e=>{const act=e.target.dataset?.fontfold; if(act) fontsOpen[e.target.open?"add":"delete"](act);},true);
const fontActs={
  formfont:b=>formFont(b.dataset.v),
  addfont:b=>{const f=document.createElement("input"); Object.assign(f,{type:"file",accept:FONTFILES,multiple:true,onchange:()=>f.files.length&&addFonts([...f.files],b.dataset.to)}); f.click();},
};

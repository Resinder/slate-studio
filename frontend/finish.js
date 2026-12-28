"use strict";
// The look of the whole film (backend/finish.py), on the page: the same tables as an SVG filter, so that the quick preview and every clip show it at once. Glow and grain come with the render.
const lookId=k=>"look-"+k.replace(/ /g,"-");
function hangLooks(){ // once, when the options are there
  if($("#finishes")) return; const rows=m=>m.map(r=>r.join(" ")+" 0 0").join(" ")+" 0 0 0 1 0";
  document.body.insertAdjacentHTML("beforeend",`<svg id="finishes" width="0" height="0" aria-hidden="true" style="position:absolute">${Object.entries(O.finishes).map(([k,l])=>`<filter id="${lookId(k)}" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB"><feColorMatrix values="${rows(l.matrix)}"/><feComponentTransfer>${["R","G","B"].map((c,i)=>`<feFunc${c} type="table" tableValues="${l.tables[i].join(" ")}"/>`).join("")}</feComponentTransfer></filter>`).join("")}</svg>`);
}
const worn=k=>k&&k!=="none"&&O.finishes[k]?`url(#${lookId(k)})`:"";
const darkCorners=k=>worn(k)?[0,.25,.5,.75,1].map(d=>`rgb(0 0 0/${(1-Math.cos(Math.acos((1-O.finishes[k].corners)**.25)*d)**4).toFixed(3)}) ${d*100}%`).join(","):"transparent,transparent";
function wearLook(el,on,k=F.settings.finish){ // el: around the pictures. on: they are not in the finished film, which has its look already
  const look=on&&worn(k); hangLooks();
  if(look){el.style.setProperty("--look",look); el.style.setProperty("--corners",darkCorners(k));}
  else{el.style.removeProperty("--look"); el.style.removeProperty("--corners");}
}
function finishTiles(act,cur,none="",of=null){ // none: what "" is called, where nothing has to be chosen. of: the scene whose picture they show
  const pic=of?thumb(of):F.scenes.map(thumb).find(Boolean), all=Object.entries(O.finishes); hangLooks(); if(none) all.unshift(["",{title:none,about:none}]);
  return `<div class="finishes" role="group" aria-label="${none?tr("Tone"):"Look of the whole film"}">${all.map(([k,l])=>{const shows=worn(k||F.settings.finish); return `<button type="button" data-act="${act}" data-v="${k}" data-k="${act}${k}" title="${l.about}" aria-pressed="${cur===k}"><span class="pic"${shows?` style="filter:${shows}"`:""}>${pic?`<img src="${url(pic)}" alt="">`:""}</span>${l.title}</button>`;}).join("")}</div>`;
}
const looksRow=()=>`<span class="lab">Look of the whole film</span>${finishTiles("finish",F.settings.finish)}
    <p class="note small">${O.finishes[F.settings.finish].about}. You see tone and colour at once; the fine grain and the glow come with the finished film.</p>`;
const finishActs={finish:b=>{const v=b.dataset.v; change(()=>F.settings.finish=v); $(`#fields [data-k="finish${v}"]`)?.focus();}};

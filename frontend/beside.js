"use strict";
// A click beside a dialog closes it, as Escape does. A dialog that asks about unsaved work itself (its "cancel" event) does so here too.
// In the others what was typed or chosen would be gone without a question: they stay open and say so.
let besideOf=null, reworked=false;   // the dialog beside which the button went down; whether something in #dialog was changed since it opened
const SAVES_ITSELF=".post,.engines,.model,.choices,.onstage:not(.mending)";  // what is changed in these is kept at once, or is no work
const WORK_IN_BUTTONS=".staying,.time,.ends,.onward,.frompage";              // here the buttons change something too, not only the fields
const outOf=(d,e)=>{const r=d.getBoundingClientRect(); return e.clientX<r.left||e.clientX>=r.right||e.clientY<r.top||e.clientY>=r.bottom;};
const wouldLose=d=>d.id==="dialog"&&!d.oncancel&&!d.matches(SAVES_ITSELF)&&(reworked||!!d.querySelector("#mendgo:not(:disabled),#intake li"));
// Where the press began counts: words selected from inside to outside close nothing. An open menu goes first, by the browser; so this looks before it does.
addEventListener("pointerdown",e=>{const d=e.target; besideOf=e.isPrimary&&e.button===0&&d.matches?.("dialog[open]")&&outOf(d,e)&&!document.querySelector(":popover-open:not(#toast)")?d:null;},true);
document.addEventListener("click",e=>{
  const d=besideOf; besideOf=null; if(!d||e.target!==d||!d.open||e.detail>1||!outOf(d,e)) return;  // the second click of a double click that opened it
  if(wouldLose(d)) return toast(tr("You changed something here. Use the buttons to keep it or to close."));
  if(d.dispatchEvent(new Event("cancel",{cancelable:true}))) d.close();
});
document.addEventListener("input",e=>{if(e.target.type!=="search"&&!e.target.matches("[data-pace=now]")&&e.target.closest("#dialog")) reworked=true;});
document.addEventListener("click",e=>{if(e.target.closest("#dialog")?.matches(WORK_IN_BUTTONS)&&e.target.closest("[data-act]:not([data-act=timeplay])")) reworked=true;});

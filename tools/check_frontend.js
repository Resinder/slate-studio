// Runs the page's scripts as index.html loads them, on a page that is not there. Finds what `node --check` cannot see:
// a name used in two files, two buttons with one name, something used before it exists. node tools/check_frontend.js
const fs=require("fs"), path=require("path"), vm=require("vm"), dir=path.join(__dirname,"../frontend");
const index=fs.readFileSync(path.join(dir,"index.html"),"utf8"), standing=new Set([...index.matchAll(/data-act="(\w+)"/g)].map(m=>m[1]));  // the buttons that are there before any script
const names=[...index.matchAll(/<script src="\/static\/([\w.]+)"/g)].map(m=>m[1]);
const any=new Proxy(function(){},{get:(_,k)=>k===Symbol.toPrimitive?()=>"":k===Symbol.iterator?function*(){}:k==="then"?undefined:any,set:()=>true,apply:()=>any,construct:()=>any});
const heard=[], hear=(kind,f)=>{heard.push([kind,f]);}, doc=new Proxy(any,{get:(_,k)=>k==="addEventListener"?hear:k==="readyState"?ready:any[k]}); let ready="loading";
const page=vm.createContext({console,URL,Intl,document:doc,location:{hash:"",search:"",origin:"",pathname:"/"},history:any,localStorage:any,sessionStorage:any,navigator:any,addEventListener:hear,matchMedia:()=>any,
  setTimeout:()=>0,clearTimeout(){},setInterval:()=>0,clearInterval(){},requestAnimationFrame:()=>0,fetch:()=>new Promise(()=>{}),Audio:any,Image:any,ResizeObserver:any,IntersectionObserver:any,MutationObserver:any});
page.window=page.self=page; vm.runInContext(`const SPEAKS={lang:"en",own:false,all:["en"],words:{}};`,page);  // words.py puts it into the page
const all=fs.readdirSync(dir).filter(n=>n.endsWith(".js")), lost=all.filter(n=>!names.includes(n));
if(lost.length) throw new Error("not in index.html: "+lost);
// what may happen while the rest still loads: the window changes its size (a phone does at nearly every start), a key, another tab, another address, a click
let tooSoon=null;                    // the first fault of a listener that is async: it comes when this script is through
const early=n=>{for(const [kind,f] of heard) if(["resize","keydown","focus","visibilitychange","hashchange"].includes(kind)){
  const bad=e=>new Error(`${kind} after ${n}, before the rest is there: ${e.message}`);
  try{f({key:"a",target:{matches:()=>false,closest:()=>null},preventDefault(){}})?.catch?.(e=>{tooSoon||=bad(e);});}catch(e){throw bad(e);}
} else if(kind==="click") for(const act of standing) try{f({target:{matches:()=>false,closest:s=>s==="[data-act]"?{dataset:{act}}:null}});}catch(e){throw new Error(`a click on ${act} after ${n}, before the rest is there: ${e.message}`);}
};
const home={};                       // function -> its file: of two functions with one name the later one wins without a word
for(const n of names){
  const code=fs.readFileSync(path.join(dir,n),"utf8"); vm.runInContext(code,page,{filename:n}); early(n);
  for(const [,f] of code.matchAll(/^(?:async )?function\*? ?(\w+)/gm)){if(home[f]) throw new Error(`function ${f} is in ${home[f]} and in ${n}`); home[f]=n;}
}
// the quick preview crosses the effects as film.tracks does (backend/test_cuts.py): one level, from the cut on, and a recording that runs on is one
const same=(a,b,what)=>{if(JSON.stringify(a)!==JSON.stringify(b)) throw new Error(`${what}: ${JSON.stringify(a)} is not ${JSON.stringify(b)}`);};
// a button works as soon as the last script has run, also while a picture or a font is still on its way, and not before
vm.runInContext("var triedActs=0; acts.tried=()=>{triedActs++;};",page); const press=()=>{for(const [kind,f] of heard) if(kind==="click") f({target:{matches:()=>false,closest:s=>s==="[data-act]"?{dataset:{act:"tried"}}:null}});};
press(); same(page.triedActs,0,"clicks while the page loads"); ready="interactive"; press(); same(page.triedActs,1,"clicks when the scripts are there");
const film=(...more)=>vm.runInContext("F=JSON.parse("+JSON.stringify(JSON.stringify({settings:{sfx:true,vol_sfx:100,vol_voice:100},scenes:more.map((m,n)=>({id:"s"+n,state:"ok",take:0,vol:100,takes:[{clip:n+".mp4",sec:4,fps:24}],effect:{wav:n+".wav",at:0,sec:12,fresh:true},...m}))}))+")",page);
const at=(i,o)=>vm.runInContext(`around(${i},${o})`,page).map(x=>x&&[x.wav,+x.at.toFixed(2),+(x.vol/.7).toFixed(2)]);
film({},{on:true}); same(at(1,.4),[["1.wav",.4,.71],["0.wav",4.4,.71]],"a scene that goes on"); same(at(1,1),[["1.wav",1,1],null],"after it");
film({},{}); same(at(1,.1),[["1.wav",.1,1],null],"a cut"); film({},{enter:"dissolve",enter_sec:1}); same(at(1,.5),[["1.wav",.5,1],["0.wav",4.5,.5]],"a transition");
film({},{on:true,effect:{wav:"0.wav",at:4,sec:12,fresh:true}}); same(at(1,.1),[["0.wav",4.1,1],null],"one recording");
// on the stage somebody is as tall as the cast says, and a child as tall as a child
const talls=["boy, age 8, height 1.28 m, brown hair","27 yaşında bir boksör","8 yaşında bir çocuk","a man, height 192 cm","girl, 16 years old","woman, age 34, hair 40 cm long"]; vm.runInContext(`F={cast:${JSON.stringify(talls.map((look,i)=>({id:"p"+i,kind:"person",look})))}}`,page);
same(talls.map((_,i)=>vm.runInContext(`tallOf("p${i}")??0`,page)),[1.3,0,1.3,1.9,1.7,0],"how tall they are");
// the channels: a recording that runs on is one block, a line lies in the channel of who says it, and muting ends when the channel is gone
film({},{effect:{wav:"0.wav",at:4,sec:12,fresh:true,from:"s0"}},{effect:null}); vm.runInContext(`Object.assign(F.settings,{narrate:true,music:false}); F.tunes=[]; F.sounds=[]; F.cast=[{id:"c",name:"Ada"}]; F.scenes.forEach((s,i)=>{s.sound="wind"; s.narration=""; s.replies=[]; if(!i) s.effect.from="s0";}); Object.assign(F.scenes[1],{speaker:"",narration:"One.",replies:[{speaker:"c",narration:"Two."}],line:{wav:"l.wav",sec:3,fresh:true,versions:[],parts:[{at:0,sec:1,wav:"a.wav"},{at:1.4,sec:1.6,wav:"b.wav"}]}})`,page);
same(vm.runInContext(`blocks().map(b=>[b.ch,b.id,b.state,b.scenes.length,b.wav||""])`,page),[["fx","s0","ok",2,"0.wav"],["narr","s1","ok",1,"a.wav"],["cast","s1","ok",1,"b.wav"],["fx","s2","missing",1,""]],"blocks");
same(vm.runInContext(`(()=>{const l=[]; solo.add("cast"); l.push(silent("narr"),silent("cast")); F.scenes[1].replies=[]; l.push(silent("narr")); solo.clear(); return l;})()`,page),[true,false,false],"only the characters");
// sounds stay with the picture of their clip when clips change, and with their second when the switch is off
const clips=(...list)=>list.map(([id,sec,cut=0])=>({id,state:"ok",take:0,vol:100,takes:[{clip:id+".mp4",sec:sec+cut,fps:24,...(cut&&{trim:[cut,0]})}]}));
const moved=(before,after,...ats)=>vm.runInContext(`(()=>{F=${JSON.stringify({settings:{},scenes:clips(...before),sounds:ats.map((at,n)=>({id:"t"+n,at,len:1}))})}; const was=anchors(); F.scenes=${JSON.stringify(clips(...after))}; carryTones(was); return F.sounds.map(x=>Math.round(x.at*10)/10);})()`,page);
const two=[["a",4],["b",4]]; same(moved(two,[["n",3],...two],1,5),[4,8],"a clip before them"); same(moved(two,[["a",4],["n",3],["b",4]],1,5),[1,8],"a clip between them");
same(moved(two,[["b",4],["a",4]],1,5),[5,1],"clips change places"); same(moved(two,[["a",3,1],["b",4]],2,5),[1,4],"the beginning is cut away"); same(moved(two,[["b",4]],1,5),[1,1],"the clip is deleted");
vm.runInContext("follows=false",page); same(moved(two,[["n",3],...two],1,5),[1,5],"the switch is off"); vm.runInContext("follows=true",page);
// a clip that went on from the one before starts with a cut when something is put between them
same(vm.runInContext(`(()=>{F={settings:{},sounds:[],scenes:[{id:"a"},{id:"n"},{id:"b",continues:true},{id:"c",continues:true}]}; cutIn(new Set(["a","b","c"])); return F.scenes.map(s=>!!s.continues);})()`,page),[false,false,false,true],"something between two clips of one shot");
// who is named in the words of a scene, also with Turkish endings; the longest name first, and nobody by half a name
const folk=[["k","person","Kaya"],["y","person","Young Kaya"],["s","person","The Shadow"],["g","place","Old gym"],["r","place","Sokak"],["a","person","Ada"],["n","person","Ann"],["e","person","Elif Arslan"],["i","person","İrem"],["t","object","Kupa"]].map(([id,kind,name])=>({id,kind,name}));
for(const [text,ids] of [["Kaya hits.","k"],["Kaya'nın yumruğu, Ada’ya","ak"],["Kaya's fist","k"],["Kayanın yumruğu","k"],["Young Kaya runs","y"],["Young Kaya and Kaya","ky"],["the Shadow waits","s"],["a shadow on the wall",""],["In the OLD GYM","g"],["Sokağa çıkar","r"],["boş sokakta","r"],["Adam sits",""],["Anne sings",""],
  ["Elif turns","e"],["Arslan turns",""],["IREM ve irem","i"],["Kupayı kaldırır","t"],["bir kaya düşer",""],["",""]]) same(vm.runInContext(`named(${JSON.stringify(text)},${JSON.stringify(folk)}).sort().join("")`,page),ids,"named in: "+text);
// ordinary words are nobody: Turkish endings follow the vowel and the last letter of the name, and a capital at the beginning of a sentence says little
const things=[["b","place","Bar"],["c","object","Car"],["u","object","Cup"],["p","object","Cap"],["i","object","Pin"],["e","place","Ev"],["g","object","Glove"],["o","object","Araba"],["s","place","Sokak"],["C","person","Can"],["W","person","Will"],["G","person","Grace"],["M","person","Mark"],["K","person","Kaya"]].map(([id,kind,name])=>({id,kind,name}));
for(const [text,ids] of [["He fights with bare hands",""],["She takes care of him",""],["A cube of ice",""],["A man in a cape",""],["A pine tree",""],["a cabin in the woods, a taxi",""],["Bara girer","b"],["Arabaya biner","o"],["Sokağa çıkar","s"],["Evde oturur","e"],["Eve döner","e"],["EVİN ÖNÜ","e"],["even now",""],
  ["two cars","c"],["red gloves","g"],["Can he win?",""],["Will the boy win? Can Kaya win?","K"],["He waits. Mark the spot.",""],["Can'ın yumruğu","C"],["Can koşar.","C"],["Can Kaya'ya vurur.","CK"],["Grace hits the bag. Mark runs.","GM"],["He asks if Will can win.","W"]]) same(vm.runInContext(`named(${JSON.stringify(text)},${JSON.stringify(things)}).sort().join("")`,page),[...ids].sort().join(""),"named in: "+text);
same(vm.runInContext(`(()=>{F={cast:${JSON.stringify(folk)}}; return ["Kaya: Come on!","kaya : a: b","At 8: he ran","Kaya and Ada: we"].map(narration=>{const x=saidBy({narration}); return x&&[x.c.id,x.line];});})()`,page),[["k","Come on!"],["k","a: b"],null,null],"who says it");
// colours: what may be typed, the last eight, and when words cannot be read on a ground (the numbers are those of poster.contrast)
same(vm.runInContext(`["#2F7D4F"," 2f7d4f","#2f7","","#2f7d4","red","#2f7d4fa"].map(hexOf)`,page),["#2f7d4f","#2f7d4f","#22ff77","","","",""],"colour codes");
same(vm.runInContext(`["d","b","h","i"].reduce(lately,["a","b","c","d","e","f","g"]).join("")`,page),"ihbdacef","the last colours");
same(vm.runInContext(`[["#ffffff","#000000"],["#2f7d4f","#ffffff"],["#ffcb3d","#101012"],["#777777","#ffffff"]].map(([a,b])=>+apart(a,b).toFixed(2))`,page),[21.0, 5.04, 12.55, 4.48],"contrast");
same(vm.runInContext(`[["#777777","#ffffff"],["#ffffff","#777777"],["#767676","#ffffff"],["#101012"],["#00aa00"],["#f6f2ea"],[undefined,"#ffffff"]].map(x=>!!hard(...x))`,page),[true,true,false,false,true,false,false],"hard to read");
same(vm.runInContext(`flowField({key:"3.color",kind:"colour",label:"Paint"},"#2F7D4F").match(/<input[^>]*>/)[0]`,page),`<input type="hidden" name="3.color" value="#2f7d4f">`,"the colour of a workflow");
// a size of a poster: ready or one's own, and what is refused (the numbers are those of poster.sized)
same(vm.runInContext(`(()=>{O={...O,poster_sizes:[{id:"a3",name:"x",w:3508,h:4961,mm:[297,420]}],poster_own:{px:[250,8000],mm:[40,3000],aspect:3,sizes:12,pixels:18e6}}; return ["a3","210x100mm","1000x500px"].map(shapeOf).map(s=>[s.w,s.h,sizeSays(s)]);})()`,page),[[3508,4961,"297 × 420 mm"],[2100,1000,"210 × 100 mm"],[1000,500,"1000 × 500"]],"the sizes of a poster");
same(vm.runInContext(`[[210,100,"mm"],[600,200,"px"],[601,200,"px"],[1000,333,"px"],[20,20,"mm"],[0,0,"px"],[300.5,300,"px"],[8000,7000,"px"],[NaN,300,"px"]].map(x=>!!sizeWrong(...x))`,page),[false,true,true,true,true,true,true,true,true],"sizes that are refused");
// the dots of a small figure keep apart and inside the picture; one with room stays on its joint, and the one that is pulled stays under the finger
same(vm.runInContext(`(()=>{const small=Object.fromEntries(Object.keys(GRIPS).map((g,i)=>[g,[.5+(i%3-1)*.01,.4+i*.02]])), at=(held,w=340,h=191)=>Object.entries(gripSpots(small,w,h,held)).map(([g,[x,y]])=>[g,x*w,y*h]), far=l=>l.every(([,x,y],i)=>x>=0&&x<=340&&y>=0&&y<=191&&l.slice(i+1).every(([,X,Y])=>Math.abs(x-X)>=25.99||Math.abs(y-Y)>=25.99));
  const pulled=at({grip:"lwri",off:[.1,0]}), [,x]=pulled.find(([g])=>g==="lwri"), wide=gripSpots({head:[.5,.1],rank:[.4,.9]},1000,1000); return [far(at()),far(pulled),Math.round(x-(small.lwri[0]+.1)*340),wide.head,wide.rank];})()`,page),[true,true,0,[.5,.1],[.4,.9]],"the dots of a small figure");
setImmediate(()=>{if(tooSoon) throw tooSoon; console.log("ok:",names.length,"scripts");});

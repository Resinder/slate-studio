// Opens every page in the engines of Chrome, Firefox and Safari, on a computer and on a phone, and does the daily work in them. Fails on an error in a page, on something wider than the screen, and on work that does not get done.
// It runs against the pretend studio (pretend.py). Once: npm install --no-save playwright && npx playwright install. Then: node tools/walk.js [chromium] [firefox] [webkit] [phone]
// Two at a time on one computer: give each its own port, PORT=7901 node tools/walk.js
const {spawn}=require("child_process"), path=require("path"), assert=require("assert"), {chromium,firefox,webkit,devices}=require("playwright");
const PORT=process.env.PORT||7897, WALK=require("crypto").randomUUID(), U=`http://127.0.0.1:${PORT}/`, DESK={viewport:{width:1440,height:830}}, FOUND=[];
const KINDS={chromium:[chromium,DESK],firefox:[firefox,DESK],webkit:[webkit,DESK],phone:[webkit,devices["iPhone 13"]]};
const ROOMS=["film","ad","edit","video","picture","logo","poster","object","music","voice","dub","flow"].map(r=>"make/"+r);
const get=async at=>(await fetch(U+at)).json(), pause=ms=>new Promise(r=>setTimeout(r,ms));
const until=async(what,fn,sec=20)=>{for(const end=Date.now()+sec*1000;;await pause(150)){const v=await fn(); if(v) return v; assert(Date.now()<end,"did not happen: "+what);}};

function wide(){ // runs in the page: what stands out on the right, unless something around it scrolls or cuts it off
  const w=document.documentElement.clientWidth, held=e=>e&&e!==document.body&&(getComputedStyle(e).overflowX!=="visible"&&e.getBoundingClientRect().right<=w+2||held(e.parentElement));
  if(document.querySelector("#tools")?.checkVisibility()&&document.querySelector("#tools").scrollWidth>document.querySelector("#tools").clientWidth+2) return ["the timeline's tools, under the panel beside them"];
  return [...document.querySelectorAll("main *,header *,nav *")].filter(e=>e.checkVisibility()&&!e.closest("svg")&&e.getBoundingClientRect().right>w+2&&!held(e.parentElement)).slice(0,3).map(e=>`<${e.tagName.toLowerCase()} class="${e.className}">`);
}
async function walk(name){
  const [engine,look]=KINDS[name], browser=await engine.launch(), page=await (await browser.newContext({locale:"en-GB",...look})).newPage(); let at="";
  const found=text=>{FOUND.push(`${name}, #/${at}: ${text}`); console.log("  "+FOUND.at(-1));};
  page.setDefaultTimeout(15000); page.on("pageerror",e=>found(e.message+"\n"+e.stack)); page.on("dialog",d=>d.accept());
  await page.addInitScript(()=>{try{localStorage.setItem("slate.guide.off","1");}catch{}});  // about:blank has none
  const press=s=>{const b=page.locator(s).filter({visible:true}).first(); return look.hasTouch?b.tap():b.click();};
  const open=async to=>{at=to; await page.goto("about:blank"); await page.goto(U+"#/"+to); await page.locator("h1:visible,h2:visible,#title:visible").first().waitFor();};
  const does=async(what,fn)=>{try{await fn(); console.log(" ",name,what);}catch(e){found([what+":",e.message.split("\n")[0],e.message.match(/waiting for [^\x1b\n]*/)?.[0]].filter(Boolean).join(" "));}};

  let fid="";
  await does("writes a storyboard",async()=>{
    await open("make/film"); await page.locator("textarea:visible").first().fill("A robot finds a flower.");
    await until("how long each quality takes",()=>page.evaluate(()=>[...document.querySelectorAll("#quality small")].filter(x=>x.textContent).length>=2)); assert.equal(await page.locator("#quality input:checked").inputValue(),"good"); await press("#quality label:has([value=quick])");  // the walk makes this film many times: 1080p would take it minutes
    await page.getByText("Write storyboard").first().click();
    await page.waitForURL(/film\/\w{12}/); fid=page.url().split("/").pop(); await until("three scenes",async()=>await page.locator(".card").count()===3); assert.equal(await page.evaluate(()=>F.settings.upscale),"None");
  });
  await does("keeps the maker's notes of a series, typed one after the other, and shows what the series uses in the library",async()=>{
    const say=(to,b)=>fetch(U+to,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)}), S="Walk "+name, k=s=>page.locator(`[data-k=${s}]`), f=new FormData(); f.append("name",S+" Ada"); f.append("look","a woman");
    const who=(await (await fetch(U+"library",{method:"POST",body:f})).json()).id; await say("projects",{ids:[fid],name:S}); await say("series",{name:S}); await say("series/change",{name:S,add:[who]});
    await open("work"); await page.selectOption("#ofproject",S); await press("[data-act=sernote]"); await k("nt0").fill("the truth"); await k("ne0").fill("8"); await k("ns0").fill("until then"); await press("[data-k=ka0]"); await k("threads").fill("who?"); await page.locator("#ofproject").focus();
    await until("saved",async()=>{const {truths:[t],threads}=(await get("series/one?name="+encodeURIComponent(S))).notes; return t?.text==="the truth"&&t.ep===8&&t.shown==="until then"&&t.knows.length===1&&threads==="who?";});
    await open("library"); await page.selectOption("[data-k=keptin]",S); assert((await page.locator("#kept .tile h2").allInnerTexts()).includes(S+" Ada"),"she is not shown"); await page.selectOption("[data-k=keptin]","");
    await fetch(U+"projects?name="+encodeURIComponent(S),{method:"DELETE"}); await fetch(U+"library/"+who,{method:"DELETE"});
  });
  await does("tells once what is new",async()=>{
    await page.route(U+"news",async r=>{const j=await (await r.fetch()).json(); await r.fulfill({json:{...j,new:r.request().method()==="GET"?j.all.slice(0,1):[],back:{number:"0.8",at:1790000000}}});});
    await open(""); await page.locator("#news section").waitFor(); if(name==="phone"){const {bottom}=await page.locator("#news").evaluate(e=>e.getBoundingClientRect()); assert(bottom<page.viewportSize().height*.6,"the news fill the first screen: "+bottom); await press("#news summary");} await page.locator("#news li").first().waitFor(); await press("[data-act=newsread]"); await until("read",async()=>await page.locator("#news section").count()===0);
    await open("setup"); await until("what is above has come",()=>page.evaluate(()=>!!document.querySelector("#version").textContent&&!/^Looking/.test(document.querySelector("#pc").textContent)));  // else it moves away under the press
    await press("#versions summary"); await page.locator("#versions li").first().waitFor(); await press("[data-act=goback]"); await press("#dialog button[value='']"); await page.unroute(U+"news");
  });
  await does("tells of a new version once, and lets the user choose what happens with the next",async()=>{
    const comes=async r=>{const j=await (await r.fetch()).json(); await r.fulfill({json:{...j,jobs:[],comes:{count:3,at:1790000000}}});};
    await page.route(U+"health",comes); await page.evaluate(()=>localStorage.removeItem("slate.newlater")); await open(""); await page.locator("#banner [data-act=renew]").waitFor();
    await press("#banner [data-act=newlater]"); await until("the line is gone",()=>page.locator("#banner").isHidden()); await page.evaluate(()=>health()); assert(await page.locator("#banner").isHidden(),"it was told again"); await page.unroute(U+"health");
    await open("setup"); const how=page.locator("#updates"); await how.waitFor(); assert.equal(await how.inputValue(),"tell"); for(const v of ["auto","off","tell"]){await how.selectOption(v); await until(v,async()=>(await get("news")).updates===v);}
  });
  await does("says which model Automatic takes, in a film and in a clip",async()=>{
    await open("film/"+fid); const film=(await get("film/"+fid)).auto, button=k=>page.locator(`[data-k=b${k}] .named`).filter({visible:true}).first(); assert.equal(await button("vidmodel").innerText(),`Automatic: ${film.vidmodel.name}`);
    await open("make/video"); await until("its name",async()=>/^Automatic: ./.test(await button("vidmodel").innerText()));
  });
  await does("keeps the place of the sample pictures in the text panel until they come",async()=>{
    let come; const held=new Promise(r=>come=r), pics=U+"film/*/text/*.jpg*", color=()=>page.evaluate(()=>{const top=k=>document.querySelector(k).getBoundingClientRect().top; return Math.round(top("[data-k=scard_color]")-top("#fields"));});
    await page.route(pics,async r=>{await held; await r.continue();});
    try{
      await open("film/"+fid); await page.evaluate(()=>{sel=null; panel="text"; F.settings.card=true; paint(); paintFields();}); const was=await color(); come();
      await until("the samples are there",()=>page.evaluate(()=>[...document.querySelectorAll("[data-sample]")].every(i=>i.hidden||i.naturalWidth))); assert.equal(await color(),was);
    }finally{come(); await page.unroute(pics);}
  });
  await does("says how long a new film gets, and keeps the rarer shapes under More",async()=>{
    await open("make/film"); const n=page.locator("[data-d=scenes]"), says=()=>page.locator("#roughly").innerText(), more=page.locator("[data-k='Feed 4:5 (560×704)']"), was=await n.inputValue();
    assert.equal(await says(),"about 20 s"); await n.fill("18"); assert.equal(await says(),"about 1:30 min"); await n.fill(was);
    assert(!await more.isVisible()); await press("[data-act=briefmore]"); await more.click(); assert.equal(await page.locator(".setup .shapes [aria-pressed=true]").innerText(),"4:5"); await press(".setup [data-v^='YouTube 16:9']"); await press("[data-act=briefmore]");
    const b=await page.locator("#brief .go .primary").boundingBox(); assert(b.y+b.height<=page.viewportSize().height,"the button is below the first screen");
  });
  await does("says why a film that is being made cannot be changed",async()=>{
    await open("film/"+fid); const why=await page.evaluate(()=>{const was=[F.status,F.job]; F.status="running"; F.job={what:"film",step:"Waiting for the current job to finish"}; paint(); paintFields(); const e=document.querySelector("#whylocked"), t=[e.innerText,document.querySelector("#fields").disabled,!!e.querySelector("[data-act=stop]")]; [F.status,F.job]=was; paint(); paintFields(); return [...t,e.innerText];});
    assert(/queue/.test(why[0])&&why[1]&&why[2]&&!why[3],"the reason: "+why);
  });
  await does("changes a scene, and takes it back",async()=>{
    await press(".card"); const words=page.locator("#side textarea:visible").first(), was=await words.inputValue(), kept=async v=>JSON.stringify((await get("film/"+fid)).scenes[0]).includes(v);
    await words.fill("Çağrı ışığı görür"); await until("saved",()=>kept("Çağrı ışığı görür")); await press("[data-k=bundo]"); await until("taken back",()=>kept(was)); assert.equal(await words.inputValue(),was);
  });
  await does("keeps the title typed here when another device changed the film first",async()=>{
    await open("film/"+fid); const was=await page.locator("#title").inputValue(), title=async v=>(await get("film/"+fid)).title===v;
    await page.evaluate(async id=>{await api("/film/"+id,{rev:F.rev,style:"chalk"}); const t=$("#title"); t.value="Mine"; t.dispatchEvent(new Event("input",{bubbles:true}));},fid);  // at once: a page that gets the focus looks for the newest film first
    const mine=page.locator("#toast [data-act=undo]"); await mine.waitFor(); assert(await title(was),"written over what the other one did");
    await (look.hasTouch?mine.tap():mine.click()); await until("mine instead",()=>title("Mine")); assert.equal(await page.locator("#title").inputValue(),"Mine"); await page.locator("#title").fill(was); await until("the title is back",()=>title(was));
  });
  await does("loses no word when the server is slow or falls over",async()=>{
    await open("film/"+fid); await press(".card"); const words=page.locator("#side textarea:visible").first(), was=await words.inputValue(), film="**/film/"+fid;
    await page.route(film+"/render",async r=>{await pause(1200); await r.fulfill({status:400,json:{detail:"No"}});}); const asked=page.evaluate(()=>render("image",sel)).catch(()=>{});
    await until("the film is locked while an order is on its way",()=>words.isDisabled(),1); await asked; assert(!await words.isDisabled(),"it stays locked"); await page.unroute(film+"/render");
    for(const [answer,said] of [[{status:200,body:'{"rev":'},/not running/],[{status:500,json:{}},/500/]]){  // the first one is cut off
      await page.route(film,r=>r.request().method()==="POST"?r.fulfill(answer):r.fallback()); await words.fill("Kept all the same"+said); await page.locator("#toast").getByText(said).waitFor(); assert(await page.evaluate(()=>pending&&F.rev&&F.sounds),"the open film lost something"); await words.fill("Kept all the same"); await page.unroute(film);}
    await page.route(film,r=>r.fulfill({status:200,body:'{"rev":'})); assert(await page.evaluate(()=>catchUp(true).catch(()=>{}).then(()=>pending&&F.rev&&F.sounds)),"a cut off answer became the open film"); await page.unroute(film);
    await page.evaluate(()=>{location.hash="#/work";}); await until("saved on the way out",async()=>(await get("film/"+fid)).scenes[0].visual==="Kept all the same");
    await open("film/"+fid); await press(".card"); await words.fill(was); await until("the words from before",async()=>(await get("film/"+fid)).scenes[0].visual===was); if(look.hasTouch) await press("[data-k=sheetshut]");
  });
  await does("puts a start and an end into an episode, and takes them back",async()=>{
    const name="Walk "+WALK.slice(0,6)+" "+at.length, send=(p,b)=>page.evaluate(([p,b])=>api(p,b),[p,b]); await open("film/"+fid); await send("/projects",{ids:[fid],name}); await send("/series",{name});
    try{
      await send("/series/ends",{name,part:"credits",scenes:[{text:"{series}",text_at:"roll",text_size:"medium",sec:5}]}); await page.reload(); await page.locator(".card").first().waitFor(); const n=(await get("film/"+fid)).scenes.length;
      await press("[data-act=filmmenu]"); await press("[data-act=ends]"); await page.locator("#dialog .switch input,#dialog [data-has=credits]").first().waitFor({state:"attached"}); await page.locator("#endssaid").fill("What comes next?"); assert.deepEqual(await page.evaluate(wide),[]);
      await press("[data-act=endsput]"); const now=await until("the end is in",async()=>{const s=(await get("film/"+fid)).scenes; return s.length>n&&s;}); assert(now.some(s=>s.part==="next"&&s.narration==="What comes next?"),"no next time");
      await press("#toast [data-act=undo]"); await until("taken back",async()=>(await get("film/"+fid)).scenes.length===n);
    } finally {await fetch(U+"projects?name="+encodeURIComponent(name),{method:"DELETE"});}
  });
  if(!look.hasTouch) await does("goes on with the keyboard after a button of the settings",async()=>{
    await open("film/"+fid); await press(".card"); await press("[data-act=side][data-v=text]"); const top=page.locator("#fields [data-act=textat][data-v=top]"); await top.focus(); await page.keyboard.press("Enter");
    assert.equal(await top.getAttribute("aria-pressed"),"true"); assert.equal(await page.evaluate(()=>document.activeElement.dataset.v),"top","the button lost the keyboard"); await press("[data-k=bundo]");
  });
  await does("keeps the words about a new film when the page is loaded again",async()=>{
    await open("make/film"); await page.locator("#synopsis").fill("Bir robot çiçek bulur"); await page.reload(); await page.locator("#synopsis").waitFor(); assert.equal(await page.locator("#synopsis").inputValue(),"Bir robot çiçek bulur"); await page.locator("#synopsis").fill("");
  });
  await does("joins and splits the scenes of a finished script, and keeps that while it is typed and loaded again",async()=>{
    const text="[A ring]\n[A gong]\n[A face]\nAda: One.\nBo: Two.", scenes=n=>page.waitForFunction(n=>document.querySelector("#cuts summary")?.textContent.startsWith(n+" scene"),n);
    await open("make/film"); await press("[data-act=exact]"); await page.locator("#synopsis").fill(text); await scenes(3); await press("[data-k=cut1]"); await scenes(2); await press("[data-k=cut4]"); await scenes(3);
    await page.locator("#synopsis").fill("[A street]\n"+text); await scenes(4); await page.reload(); await scenes(4); assert.equal(await page.locator("[data-k=cut2]").getAttribute("data-on"),"1","the join is gone");
    await page.locator("#synopsis").fill(""); await press("[data-act=exact]");
  });
  await does("keeps what is typed in a room, and its model, when the page is loaded again",async()=>{
    const words=page.locator("#quick [name=topic]"), model=page.locator("#quick [name=vidmodel]"), form=page.locator("#flowform textarea"), id="0123456789ab", made="ba9876543210";
    await open("make/video"); await until("the models",()=>model.evaluate(e=>[...e.options].some(o=>o.value==="ltx-2"))); await words.fill("Buharı tüten bir fincan"); await model.evaluate(e=>{e.value="ltx-2";});
    await page.evaluate(()=>{location.hash="#/make/music";}); await page.locator("#quick [name=musicseconds]").waitFor(); await words.fill("Rain on a window"); await page.reload(); await page.locator("#quick [name=musicseconds]").waitFor(); assert.equal(await words.inputValue(),"Rain on a window");
    await page.evaluate(()=>{location.hash="#/make/video";}); await model.waitFor({state:"attached"}); assert.equal(await words.inputValue(),"Buharı tüten bir fincan","the room that was left");
    await page.reload(); await words.waitFor(); await until("the model that was chosen",async()=>await model.inputValue()==="ltx-2"); assert.equal(await words.inputValue(),"Buharı tüten bir fincan"); await words.fill(""); await model.evaluate(e=>{e.value="auto";});
    await page.route(U+"flows/"+id,r=>r.fulfill({json:{id,name:"Fox",makes:["image"],found:{},use:null,addons:[],bases:[],fields:[{key:"2.text",kind:"words",label:"Text",node:"Encode",value:"a fox",main:true}]}}));
    await page.route(U+"gallery",async r=>{const all=await (await r.fetch()).json(); all.items.push({id:made,kind:"image",type:"image",title:"Fox",file:"fox.png",asked:{flow:id,values:{"2.text":"an old fox"}}}); await r.fulfill({json:all});});
    await open("make/flow/"+id); await form.fill("a hare"); await page.reload(); await form.waitFor(); assert.equal(await form.inputValue(),"a hare");
    await open("make/flow/"+made); await form.waitFor(); assert.equal(await form.inputValue(),"an old fox","a result opens with its own words"); await form.fill("an owl"); await page.reload(); await form.waitFor(); assert.equal(await form.inputValue(),"an owl");
    await page.unroute(U+"flows/"+id); await page.unroute(U+"gallery");
  });
  await does("one press is one step, and one order",async()=>{
    const was=(await get("film/"+fid)).settings.fmt, saved=()=>until("saved",()=>page.evaluate(()=>!pending&&!saving&&!busy()));
    await open("film/"+fid); await page.evaluate(()=>{pick(null); panel="look"; paint(); paintFields();}); await page.evaluate(()=>[...document.querySelectorAll("#fields [data-act=fmt][aria-pressed=false]")][0].click()); await saved();
    assert.notEqual((await get("film/"+fid)).settings.fmt,was); await page.evaluate(()=>undo()); await saved(); assert.equal((await get("film/"+fid)).settings.fmt,was,"the shape cannot be undone");
    await page.evaluate(()=>{gap={fid:F.fid,n:1}; $("#dialog").showModal(); plusBlack(false);}); await until("a black moment",()=>page.evaluate(()=>F.scenes.length===4)); await saved();
    const black=(await get("film/"+fid)).scenes[1]; assert(black.photo&&black.seconds===1,"the video model would film the black moment"); await page.evaluate(()=>undo()); await saved(); assert.equal((await get("film/"+fid)).scenes.length,3);
    let n=0; await page.route("**/film/"+fid+"/render",r=>{n++; return r.fulfill({status:400,json:{detail:"No"}});}); await page.evaluate(()=>{render("image",F.scenes[0].id); return render("image",F.scenes[0].id);}); await pause(400); assert.equal(n,1,"pressed twice, ordered twice"); await page.unroute("**/film/"+fid+"/render");
    await page.route("**/film/"+fid+"/rewrite",r=>r.fulfill({status:400,json:{detail:"The writer is gone"}})); const wish=page.locator("#dialog textarea"); for(const old of ["","At night"]){await page.evaluate(()=>{pick(F.scenes[0].id); writerActs.rewrite();}); assert.equal(await wish.inputValue(),old,"what the writer was asked"); await wish.fill("At night"); await Promise.all([page.waitForResponse(r=>r.url().endsWith("/rewrite")),page.locator("#dialog .primary").click()]); await until("no answer",()=>page.evaluate(()=>!thinking));} await page.unroute("**/film/"+fid+"/rewrite");
  });
  await does("moves scenes on the storyboard, which stays open",async()=>{
    await open("film/"+fid); if(!await page.locator(".board").isVisible()) await press("[data-k=stepboard]"); const order=()=>page.evaluate(()=>F.scenes.map(s=>s.id)), [a,b,c]=await order(), card=id=>page.locator(`.card[data-id="${id}"]`);
    await card(a).click(); await page.locator("#info .shead h2").filter({hasText:"Scene 1"}).waitFor(); assert(await page.locator(".board").isVisible(),"the board closed");
    if(look.hasTouch) await press("[data-k=sheetshut]"); else{
      const to=await card(c).boundingBox(), at=await card(a).boundingBox(); await page.mouse.move(at.x+40,at.y+40); await page.mouse.down(); await page.mouse.move(to.x+to.width-9,to.y+40); await page.mouse.up(); assert.deepEqual(await order(),[b,c,a],"dragged in one quick move");
      await press("#vtabs [data-act=undo]"); assert.deepEqual(await order(),[a,b,c]);
    }
    await card(b).focus(); await page.keyboard.press("Alt+ArrowLeft"); assert.deepEqual(await order(),[b,a,c]); assert.equal(await page.evaluate(()=>document.activeElement.dataset.id),b,"the card lost the keyboard"); if(look.hasTouch) await press("[data-k=sheetshut]"); await press("#vtabs [data-act=undo]");  // the sheet lies over the cards
    await page.locator("#vtabs [data-act=printboard]").focus(); for(const k of ["End","Home","ArrowRight"]) await page.keyboard.press(k); assert(await page.locator(".board").isVisible(),"a key on a button closed the board");
    await card(c).click(); if(look.hasTouch) await press("[data-act=scenemore]"); await press("#side [data-act=moveto]"); await page.selectOption("#moveto",a); await press("dialog .primary"); await until("moved to the front",async()=>(await order())[0]===c);
    if(look.hasTouch) await press("[data-k=sheetshut]"); await press("[data-k=stepedit]"); await page.locator("#strip").waitFor(); assert.equal(await page.evaluate(()=>sel),look.hasTouch?null:c,"what is chosen"); await press("[data-k=stepboard]"); await press("#vtabs [data-act=undo]"); assert.deepEqual(await order(),[a,b,c]); await until("saved",async()=>(await get("film/"+fid)).scenes.map(s=>s.id).join()===[a,b,c].join());
  });
  await does("sets the tension of a scene, and a thread",async()=>{
    await open("film/"+fid); if(!await page.locator(".board").isVisible()) await press("[data-k=stepboard]"); await press("[data-k=course]"); const kept=async()=>get("film/"+fid), was=(await kept()).scenes.map(s=>s.state), point=page.locator(".point input").first(), box=await point.boundingBox();
    assert(box.height>2*box.width,"the slider does not stand upright"); await point.focus(); await page.keyboard.press("ArrowUp"); await until("the point is kept",async()=>{const s=(await kept()).scenes[0]; return s.tension===6&&s.tension_own;}); assert(await point.evaluate(e=>e===document.activeElement),"the point lost the keyboard");
    const y=async()=>(await page.evaluate(()=>{const e=document.querySelector(".point input").getBoundingClientRect(), l=document.querySelector(".course svg").getBoundingClientRect(); return Math.abs(e.top+e.height/2-l.top-l.height/2);})); assert(await y()<1.5,"the line does not run through the points");
    await press("[data-act=threadadd]"); await page.keyboard.type("Whose flower?"); await until("the thread is kept",async()=>(await kept()).threads[0]?.text==="Whose flower?"); assert.deepEqual((await kept()).scenes.map(s=>s.state),was,"something has to be made again"); await (look.hasTouch?press("[data-act=threadout]"):page.locator("[data-act=threadout]").first().click({delay:200})); await until("the thread is gone",async()=>!(await kept()).threads.length); await press("[data-k=course]");
  });
  await does("deletes a scene by key only from the timeline, not from a button of the settings",async()=>{
    await open("film/"+fid); const count=()=>page.evaluate(()=>F.scenes.length); await press("[data-k=stepedit]"); await press(".shot"); await page.locator("#side.ofscene, #side [data-k=drop]").first().waitFor();
    const chip=page.locator("#side button:enabled:visible").first(), /* WebKit on Windows goes back a page on Backspace */ shot=page.locator(".shot[aria-current=true]");
    for(const k of ["Delete",...(["webkit","phone"].includes(name)?[]:["Backspace"])]){await chip.focus(); assert.equal(await page.evaluate(()=>document.activeElement.closest("#side")?"side":document.activeElement.outerHTML.slice(0,90)),"side"); await page.keyboard.press(k); assert.equal(await count(),3,k+" on a button of the settings took the scene");}
    await shot.focus(); await page.keyboard.press("Delete"); assert.equal(await count(),2,"Delete on the timeline"); await page.keyboard.press("Control+z"); await until("saved",async()=>(await get("film/"+fid)).scenes.length===3);
  });
  await does("paints only the clip whose words are typed",async()=>{
    await open("film/"+fid); await press("[data-k=stepedit]"); await press(".shot"); await page.locator("#side [data-f=visual]:visible").waitFor();
    const r=await page.evaluate(()=>{const cols=()=>[...document.querySelectorAll("#clips .col")], was=cols(), e=document.querySelector("#side [data-f=visual]"), old=e.value, type=v=>{e.value=v; e.dispatchEvent(new Event("input",{bubbles:true}));};
      type("A lighthouse"); const now=cols(), html=$("#clips").innerHTML; redraw(); paintStrip(); const anew=$("#clips").innerHTML; type(old); return {kept:now.map((c,i)=>c===was[i]),said:now[0].textContent.includes("A lighthouse"),same:html===anew};});
    assert.deepEqual(r,{kept:[false,true,true],said:true,same:true});
  });
  await does("looks at every picture before it is animated",async()=>{
    await open("film/"+fid); const sheet=()=>get(`film/${fid}/sheet`), cards=page.locator("#sheetgrid>div"), idle=()=>until("the job",async()=>(await get("film/"+fid)).status!=="running",60);
    await press("[data-act=sheetmake]"); await until("the pictures",async()=>!Object.values((await sheet()).make).some(Boolean),60); await idle(); await page.locator(".askfine [data-v=fine]").first().waitFor(); await press("[data-k=aslarge]"); assert.equal(await cards.count(),3); await cards.first().locator(".look img").waitFor();  // the page hears of the picture a moment later
    if(look.hasTouch) await cards.first().locator("[data-v=fine]").tap(); else{await cards.first().focus(); await page.keyboard.press("Space");}
    await until("one is fine",async()=>(await sheet()).ready.length===1); await press("[data-act=sheetgo]"); await until("only that one is animated",async()=>{const f=await get("film/"+fid); return f.status!=="running"&&f.scenes.filter(s=>s.takes.length).length===1&&!f.file;},60);
    await press("[data-k=stepboard]"); assert(await page.locator(".board").isVisible(),"the storyboard did not come back");
  });
  await does("goes from step to step, with one yellow button",async()=>{
    await open("film/"+fid); const now=()=>page.locator("#steps [aria-current]").getAttribute("data-v"), yellow=()=>page.locator(".primary:visible").count(); assert.equal(await page.locator("#steps button").count(),4);
    await page.locator("#acts .primary").waitFor();  // it waits for what was said about the scenes
    for(const v of ["story","board","shoot","edit"]){await press(`[data-k=step${v}]`); assert.equal(await now(),v); assert.equal(await yellow(),1,"yellow buttons in "+v);}
    await press("[data-k=stepstory]"); await page.locator("#fields [data-g=synopsis]").waitFor(); await press("#side [data-v=cast]"); assert.equal(await now(),"story"); await press("[data-k=stepshoot]"); assert.equal(await page.locator(".askfine button:visible").count(),0);
    await press("[data-k=stepboard]"); const fine=page.locator(".askfine [data-v=fine]").first(); await fine.waitFor(); const was=await fine.getAttribute("aria-pressed"); await fine.focus(); await page.keyboard.press("Enter");
    await until("the answer is on the card",async()=>await fine.getAttribute("aria-pressed")!==was); assert.equal(await page.evaluate(()=>document.activeElement.dataset.v),"fine","the button lost the keyboard");
  });
  await does("makes the film",async()=>{
    await fetch(U+`film/${fid}/render`,{method:"POST",headers:{"Content-Type":"application/json"},body:'{"what":"film"}'}); await until("the film",async()=>(await get("film/"+fid)).file,90);
  });
  await does("shows the words on a scene while they are typed",async()=>{
    await open("film/"+fid); await page.evaluate(()=>{board=false; sheetMore=true; pick(F.scenes[1].id);}); await page.locator("#screen>video").waitFor(); await press("#side [data-act=side][data-v=text]"); assert(await page.locator("#screen>video").isVisible(),"without words the take stays");
    const box=page.locator("#fields [data-f=text]"), seen=page.locator("#screen .put"), inside=()=>seen.evaluate(p=>{const a=p.getBoundingClientRect(), b=p.parentNode.getBoundingClientRect(); return a.height>4&&a.top>=b.top&&a.bottom<=b.bottom+1&&!!document.elementFromPoint(a.left+a.width/2,a.top+a.height/2)?.closest(".rough");});  // on a phone, not under the sheet
    await box.fill("Istanbul, 1987"); await until("the words are on the picture",async()=>await seen.innerText()==="Istanbul, 1987"&&await inside()); assert(await page.locator("#screen .rough>.on").isVisible(),"no picture under the words"); assert.equal(await page.evaluate(()=>clipAt(T)),1);
    await press("[data-act=textat][data-v=roll]"); await until("words that roll up are seen too",inside); await press("#side [data-act=side][data-v=picture]"); await page.locator("#screen>video").waitFor();
    await press("#side [data-act=side][data-v=text]"); await press("[data-act=textat][data-v=bottom]"); await box.fill(""); await page.locator("#screen>video").waitFor(); await until("saved",()=>page.evaluate(()=>!pending&&!saving));
  });
  await does("corrects one moment of a finished clip by hand",async()=>{
    await open("film/"+fid); await page.evaluate(()=>{pick(F.scenes[0].id); sheetMore=true; paintInfo();}); await press("[data-act=mend]"); const hand=page.locator("#mendgrips [data-id=rwri]"); await hand.waitFor(); assert(await page.locator("#mendgo").isDisabled());
    const had=(await get("film/"+fid)).scenes[0].takes.length, was=await hand.boundingBox(); await hand.focus(); await page.keyboard.press("ArrowUp"); await until("the hand went up",async()=>!await page.locator("#mendgo").isDisabled()&&(await hand.boundingBox()).y<was.y);
    await press("#mendgo"); await until("the corrected take",async()=>{const f=await get("film/"+fid), all=f.scenes[0].takes; return f.status!=="running"&&all.length===had+1&&all.at(-1).mended;},60);
  });
  await does("reports on the first page what was made",async()=>{
    await open(""); await page.locator("#night").getByText("scenes animated").first().waitFor(); await press("[data-act=nightread]"); await page.locator("#night section").waitFor({state:"detached"});
  });
  await does("renders a film from the list for the night",async()=>{
    const more=await (await fetch(U+"film",{method:"POST",headers:{"Content-Type":"application/json"},body:'{"synopsis":"a second robot"}'})).json();
    await open(""); await page.locator(`.tile [data-act=tilemenu][data-id="${more.fid}"]`).click(); await press("#deeds [data-act=tonightone]"); await press("[data-act=tonightgo]");
    await until("the film for the night",async()=>(await get("film/"+more.fid)).status==="done",90); await page.locator("#tonight section").waitFor({state:"detached"}); await page.locator(`#night a[href="#/film/${more.fid}"]`).first().waitFor();
    await fetch(U+"item/"+more.fid,{method:"DELETE"}); await press("[data-act=nightread]");
  });
  await does("plays it before it is put together",async()=>{ // the clips, voices and music one after another
    await open("film/"+fid); for(let i=0;i<4;i++){
      await page.evaluate(()=>{ahead=true; seek(0);}); await press("[data-k=broll]"); await until("playing",()=>page.evaluate(()=>rolling&&T>.4),8); await press("[data-k=broll]"); await until("paused",()=>page.evaluate(()=>!rolling),3);}
  });
  if(look.hasTouch) await does("opens a scene in a sheet, and the tools by name",async()=>{
    await open("film/"+fid); await press(".shot"); const sheet=page.locator("#side.ofscene"), more=sheet.locator("[data-act=rewrite]"); await sheet.locator(".shead img").waitFor();
    const [top,shot]=await page.evaluate(()=>[document.querySelector("#side").getBoundingClientRect().top,document.querySelector(".shot").getBoundingClientRect().bottom]); assert(shot<=top,"the sheet covers the scene on the timeline");
    assert(!await more.isVisible()); await press("[data-act=scenemore]"); await more.waitFor();
    const [last,edge]=await page.evaluate(()=>{const m=document.querySelector("main"); m.scrollTop=m.scrollHeight; return [Math.max(...[...document.querySelectorAll(".film>:not(#side)")].filter(e=>e.checkVisibility()).map(e=>e.getBoundingClientRect().bottom)),document.querySelector("#side").getBoundingClientRect().top];}); assert(last<=edge+1,`the sheet covers the last ${Math.round(last-edge)} pixels of the page`);
    await press("[data-k=sheetshut]"); await sheet.waitFor({state:"detached"});
    for(const t of ["Undo","Split","Delete"]){const b=await page.locator("#tools button").filter({hasText:t}).boundingBox(); assert(b.width>=44&&b.height>=44,t+" is too small for a finger");}
    await press("[data-act=moretools]"); await page.locator("#deeds").getByText("Freeze the picture").waitFor(); await page.keyboard.press("Escape");
  });
  await does("makes one line again and takes the first one back, and hears one channel alone",async()=>{
    await open("film/"+fid); const line=async()=>(await get("film/"+fid)).scenes[0].line, was=(await line()).wav, takes=async()=>JSON.stringify((await get("film/"+fid)).scenes.map(s=>s.takes)), drawn=await takes();
    if(look.hasTouch) await page.locator("#which select").selectOption("narr"); await press("#rows [data-ch=narr]"); await press("[data-act=blockagain]"); await until("another version",async()=>(await line()).wav!==was); await until("it is shown",()=>page.evaluate(()=>!busy()&&document.querySelectorAll("#fields .tries li").length===2));
    await press("[data-act=blockuse]"); await until("the first version",async()=>(await line()).wav===was); assert.equal(await takes(),drawn,"a picture was made again");
    await press("[data-act=chsolo]"); assert(await page.evaluate(()=>rough()&&silent("music")&&!silent("narr")),"the music is still heard"); await press("[data-act=challs]"); assert(!await page.evaluate(()=>quieted()));
  });
  await does("makes a version, changes the film and makes the version again",async()=>{
    const has=(status,made,had)=>until(`${status}, ${made} made, ${had} from before`,()=>page.evaluate(([s,m,h])=>!busy()&&!pending&&!saving&&F.status===s&&F.exports.length===m&&F.had.length===h,[status,made,had]),60);
    await open("film/"+fid); await has("done",0,0); await press("[data-act=exports]"); await page.evaluate(()=>{EX.to=["square"]; paintExport();}); await press("#dialog [data-act=export][data-v=platform]"); await has("done",1,0);
    await page.evaluate(()=>change(()=>{F.settings.vol_music=F.settings.vol_music===40?41:40;})); await has("changed",1,0); await page.evaluate(async()=>{F=await api(`/film/${F.fid}/render`,{what:"film"}); goal="film"; paint(); poll();}); await has("done",0,1);
    await press("[data-act=exports]"); await press("#dialog [data-act=exporthad]"); await has("done",1,0);
  });
  await does("shows the film in another shape, moves the picture there and puts it back",async()=>{
    const now=()=>page.evaluate(()=>!pending&&!saving&&JSON.stringify([F.scenes.map(s=>s.crops["1x1"]).filter(Boolean).length,F.moved,F.built]));
    await open("film/"+fid); await until("the film",()=>page.evaluate(()=>!!F&&!busy()&&F.exports.length===1)); await press("[data-act=exports]"); await page.evaluate(()=>{EX.to=["square"]; paintExport();}); await press("#dialog [data-act=shapesee]"); await until("the picture",()=>page.evaluate(()=>!!SEE?.r&&SEE.shape==="1x1"));
    await page.locator("#dialog .part").focus(); await page.keyboard.press("Shift+ArrowRight"); await page.keyboard.press("Shift+ArrowDown"); await until("it is kept, and the film is still finished",async()=>await now()==='[1,["square"],true]');
    await press("[data-act=seeback]"); await page.locator("#dialog [data-act=exporthad]").waitFor(); await press("#dialog [data-act=shapesee]"); await press("[data-act=seeauto]"); await until("it lies as before",async()=>await now()==='[0,[],true]'); await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"});
  });
  await does("makes a GIF and a sound file of it, and says what it cannot be",async()=>{
    const made=(...kinds)=>until("made: "+kinds,()=>page.evaluate(k=>!busy()&&k.every(x=>F.exports.some(e=>e.to===x)),kinds),60);
    await open("film/"+fid); await until("the film",()=>page.evaluate(()=>!!F&&!busy()&&F.built)); await press("[data-act=exports]"); await press("[data-fold=file] summary"); await press("[data-act=afkind][data-v=gif]");
    await page.locator("[data-gif=len]").fill("1"); await page.locator("[data-gif=at]").fill("0.5"); await press("[data-act=afmake]"); await made("gif"); assert.deepEqual(await page.evaluate(()=>F.exports.find(e=>e.to==="gif").part),[.5,1]);
    await press("[data-act=exports]"); await press("[data-fold=file] summary"); await press("[data-act=afkind][data-v=small]"); await page.locator("#dialog [data-asfile] a[download]").waitFor(); await press("[data-act=afkind][data-v=sound]"); await press("[data-act=afmake]"); await made("gif","mp3");
    await press("[data-act=exports]"); await page.locator("#dialog .made a[download$='.mp3']").waitFor(); await page.locator("#dialog .made a[download$='.gif']").waitFor(); await press("[data-fold=file] summary");
    await press("[data-act=afkind][data-v=small]"); await page.evaluate(()=>{AF.got.small.mb16=null; afPaint();}); assert(await page.locator("[data-act=afmake]").isDisabled(),"a film that is too long can be ordered"); await page.evaluate(()=>{AF.of="";});
    await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"});
  });
  await does("exports it",async()=>{await press("[data-act=exports]"); await page.locator("dialog[open]").waitFor(); const zip=page.locator("dialog [data-v=editor]"); assert(!await zip.isVisible(),"the rest is not folded"); await press("[data-fold=editor] summary"); await zip.waitFor(); await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"});});
  await does("edits files of its own",async()=>{
    await open("make/edit"); const [choose]=await Promise.all([page.waitForEvent("filechooser"),press("main [data-act=startedit]")]), clips=path.join(__dirname,"../frontend/examples/cameras/");
    await choose.setFiles([clips+"aerial.mp4",clips+"crane-up.mp4"]); await page.waitForURL(/film\/\w{12}/); await until("two clips",async()=>await page.locator(".shot").count()===2);
  });
  await does("adds a scene and a black moment between two clips",async()=>{
    await press("[data-act=plus][data-v='1']"); await page.locator("#pluswish").fill("A small boat on a lake"); await press("[data-act=plusscene]"); await until("the scene between them",()=>page.evaluate(()=>F.scenes.length===3&&F.scenes[1].visual==="A small boat on a lake"));
    if(look.hasTouch) await page.evaluate(()=>pick(null));
    await press("[data-act=plus][data-v='0']"); await press("[data-act=plusblack]"); await until("the black moment at the beginning",()=>page.evaluate(()=>F.scenes.length===4&&F.scenes[0].photo&&!pending&&!saving));
  });
  await does("makes a sound longer than its file",async()=>{
    const rate=8000, wav=Buffer.alloc(44+rate*4); wav.write("RIFF",0); wav.writeUInt32LE(36+rate*4,4); wav.write("WAVEfmt ",8); wav.writeUInt32LE(16,16); wav.writeUInt16LE(1,20); wav.writeUInt16LE(1,22); wav.writeUInt32LE(rate,24); wav.writeUInt32LE(rate*2,28); wav.writeUInt16LE(2,32); wav.writeUInt16LE(16,34); wav.write("data",36); wav.writeUInt32LE(rate*4,40);
    for(let n=0;n<rate*2;n++) wav.writeInt16LE(Math.round(8000*Math.sin(n*.2)*(n%2000<900?1:.2)),44+n*2);
    await page.evaluate(b=>layTones([new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],"rain.wav",{type:"audio/wav"})],0),wav.toString("base64")); await until("the sound",()=>page.evaluate(()=>F.sounds.length===1));
    await press("[data-act=tofilmend]"); await press("dialog[open] .way[value='go on']"); await until("it lasts as long as the film",()=>page.evaluate(()=>F.sounds[0].base&&Math.abs(F.sounds[0].at+F.sounds[0].len-planned())<.1));
    await until("undo",async()=>{await press("#tools [data-act=undo]"); return page.evaluate(()=>!F.sounds[0]?.base);});
  });
  await does("puts another file in the place of a clip, and goes back to the one before",async()=>{
    const now=()=>page.evaluate(()=>{const s=scene(); return !busy()&&!pending&&!saving&&{n:F.scenes.length,take:s.take,takes:s.takes.length,text:s.text,at:starts(),sounds:F.sounds.map(x=>x.at)};}), inPlace="#side [data-act=swapfile]";
    await page.evaluate(()=>{pick(F.scenes.find(s=>current(s)?.source).id); change(()=>{scene().text="Hello";});}); await until("the words",now); const was=await now();
    if(!await page.locator(inPlace).isVisible()) await press("[data-act=scenemore]");
    const [choose]=await Promise.all([page.waitForEvent("filechooser"),press(inPlace)]); await choose.setFiles(path.join(__dirname,"../frontend/examples/cameras/dolly-in.mp4"));
    await until("the new file",async()=>(await now()).takes===2); assert.deepEqual(await now(),{...was,take:1,takes:2},"something else changed"); assert.match(await page.locator("#toast").innerText(),/in its place/);
    if(!await page.locator("#side .take").first().isVisible()) await press("[data-act=scenemore]");
    await press("#side .take[data-n='0']"); await until("the one before",async()=>(await now()).take===0); assert.deepEqual(await now(),{...was,takes:2});
    const mark=await page.evaluate(()=>{const el=document.querySelector(`.shot[data-id="${sel}"]`), t=new DataTransfer(); t.items.add(new File(["x"],"x.mp4",{type:"video/mp4"})); const over=altKey=>{el.dispatchEvent(new DragEvent("dragover",{bubbles:true,cancelable:true,dataTransfer:t,altKey})); const on=el.classList.contains("drop"); undrop(); return on;}; return [over(true),over(false)];}); assert.deepEqual(mark,[true,false],"only with Alt a file takes the place");
  });
  await does("turns a clip, mirrors it and chooses the part that is seen",async()=>{
    const lies=()=>page.evaluate(()=>{const s=scene(), t=current(s); return !busy()&&!pending&&!saving&&{takes:s.takes.length,fit:t.fit,turn:t.turn||0,mirror:!!t.mirror,aim:t.aim||null};}), aim=()=>page.evaluate(()=>framed.aim), button="#side [data-act=frame]", go="dialog[open] #framego";
    await page.evaluate(()=>pick(F.scenes.find(s=>current(s)?.source).id)); await until("nothing runs",lies); const was=await lies(); if(!await page.locator(button).isVisible()) await press("[data-act=scenemore]");
    const open=async()=>{await press(button); await until("all of the picture",()=>page.evaluate(()=>framed?.r>0&&!document.querySelector(".lay").hidden));}; await open(); assert(await page.locator(go).isDisabled(),"nothing is changed yet");
    const at=await page.evaluate(()=>{const r=document.querySelector("#dialog").getBoundingClientRect(); return Math.abs(r.left+r.right-innerWidth);}); assert(at<3,"the window does not stand in the middle: "+at);
    await press("dialog[open] [data-act=frameturn]"); await press("dialog[open] [data-act=framefit][data-v=fill]"); const lay=await page.locator(".lay").boundingBox(); await page.mouse.click(lay.x+lay.width/2,lay.y+4); assert.deepEqual(await aim(),[.5,0],"a click beside the part brings it there");
    await page.keyboard.press("Shift+ArrowDown"); const [,down]=await aim(); assert(down>.1&&down<.3,"the arrow keys do not move it: "+down); await press("dialog[open] [data-act=framemirror]"); assert(await page.locator("#frameback").isVisible(),"writing reads backwards");
    await press(go); await until("the clip lies as chosen",async()=>(await lies()).takes===was.takes+1); assert.deepEqual(await lies(),{takes:was.takes+1,fit:"fill",turn:1,mirror:true,aim:[.5,down]});
    if(!await page.locator(button).isVisible()) await press("[data-act=scenemore]"); await open(); assert.deepEqual(await aim(),[.5,down],"the window forgot it"); await page.keyboard.press("Escape"); await until("the window is gone",()=>page.evaluate(()=>!framed)); assert.equal((await lies()).takes,was.takes+1);
  });
  await does("says when the lyrics will not be sung",async()=>{ // a song to start from keeps its own words, unless it becomes a new one
    await open("make/music"); const q=s=>page.locator("#quick "+s), note=q(".oldwords"), want=q("[name=change]"); assert(!await want.isVisible(),"asked without a song");
    // the form is painted again when the models arrive, and a file put in at that moment is lost with the old field
    await until("the song is taken",async()=>{await q("[name=file]").setInputFiles({name:"song.wav",mimeType:"audio/wav",buffer:Buffer.alloc(900)}); return want.isVisible();}); await q("[name=lyrics]").fill("one two"); assert(!await note.isVisible(),"a new song sings them");
    await want.selectOption("0.5"); await note.waitFor(); await q("[name=lyrics]").fill(""); assert(!await note.isVisible(),"no lyrics, no note"); await want.selectOption({index:0});
  });
  for(const [room,made] of [["picture","img"],["video","video"],["music","audio"],["voice","audio"]]) await does(`makes one: ${room}`,async()=>{
    const words=`Something for ${name}`; await open("make/"+room); await page.locator("#quick textarea:visible").first().fill(words); await page.evaluate(()=>document.querySelector("#quick").requestSubmit());
    await until("the result",()=>page.evaluate(([w,t])=>{const m=document.querySelector(".made"); return m?.innerText.includes(w)&&!!(m.querySelector(t)||document.querySelector(t));},[words,made]),40);
  });
  await does("makes four voices, changes one and keeps it",async()=>{
    await open("voice/new"); assert.match(await page.evaluate(()=>{const b=()=>document.querySelector("[data-act=fourvoices]"); b().click(); return b().textContent;}),/4 to go/); await until("four voices",()=>page.evaluate(()=>!V.busy&&V.tries.length===4),40); if(!look.hasTouch){await page.focus("[data-act=fourvoices]"); await page.keyboard.press("Enter"); await until("four more",()=>page.evaluate(()=>!V.busy&&V.tries.length===8),40); assert.equal(await page.evaluate(()=>document.activeElement.dataset.act),"fourvoices","the keyboard lost its place");} await press("[data-act=pickvoicetry]"); await press("[data-act=trait][data-v='husky timbre']");
    await press("[data-act=changevoice]"); await until("before and after",()=>page.evaluate(()=>!V.busy&&!!V.tries.at(-1).was)); await page.locator("#keepvoice [data-v=name]").fill("Voice of "+name); await press("#keepvoice .primary"); await until("it is kept",()=>page.evaluate(n=>!V.busy&&kept.some(e=>e.name===n&&e.asks.timbre==="husky timbre"),"Voice of "+name));
    if(look.hasTouch){const seen=s=>page.evaluate(s=>{const r=document.querySelector(s).getBoundingClientRect(); return !!document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)?.closest(s);},s);  // change one thing and hear before and after, without looking for them
      await open("voice/new"); await press("[data-act=fourvoices]"); await until("the first voice is on the screen",()=>page.evaluate(()=>!!V.tries.length)); assert(await seen(".voicecards .hear"),"the voices are out of sight"); await until("four",()=>page.evaluate(()=>!V.busy),40); await press("[data-act=pickvoicetry]");
      await page.locator("#vpace").scrollIntoViewIfNeeded(); await press("[data-act=trait][data-v='husky timbre']"); assert(await seen("[data-act=changevoice]"),"Change is out of reach"); await press("[data-act=changevoice]"); await until("changed",()=>page.evaluate(()=>!V.busy&&!!V.tries.at(-1).was),40); assert(await seen(".voicecards li:last-child .hear"),"before and after are out of sight");}
    else{const size=page.viewportSize(); await page.setViewportSize({width:800,height:860}); await open("voice/new"); await press("[data-act=fourvoices]"); await until("four in a narrow window",()=>page.evaluate(()=>!V.busy&&V.tries.length===4),40); const y=await page.evaluate(()=>document.querySelector(".voicecards").getBoundingClientRect().top); await page.setViewportSize(size); assert(y>=0&&y<430,"the first voice of four is out of sight: "+y);}
  });
  await does("goes back from the voice studio to where it was opened",async()=>{
    await open("work"); const id=await page.evaluate(async()=>{const v=await api("/film",{blank:true,mode:"film"}); await api("/film/"+v.fid,{scenes:[{visual:"A quay",narration:"The boats are late today."}],cast:[{kind:"person",name:"Mina",look:"a sailor"}]}); return v.fid;});
    const goes=async(way,there)=>{await press("#side [data-act=voice]"); await page.locator("#voicehead").waitFor(); await way(); await until("the button that was pressed",()=>page.evaluate(()=>document.activeElement.matches("#side [data-act=voice]"))); assert(await page.evaluate(there),"another place: "+there);};
    const link=()=>press(".back"), key=()=>page.goBack();
    await open("film/"+id); await page.evaluate(()=>acts.panel({dataset:{v:"cast"}})); await press("[data-act=member]"); await goes(link,()=>panel==="cast"&&member===F.cast[0].id&&!sel); await goes(key,()=>panel==="cast"&&member===F.cast[0].id&&!sel);
    await page.evaluate(()=>acts.panel({dataset:{v:"voice"}})); await goes(link,()=>panel==="voice"&&!sel);
    await page.evaluate(()=>acts.words({dataset:{id:F.scenes[0].id}})); await goes(link,()=>sel===F.scenes[0].id&&side==="sound");
    await open("work"); await open("film/"+id); assert(await page.evaluate(()=>!sel&&!member&&panel!=="cast"&&panel!=="voice"),"a film opened from elsewhere starts as ever");
  });
  await does("keeps a button under the finger when a notice comes",async()=>{
    await open("make/film"); await page.waitForFunction(()=>H); const button=page.locator("main [data-act=presets]"); if(look.hasTouch) return;  // a tap is too short for it
    await page.evaluate(()=>{H.free=1e10; banner();}); await button.hover(); const at=await button.boundingBox(); await page.mouse.down();  // hover waits until the page has come to rest
    await page.evaluate(()=>{H.free=1; banner();}); assert.deepEqual(await button.boundingBox(),at,"the button moved away"); await page.mouse.up(); await page.locator("dialog[open]").waitFor(); await until("the notice comes",()=>page.evaluate(()=>/almost full/.test(document.querySelector("#banner").textContent)&&!document.querySelector("#banner").hidden));
    await page.keyboard.press("Escape"); await page.evaluate(()=>health());
  });
  await does("opens a page once, also when Slate Studio is slow to answer",async()=>{
    await open("work"); const id=await page.evaluate(async()=>(await api("/film",{blank:true,mode:"film"})).fid), health=()=>page.waitForResponse(r=>new URL(r.url()).pathname==="/health"); let times=0, known;
    const slow=async r=>{await known; await pause(500); await r.continue();};  // the choices come after the state of the engines, which asks for them too
    const count=r=>{if(r.method()==="GET"&&new URL(r.url()).pathname==="/film/"+id) times++;}; await page.route("**/options",slow); page.on("request",count);
    try{await page.goto("about:blank"); known=health(); await open("film/"+id); await pause(1500);}finally{page.off("request",count); await page.unroute("**/options",slow);} assert.equal(times,1,"the film was opened "+times+" times");
  });
  await does("paints over a part of a picture and has only that drawn anew",async()=>{
    await open("make/picture"); await press("[data-act=paintmade]"); await page.locator("#painting canvas[data-ready]").waitFor(); const box=await page.locator("#painting canvas").boundingBox(), x=box.x+box.width*.4, y=box.y+box.height*.5, was=page.url();
    if(look.hasTouch) await page.touchscreen.tap(x,y); else{await page.mouse.move(x,y); await page.mouse.down(); await page.mouse.move(x+40,y+10,{steps:4}); await page.mouse.up();}
    await page.locator("#painting [name=words]").fill("a red ball"); await press("#painting .primary:not([data-p])"); await press("[data-p=use]"); await until("a new picture",()=>page.url()!==was); await page.locator("#result img").waitFor();
  });
  await does("asks before typed names, or what was painted, are lost",async()=>{
    const open_=id=>page.evaluate(id=>document.querySelector(id).open,id), escape=async()=>{for(let n=0;n<4;n++) await page.keyboard.press("Escape");};
    await open("make/voice"); await press("#quick [data-act=names]"); await page.locator("#namesform [name=say]").first().fill("Sleyt"); await escape(); assert(await open_("#dialog"),"the names are gone"); assert.equal(await page.locator("#namesform [name=say]").first().inputValue(),"Sleyt"); await press("[data-act=namesdrop]"); assert(!await open_("#dialog"));
    await open("make/picture"); await press("[data-act=paintmade]"); await page.locator("#painting canvas[data-ready]").waitFor(); await page.locator("#painting [name=words]").fill("a red ball"); await escape(); assert(await open_("#painting"),"the painting is gone");
    await press("[data-p=stay]"); assert.equal(await page.locator("#painting [name=words]").inputValue(),"a red ball"); await press("[data-p=close]"); await press("[data-p=leave]"); assert(!await open_("#painting"));
  });
  await does("keeps an order for a poster whose room was left meanwhile",async()=>{
    const fd={head:"Opening day",style:"words"}, id=await page.evaluate(async f=>{const fd=new FormData(); for(const k in f) fd.set(k,f[k]); return (await api("/poster",fd)).job_id;},fd); await until("the poster",async()=>(await get("status/"+id)).status==="done");
    await open("make/poster/"+id); await page.locator("#edit .bill").waitFor(); await page.route(/poster\/\w+\/picture$/,async r=>{await pause(600); await r.continue();});
    await page.locator("#edit details",{has:page.locator(".billwords")}).locator("summary").click(); await page.locator(".billwords").fill("a cup"); const sent=page.waitForResponse(/picture$/); await press("[data-act=billdraw]"); await page.evaluate(()=>{location.hash="#/make/video";}); await sent;
    await until("the order",()=>page.evaluate(id=>going.some(g=>g.id===id&&g.title==="Opening day")||latest?.id===id,id)); await page.unroute(/poster\/\w+\/picture$/);
  });
  await does("shows the orders of two tabs in both, and tells of one once, in the tab that ordered it",async()=>{
    const tabs=page.context(), other=await tabs.newPage(), ends={}, titles=p=>p.locator("#orders b,#orders .what").allInnerTexts(), listed=(p,...want)=>until("the list "+want,async()=>(await titles(p)).sort().join()===want.sort().join());
    other.on("pageerror",e=>found(e.message)); await tabs.route("**/status/*",r=>r.fulfill({json:ends[r.request().url().split("/").pop()]||{status:"running",step:"Drawing"}}));
    const listen=p=>p.evaluate(()=>{window.toldHere=[]; const was=arrived; arrived=g=>{toldHere.push(g.title); was(g);};}), heard=p=>p.evaluate(()=>toldHere.join()), again=async p=>{await p.reload(); await p.locator("#quick [name=topic]").waitFor(); await listen(p);};
    const order=async(p,words)=>{await p.locator("#quick [name=topic]").fill(words); await p.locator("#quick .send .primary").click(); return until("the order "+words,()=>p.evaluate(t=>going.find(g=>g.title===t)?.id,words));};
    try{
      await open("make/picture"); await page.evaluate(()=>{ordersKept().forEach(endOrder); watch();}); await other.goto(U+"#/make/picture"); await again(other); const a=await order(page,"One"), b=await order(other,"Two"), c=await order(page,"Three"); await again(page); await listed(page,"One","Two","Three"); await listed(other,"One","Two","Three"); await again(other); await listed(other,"One","Two","Three");
      ends[a]={status:"done"}; await until("the tab that ordered it tells",async()=>await heard(page)==="One"); await listed(page,"Two","Three"); await listed(other,"Two","Three");
      delete ends[a]; await page.evaluate(id=>ordered({id,kind:"image",title:"One again"}),a); await listed(other,"One again","Two","Three"); ends[a]={status:"done"}; await until("the same id tells again",async()=>await heard(page)==="One,One again");  // a poster's job has the id of the poster
      ends[c]={status:"error",error:"No"}; await other.locator("#orders .fail").waitFor(); await page.locator("#orders .fail button").click(); await listed(other,"Two"); await again(page); await pause(2000); await listed(page,"Two"); await listed(other,"Two"); assert.equal(await heard(other),"","told in the wrong tab");
      await other.close(); ends[b]={status:"done"}; await until("another tab tells for one that is closed",async()=>await heard(page)==="Two"); await listed(page);
    }finally{await tabs.unroute("**/status/*"); await other.close();}
  });
  await does("says it when the results of a room cannot be read",async()=>{
    await page.route("**/gallery",r=>r.fulfill({status:500,body:"{}"})); await open("make/picture"); await page.locator("#result .failed").waitFor(); await page.unroute("**/gallery"); await until("the results",()=>page.locator("#result .made").isVisible());
  });
  await does("searches",async()=>{await open(""); if(look.hasTouch) await press("[aria-label^=Search],.lookup"); else await page.keyboard.press("Control+k"); await page.locator("dialog[open] input").waitFor(); await page.keyboard.type("robot"); await page.locator("dialog[open]").getByText("Robot").first().waitFor();});
  await does("leads to every room from every page",async()=>{
    await open("library"); const video=page.locator("#rooms a[href='#/make/video']");
    if(look.hasTouch){for(const [v,to,n] of [["make","make/video",12],["more","setup",3]]){await press(`[data-v=${v}].onbar`); assert.equal(await page.locator("#deeds a:visible").count(),n); await press(`#deeds [href="#/${to}"]`); await page.waitForURL(U+"#/"+to); await page.locator(`[data-v=${v}].onbar[aria-current]`).waitFor();} return;}
    assert.equal(await video.count(),0,"the tools are not folded"); await page.locator("[data-act=foldtools]").focus(); await page.keyboard.press("Enter"); assert.equal(await page.evaluate(()=>document.activeElement.dataset.act),"foldtools","the button lost the keyboard"); await page.reload(); await video.click(); await page.waitForURL(/make.video/);
    await press("[data-act=foldtools]"); assert.equal(await video.count(),1,"the open tool is not in the menu"); assert.equal(await page.locator("#rooms a[href='#/make/music']").count(),0);
  });
  await does("has one yellow button on a page, and misses the writer only where it writes",async()=>{
    for(const to of ["","work","library","brands","models","make/film","make/picture","make/music","make/logo","make/poster","make/dub","make/flow"]){
      await open(to); await page.waitForFunction(()=>H); const [yellow,said]=await page.evaluate(()=>{H.writer={state:"stopped"}; banner(); paintPenless(); return [[...document.querySelectorAll("main .primary")].filter(b=>b.checkVisibility()).length,[...document.querySelectorAll("#banner,#penless")].filter(b=>b.checkVisibility()&&/writer/.test(b.innerText)).length];});
      assert(yellow<2,`${yellow} yellow buttons on #/${to}`); assert.equal(said,["make/film","make/poster","make/dub"].includes(to)?1:0,"the writer on #/"+to);
    }
  });
  await does("finds the latest work first",async()=>{
    await open(""); await page.evaluate(async()=>api("/night/read",{upto:(await api("/night")).upto}));  // the report on the films made by the steps before stands above it until it is read
    await open(""); await page.locator("#latest .tile").first().waitFor(); const [last,doors]=await page.evaluate(()=>["#latest .tile","#doors"].map(s=>document.querySelector(s).getBoundingClientRect()));
    assert(last.top<doors.top&&last.bottom<page.viewportSize().height,"the latest work is not on the first screen");
  });
  await does("reads the name of what is being made",async()=>{
    const name="Lighthouse night, open on Saturday"; await open("make/poster"); await page.evaluate(t=>{going=[{id:"x",kind:"poster",title:t,step:"Waiting for the current job to finish"}]; paintOrders();},name);
    const cut=await page.locator("#orders .what").evaluate(e=>e.scrollWidth-e.clientWidth); await page.evaluate(()=>{going=[]; paintOrders();}); assert(cut<=0,`the name is cut by ${cut} pixels`);
  });
  for(const to of ["",...ROOMS,"work","library","voice/new","brands","models","setup","film/"+fid]) await does("opens "+(to||"home"),async()=>{
    await open(to); await pause(700); const out=await page.evaluate(wide); assert(!out.length,"wider than the screen: "+out);
    if(!look.hasTouch) assert(await page.evaluate(()=>new Set([...document.querySelectorAll("#rooms a")].map(a=>a.getBoundingClientRect().left)).size<2),"the menu's entries do not stand under each other");
  });
  if(!look.hasTouch) for(const [width,height] of [[960,480],[1024,768]]) await does(`shows the film in a window of ${width}×${height}`,async()=>{
    await page.setViewportSize({width,height}); await page.locator("#view").waitFor(); await pause(300); const out=await page.evaluate(wide); assert(!out.length,"wider than the screen: "+out);
    assert(await page.evaluate(()=>document.querySelector("#view").offsetHeight>=240),"nothing is left of the picture");
  });
  // what misled a new user, page by page
  const says=(of,re)=>until(`${of} says ${re}`,async()=>re.test(await page.locator(of).innerText().catch(()=>""))), fails=(to,answer={status:500,body:"{}"})=>page.route(U+to,r=>r.request().resourceType()==="fetch"?r.fulfill(answer):r.continue());
  const held=()=>page.evaluate(()=>document.activeElement!==document.body), isOpen=()=>page.locator("#dialog").evaluate(d=>d.open);
  await does("asks before an entry of the library that is not saved goes: Escape, Back",async()=>{
    await open("work"); await page.evaluate(()=>{location.hash="#/library";}); await press(".mhead [data-act=entry]"); await page.locator("[data-l=look]").fill("words");
    for(let n=0;n<4;n++){await page.keyboard.press("Escape"); await pause(150); assert(await isOpen(),`gone at Escape ${n+1}`);}
    await page.evaluate(()=>history.back()); await pause(600); assert(await isOpen()&&page.url().endsWith("#/library"),"gone at Back");
    await press("#dialog [data-act=leavenow]"); await until("it closes",async()=>!await isOpen());
  });
  await does("closes a dialog by a click beside it, but never with unsaved work in it",async()=>{
    const out=()=>page.mouse.click(3,3), still=async why=>{await pause(300); assert(await isOpen(),why);}, gone=()=>until("it closes",async()=>!await isOpen());
    await open("work"); await press("[data-act=trash]"); await page.locator("#dialog h2").first().waitFor();
    const r=await page.locator("#dialog").evaluate(d=>{const r=d.getBoundingClientRect(); return {x:r.left,y:r.top,w:r.width,h:r.height};}); assert(r.x>5||r.y>5,"there is nothing beside it");
    await page.mouse.click(r.x+r.w/2,r.y+4); await still("a click on its own edge closed it");
    await page.mouse.move(r.x+r.w/2,r.y+4); await page.mouse.down(); await page.mouse.move(3,3); await page.mouse.up(); await still("a pull from inside to outside closed it"); await out(); await gone();
    await open("brands"); await press("[data-act=brandnew]"); await out(); await gone();
    await press("[data-act=brandnew]"); await page.locator("#dialog input").fill("Kahve"); await out(); await says("#toast",/changed something/); await still("what was typed is lost"); await press("#dialog .end button >> nth=0"); await gone();
    await press("[data-act=brandnew]"); await out(); await gone();  // it was asked anew
    await open("library"); await press(".mhead [data-act=entry]"); await page.locator("[data-l=look]").fill("words"); await out(); await still("the entry is lost"); await press("#dialog [data-act=leavenow]"); await gone();
  });
  await does("opens somebody with many pictures at the top, where the pictures are",async()=>{
    await open("library"); const id=await page.evaluate(async()=>{
      const c=Object.assign(document.createElement("canvas"),{width:300,height:400}); c.getContext("2d").fillRect(0,0,300,400); const pic=await new Promise(r=>c.toBlob(r,"image/png")), f=new FormData();
      for(const [k,v] of Object.entries({kind:"person",name:"Walk Top",look:"a tall woman"})) f.append(k,v); f.append("photo",pic,"a.png"); const {id}=await api("/library",f); await loadKept(); paintKept(); return id;
    });
    await press(`#kept [data-act=entry][data-id="${id}"]`); const at=await page.evaluate(()=>[$("#dialog").scrollTop,document.activeElement.tagName,!!$("#dialog .lookgrid")]);
    await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"}); await fetch(U+"library/"+id,{method:"DELETE"}); assert.deepEqual(at,[0,"H2",true]);
  });
  await does("keeps somebody from several sides: a photo at its side, and a picture from elsewhere",async()=>{
    await open("library"); const id=await page.evaluate(async()=>{
      const c=Object.assign(document.createElement("canvas"),{width:300,height:400}); c.getContext("2d").fillRect(0,0,300,400); window.sidePic=await new Promise(r=>c.toBlob(r,"image/png")); const f=new FormData();
      for(const [k,v] of Object.entries({kind:"person",name:"Walk Side",look:"a tall woman"})) f.append(k,v); f.append("photo",sidePic,"a.png"); const {id}=await api("/library",f); await loadKept(); paintKept(); return id;
    });
    const side=(r,look="")=>page.locator(`#dialog [data-k="side${look}:${r}"] img`), fits=()=>page.evaluate(()=>$("#dialog").scrollWidth<=$("#dialog").clientWidth);
    await press(`#kept [data-act=entry][data-id="${id}"]`); assert.equal(await page.locator("#dialog [data-act=sideopen]").count(),8); await press(`#dialog [data-k="side:back"]`);
    await page.locator("#dialog [name=sidefile]").setInputFiles({name:"b.png",mimeType:"image/png",buffer:Buffer.from(await page.evaluate(async()=>[...new Uint8Array(await sidePic.arrayBuffer())]))}); await side("back").waitFor(); assert(await fits(),"wider than the window");
    await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"});
    const give=async()=>{await page.evaluate(()=>giveTo(new File([sidePic],"c.png",{type:"image/png"}))); await page.locator("#give [data-give=who]").selectOption(id);};
    await give(); await page.locator("#give [data-give=role]").selectOption("back"); await says("#give",/takes its place/); await page.locator("#give [data-give=role]").selectOption("left"); assert(await fits(),"wider than the window"); await press("#give .primary"); await side("left").waitFor();
    await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"}); await give(); await page.locator("#give [name=given]").fill("Walk coat"); await press("#give .primary"); await says("#dialog",/Walk coat/);
    await press("#dialog .lookdiff summary"); await page.locator("#dialog [data-differs=clothes]").fill("yellow coat"); await page.keyboard.press("Tab"); await says("#dialog .lookdiff summary",/yellow coat/); assert(await fits(),"wider than the window"); await until("kept",async()=>(await get("library")).items.find(e=>e.id===id).looks[0].changes.clothes==="yellow coat");
    const e=(await get("library")).items.find(e=>e.id===id); await page.keyboard.press("Escape"); await page.locator("dialog[open]").waitFor({state:"hidden"}); await fetch(U+"library/"+id,{method:"DELETE"});
    assert.deepEqual([e.pictures.map(p=>p.role).sort(),e.looks.map(l=>l.name)],[["back","left"],["Walk coat"]]);
  });
  await does("takes many files into the library at once, and what fails stays with the reason",async()=>{
    await open("library"); await page.evaluate(async()=>{
      const c=document.createElement("canvas"); c.width=c.height=64; c.getContext("2d").fillRect(0,0,64,64); const png=await new Promise(r=>c.toBlob(r,"image/png")), t=new DataTransfer();
      for(const [name,data] of [["walk_one.png",png],["walk two.png",png],["broken.png","no"]]) t.items.add(new File([data],name,{type:"image/png"})); document.querySelector("#kept").dispatchEvent(new DragEvent("drop",{dataTransfer:t,bubbles:true,cancelable:true}));});
    assert.deepEqual(await page.locator("#intake [data-of=name]").evaluateAll(l=>l.map(i=>i.value)),["Walk one","Walk two","Broken"]); await press("[data-act=intakeall][data-v=place]"); await press("#intake .primary");
    await says("#intake .bad",/no picture/); await says("#kept",/Walk one[^]*Walk two|Walk two[^]*Walk one/); assert.equal(await page.locator("#intake li").count(),1); await press("#dialog .shead button");
    for(const e of (await get("library")).items) if(e.name.startsWith("Walk ")) await fetch(U+"library/"+e.id,{method:"DELETE"});
  });
  await does("says it when a page cannot be read or takes long",async()=>{
    await fails("setup"); await open("setup"); await says("#pc",/500/); await page.unroute(U+"setup"); await says("#pc",/^(?!.*500)/);
    await fails("models/installed"); await open("models"); await says("#mbody",/cannot be shown/); await page.unroute(U+"models/installed");
    await page.route(U+"films",async r=>{await pause(1500); await r.continue().catch(()=>{});}); await open("work"); await says("#all",/Loading/); await page.unroute(U+"films"); await says("#all",/All/);
  });
  await does("keeps a brand's name, and says no to a name of spaces",async()=>{
    await open("brands"); await press("[data-act=brandnew]"); await page.locator("#dialog input").fill("  "); await page.keyboard.press("Enter"); await pause(300); assert(await isOpen(),"closed without a word");
    await page.locator("#dialog input").fill("Kahve"); await page.keyboard.press("Enter"); const name=page.locator("[data-r=name]"); await name.waitFor(); await name.fill("K"); await pause(900); await name.fill(""); await name.blur(); assert(await name.inputValue(),"the name is empty");
  });
  await does("offers the colours of a brand and the last ones used in every colour field, also by keyboard",async()=>{
    const make=(to,f)=>page.evaluate(([to,f])=>{const fd=new FormData(); for(const k in f) fd.set(k,f[k]); return api(to,fd);},[to,f]), b=(await make("/brands",{name:"Green"})).id;
    try{
      await page.evaluate(b=>api("/brands/"+b,{ground:"#2f7d4f",ink:"#ffffff"}),b); const id=(await make("/poster",{head:"Sale",style:"words"})).job_id;
      await until("the poster",async()=>(await get("status/"+id)).status==="done"); await open("make/poster/"+id); const ground=page.locator("[data-k=bcground]"), saved=(k,v)=>until(k+" is saved",async()=>(await get("poster/"+id))[k]===v), box=page.locator("#hues");
      await until("the brands are there",()=>page.evaluate(()=>brandList().some(b=>b.name==="Green"))); await ground.focus(); await page.keyboard.press("Enter"); const green=box.locator("[role=group][aria-label=Green] [data-v='#2f7d4f']"); await green.focus(); await page.keyboard.press("Enter"); await saved("ground","#2f7d4f");
      await page.keyboard.press("Escape"); await until("the focus is back on the field",()=>ground.evaluate(e=>e===document.activeElement)); assert(/#2f7d4f/.test(await ground.getAttribute("aria-label")));
      await press("[data-k=bcink]"); await box.locator("[data-hue=code]").fill("#3a8a5a"); await box.locator("[role=status] .warn").waitFor(); await box.locator("[data-hue=code]").fill("fff"); await page.keyboard.press("Enter"); await saved("ink","#ffffff"); assert(!await box.isVisible()); await until("no warning",async()=>await page.locator("#edit .hard .warn").count()===0);
      await press("[data-k=bcground]"); await box.locator("[data-hue=code]").fill("#204060"); await press("[data-k=bcink]"); await until("the panel is open for the words",async()=>await box.isVisible()&&await box.getAttribute("aria-label")==="Words");  // straight from one field to the next
      await box.locator("[aria-label='Last used'] [data-v='#204060']").waitFor(); await press("[data-k=bcink]"); await until("the same field closes it",async()=>!await box.isVisible()); await saved("ground","#204060");
      await open("film/"+fid); await page.evaluate(()=>{sel=null; panel="text"; F.settings.card=true; paint(); paintFields();});
      await until("the samples are there",()=>page.evaluate(()=>[...document.querySelectorAll("[data-sample]")].every(i=>i.hidden||i.complete)));  // else the field moves away under the press
      await press("[data-k=scard_color]"); await press("#hues [aria-label='Last used'] [data-v='#2f7d4f']"); await page.keyboard.press("Escape"); await until("the end card is saved",async()=>(await get("film/"+fid)).settings.card_color==="#2f7d4f");
    }finally{await fetch(U+"brands/"+b,{method:"DELETE"});}  // else the next browser finds two
  });
  await does("goes from one tile's menu straight to the next",async()=>{
    await open("work"); const menu=page.locator("#deeds"), dots=page.locator("#all [data-act=tilemenu]"), whose=()=>page.evaluate(()=>document.querySelector("#deeds:popover-open [data-id]")?.dataset.id); await dots.first().waitFor(); await press("#all [data-act=tilemenu]"); const one=await whose(); assert(one,"the first menu");
    const two=await dots.evaluateAll((list,one)=>list.find(b=>{const r=b.getBoundingClientRect(); return b.dataset.id!==one&&b.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));})?.dataset.id,one); assert(two,"no other tile beside the menu");
    const its=`#all [data-act=tilemenu][data-id="${two}"]`; await press(its); await until("the second one's menu",async()=>await whose()===two); assert.equal(await page.evaluate(()=>document.querySelectorAll("[data-open]").length),1);
    await page.evaluate(()=>paintAll()); await press(its); await until("the same button closes it",async()=>!await menu.isVisible());
  });
  await does("keeps the keyboard's place when something is deleted and comes back",async()=>{
    await open("work"); await press("#all [data-act=tilemenu]"); await press("#deeds [data-act=remove]"); await says("#toast",/deleted/); await until("the focus is on the page",held);
    await press("#toast [data-act=undelete]"); await says("#toast",/back/); await until("the focus is on the page again",held);
  });
  await does("renames and deletes a preset by its three dots, in the dialog",async()=>{
    const preset=async n=>(await get("presets")).items.some(p=>p.name===n), dots=n=>press(`#dialog .tile:has-text("${n}") [data-act=keptmenu]`);
    await fetch(U+"presets",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({fid,name:"Walk one"})}); await open("make/film"); await press("[data-act=presets]"); await dots("Walk one"); await page.keyboard.press("Escape"); assert(await isOpen(),"Escape closed more than the menu");
    await dots("Walk one"); await press("#deeds [data-act=namepreset]"); await page.locator("#dialog input[type=text]").fill("Walk two"); await page.keyboard.press("Enter"); await until("renamed",()=>preset("Walk two"));
    await dots("Walk two"); await press("#deeds [data-act=droppreset]"); await until("deleted",async()=>!await preset("Walk two")); await press("#dialog [aria-label=Close]");
    await open("work"); await press("#all [data-act=tilemenu]"); assert(await page.locator("#deeds [data-act=remove]").isVisible(),"the menu did not come back to the page"); await page.keyboard.press("Escape");
  });
  await does("shows the part of the help that the search found",async()=>{
    await open(""); await press("[data-act=lookup]"); await page.locator("#hunt").fill("qqqq"); await says("#hitcount",/^0 /); await page.locator("#hunt").fill("exporting"); await press("#hits [role=option]:has-text('Exporting')"); await says("#guidereply",/Export/); await press("#helpme");
  });
  await does("a double click in a menu or dialog presses nothing else",async()=>{
    await open("work"); await press("#all [data-act=tilemenu]"); await page.evaluate(()=>{const to=document.querySelector("#all .tile a"); document.querySelector("#deeds [data-act=remove]").click(); to.dispatchEvent(new MouseEvent("click",{detail:2,bubbles:true,cancelable:true}));}); await says("#toast",/deleted/); await pause(500); assert(page.url().endsWith("#/work"),"it opened "+page.url()); await press("#toast [data-act=undelete]"); await says("#toast",/back/);
    await press("[data-act=trash]"); await page.locator("#dialog [data-k=close]").waitFor(); await page.evaluate(()=>{document.querySelector("#dialog [data-k=close]").click(); document.querySelector("#all .tile a").dispatchEvent(new MouseEvent("click",{detail:2,bubbles:true,cancelable:true}));}); await pause(500); assert(page.url().endsWith("#/work"),"the dialog let it through to "+page.url());
    await open("library"); await page.evaluate(()=>{document.querySelector(".mhead [data-act=entry]").click(); document.querySelector("#dialog [data-act=leave]").dispatchEvent(new MouseEvent("click",{detail:2,bubbles:true,cancelable:true}));}); await pause(300); assert(await isOpen(),"it pressed something in the dialog that just opened"); await press("#dialog [data-act=leave]");
  });
  await does("goes back to the field when a key is wrong",async()=>{
    await page.route(U+"models/keys",r=>r.request().method()==="POST"?r.fulfill({status:400,contentType:"application/json",body:'{"detail":"Not known."}'}):r.continue()); await open("setup"); const key=page.locator("#keys input").first(); await key.fill("abc"); await press("#keys button.primary");
    await says("#keys",/Not known/); await until("the focus is in the field",()=>key.evaluate(e=>e===document.activeElement)); await page.unroute(U+"models/keys");
  });
  await browser.close();
}
(async()=>{
  const names=process.argv.slice(2), studio=spawn(process.env.PYTHON||"python",["-X","utf8",path.join(__dirname,"pretend.py"),PORT],{stdio:["ignore","inherit","inherit"],env:{...process.env,WALK}}); let ours=false, leaving=false;
  const ended=why=>{if(!leaving){console.log(`The pretend studio of this walk ended (${why}). If port ${PORT} is taken, choose another: PORT=7901 node tools/walk.js`); process.exit(1);}};
  studio.on("error",e=>ended(e.message)); studio.on("exit",(code,signal)=>ended(signal||"code "+code));
  try{
    await until("the pretend studio starts",async()=>{try{const r=await fetch(U+"health"); return ours=r.ok&&r.headers.get("x-walk")===WALK;}catch{return false;}},60);  // another studio may answer at this port
    for(const n of names.length?names:Object.keys(KINDS)){console.log(n); await walk(n);}
  }finally{leaving=true; if(ours) await fetch(U+"quit",{method:"POST"}).catch(()=>{}); setTimeout(()=>studio.kill(),ours?8000:0).unref();}
  console.log(FOUND.length?`${FOUND.length} found:\n${FOUND.join("\n")}`:"ok"); process.exitCode=FOUND.length?1:0;
  if(process.env.GITHUB_ACTIONS) for(const f of FOUND) console.log("::error::"+f.replace(/%/g,"%25").replace(/\r/g,"%0D").replace(/\n/g,"%0A"));  // one line each: GitHub cuts the text at a line's end
})().catch(e=>{console.log(e); process.exitCode=1;});

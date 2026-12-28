"""Self-check for time inside a scene: the clock, the pictures, the sound, and what a film does with it. Run: python test_pace.py"""
from test_film import *
import captions, pace, stretch
RATE=stretch.RATE

def grey(clip, n):
    """How bright picture n of a clip is."""
    f=TMP/"grey.png"; P.ff("-i",clip,"-vf",f"select='eq(n,{n})'","-frames:v","1",f); return float(cv2.imread(str(f)).mean())
def ramp(name, frames=48, fps=24): f=TMP/name; P.ff("-f","lavfi","-i",f"color=black:s=64x48:r={fps}:d={frames/fps}","-vf","geq=lum='16+N*4':cb=128:cr=128","-frames:v",frames,"-pix_fmt","yuv420p","-crf","1",f); return f  # every picture is a little brighter than the one before
def pitch(x): z=np.fft.rfft(x*np.hanning(len(x))); return np.argmax(abs(z))*RATE/len(x)

def test_clock():
    C=pace.checked
    assert C([],3)==[] and C([[1,1,0],[2,1,0]],3)==[] and C([[2,9,0],[1,.01,99],[5,1,0]],3)==[[1,.1,5],[2,4,0],[3,1,0]]
    for bad in ("x",[[1,1]],[[1,float("nan"),0]],[[1,"2",0]],[[1,True,0]],[[k,1,1] for k in range(13)]):
        try: C(bad,20); raise AssertionError(bad)
        except ValueError: pass
    try: C([[0,.1,0]],100); raise AssertionError("too long")
    except ValueError: pass
    assert abs(pace.lasts([[0,.5,0]],2)-4)<1e-6 and abs(pace.lasts([[1,1,1.5]],2)-3.5)<1e-6 and abs(pace.lasts([[2,1,1]],2)-3)<1e-6
    p=[[1,1,0],[1.5,.25,0],[2,.25,0],[2.5,1,0]]; want=1+2*.5*np.log(4)/.75+2+.5; assert abs(pace.lasts(p,3)-want)<1e-3,(pace.lasts(p,3),want)
    for x in (0,.4,1.2,1.9,2.7,3): assert abs(pace.back(p,3,pace.there(p,3,x))-x)<1e-6
    assert pace.back([[1,1,2]],3,2.2)==1  # it stands still there

def test_plan():
    all_=pace.plan([[1,1,1]],48,24,0,64,48,True); assert len(all_)==72 and all(k is None for k,_ in all_) and [j for _,j in all_].count(24)==25 and [j for _,j in all_][-1]==47, all_
    slow=pace.plan([[.5,1,0],[.75,.25,0],[1.25,.25,0],[1.5,1,0]],48,24,0,64,48,True); at=[j if k is None else k[0]+j/k[2] for k,j in slow]
    assert max(np.diff(at))<=1.01 and min(np.diff(at))>=0 and any(x%1 for x in at) and at[-1]==47 and {k[2] for k,_ in slow if k}=={4}, at
    assert not any(k for k,_ in pace.plan([[0,.25,0]],48,24,0,64,48,False))
    cut=pace.plan([[0,.25,0]],48,24,0,4000,3000,True); parts=list(dict.fromkeys(k for k,_ in cut if k)); assert len(parts)>3 and all(a[1]==b[0] for a,b in zip(parts,parts[1:])) and all((b-a)*t*12*4000*3000<=pace.ROOM for a,b,t in parts), parts
    assert len(pace.plan([[0,2,0]],48,24,3,64,48,True))==72  # it lasts at least so long

def test_pictures():
    src=ramp("ramp.mp4"); out=pace.film(src,TMP/"fast.mp4",[[0,2,0]],24); assert P.frames(out,24)==24 and abs(grey(out,10)-grey(src,20))<2 and abs(grey(out,23)-grey(src,47))<2
    out=pace.film(src,TMP/"held.mp4",[[1,1,1]],24); assert P.frames(out,24)==72 and abs(grey(out,30)-grey(src,24))<2 and abs(grey(out,60)-grey(src,36))<2
    tagged=TMP/"tagged.mp4"; P.ff("-i",src,"-vf","setparams=colorspace=bt709:color_primaries=bt709:color_trc=iec61966-2-1",tagged); assert "bt709/bt709/iec61966-2-1" in P.ff("-i",pace.film(tagged,TMP/"out.mp4",[[0,2,0]],24),"-t","0","-f","null","-")
    # with the model: only what is slow is sent, and what comes back is put in its place
    sent=[]; real=P.comfy_run,P.smooths; P.smooths=lambda: True
    def run(g,timeout=0):
        n=g["fi"]["inputs"]["multiplier"]; f=P.COMFY_IN/g["v"]["inputs"]["file"]; k=P.frames(f,24); lo=round(grey(f,0)/1.164/4); sent.append((k,n)); out=TMP/f"drawn{len(sent)}.mp4"
        P.ff("-f","lavfi","-i","color=black:s=64x48:r=24:d=99","-vf",f"geq=lum='16+({lo}+N/{n})*4':cb=128:cr=128","-frames:v",(k-1)*n+1,"-pix_fmt","yuv420p","-crf","1",out); return out
    P.comfy_run=run
    try: out=pace.film(src,TMP/"slow.mp4",[[.999,1,0],[1,.25,0],[1.5,.25,0],[1.501,1,0]],24)
    finally: P.comfy_run,P.smooths=real
    n=P.frames(out,24); assert n==84 and len(sent)==1 and sent[0][1]==4 and 12<=sent[0][0]<=14, (n,sent)
    line=[grey(out,k) for k in range(20,80,3)]; assert all(-.6<b-a<16 for a,b in zip(line,line[1:])) and abs(grey(out,48)-grey(src,30))<3, line

def test_sound():
    t=np.arange(3*RATE)/RATE; x=np.stack([np.sin(2*np.pi*880*t)*.5]*2,1); src=TMP/"tone.wav"; stretch._write(x,src)
    y=stretch._read(pace.sound(src,TMP/"out.wav",[[.999,1,0],[1,.5,.5],[2,.5,0],[2.001,1,0]],2.5))[:,0]
    assert abs(len(y)/RATE-(1+.5+2+1))<.01 and abs(pitch(y[:RATE//2])-880)<4 and abs(pitch(y[2*RATE:3*RATE])-440)<4 and abs(pitch(y[int(3.7*RATE):int(4.4*RATE)])-880)<4  # what is after the clip runs as always
    assert abs(y[int(1.05*RATE):int(1.45*RATE)]).max()<1e-3<.4<abs(y[int(1.6*RATE):2*RATE]).max()
    y=stretch._read(pace.sound(src,TMP/"out.wav",[[0,4,0]],3))[:,0]; assert abs(pitch(y[:RATE//2])-3520)<8

def points(*p, **more): return json.dumps({"points":p,**more})
def words(s): return {k:s[k] for k in ("id","visual","narration","seconds","continues","take")}
def serve():
    fake_engines(); threading.Thread(target=lambda: uvicorn.run(server.app,host="127.0.0.1",port=PORT,log_level="error"),daemon=True).start()
    for _ in range(50):
        try: api("GET","/films"); break
        except OSError: time.sleep(0.2)
def test_generated():
    # generated scenes, of which the second goes on from the first
    v=api("POST","/film",{"synopsis":"a robot","settings":{"fmt":"Custom","cw":256,"ch":144,"fps":24,"sfx":True,"music":False}}); v=wait(v["fid"]) if v.get("status")=="running" else v
    v=run(v); assert v["status"]=="done" and v["scenes"][1]["continues"], v; fid=v["fid"]; todo=f"/film/{fid}/render"; a,b,c=v["scenes"]; first=a["takes"][0]; long=P.ff_dur(OUT/v["file"])
    slow=points([.5,1,0],[1,.25,.5],[1.5,1,0]); v=run(v,"pace",b["id"],slow); b=v["scenes"][1]; t=b["takes"][1]
    assert b["take"]==1 and t["plain"]["clip"]==b["takes"][0]["clip"]!=t["clip"] and abs(t["sec"]-pace.lasts(t["pace"],t["plain"]["sec"]))<.05 and not CALLS and states(v)==["ok"]*3, (t,CALLS)
    assert not any(s["broken"] for s in v["scenes"]) and v["status"]=="changed"
    v=run(v,"pace",a["id"],points([1,.5,0])); assert not any(s["broken"] for s in v["scenes"]), v  # the scene that goes on from it still does
    e=v["scenes"][0]["effect"]; k=film.load(fid)["scenes"][0]; assert e["fresh"] and e["wav"]!=k["sfx"]["wav"] and k["takes"][1]["effects"][0]["of"]==k["sfx"]["wav"], e
    v=run(v); assert v["status"]=="done" and not clips() and "sfx" not in CALLS and P.ff_dur(OUT/v["file"])>long+3, (CALLS,P.ff_dur(OUT/v["file"]),long)
    # trimmed in its own time, it is trimmed there afterwards as well
    s=v["scenes"][2]; v=edit(v,scenes=[*map(words,v["scenes"][:2]),{**words(s),"trims":[[.5,.25]]}]); v=run(v,"pace",s["id"],points([0,.5,0])); s=v["scenes"][2]; assert [round(x,1) for x in s["takes"][1]["trim"]]==[1,.5], s["takes"][1]
    v=run(v,"pace",s["id"],points()); s=v["scenes"][2]; assert s["take"]==0 and s["takes"][0]["trim"]==[.5,.25] and len(s["takes"])==2, s
    # what is refused, before anything is made
    for bad in ("x","[]","{}",points([1]),points([1,1,0,0])): api("POST",todo,{"what":"pace","scene":a["id"],"text":bad},400)
    api("POST",todo,{"what":"pace","scene":"nobody","text":slow},400); api("POST",todo,{"what":"pace","scene":a["id"],"text":points([0,4,0])},400)  # its voice would not fit
    # the takes that are not seen go, and what is seen can still go back
    kept,_=film.clear_out(film.load(fid)); assert all((OUT/x["plain"]["clip"]).is_file() for x in (film.take(kept,kept["scenes"][0]),film.take(kept,kept["scenes"][1])))
    v=run(v,"pace",b["id"],points()); t=v["scenes"][1]["takes"][-1]; assert not t.get("pace") and t["clip"]==b["takes"][0]["clip"] and "plain" not in t and not any(s["broken"] for s in v["scenes"]), t
    # as a file, and back
    import filmfile; f=TMP/"x.slate"; f.write_bytes(b"".join(filmfile.pack(film.load(fid)))); new=filmfile.unpack(f); t=film.take(new,new["scenes"][0]); assert (OUT/t["plain"]["clip"]).is_file() and t["pace"]==[[1,.5,0]] and new["fid"] in t["plain"]["clip"]
    import copy; n=t["plain"]["clip"]; ok=lambda x: filmfile.mended(x,new["fid"]); ok(copy.deepcopy(t))
    for bad in ({"plain":{**t["plain"],"better":{"of":{"source":"../x"}}}},{"plain":{**t["plain"],"source":"/etc/passwd"}},{"plain":{**t["plain"],"clip":"../x.mp4"}},{"plain":{**t["plain"],"sec":"2;x"}},{"plain":{**t["plain"],"sec":float("nan")}},{"plain":{**t["plain"],"ends":[["a",0],[0,0]]}},{"effects":[{"of":n,"wav":n,"sec":1,"x":1}]},{"pace":[[1,99,0]]}):
        try: ok({**copy.deepcopy(t),**bad})
        except (ValueError,TypeError): continue
        raise AssertionError(bad)
def test_own():
    # a video of the user's own, with its sound: along with the picture, or as it was
    v=api("POST","/film",{"blank":True,"mode":"edit","settings":{"fmt":"Custom","cw":256,"ch":144,"fps":24}}); fid=v["fid"]
    v=send(f"/film/{fid}/upload",media("own.mp4","-f","lavfi","-i","testsrc=s=640x360:r=24:d=4","-f","lavfi","-i","sine=frequency=880:duration=4","-pix_fmt","yuv420p")); s=v["scenes"][0]; sid=s["id"]
    v=run(v,"pace",sid,points([0,.5,0])); t=v["scenes"][0]["takes"][1]; assert abs(t["sec"]-8)<.1 and abs(P.ff_dur(OUT/t["sound"])-8)<.1 and t["sound0"]==s["takes"][0]["sound"]
    ctx=film.load(fid); t=film.take(ctx,ctx["scenes"][0]); assert abs(captions.onto(t,1)-2)<.001 and abs(captions.into(t,2)-1)<.001
    v=run(v,"pace",sid,points([0,.5,0],sync=False)); t=v["scenes"][0]["takes"][2]; assert t["sound"]==s["takes"][0]["sound"] and v["scenes"][0]["take"]==2
    v=run(v,"pace",sid,points([0,.5,0])); assert v["scenes"][0]["take"]==1 and len(v["scenes"][0]["takes"])==3  # made before
    v=run(v); assert v["status"]=="done" and abs(P.ff_dur(OUT/v["file"])-8)<.2 and P.ff_size(OUT/v["file"])==(1920,1080), v  # larger than its clip: cut from the user's file again, in the same time
    v=run(v,"fit",sid,"whole"); t=v["scenes"][0]["takes"][-1]; assert t["pace"] and abs(t["sec"]-8)<.1 and t["plain"]["clip"]!=s["takes"][0]["clip"]
    v=run(v,"speed",sid,"2"); t=v["scenes"][0]["takes"][-1]; assert not t.get("pace") and abs(t["sec"]-2)<.1 and abs(P.ff_dur(OUT/t["sound"])-2)<.1
    v=run(v,"pace",sid,points([0,.5,0])); t=v["scenes"][0]["takes"][-1]; assert abs(t["sec"]-4)<.1 and abs(P.ff_dur(OUT/t["sound"])-4)<.1
    v=edit(v,settings={"cw":144,"ch":256}); v=run(v); t=v["scenes"][0]["takes"][v["scenes"][0]["take"]]; assert v["status"]=="done" and t["size"]==[144,256] and abs(t["sec"]-4)<.1  # another format: from the same file, in the same time

if __name__=="__main__":
    test_clock(); test_plan(); test_pictures(); test_sound(); print("ok: the clock, the pictures, the sound"); serve(); test_generated(); test_own(); print("ok: in a film")

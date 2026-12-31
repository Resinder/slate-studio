"""The same work by a model set that everybody gets and by those that can stand in for it (choice.py), with the same words and seeds, on your own graphics card.
Run it while Slate Studio does nothing: python -X utf8 tools/compare_sets.py music|video [folder, else sets_compared] [seed, else 7]
It prints the seconds of each, and saves everything under the name of the set that made it; clips start from one picture, and a pair also comes as one video, the usual set on the left. Listen without looking at the names first.
A whole film with the other set: start Slate Studio with SLATE_INSTEAD=music_xl, music_flash or video_1022, or with SLATE_INSTEAD=0 for none."""
import shutil, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
import animate, choice, draw, film, motion, planner, pipeline as P
from compare_motion import FPS, H, SCENES, W

SECONDS=40
MUSIC={"piano":dict(tags="calm solo piano, warm, slow, film score"),"tension":dict(tags="dark orchestral tension, low strings, slow pulse, film score"),
       "advert":dict(tags="bright acoustic pop, hand claps, ukulele, cheerful advert",tempo=112),"turkish":dict(tags="Turkish folk, bağlama, ney, daf, warm, slow"),
       "song":dict(tags="indie folk, female voice, acoustic guitar",lyrics="[verse]\nThe harbour wakes, the lamps go down\nA letter waits across the town\n[chorus]\nCome home, come home, the tide is low",language="en")}

def music(name, seed): return P.g_music(seconds=SECONDS,seed=seed,**MUSIC[name])
def video(name, seed):
    """A scene of compare_motion.py, said as Slate says it to Wan."""
    s=film.new_scene(**planner.normalize_scene(SCENES[name])); c={"style":"cinematic film still","cast":[],"settings":{**film.DEFAULTS,"vidmodel":"auto","fps":FPS}}
    if name not in starts: starts[name]=P.to_input(P.picture(film.prompt(c,s,still=True)+P.FINE,draw.best(draw.usable())[0],2*W,2*H,seed=seed),"compare")
    return P.comfy_i2v(starts[name],film.prompt(c,s)+motion.tail(s,False),P.chunk_frames(5*P.base_rate(FPS)+1)[0],W,H,FPS,seed=seed)
starts={}
WORK={"music":(("music_xl","music_flash"),MUSIC,music),"video":(("video_1022",),SCENES,video)}  # what to compare: the sets that stand in, as far as they are here, what is made, how

def main(what, to, seed):
    others,all_,make=WORK[what]; to.mkdir(parents=True,exist_ok=True); here=[s for s in (what,*others) if choice.models.has(s)]
    if len(here)<2 or here[0]!=what: sys.exit("Not here yet: "+", ".join(choice.models.titled(s) for s in (what,*others) if s not in here)+". Download it on the Models page.")
    for sid in here:
        choice.SAID=sid; assert choice.used(what)==sid
        if what=="music": make(next(iter(all_)),seed)  # loads the model, which is not the time of the first one. Wan's halves are loaded anew for every clip
        for name in all_:
            t0=time.monotonic(); made=make(name,seed); sec=time.monotonic()-t0; f=to/f"{name}_{sid}{made.suffix}"; shutil.copy(made,f); print(f"{f.name:32}{sec:6.1f} s",flush=True)
    if what=="video":
        for name in all_: P.ff("-i",to/f"{name}_{what}.mp4","-i",to/f"{name}_{here[1]}.mp4","-filter_complex","hstack","-c:v","libx264","-pix_fmt","yuv420p","-crf","15",to/f"{name}_both.mp4")
    print("saved in",to.resolve())

if __name__=="__main__":
    a=sys.argv[1:]
    if a[:1] not in [[w] for w in WORK]: sys.exit(__doc__)
    main(a[0],Path(a[1] if len(a)>1 else "sets_compared"),int(a[2]) if len(a)>2 else 7)

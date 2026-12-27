"""The same work by a model set that everybody gets and by the one that can stand in for it (choice.py), with the same words and seeds, on your own graphics card.
Run it while Slate Studio does nothing: python -X utf8 tools/compare_sets.py music [folder, else sets_compared] [seed, else 7]
It prints the seconds of each, without those for loading the model, and saves everything under the name of the set that made it. Listen without looking at the names first.
A whole film with the other set: start Slate Studio with SLATE_INSTEAD=music_xl, or with SLATE_INSTEAD=0 for none."""
import shutil, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
import choice, pipeline as P

SECONDS=40
MUSIC={"piano":dict(tags="calm solo piano, warm, slow, film score"),"tension":dict(tags="dark orchestral tension, low strings, slow pulse, film score"),
       "advert":dict(tags="bright acoustic pop, hand claps, ukulele, cheerful advert",tempo=112),"turkish":dict(tags="Turkish folk, bağlama, ney, daf, warm, slow"),
       "song":dict(tags="indie folk, female voice, acoustic guitar",lyrics="[verse]\nThe harbour wakes, the lamps go down\nA letter waits across the town\n[chorus]\nCome home, come home, the tide is low",language="en")}

def music(name, seed): return P.g_music(seconds=SECONDS,seed=seed,**MUSIC[name])
WORK={"music":("music_xl",MUSIC,music)}  # what to compare: the set that stands in, what is made, how

def main(what, to, seed):
    other,all_,make=WORK[what]; to.mkdir(parents=True,exist_ok=True)
    if lacks:=[s for s in (what,other) if not choice.models.has(s)]: sys.exit("Not here yet: "+", ".join(choice.models.titled(s) for s in lacks)+". Download it on the Models page.")
    for sid in (what,other):
        choice.SAID=sid; assert choice.used(what)==sid; make(next(iter(all_)),seed)  # loads the model, which is not the time of the first one
        for name in all_:
            t0=time.monotonic(); made=make(name,seed); sec=time.monotonic()-t0; f=to/f"{name}_{sid}{made.suffix}"; shutil.copy(made,f); print(f"{f.name:32}{sec:6.1f} s",flush=True)
    print("saved in",to.resolve())

if __name__=="__main__":
    a=sys.argv[1:]
    if a[:1] not in [[w] for w in WORK]: sys.exit(__doc__)
    main(a[0],Path(a[1] if len(a)>1 else "sets_compared"),int(a[2]) if len(a)>2 else 7)

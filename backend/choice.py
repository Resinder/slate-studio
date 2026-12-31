"""Slate Studio — choice: for some work Slate knows more than one model set. Everybody gets the first; another one, with "instead" in MODEL_SETS (the id of the first), works only for who has it and
switched it on, on the Models page. SLATE_INSTEAD (ids with commas, or 0 for none) says it for one start instead, and tools/compare_sets.py for each picture or piece of music, to compare the two."""
import os
from pathlib import Path
from config import MODEL_SETS, SETTINGS
import models

SAID = os.getenv("SLATE_INSTEAD")

def on(id): return id in (SETTINGS.get("instead") or [] if SAID is None else SAID.split(","))
def used(sid):
    """The id of the set that does the work of this one now."""
    return next((s["id"] for s in MODEL_SETS if s.get("instead")==sid and on(s["id"]) and models.has(s["id"])),sid)
def loras(sid):
    """The first two add-ons of the set that does this work: for Wan the speed-up of the high and of the low half."""
    return [Path(p).name for s in MODEL_SETS if s["id"]==used(sid) for _,p,folder,_ in s["files"] if folder=="loras"][:2]
def switched(id, yes):
    """What to keep in the settings when the user says yes or no to a set."""
    s=next((s for s in MODEL_SETS if s["id"]==id and "instead" in s),None)
    if not s: raise models.Problem("There is nothing to choose for this model.")
    if SAID is not None: raise models.Problem("Slate Studio was started with SLATE_INSTEAD, which says what is used.")
    if yes and not models.has(id): raise models.Problem(f"{s['name']} is not here yet. Download it first.")
    same={x["id"] for x in MODEL_SETS if x.get("instead")==s["instead"]} if yes else {id}  # one at a time does the work
    return [x for x in SETTINGS.get("instead") or [] if x not in same]+[id]*yes

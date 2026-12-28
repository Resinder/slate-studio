"""A drawing of how a picture is composed. No model needed. Run: python test_layout.py"""
import cv2, numpy as np
import layout, planner, stage
W,H=832,480; S=lambda **k: planner.normalize_scene(k); white=lambda w=W,h=H: np.full((h,w,3),255,np.uint8)
def stick(im, n, x, top, tall): # head, body, arms, legs, as somebody draws with a mouse
    c=stage.COLOURS[n][1]; y=lambda k: int(top+tall*k); cv2.circle(im,(x,y(.08)),int(tall*.07),c,4); cv2.line(im,(x,y(.15)),(x,y(.55)),c,4)
    for d in (-1,1): cv2.line(im,(x,y(.25)),(x+int(d*tall*.15),y(.45)),c,4); cv2.line(im,(x,y(.55)),(x+int(d*tall*.12),y(1)),c,4)
    return im

# who is where is read off the colours; grey is nobody, and neither is a speck
im=stick(stick(white(),0,200,60,380),2,600,150,250); cv2.line(im,(0,300),(W,300),(58,58,58),6); im[5:8,5:8]=stage.COLOURS[3][1]
at=layout.figures(im); assert set(at)=={0,2} and abs(at[0][0]*W-150)<15 and abs(at[2][1]*H-150)<15,at
assert not layout.figures(layout.fitted(cv2.cvtColor(layout.lines(im),cv2.COLOR_GRAY2BGR),W,H)[0]), "the lines of a photo have no colour"

# the stage shows them where they were drawn, as large as they were drawn
def lands(im, said=None, **scene):
    s=S(**scene); got=layout.placed(im,layout.checked(said),s,W,H); bodies,cam=stage.setting({**s,**got},W,H); return got,[stage.project(cam,b.J["head"])[:2]+(1.75*cam["k"]/stage.project(cam,b.J["head"])[2],) for b in bodies]
for angle in ("","low","high"):
    got,at=lands(im,angle=angle); assert len(got["stage"])==2 and got["shot"],got
    for (x,y,tall),(X,Y,T) in zip(at,((200,90,380),(600,170,250))): assert abs(x-X)<20 and (angle=="high" or abs(y-Y)<45) and .75<tall/T<1.3,(angle,at,got)  # from above, who is farther away stands higher in the picture, whatever was drawn: the angle of the scene counts
got,at=lands(stick(white(),1,640,40,400)); assert len(got["stage"])==1 and abs(at[0][0]-640)<15 and got["aim"][0]>.15,(got,at)  # alone, and not in the middle
lie=white(); cv2.ellipse(lie,(400,380),(220,40),0,0,360,stage.COLOURS[0][1],4); assert lands(lie)[0]["stage"][0]["pose"]=="lie on the back"
near=white(); cv2.ellipse(near,(400,200),(60,80),0,0,360,stage.COLOURS[0][1],4); cv2.line(near,(400,280),(400,479),stage.COLOURS[0][1],4); cv2.line(near,(230,479),(570,479),stage.COLOURS[0][1],6); assert lands(near)[0]["shot"] in ("medium","close-up")
assert layout.placed(white(),layout.checked(None),S(),W,H) is None
# somebody a photo showed keeps the pose of the photo, and the frame of the photo may be another
said={"who":["abc123"],"found":[{"colour":0,"x":.5,"y":.2,"size":.4,"pose":"sit","turn":90,"limbs":{"larm":[0,1,0]}}]}; got,at=lands(white(480,480),said); p=got["stage"][0]
assert p["who"]=="abc123" and p["pose"]=="sit" and p["limbs"]["larm"] and abs(p["turn"]-90)<10 and abs(at[0][0]-W/2)<15,got

# what a page or a file says is not trusted
assert layout.checked(None)==layout.checked([1])==layout.checked({"who":"x","found":{}})=={"who":[""]*4,"found":[]}
assert layout.checked({"who":["abc123","abc123","../x",7,"abc123"]})["who"]==["abc123","","",""] and layout.checked({"who":["abc123"]},{"fff000"})["who"][0]==""
nan=float("nan"); assert not layout.checked({"found":[{"colour":0,"x":nan,"y":0,"size":1},{"colour":9,"x":0,"y":0,"size":1},{"colour":True,"x":0,"y":0,"size":1},{"colour":0,"x":0,"y":0,"size":0},"x"]})["found"]
once=layout.checked(said); assert layout.checked(once)==once

# in words: only where the place and the things are, whether the mannequins are beside it or nobody is in it
for beside in (False,True):
    t=layout.told(beside); assert t.startswith(f"Image {1+beside} is a rough drawing") and "Take from it only where" in t and "strokes, colours, paper or writing" in t and "blue" not in t and ("where image 1 has them" in t)==beside,t
print("ok: layout")

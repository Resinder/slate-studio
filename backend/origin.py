"""Slate Studio — origin: what a finished file says about itself, for programs: that AI made it, or a part of it, and which models did. The words are IPTC's Digital Source Type
(cv.iptc.org/newscodes/digitalsourcetype), which platforms and search engines read, as XMP; ffmpeg's comment says the same, because it is still there after a copy with ffmpeg.
Nothing about the user goes in: no title, no file name, no account, and what their camera wrote (place, time, device) is taken out."""
import os, re, struct, zlib
from html import escape, unescape
from pathlib import Path
import cv2, numpy as np
import models, pipeline as P
from config import MODEL_SETS, rid

TERM="http://cv.iptc.org/newscodes/digitalsourcetype/"
MADE,MIXED,EDITED=(TERM+x for x in ("trainedAlgorithmicMedia","compositeSynthetic","compositeWithTrainedAlgorithmicMedia"))  # wholly by a model; put together with the user's own; the user's own picture, changed by a model
SAID=re.compile(rb"digitalsourcetype/(trainedAlgorithmicMedia|compositeWithTrainedAlgorithmicMedia|compositeSynthetic|algorithmicMedia)\b",re.I)
XMP_BOX=bytes.fromhex("be7acfcb97a942e89c71999491e3afac")  # the uuid box for XMP in MP4: XMP specification, part 3

def source(who):
    """who: a set of "ai" and "own" -> what IPTC calls that; "" when no model made anything of it."""
    return "" if "ai" not in who else MIXED if "own" in who else MADE
def found(words, f):
    """It stands near the beginning of a file or at its end."""
    try:
        with open(f,"rb") as x: head=x.read(1<<19); x.seek(max(0,os.path.getsize(f)-(1<<16))); return words.search(head) or words.search(x.read())
    except OSError: return None
def who(f):
    """Who made a file that came from outside or from here, by its own mark: of ours, or of another program that says it the same way. Without one it is the user's own."""
    got=found(SAID,f)
    return {"own"} if not got else {"ai","own"} if got[1].lower().startswith(b"composite") else {"ai"}

def by(f):
    """The models that a picture of ours names."""
    got=found(re.compile(rb"<Iptc4xmpExt:AISystemUsed>(.*?)</"),f)
    return unescape(got[1].decode()).split(", ") if got else []

VOICES={"voice":"VoxCPM2","steady":"ZONOS3-Mini","acting":"Drama 3","natural":"FireRedTTS3"}
def named():
    """The models that this job has used so far (pipeline.USED), as people know them. A file of the user's own is only named when a site knows it: its file name is theirs."""
    ours={Path(p).name:s["name"] for s in reversed(MODEL_SETS) for _,p,folder,_ in s["files"] if folder in models.MAIN}
    return sorted({n for f in P.USED if (n:=VOICES.get(f) or ours.get(f.replace("\\","/").rsplit("/",1)[-1]) or models.known(f).get("name"))})

def xmp(src, by=()):
    tag=lambda k,v: f"<Iptc4xmpExt:{k}>{escape(v)}</Iptc4xmpExt:{k}>" if v else ""
    return ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/" xmlns:Iptc4xmpExt="http://iptc.org/std/Iptc4xmpExt/2008-02-29/"><xmp:CreatorTool>Slate Studio</xmp:CreatorTool>'
        f'{tag("DigitalSourceType",src)}{tag("AISystemUsed",src and ", ".join(by))}</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>').encode()
def words(src, by=()): return "Made with Slate Studio."+(f" {'Made' if src==MADE else 'Partly made'} with AI: {src}"+(f" Models: {', '.join(by)}" if by else "") if src else "")

# ---------------- pictures ----------------
def picture(data, src, by=()):
    """The bytes of a PNG, JPEG or WebP with the mark, and without what else was written into it. The picture itself is not touched."""
    x=xmp(EDITED if src==MIXED else src,by)
    if data[:8]==b"\x89PNG\r\n\x1a\n":
        def chunk(k,d): return struct.pack(">I",len(d))+k+d+struct.pack(">I",zlib.crc32(k+d))
        out=[data[:33],chunk(b"iTXt",b"XML:com.adobe.xmp\0\0\0\0\0"+x)]; at=33  # behind the header
        while at+8<=len(data):
            n,k=struct.unpack(">I4s",data[at:at+8])
            if k not in (b"tEXt",b"zTXt",b"iTXt",b"eXIf",b"tIME"): out.append(data[at:at+12+n])
            at+=12+n
        return b"".join(out)
    if data[:3]==b"\xff\xd8\xff":
        x=b"http://ns.adobe.com/xap/1.0/\0"+x; ours=b"\xff\xe1"+struct.pack(">H",len(x)+2)+x; out=[]; at=2
        while data[at]==0xff and data[at+1]!=0xda:  # up to the picture itself
            n=2+struct.unpack(">H",data[at+2:at+4])[0]
            if data[at+1] not in (0xe1,0xed,0xfe): out.append(data[at:at+n])  # Exif and XMP, IPTC, a comment
            at+=n
        jfif=[p for p in out if p[1]==0xe0]; return b"".join([data[:2],*jfif,ours,*(p for p in out if p[1]!=0xe0),data[at:]])  # JFIF has to be the first
    if data[:4]==b"RIFF" and data[8:12]==b"WEBP":
        parts=[]; at=12
        while at+8<=len(data): n=struct.unpack("<I",data[at+4:at+8])[0]; parts.append((data[at:at+4],data[at+8:at+8+n])); at+=8+n+n%2
        if parts[0][0]!=b"VP8X":  # the short form has no room for it
            h,w,*c=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED).shape
            parts.insert(0,(b"VP8X",bytes([16*(c==[4]),0,0,0])+(w-1).to_bytes(3,"little")+(h-1).to_bytes(3,"little")))
        head=bytes([parts[0][1][0]&~8|4])+parts[0][1][1:]; parts=[(b"VP8X",head),*(p for p in parts[1:] if p[0] not in (b"EXIF",b"XMP ")),(b"XMP ",x)]
        body=b"WEBP"+b"".join(k+struct.pack("<I",len(d))+d+b"\0"*(len(d)%2) for k,d in parts); return b"RIFF"+struct.pack("<I",len(body))+body
    return data
def drawing(svg, src, by=()):
    """The same for an SVG."""
    return svg.replace("</svg>",f"<metadata>{re.sub(r'<[?]xpacket.*?[?]>','',xmp(src,by).decode())}</metadata></svg>") if src else svg

# ---------------- files ----------------
def put(f, src, by=(), out=None):
    """Write the mark into a finished picture, video or sound; its streams are copied as they are. out: a file of its own instead. What Slate Studio does not know stays as it is. Returns the file."""
    f=Path(f); out=Path(out or f); end=f.suffix.lower()
    part=out.with_name(f"{out.stem}_origin{end}")
    try:
        if end in (".png",".jpg",".jpeg",".webp"): part.write_bytes(picture(f.read_bytes(),src,by))
        elif end==".gif": data=f.read_bytes(); part.write_bytes(data[:-1]+b"\x21\xff\x0bXMP DataXMP"+xmp(src,by)+b"\x01"+bytes(range(255,-1,-1))+b"\0"+data[-1:])  # XMP specification, part 3: whoever reads its letters as lengths lands in the numbers behind it, and those lead out
        elif end in (".mp4",".webm",".wav",".mp3",".flac"):
            more=["-movflags","+faststart"] if end==".mp4" else ["-id3v2_version","3","-metadata","id3v2_priv.XMP="+re.sub("[^ -~]",lambda m:"".join(rf"\x{b:02x}" for b in m[0].encode()),xmp(src,by).decode())] if end==".mp3" else []
            P.ff("-i",f,"-map","0:v?","-map","0:a?","-c","copy","-map_metadata","-1","-map_metadata:s","-1","-metadata","comment="+words(src,by),*more,part); x=xmp(src,by)
            if end==".mp4":
                with part.open("ab") as o: o.write(struct.pack(">I4s",24+len(x),b"uuid")+XMP_BOX+x)
            if end==".wav":
                with part.open("r+b") as o: o.seek(0,2); o.write(b"_PMX"+struct.pack("<I",len(x))+x+b"\0"*(len(x)%2)); n=o.tell(); o.seek(4); o.write(struct.pack("<I",n-8))
        else: return f
        os.replace(part,out)
    finally: rid(part)
    return out

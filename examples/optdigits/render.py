"""Render the actual independently audited model comparison."""
import json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
e=json.loads((ROOT/"docs/optdigits-evidence.json").read_text())
assert e["audit"]["verified"] and e["repeatability"]["ok"]
def font(n,bold=False):
    for p in (Path("C:/Windows/Fonts/"+("segoeuib.ttf" if bold else "segoeui.ttf")),Path("/usr/share/fonts/truetype/dejavu/"+("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))):
        if p.exists():return ImageFont.truetype(str(p),n)
    return ImageFont.load_default()
def frame(stage):
    im=Image.new("RGB",(1440,900),"#101923");d=ImageDraw.Draw(im)
    def txt(x,y,s,n=22,c="#eaf0f4",bold=False):d.text((x,y),str(s),font=font(n,bold),fill=c)
    txt(40,26,"MERIDIAN / AUDITABLE MODEL EXPERIMENTS",18,"#82d7c7",True)
    txt(40,63,"Accuracy is not robustness.",49,bold=True)
    txt(40,129,"Official UCI handwriting test split / 1,797 samples / calibrated classifiers",23,"#b0c1cc")
    for j,(condition,title) in enumerate([("clean","Original test set"),("occluded","3 x 3 block occlusion")]):
        l=40+700*j;r=l+660
        d.rectangle((l,192,r,690),fill="#172936",outline="#38505c")
        txt(l+20,212,title,29,bold=True)
        if stage<j+1:
            txt(l+25,280,"Comparison not yet displayed",22,"#b0c1cc");continue
        m=e["metrics"]["conditions"][condition]
        for i,(k,name,color) in enumerate([("linear","Linear softmax","#e6b181"),("mlp","Neural network","#70d9c1")]):
            y=285+i*130;v=m[k]
            txt(l+25,y,name,22,color,True)
            txt(r-145,y,f"{v['accuracy']:.2%}",24,color,True)
            d.rounded_rectangle((l+25,y+42,r-25,y+62),5,fill="#314957")
            d.rounded_rectangle((l+25,y+42,l+25+(610*v["accuracy"]),y+62),5,fill=color)
            txt(l+25,y+76,f"NLL {v['nll']:.3f}   |   ECE {v['ece_10']:.3f}",20,"#b0c1cc")
        pair=m["paired"];txt(l+25,580,f"MLP-only correct: {pair['candidate_only']}",20)
        txt(l+25,615,f"Linear-only correct: {pair['baseline_only']}",20)
        delta=(m["mlp"]["accuracy"]-m["linear"]["accuracy"])*100
        txt(l+25,651,f"MLP accuracy delta: {delta:+.2f} percentage points",19,"#e6b181" if delta<0 else "#70d9c1")
    if stage==3:
        txt(40,730,"2 fresh executions / 5 identical output fingerprints / independent metric audit passed",26,"#82d7c7",True)
        txt(40,777,"Candidate wins on clean data but loses accuracy and calibration under occlusion.",23,bold=True)
    txt(40,850,"Real handwriting data; synthetic occlusion. No frontier-model or production-readiness claim.",18,"#b0c1cc")
    return im
with TemporaryDirectory() as td:
    for stage in range(1,4):
        im=frame(stage)
        for j in range(16):im.save(Path(td)/f"{(stage-1)*16+j:04d}.png")
    frame(3).save(ROOT/"docs/optdigits.png")
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-framerate","8","-i",str(Path(td)/"%04d.png")]
    subprocess.run(cmd+["-vf","scale=1200:-2","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(ROOT/"docs/optdigits.mp4")],check=True)
    subprocess.run(cmd+["-filter_complex","scale=960:-2,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse","-loop","0",str(ROOT/"docs/optdigits.gif")],check=True)
print("48 frames from audited metrics")

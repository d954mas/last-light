"""Mix compatible CC0 heel and sole layers from the source files in footsteps.json."""
from pathlib import Path
import sys, subprocess, hashlib, json
import numpy as np

src=Path(sys.argv[1])
out=Path(__file__).resolve().parents[2]/'assets/audio/music'
rate=24000
count=round(rate*.4)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def layer(name,pitch,low,high,delay):
    filters=f'aresample={rate},asetrate={round(rate*pitch)},aresample={rate},highpass=f={low},lowpass=f={high}'
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(src/name),'-af',filters,'-ac','1','-f','f32le','-'])
    x=np.frombuffer(pcm,dtype='<f4')
    x=x/max(.0001,np.abs(x).max())
    onset=np.argmax(np.abs(x)>.028)
    x=x[max(0,onset-50):]
    return np.pad(x,(int(delay*rate),count))[:count]

renders={}
for i in range(6):
    wood=i<3
    sole=layer(f'footstep_carpet_{1+i%2}.mp3',(.75,.82,.89,.8,.9,.78)[i],125,2650,.006+.011*(i%3))
    heel=layer(f'wood0{1+i%3}.ogg',(.93,1.01,.91,1.07,1.19,1.14)[i],54,1450 if wood else 640,0)
    step=heel*(.53 if wood else .30)+sole*(.108 if wood else .164)
    if wood:
        step+=.09*layer(f'footstep_carpet_{3+i%2}.mp3',.72+.08*i,170,2400,.049)
    else:
        step+=.20*layer('stone01.ogg',.74+.092*(i-3),180,3200,.004)
    step*=np.clip((.39-np.arange(count)/rate)/.12,0,1)
    output=out/(('step' if i==0 else f'step{i}')+'.mp3')
    subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(rate),'-ac','1','-i','-','-c:a','libmp3lame','-b:a','80k',str(output)],input=step.astype('<f4').tobytes(),check=True)
    renders[output.name]=sha(output)
sources=[]
for author,url,names in [
    ('TinyWorlds','different-steps-on-wood-stone-leaves-gravel-and-mud',['wood01.ogg','wood02.ogg','wood03.ogg','stone01.ogg']),
    ('rubberduck','100-cc0-sfx-2',[f'footstep_carpet_{j}.mp3' for j in range(1,5)])]:
    sources.append(dict(author=author,source='https://opengameart.org/content/'+url,sha256={name:sha(src/name) for name in names}))
(out/'footsteps.json').write_text(json.dumps(dict(origin='adapted',license='CC0-1.0',sources=sources,
    upstream=['sfx100v2_footstep_02.ogg','sfx100v2_footstep_01.ogg','sfx100v2_footstep_wood_03.ogg','sfx100v2_footstep_wood_04.ogg'],
    provenance='Pitch, filtering and heel/sole layering in tools/authoring/steps.py. rubberduck files are 24 kHz MP3 conversions.',sha256=renders),indent=2)+'\n')

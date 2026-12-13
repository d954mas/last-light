"""Synthesize looping wind, surf and a small two-stroke engine at the helm."""
import hashlib, json, subprocess
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[2] / 'assets/audio/music'
root.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(319)
rate = 44100
meta = {}
def noise(t, low, high):
    f = np.fft.rfftfreq(t.size, 1/rate)
    s = np.fft.rfft(rng.standard_normal(t.size))
    y = np.fft.irfft(s * np.exp(-((f/high)**2+(low/(f+.01))**2)))
    return y/y.std()

def save(name, channels):
    data = np.stack(channels,axis=1)
    path = root / (name+'.mp3')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar',str(rate),'-ac','2','-i','-',
                    '-c:a','libmp3lame','-b:a','160k','-write_xing','1',str(path)],
                   input=np.tanh(data).astype('<f4').tobytes(),check=True)
    meta[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()

t = np.arange(rate*22)/rate
gust = 1+.33*np.sin(t*2*np.pi*3/22)+.21*np.sin(t*2*np.pi*5/22)
base = noise(t,32,135)*.081*gust
def sea():
    swell = np.maximum(0,noise(t,.13,.49))
    spray = noise(t,230,2400)*(.018+.06*swell)
    return base + spray + noise(t,66,480)*(.055+.051*swell) + noise(t,2700,11000)*.029*gust
save('gale',[sea(),sea()])
t = np.arange(rate*4)/rate
cycle = 2*np.pi*32*t+.22*np.sin(t*3*np.pi)+.025*noise(t,3,20)
motor = sum(.19/i**.85*np.sin(i*cycle+.35*i*i) for i in range(1,14))
save('idle',[motor+.034*noise(t,100,1000) for _ in range(2)])
t=np.arange(rate*7)/rate
rumble = noise(t,30,96)*np.exp(-t*.47)*.48
def thunder():
    y=rumble+noise(t,40,280)*np.exp(-t*.79)*.34+noise(t,100,2200)*np.exp(-t*4)*.12
    return y*np.minimum(1,t*38)*np.minimum(1,(7-t)*3)
save('thunder',[thunder(),thunder()])
t=np.arange(rate*5)/rate
phase=np.cumsum((61+34*np.exp(-((t-1.3)**2)*1.4)+3*np.sin(t*4)+1.3*noise(t,.5,3))*2*np.pi/rate)
envelope=np.minimum(1,t*2.3)*np.exp(-.44*t)*np.minimum(1,(5-t)*1.2)
voice=envelope*(.45*np.sin(phase)+.21*np.sin(phase*2.017)+.11*np.sin(phase*3)+.17*noise(t,35,120))
save('call',[voice+.12*noise(t,140,500)*envelope for _ in range(2)])
t=np.arange(int(rate*.44))/rate
sole=noise(t,48,198)*np.exp(-t*17)*.45+noise(t,210,1760)*np.exp(-t*33)*.21
sole+=.14*noise(t,820,5100)*np.exp(-((t-.076)/.044)**2)
save('step',[(1-np.exp(-t*700))*sole for _ in range(2)])
t=np.arange(rate*7)/rate
surge=np.exp(-((t-3.2)/1.85)**2)*np.minimum(1,t*3)*np.minimum(1,(7-t)*4)
save('collapse',[surge*(noise(t,24,79)*.46+noise(t,90,940)*.19+noise(t,1400,5900)*.095) for _ in range(2)])
(root/'origin.json').write_text(json.dumps(dict(origin='authored',license='Original project audio',
    provenance='Original stereo synthesis with NumPy and LAME. No source recordings.',source='../../../tools/authoring/sound.py',sha256=meta),indent=2)+'\n')

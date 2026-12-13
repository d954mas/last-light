"""Periodic wind spectrum for sub-grid slopes and whitecap breakup."""
import numpy as np
from PIL import Image
from pathlib import Path
rng = np.random.default_rng(141)
n = 512
x, y = np.meshgrid(np.fft.fftfreq(n)*n, np.fft.fftfreq(n)*n)
k = np.maximum(0.01, np.hypot(x,y))
def band(peak,spread):
    wind = np.abs((y+0.42*x)/k)
    amplitude = (0.19+wind**2) * k**-1.9 * np.exp(-(peak/k)**2 - (k/spread)**2)
    return np.fft.fft2(rng.normal(size=(n,n))) * amplitude
def encode(field):
    a = np.fft.ifft2(field).real
    return np.clip(127.5 + a*43/a.std(),0,255).astype('uint8')
s = band(5,140)
layers = [encode(1j*x*s), encode(1j*y*s), encode(band(4,100)), encode(band(23,190))]
Image.fromarray(np.stack(layers,axis=-1)).save(Path(__file__).parents[1]/'assets/sea/spectrum.png')

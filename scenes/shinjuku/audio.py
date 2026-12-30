import numpy as np
from pathlib import Path
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
from scipy.ndimage import gaussian_filter1d
from detail import trains,moving
from flight import P as p,right
SR,FPS,DUR=44100,24,577/24
N=int(round(SR*DUR))
TAU=2*np.pi
rng=np.random.default_rng(702)
t=np.arange(N)/SR
out=np.zeros((2,N))
times=np.arange(len(p))/FPS
vel=np.linalg.norm(np.gradient(p,axis=0)*FPS,axis=1)
speed=np.interp(t,times,gaussian_filter1d(vel,3))/100
def noise(a,b,n=N):
 s=sosfilt(butter(3,(a,b),fs=SR,btype='band',output='sos'),rng.normal(size=n))
 return s/s.std()
def osc(f):return np.sin(TAU/SR*np.cumsum(f))
def pulse(x,w):return 1/(1+((t-x)/w)**2)
def gust(rate):
 a=np.arange(0,DUR+1,1/rate)
 return np.interp(t,a,rng.standard_normal(len(a)))
def put(s,pan=0,i=0):
 n=min(len(s),N-i)
 out[0,i:i+n]+=s[:n]*np.sqrt(1-pan)
 out[1,i:i+n]+=s[:n]*np.sqrt(1+pan)
# Wind pressure, turbulent layers at the microphone and diffuse traffic.
urban=np.interp(t,times,np.exp(-(p[:,2]-40)/135))
tunnel=pulse(4.95,.43)
base=noise(36,166)
for ch in range(2):
 for a,b,g,v in [(36,185,.211,2.8),(140,640,.094,4.7),(530,1700,.039,3.4),(1450,7400,.022,1.7)]:
  amp=(.23+.83*speed**1.25+.64*tunnel)*np.exp(.16*gust(v)+.068*gust(v*5))
  out[ch]+=g*amp*(noise(a,b) if a>40 else (.6*base+.64*noise(a,b)))
 out[ch]+=(.28+urban)*(.063*noise(83,490)+.046*noise(420,1650)+.017*noise(1400,5600))
put((noise(48,94)*.26+noise(202,290)*.07)*(tunnel+.36*pulse(10.49,.33)))
for x,d,pan,g in [(4.48,.28,-.69,.24),(5.18,.34,.69,.3),(5.54,.19,-.49,.21),(7.85,.39,.71,.19),(8.98,.43,-.78,.17),(10.48,.28,-.84,.4),(10.75,.22,-.62,.23),(13.17,.43,-.47,.21),(18.65,.47,.76,.2),(20.16,.59,-.8,.14)]:
 e=pulse(x,d)
 whoosh=noise(82,285)+.36*noise(320,860)+.16*noise(1200,4650)
 put(whoosh*e*g,pan)
 put(whoosh*e*g*.29,-pan,int(SR*.049))
# Engines crossing below the turns, with changing radial speed.
for x,pan in [(7.46,.5),(8.78,-.23),(10.96,.61),(11.83,-.51),(12.44,.3),(13.28,.41),(16.96,-.7),(18.45,.56)]:
 u=t-x
 f=rng.uniform(57,87)*(1-.245*u/(u*u+.39)**.5)
 engine=osc(f)+.63*osc(2*f)+.21*osc(3*f)+noise(70,385)*1.2+noise(400,3400)*.48
 put(engine*pulse(x,.7)*.061,pan)
# Spatialize each car of each train from the same spline keys as the picture.
trains()
i=int(12.15*SR);j=int(20.22*SR)
a=t[i:j]
ramp=np.minimum(1,np.minimum(a-a[0],a[-1]-a)*2)
for name,items in moving.items():
 for keys in items:
  xy=np.stack([np.interp(np.arange(577),keys[:,0],v) for v in keys[:,1:4].T],1)
  delta=xy+[0,0,2.5]-p
  dist=np.linalg.norm(delta,axis=1)
  pan=np.interp(a,times,(delta*right).sum(1)/dist)*.83
  vol=np.interp(a,times,(13/np.maximum(12,dist))**1.85)*ramp
  doppler=np.interp(a,times,1-np.gradient(dist)*FPS/343)
  n=len(a)
  axle=(.016*noise(2000,5300,n)+.08*noise(65,195,n)+.052*noise(240,970,n))
  phase=TAU*rng.uniform(1.4,2.8)*np.cumsum(doppler)/SR+rng.uniform(0,TAU)
  clack=(.5+.5*np.sin(phase))**46+(.5+.5*np.sin(phase+1.73))**42
  drive=osc(doppler*rng.uniform(395,575))+.56*osc(doppler*rng.uniform(1060,1390))
  put(vol*(axle*(1.4+3.7*clack)+.041*drive+.042*noise(780,930,n)),pan,i)
for y in range(201,555,39):
 x=np.interp(y,p[336:470,1],times[336:470])
 put(pulse(x,.041)*(.087*noise(140,820)+.031*noise(1200,4200)))
out=sosfilt(butter(2,32,fs=SR,btype='highpass',output='sos'),out)
out*=np.clip(t/.12,0,1)*np.clip((DUR-t)/.52,0,1)
out=np.tanh(out*.54)
out*=.753/np.abs(out).max()
assert out.shape==(2,N) and np.isfinite(out).all() and .01<out.std()<.4 and abs(out).max()<.91
Path('build').mkdir(exist_ok=True)
write('build/audio.wav',SR,(out.T*32767).round().astype(np.int16))

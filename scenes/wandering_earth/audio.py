import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100
DUR=55.375
N=round(SR*DUR)
tau=np.pi*2
rng=np.random.default_rng(806)
mix=np.zeros((2,N))
def span(d):return np.arange(round(d*SR))/SR
def put(t,x,g=1,p=.5):
 i=round(t*SR);a=max(-i,0);b=min(len(x),N-i)
 if b>a:
  y=x[a:b]*g;pan=np.broadcast_to(p,x.shape)[a:b]*np.pi/2
  mix[0,i+a:i+b]+=y*np.cos(pan);mix[1,i+a:i+b]+=y*np.sin(pan)
def env(t,*pairs):return np.interp(t,*np.array(pairs).reshape(-1,2).T)
def noise(t,lo,hi):
 x=sosfilt(butter(3,[lo,hi],btype='bandpass',fs=SR,output='sos'),rng.normal(size=len(t)))
 return x/x.std()
def osc(hz):return np.sin(tau/SR*np.cumsum(hz))
def whoosh(s,d,g,pan,bass=1):
 t=span(d);a=t/d
 shape=np.exp(-abs(a-.39)*9)*(1-a)
 x=noise(t,68*bass,360*bass)+.4*noise(t,540*bass,2400*bass)+1.6*osc((149-103*a)*bass)
 put(s-.39*d,x*shape,g,.5+pan*.46*np.tanh((a-.39)*10))
def strike(s,g,p,rate):
 t=span(2)
 x=noise(t,100,4200)*np.exp(-t*32)
 for i,f in enumerate((54,88,227,379,736,981,1737)):
  x+=np.sin(tau*f*rate*(t+.003*(1-np.exp(-70*t))))*np.exp(-(3+i)*t)/(1+.36*i)
 put(s,x,g,p)
t=span(31)
for side in (.14,.86):
 e=env(t,0,.12,2,.105,4,.075,8,.045,13,.065,17,.11,21,.12,23,.046,25,.052,29,.16,31,0)
 put(0,(noise(t,24,91)+.51*noise(t,105,514)+.15*noise(t,500,4000))*(1+.18*noise(t,.2,1.5))*e,1,side)
t=span(10)
hz=env(t,0,23,1.3,28,2.2,29,3,26,3.9,32,5,27,9,19)*(1+.006*noise(t,1,10))
phase=tau*np.cumsum(hz)/SR
motor=sum(np.sin(phase*i+i**2)/(i**.71) for i in range(1,18))
grit=noise(t,41,480)*(.45+.44*np.cos(phase*2))+.08*noise(t,1350,4200)
put(0,(motor+grit)*env(t,0,.32,1,.34,2.8,.21,4,.22,7,.05,10,0),1,env(t,0,.65,2.6,.74,4,.34,7,.51))
for i in range(46):
 strike(rng.uniform(.2,7.2),rng.uniform(.009,.035),rng.random(),rng.uniform(.75,1.4))
for s,d,g,p,r in [(2.99,1.42,.35,-1,.58),(4.7,1.2,.12,-1,1),(6.6,.88,.11,-1,1.45),(7.48,1.61,.13,1,.9),(9.76,2,.22,-1,.5),(11.38,1.2,.18,-1,1),(12.46,1.6,.19,1,.81),(14.99,1.8,.29,-1,.65),(15.84,1.6,.24,1,.58),(18.32,2,.22,-1,.5),(19.95,.9,.16,1,.78),(21.33,1.9,.21,1,.84),(23.8,3,.11,-1,.4),(29.55,2.6,.37,1,.71),(31,4.2,.14,-1,1.6),(37.8,3.2,.11,-1,.44),(43.32,1.5,.11,-1,.47),(44,1.42,.059,1,.65),(45.35,1.92,.055,-1,.5),(46.4,1.13,.044,1,.9),(47.79,2.27,.092,1,.5)]:
 whoosh(s,d,g,p,r)
for i in range(29):
 s=9.53+i*.31
 strike(s,.042+.12*np.exp(-abs(s-16)*1.9),.54+.21*np.cos(i*.4),rng.uniform(.34,.68))
for s in (3.09,10.2,11.46,15.28,16.05,18.48,20.13,20.86,29.53,43.39,45.64,47.89):
 strike(s,.14 if s<31 else .042,.46,.42)
t=span(17)
amp=env(t,0,0,3,.095,6,.29,7.2,.36,8,.22,10,.12,13,.045,17,0)
freq=env(t,0,42,4,54,7.4,105,7.7,67,10,49,16,24)
for i in range(2):
 put(22,(noise(t,22,134)+.34*noise(t,300,950)+.15*noise(t,1850,5500)+.43*osc(freq*(1+i*.012))+.19*osc(freq*4.002))*amp,1,.23+.54*i)
put(29.42,osc(31+62*np.exp(-span(6)*4))*np.exp(-span(6)*1.4),.54)
for s,d,g,notes in [(0,8,.046,(31,38,50,57)),(5.1,8,.077,(27,39,46,55,60)),(10.6,8,.086,(24,36,43,50,55,63)),(16,9,.10,(26,38,45,53,57,64)),(21.6,8.8,.13,(27,39,46,55,62,67)),(26.7,8,.16,(29,41,48,55,60,65,69)),(29.45,10.4,.18,(31,38,43,53,58,62,70)),(34,7.1,.071,(24,36,48,55,62,67)),(41.8,9,.039,(31,43,50,58)),(46.1,9,.102,(27,39,46,55,62,70)),(49,9,.14,(24,36,43,51,58,62,67)),(52.8,7,.098,(31,38,46,53,57,62))]:
 t=span(d)
 for j,m in enumerate(notes):
  hz=440*2**((m-69)/12)
  for k in range(3):
   phase=tau*hz*(t*(1+rng.normal(0,.002))+.000095*np.sin((26+k)*t+j)+.00038*np.sin(t*2.21+k))+rng.random()*tau
   amp=env(t,0,0,d*.28,1,d*.56,.9,d,0)**1.2
   tone=sum(np.sin(i*phase+.1*i)*(.78**i)/i for i in range(1,10))
   put(s+.04*j,tone*amp,g*(1.22 if m<50 else .64),.18+.34*k)
for s,m in [(24,74),(27,69),(29.5,77),(32,74),(34,67),(47.7,62),(49.2,70),(51.1,67),(53,65)]:
 t=span(6);f=440*2**((m-69)/12)
 put(s,np.exp(-t*.85)*(1-np.exp(-t*52))*(np.sin(tau*f*t)+.32*np.sin(tau*f*2.007*t)+.2*np.sin(tau*f*4.11*t)),.063,.65)
for y in mix:
 t=span(4.2);ir=noise(t,100,6200)*np.exp(-t*2.2)*(1-np.exp(-t*23))
 y+=fftconvolve(y,ir)[:N]*.003
mix=np.tanh(mix*.85)*env(span(DUR),0,.3,.05,1,38,1,40.6,.21,42,.35,43.35,.88,49,1,54.5,.94,DUR,0)
peak=np.max(abs(mix)); assert np.isfinite(peak) and peak>.01 and mix.shape==(2,N)
os.makedirs('build',exist_ok=True)
wavfile.write('build/audio.wav',SR,(mix.T*(.858/peak)*32767).astype(np.int16))

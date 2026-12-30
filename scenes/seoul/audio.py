import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
SR=44100
DUR=673/24
N=round(SR*DUR)
rng=np.random.default_rng(217)
rnd=rng.uniform
pick=rng.choice
tau=2*np.pi
mix=np.zeros((2,N))
def span(d):return np.arange(round(d*SR))/SR
def filt(a,lo,hi):
 return sosfilt(butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),a)
def noise(t,lo,hi):
 x=filt(rng.standard_normal(len(t)),lo,hi)
 return x/np.std(x)
def osc(f):return np.sin(np.cumsum(f)*tau/SR)
def put(start,x,g=1,p=.5):
 i=round(start*SR);l=max(0,-i);u=min(len(x),N-i)
 if l>=u:return
 pan=np.atleast_1d(p)*np.pi*.5
 mix[:,i+l:i+u]+=(x*g*np.array([np.cos(pan),np.sin(pan)]))[:,l:u]
def curve(t,*xy):return np.interp(t,*np.array(xy).T)
def gust(t,hz):
 u=np.arange(-1,t[-1]+1,1/hz)
 return np.interp(t,u,rnd(.23,1.12,len(u)))
t=span(DUR)
wind=curve(t,(0,.61),(3,.69),(4.8,.7),(5.48,1.31),(5.96,1.07),(6.6,1.54),(7.35,1.78),(8.06,1.48),(8.83,.78),(9.8,1.13),(11.54,1.26),(13.7,.64),(14.29,.55),(15.26,1.48),(16.09,1.73),(17.36,.92),(19.7,.73),(21.58,.51),(22.91,.61),(24.15,.92),(25.8,.36),(27.3,.12))
street=curve(t,(0,1),(4.6,.96),(5.62,.17),(6.55,.02),(8.9,.03),(12,.27),(14.24,.42),(16,1),(19.9,1.13),(21.92,.5),(24,.21),(27,.19))
for pan in [.07,.5,.93]:
 mod=gust(t,2.6)*.41+.57
 x=noise(t,53,205)*.043+noise(t,200,997)*.028+noise(t,1140,4820)*.012
 put(0,x*wind*mod*(.64-.3*street),p=pan)
 x=noise(t,64,186)*.049+noise(t,274,490)*.017+noise(t,816,5594)*.026
 put(0,x*(.128+street*.21)*gust(t,1.5),p=pan)
put(0,noise(t,24,81)*wind**1.29*gust(t,8)*.028)
put(0,noise(t,102,260)*.016*(1.27-.38*street))
# Tire spray and engines pass the two sides of the camera
for time,side,g,bus in [(0.35,1,.77,0),(1.19,-1,.78,0),(1.56,1,.71,0),(2.44,-1,1.05,1),(3.32,1,.7,0),(4.07,-1,.8,0),(4.69,1,.76,0),(15.87,-1,.57,0),(16.87,1,.82,1),(17.67,-1,1,0),(18.31,1,.81,0),(18.93,-1,.71,0),(19.76,-1,.8,1),(20.4,1,.59,0),(21.13,-1,.42,0)]:
 u=span(3)-1.5;d=np.sqrt((u*rnd(16,35))**2+3.2**2);a=3.2/d
 f=(53 if bus else rnd(67,129))*(1-.14*np.tanh(5*u))*(1+.016*np.cos(6*u))
 engine=sum(osc(f*j)*g for j,g in [(1,.048),(2,.031),(3,.017),(5,.012),(9,.005)])
 spray=noise(u,483,4924)*.028+noise(u,160,390)*.019+noise(u,3270,8700)*.006
 put(time-1.5,(spray*a+engine*1.45*(a**.83))*np.hanning(len(u)),g,.5+side*.45*a)
# Filtered overlapping speech syllables around the pavements
vowels=[(330,2140,2910),(720,1230,2510),(531,783,2402),(580,1710,2590),(420,1230,2640)]
for j in range(188):
 start=rnd(-.4,4.91) if j<162 else rnd(15.7,19.7)
 a=rnd(.075,.316);u=span(a)
 f=rnd(105,241);v=rnd(-.17,.23)
 phase=np.cumsum(f*(1+v*u/a+.027*np.sin(37*u)))/SR
 voice=(phase%1-.5)+rng.normal(0,.059,len(u))
 x=0
 for bw,F in zip([91,141,225],vowels[rng.integers(5)]):x+=filt(voice,F-bw,F+bw)
 x+=rng.standard_normal(len(u))*.003
 x=x*np.sin(u*np.pi/a)**1.35
 put(start,x,rnd(.025,.19)*(1 if j<162 else .34),rnd(.03,.97))
for time in [.63,2.86,4.33,16.44,19.82]:
 for j in range(3):
  u=span(1.83);f=rnd(370,568)*(1.07-.086*u)
  put(time-.29+j*.047,osc(f)*np.sin(np.pi*u/1.83)**2,rnd(.001,.003),rnd(.19,.85))
for time,pan,f,d in [(.83,.2,409,.18),(1.1,.2,409,.11),(3.71,.83,336,.35),(16.26,.38,391,.46),(18.49,.28,362,.24),(20.06,.77,480,.23),(24.77,.6,310,.34)]:
 u=span(d);x=0
 for hz in [f,f*1.185]:
  for j in range(1,5):x+=osc(j*hz*(1-.061*u))/j
 put(time,x*(1-np.exp(-120*u))*(1-np.exp(-51*(d-u))),.009 if time<21 else .0022,pan)
# Muffled club thumps behind the shops
for time in np.arange(-.18,5,.493):
 u=span(.42);x=osc(49+36*np.exp(-u*36))*np.exp(-8*u)*(1-np.exp(-90*u))
 put(time,x,.094*(.45+.55*np.sin(time*.86)**2),.26)
for time,d,amp in [(5.27,.92,.06),(6.42,.77,.062),(7.34,.62,.077),(7.79,.89,.068),(8.81,.58,.074),(12.79,.9,.06),(14.23,.76,.055),(15.7,1.06,.085),(16.91,.66,.046),(22.89,1.36,.05),(24,1.1,.053)]:
 u=span(d);q=u/d
 x=(noise(u,72,366)+.34*noise(u,862,3684))*np.sin(np.pi*q)**3
 put(time-d*.5,x,amp,q if time<9 else 1-q)
for j in range(211):
 u=span(rnd(.026,.123))
 x=(noise(u,1932,8826)+noise(u,515,2150))*(np.sin(u/u[-1]*np.pi)**1.6)
 put(rnd(7.14,8.13),x,rnd(.001,.009),rnd(.02,.98))
# Short overlapping utterances, changing vowel resonances and consonant noise
for j in range(25):
 at=rnd(-.42,4.81) if j<21 else rnd(16,18)
 pitch=rnd(125,248);pan=pick([.18,.86])+rnd(-.1,.1)
 for k in range(rng.integers(3,7)):
  d=rnd(.09,.24);u=span(d)
  phase=np.cumsum(pitch*(rnd(.86,1.11)+rnd(-.25,.22)*u/d))/SR
  voice=2*(phase%1)-1
  y=0
  for F,bw in zip(vowels[rng.integers(len(vowels))],[75,114,160]):
   y+=filt(voice,F-bw,F+bw)
  y+=.067*noise(u,2020,5410)*np.exp(-38*u)
  put(at,y*np.sin(u/d*np.pi)**.79,rnd(.017,.081)*(1 if j<21 else .35),pan)
  at+=d+rnd(-.03,.07)
for j in range(2):
 u=span(.58);ir=rng.normal(size=len(u))*np.exp(-8*u)
 mix[j]+=fftconvolve(mix[1-j]*street,ir)[:N]*.0021
mix*=np.minimum(np.clip(t/.054,0,1),np.clip((DUR-t)/.42,0,1))
mix=np.tanh(mix*2.81)
peak=np.max(abs(mix))
assert mix.shape==(2,N) and np.isfinite(peak) and .05<peak<=1
os.makedirs('build',exist_ok=True)
wavfile.write('build/audio.wav',SR,(mix.T*(.91*32767/peak)).astype('int16'))

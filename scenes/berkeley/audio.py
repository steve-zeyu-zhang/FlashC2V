import json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,iirpeak,lfilter
from scipy.ndimage import gaussian_filter1d

SR=44100
FPS=24
DUR=577/FPS
N=round(DUR*SR)
t=np.arange(N)/SR
tau=2*np.pi
mix=np.zeros((2,N))
rng=np.random.default_rng(941)
U=rng.uniform
span=lambda d:np.arange(round(SR*d))/SR
fly=json.load(open('out/camera.json'))
p=np.array([f['position'] for f in fly])
v=gaussian_filter1d(np.linalg.norm(np.gradient(p,axis=0),axis=1)*FPS,4)
def sync(a):return np.interp(t,np.arange(len(a))/FPS,a)
def env(knots):return np.interp(t,*zip(*knots))
def noise(n,lo,hi):
    a=sosfilt(butter(3,[lo,hi],fs=SR,btype='band',output='sos'),rng.normal(size=n))
    return a/np.std(a)
def scatter(f):
    return np.interp(t,np.arange(0,DUR+1/f,1/f),rng.random(len(np.arange(0,DUR+1/f,1/f))))
def put(x,start,g,pan):
    off=round(SR*start);i=max(0,-off);j=min(len(x),N-off)
    if j>i:
        a=np.asarray(pan)
        if a.ndim:a=a[i:j]
        mix[:,off+i:off+j]+=x[None,i:j]*g*np.sqrt(np.stack((1-a,a))).reshape(2,-1)
speed=sync(v)/48
trees=env([(0,.64),(1,.74),(1.73,1),(2.45,.55),(3.4,.91),(4,.47),(5.05,.76),(7.28,.48),(8.81,.3),(10.51,.15),(13,.018),(23,.023)])
flow=.16+speed**.79
center=noise(N,48,196)*.016+noise(N,201,543)*.0092
for ch in range(2):
    buffets=.58+.5*scatter(3.72)+.227*scatter(13.4)
    wind=noise(N,39,111)*.019+noise(N,95,643)*.014+noise(N,500,2450)*.0047
    rustle=noise(N,3300,12350)*.006+noise(N,801,4272)*.011
    mix[ch]+=(center+wind*buffets)*flow+rustle*trees*(.52+.657*scatter(12)+.41*scatter(42))
    mix[ch]+=noise(N,83,379)*.0054+noise(N,295,1360)*.00287
# Short air reflections at the gate, canopy, road crossing and corners.
for sec,length,g,pan in [(1.13,.16,.057,.5),(1.69,.47,.022,.09),(2.64,.38,.008,.76),(3.42,.31,.024,.91),(4.96,.36,.023,.16),(5.62,.19,.018,.084),(6.66,.27,.018,.86),(8.18,.47,.02,.37),(9.66,.6,.012,.87),(11.1,.8,.009,.047),(13.21,.71,.011,.848),(15.13,.93,.016,.208),(16.81,.76,.012,.85),(19.17,1.61,.016,.32)]:
    u=span(7*length)-3.5*length;a=u/length
    rush=(noise(len(a),70,189)+.53*noise(len(a),216,915)+.18*noise(len(a),1200,6800))/(1+2.5*a*a)
    put(rush,sec-3.5*length,g,np.clip(pan+.13*np.tanh(a),0,1))
# Distant pairs of short calls.
for start,f,pan,g in [(-.08,2673,.21,.014),(1.88,3207,.625,.014),(3.85,2274,.135,.009),(5.37,3340,.827,.009),(7.415,2540,.325,.008),(10.48,2043,.937,.004),(21.58,2617,.649,.003)]:
    for j in range(int(rng.integers(2,5))):
        d=U(.079,.187);s=span(d);u=s/d
        w=tau*np.cumsum(f*(1.087+U(-.34,.3)*u+.088*np.sin(u*tau*.736)+.015*np.sin(tau*41*s)))/SR
        x=(np.sin(w)+.159*np.sin(2*w))*(np.sin(np.pi*u)**1.567)
        put(x,start,g*U(.55,1),pan);put(x,start+.069,g*.123,1-pan)
        start+=d+U(.032,.119)
# Incoherent vowel formants for voices in the plaza and on the path.
for start,pan,g in [(-.29,.813,.006),(.14,.114,.004),(1.53,.695,.0036),(2.07,.21,.0055),(3.44,.87,.004),(5.26,.32,.0031),(6.48,.828,.0025)]:
    base=U(107,223)
    for j in range(7):
        s=span(U(.121,.297));u=s/s[-1]
        pitch=base*U(.817,1.14)*(1+.072*np.sin(u*4)-.042*u)
        phase=np.cumsum(pitch)/SR
        x=(phase%1-.5)+.032*rng.normal(size=len(s))
        voice=0
        for f0,gain in [(U(312,790),1),(U(805,2176),.56),(U(2232,2921),.136)]:
            voice+=gain*lfilter(*iirpeak(f0,7,fs=SR),x)
        voice=voice/voice.std()*np.sin(np.pi*u)**.79
        put(voice,start,g*U(.51,1.019),pan);start+=len(s)/SR+U(-.051,.156)
# A large bell and its answering strike. Each partial decays independently.
dist=sync(np.linalg.norm(p-[-1.29,6.47,162.88],axis=1))
for hit,f,g in [(13.1,278.1,.042),(15.32,278.1,.052)]:
    u=t-hit-dist/343
    a=u.clip(0)
    tone=np.zeros(N)
    for ratio,amp,decay in [(.499,.57,4.21),(1,.873,3.53),(1.194,.464,2.17),(1.502,.127,1.31),(1.996,1,1.731),(2.517,.242,.98),(2.664,.117,1.4),(3.006,.144,.956),(3.713,.207,.804),(4.164,.082,.531),(5.506,.08,.367),(6.997,.03,.266),(8.127,.015,.23)]:
        phase=tau*ratio*f*a+U(0,tau)
        tone+=amp*(np.sin(phase)+.42*np.sin(phase*(1+U(.00026,.00111))))*np.exp(-a/decay)
    tone+=noise(N,1544,5873)*np.exp(-a*62)*.56
    tone*=(1-np.exp(-a*257))*(22.5/dist)**.94
    put(tone,0,g,.496+.109*np.sin(t*1.43))
    for j in range(21):
        delay=U(.047,.863)
        put(tone,delay,g*.117*np.exp(-delay*2.84),U(.03,.97))
mix*=env([(0,0),(.094,1),(23.37,1),(DUR,0)])
mix=np.tanh(mix*3.16)
peak=np.max(np.abs(mix))
assert .02<peak<=1 and np.all(np.isfinite(mix)) and mix.shape==(2,N)
Path('build').mkdir(exist_ok=True)
wavfile.write('build/audio.wav',SR,(mix.T*(.895*32767/peak)).round().astype('<i2'))

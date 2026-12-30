import numpy as np,json
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
from pathlib import Path
rng=np.random.default_rng(458)
Path('build').mkdir(exist_ok=True)

def sky():
 # Orthographic density volumes in azimuth and elevation coordinates.
 from scipy.ndimage import gaussian_filter
 rng=np.random.default_rng(668)
 w,h=8192,1184
 a=np.arange(w)*2*np.pi/w
 z=(.72-np.arange(h)[:,None]*.8/h)
 light=(.92-.145*np.cos(a)+.102*np.cos(2*a-.48))*np.exp(-z.clip(0)*(6.3+7.42*np.exp(-((a-3.88)/.68)**2)))
 base=np.array([.015,.101,.249])+light[...,None]*[.48,.54,.58]
 # Broad changes in clear sky brightness with bearing and elevation.
 texture=map_coordinates(rng.normal(0,1,(10,40)),np.array(np.broadcast_arrays(1.+z*10,a[None,:]*6.3662)),order=3,mode='grid-wrap')
 base*=1+(.019*texture)[...,None]
 rng=np.random.default_rng(668)
 noise=rng.standard_normal((89,89,89),dtype='f')
 groups=[(.536,.159,128),(.581,.074,94),(.604,.188,181),(.660,.132,134),(.679,.105,80),(.72,.173,143),(.195,.312,161),(.27,.267,123),(.13,.209,130)]
 for i in range(78+len(groups)):
  u=(rng.uniform(0,1)+.018)%1
  alt=.028+.465*rng.random()**3.45
  width=round((72+404*alt)*rng.uniform(.45,1.49))
  if i>=78:u,alt,width=groups[i-78]
  height=round(width*rng.uniform(.29,.53))
  x0=round(w*u)-width//2
  y0=round((.72-alt)*h/.8)-height//2
  y,x=np.mgrid[-1:1:height*1j,-1:1:width*1j].astype('f')
  sigma=rng.uniform(.5,1.19)
  dens=np.zeros((28,height,width),'f')
  lobe=[]
  for j in range(rng.integers(9,19)):
   lu=rng.uniform(-.74,.74)
   radius=rng.uniform(.155,.45)*(1-.72*abs(lu))
   lobe.append((lu,.36-radius+rng.uniform(-.145,.11),rng.uniform(-.42,.42),radius))
  lobe.append((rng.uniform(-.35,.35),-.075,rng.uniform(-.1,.3),rng.uniform(.26,.545)))
  skew=rng.uniform(-.25,.25)
  warp=skew*x+.075*map_coordinates(noise,np.stack([x*3,y*2,x*0+i]),mode='grid-wrap',order=1)
  for k,r in enumerate(np.linspace(-.94,.94,len(dens))):
   field=np.full_like(x,-.8)
   for lu,lv,lz,lr in lobe:
    dist=((x-lu)*1.52)**2+((y+warp-lv)*.85)**2+((r-lz)*.95)**2
    field=np.maximum(field,lr-np.sqrt(dist))
   field=np.minimum(field,.435-y-warp)
   q=np.stack([x*7,(y+warp)*3.5,np.full_like(x,4*r)])
   for level,amp in [(1,.102),(2,.055),(4,.037),(8,.028),(16,.016),(32,.011)]:
    field+=amp*map_coordinates(noise,q*level+i*.7,order=1,mode='grid-wrap')
   dens[k]=np.maximum(0,field*2.72)
  light=np.exp(-gaussian_filter(dens.cumsum(axis=1),(.6,.8,.8))*(16/height))
  light*=np.exp(-np.cumsum(dens,axis=0)*.1)
  absorption=1-np.exp(-dens*sigma)
  illum=np.clip(.22+light*1.10-.10*y,0,1)
  transmission=np.ones_like(x)
  tone=np.zeros_like(x)
  for k in range(len(dens)):
   tone+=transmission*absorption[k]*illum[k]
   transmission*=1-absorption[k]
  fade=min(1.,(.62+alt*4.5))*rng.uniform(.8,1.)
  alpha=fade*gaussian_filter(1-transmission,.57)
  tone=fade*gaussian_filter(tone,.54)
  idx=np.arange(x0,x0+width)%w
  cloud=tone[...,None]*[1,.972,.934]+(alpha-tone)[...,None]*[.075,.073,.128]
  base[y0:y0+height,idx]=base[y0:y0+height,idx]*(1-alpha[...,None])+cloud
 Image.fromarray(np.uint8(255*base.clip(0,1)**(1/2.2))).save('build/day.png')

def cladding():
 im=Image.new('RGB',(1024,2048));pen=ImageDraw.Draw(im)
 for k in range(8):
  y=k*256
  pen.rectangle((0,y,1023,y+255),'#c7c3bc')
  for i in range(8):
   for j in range(2):
    x=i*128;z=y+j*128
    pen.rectangle((x,z,x+127,z+2),'#887c6c')
    p=[14,3,8,20,6,5,1,26][k];q=[22,34,28,30,20,8,32,17][k]
    pen.rectangle((x+p,z+q,x+128-p,z+128-q),'#292e34')
    color=tuple(np.uint8(np.array([64,86,100])*rng.uniform(.65,1.55)))
    pen.rectangle((x+p+3,z+q+6,x+125-p,z+126-q),color)
    for l in range(1,2+k%3):
     u=int(x+p+(128-2*p)*l/(2+k%3))
     pen.rectangle((u,z+q+2,u+2,z+127-q),'#aeb3bd')
    pen.rectangle((x+p,z+126-q,x+128-p,z+128-q),'#f2efe3')
    if k%3==1:pen.rectangle((x,z+103,x+127,z+106),'#6b7379')
 im.save('build/bays.png')

def save(name,V,T,uv,material,rgb):
 # Merge identical points but keep corner UVs at seams.
 v=V[T].reshape(-1,3).copy()
 _,idx,t=np.unique(v.view('V12').ravel(),return_index=True,return_inverse=True)
 np.savez('build/'+name+'.npz',v=v[idx],t=t.reshape(-1,3).astype('i'),uv=uv.astype('f'),m=material.astype('i'),rgb=rgb.astype('f'))
 print(name,len(idx),len(T),flush=True)
def coordinates(v,ids):
 n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
 axis=n[:,[1,0]]*[1,-1]
 axis/=np.linalg.norm(axis,axis=1).clip(.000001)[:,None]
 u=(v[:,:,:2]*axis[:,None]).sum(2)/28
 z=v[:,:,2]/7.15
 # Divide vertical coordinates in the material, after interpolation.
 return np.stack([u,z+ids[:,None]*1000.],2)
def core():
 d=np.load('data/city.npz')
 V,T,uv,m,c,b=map(d.get,('V','T','UV','tex','cls','bld'))
 v=V[T];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
 area=np.linalg.norm(n,axis=1)*.5
 uv=uv[T]
 # Estimate illumination on each wall from sparse samples, independent of triangulation.
 rgb=np.zeros((len(b),3))
 bary=rng.dirichlet([2.,2.,2.],20)
 for k in range(8):
  use=m==k
  im=np.asarray(Image.open('data/atlas_%d.jpg'%k))
  xy=(bary@uv[use]*[8192,-8192]+[0,8192]).astype('i').clip(0,8191)
  rgb[use]=np.mean(im[xy[:,:,1],xy[:,:,0]],axis=1)/255
  del im
 ang=np.rint(np.arctan2(n[:,1],n[:,0])*12/np.pi).astype(int)%24
 face=b*28+np.where(c==0,ang,24+c)
 def average(ids):
  w=(m>=0)*area
  return np.stack([np.bincount(ids,x*w)/np.bincount(ids,w).clip(.01) for x in rgb.T],1)[ids]
 base=average(b*4+c)
 f=average(face)
 gain=(.54/f.mean(1).clip(.23))**1.55
 gain=gain.clip(.84,3.75)
 factor=(f.mean(1)[:,None]/f.clip(.15))**.75
 correction=gain[:,None]*factor
 correction[c!=0]=[1.07,1.08,1.08]
 color=base*1.05
 color=(color*.73+.27*np.array([.61,.60,.58])).clip(.25,.8)**2.2
 un=m<0;walls=un&(c==0)
 roof=un&~walls
 palette=np.array([[.37,.344,.305],[.42,.425,.44],[.30,.305,.304],[.25,.205,.18],[.39,.365,.33],[.27,.295,.32],[.31,.31,.30],[.34,.315,.29]])
 color[un]=palette[b[un]%8]
 color[roof]*=.7
 for id,col in [(10627,[.32,.32,.30]),(11725,[.105,.18,.24]),(11206,[.42,.41,.39]),(16312,[.24,.18,.16]),(17448,[.07,.09,.12])]:
  color[b==id]=col
 m[walls]=8;m[roof]=9
 for k in range(8):
  mask=(b==10627)&(c==0)&(m==k)
  correction[mask]*=[1.59,1.29,1.025]
 # The three long diamond panels use a darker glass backing for the raised lattice.
 panel=(b==11725)&(m==1)&(v[:,:,2].max(1)>100)
 glass=((np.abs(((np.rad2deg(np.arctan2(n[:,1],n[:,0]))+176.6+60)%120)-60)<14)&panel)
 m[glass]=10
 correction[un]=color[un]
 uv[walls]=coordinates(v[walls],b[walls]%8)
 save('city',V,T,uv,m,np.c_[color,correction])
def outskirts():
 d=np.load('data/far_city.npz');V,T,c=map(d.get,('V','T','cls'))
 # Every group has base, walls, roof. Cull only the smallest distant blocks.
 start=np.flatnonzero((c[1:]==0)&(c[:-1]==1))+1
 idx=np.searchsorted(start,np.arange(len(T)),side='right')-1
 x,y,z=V[T[start,0]].T
 h=np.ptp(V[T[start],2],axis=1)
 dist=np.hypot(x,y)
 keep=(h>np.clip((dist-1800)*.005,0,14))&(dist<7700)
 top=V[T[:,0],2]
 sel=keep[idx]&((c==0)|(np.abs(top-z[idx])<.05))&(idx>=0)
 T=T[sel];c=c[sel];idx=idx[sel]
 uv=coordinates(V[T],idx%8)
 palette=np.array([[.29,.29,.29],[.40,.39,.38],[.26,.26,.26],[.25,.21,.18],[.34,.33,.31],[.292,.29,.29],[.24,.24,.25],[.365,.35,.33]])
 color=palette[idx%8]*np.where(c[:,None]==0,1,.72)
 save('horizon',V,T,uv,c,np.c_[color,color])

if __name__=='__main__':
 core()
 outskirts()
 cladding()
 sky()

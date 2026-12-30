import json, numpy as np
from scipy.ndimage import map_coordinates
from scipy.interpolate import CubicSpline
from numpy.linalg import norm
from math import pi
from collections import defaultdict
osm=json.load(open('data/osm.json'))
g=dict(np.load('data/ground.npz'))
def height(xy):
 return map_coordinates(g['z'],((xy[...,::-1]-[g['y0'],g['x0']])/4).reshape(-1,2).T,order=1,mode='nearest').reshape(xy.shape[:-1])
def unit(a):return a/norm(a,axis=-1,keepdims=True).clip(.00001)
def profile(p,spacing):
 s=np.r_[0,norm(np.diff(p,axis=0),axis=1).cumsum()]
 return np.stack([np.interp(np.linspace(0,s[-1],int(s[-1]/spacing)+2),s,v) for v in p.T],1)
def right(p):
 t=unit(np.gradient(p[:,:2],axis=0))
 return np.column_stack([t[:,1],-t[:,0]])
def shift(p,x=0,z=0):
 return p+np.column_stack([right(p)*x,np.broadcast_to(z,(len(p),))])
Z=np.array([0.,0.,1.])
cube=np.array([[x,y,z] for z in [-.5,.5] for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
faces=np.array([[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])
mats={}
pack={}
moving=defaultdict(list)
class Batch:
 def __init__(self):
  self.geo=[];self.size=0
 def add(self,v,t,color):
  if not len(v):return
  ix=mats.setdefault(color,len(mats))
  self.geo.append((v.reshape(-1,3).astype('f'),(t.reshape(-1,4)+self.size).astype('i'),np.full(t.size//4,ix,'i')))
  self.size+=v.size//3
 def box(self,p,size,c,axis=None):
  size=np.asarray(size)
  coords=cube*size[...,None,:]
  if axis is not None:coords=coords@axis
  v=coords+np.asarray(p)[...,None,:]
  self.add(v,np.arange(v.size//24)[:,None,None]*8+faces,c)
 def bar(self,a,b,w,h,c,extra=0):
  a,b=np.broadcast_arrays(a,b)
  d=b-a
  side=np.cross(d,Z)
  side=np.where(norm(side,axis=-1,keepdims=True)<.00001,[1.,0.,0.],unit(side))
  axis=np.stack([side,unit(d),unit(np.cross(side,d))],-2)
  self.box((a+b)*.5,np.stack(np.broadcast_arrays(w,norm(d,axis=-1)+extra,h),-1),c,axis)
 def run(self,p,w,h,c):
  self.bar(p[:-1],p[1:],w,h,c,.025)
 def strip(self,a,b,c):
  v=np.stack([a,b],1)
  self.add(v,np.arange(len(a)-1)[:,None]*2+np.array([0,1,3,2]),c)
 def tube(self,a,b,r,c,k=10):
  a,b=np.broadcast_arrays(a,b);d=unit(b-a);n=np.cross(d,Z)
  n=np.where(norm(n,axis=-1,keepdims=True)<.001,[1,0,0],unit(n))
  u=np.arange(k)[:,None]*2*pi/k
  e=(np.cos(u)*n[...,None,:]+np.sin(u)*np.cross(d,n)[...,None,:])*r
  v=np.concatenate((a[...,None,:]+e,b[...,None,:]+e,np.stack([a,b],-2)),axis=-2)
  i=np.arange(k);j=(i+1)%k
  t=np.vstack((np.stack([i,j,j+k,i+k],1),np.stack([j,i,i*0+2*k,i*0+2*k],1),np.stack([i+k,j+k,i*0+2*k+1,i*0+2*k+1],1)))
  self.add(v,np.arange(v.size//(3*(k*2+2)))[:,None,None]*(k*2+2)+t,c)
 def save(self,name):
  pack.update({name+'_'+k:np.concatenate(part) for k,part in zip(('v','t','m'),zip(*self.geo))})

def rail_z(y):
 return np.interp(y,[0,145,205,258,280,340,372,412,475,560,620,665,720,905],[38.85,39.2,41,42.95,42.82,41.72,41.12,38.44,38.56,39.96,41.82,42.06,40.16,37.98])
def tracks():
 b=Batch()
 rng=np.random.default_rng(31)
 for i,e in enumerate(osm):
  tag=e['tags'];xy=np.array(e['xy'])
  if tag.get('railway')!='rail' or tag.get('tunnel')=='yes' or len(xy)<2:continue
  near=np.any((xy[:,1]>19)&(xy[:,1]<970)&(xy[:,0]>315)&(xy[:,0]<565))
  if not near:continue
  p=profile(xy,4)
  if p[0,1]>p[-1,1]:p=p[::-1].copy()
  p=np.c_[p,rail_z(p[:,1])]
  # Keep separate heights for converging switch tracks.
  p[:,2]+=rng.random()*.018
  b.run(shift(p,z=-1.12),3.38,1.46,'625d57:ballast')
  b.run(shift(p,z=-.4),2.98,.16,'655e57:ballast')
  ties=profile(p,.69)
  a=shift(ties,-1.12,-.245);v=shift(ties,1.12,-.245)
  b.bar(a,v,.23,.16,'8c8478')
  for x in [-.56,.56]:
   b.run(shift(p,x,-.117),.107,.153,'4d392e')
   b.run(shift(p,x,-.027),.082,.058,'babab6:metal')
   if np.mean(p[:,1])<590:
    mid=shift(ties,x,-.148)
    b.bar(mid-(v-a)*.063,mid+(v-a)*.063,.16,.058,'54463e')
  if tag.get('service')=='siding':continue
  b.run(shift(p,z=5.10),.032,.035,'463833')
  wire=shift(p,z=5.33+.51*np.abs(np.sin((p[:,1]-201)*pi/39)))
  b.run(wire,.034,.035,'352f2b')
  b.bar(wire,shift(p,z=5.1),.021,.02,'423537')
 for i,y in enumerate(range(201,765,39)):
  xmin=np.interp(y,[200,300,400,500,660,750],[430,434,423,406,379,378])
  xmax=np.interp(y,[200,300,400,500,660,750],[544,502,477,459,446,449])
  z=rail_z(y)
  a=np.array([xmin,y,z+6.76]);v=np.array([xmax,y,z+6.76])
  for q in [a,v]:
   b.tube(q-Z*8.5,q+Z*1.37,.173,'797773:metal')
   b.box(q-Z*6.6,(.82,.83,.98),'928e82')
   b.box(q+Z*.98,(.45,.43,.12),'918977')
  for k in [-.34,.34]:
   for h in [0,.92]:
    offset=[0,k,h]
    b.bar(a+offset,v+offset,.105,.115,'7b7872:metal')
   zig=np.linspace(a,v,int((xmax-xmin)/1.32))
   zig[:,1]+=k;zig[::2,2]+=.92
   b.run(zig,.084,.098,'686464')
  for q in np.linspace(a,v,int((xmax-xmin)/5.25))[1:-1]:
   b.bar(q,q-1.43*Z,.052,.052,'473a36')
   b.bar(q-Z*.63,q-Z*1.05,.172,.172,'e8ded0')
   b.bar(q-Z*1.43,q+np.array([1.2,0,-1.58]),.045,.043,'514c47')
 for side in (-1,1):
  xp=[435,438,421,410,382] if side<0 else [510,493,475,456,447]
  y=np.arange(260,596,3.)
  p=np.c_[np.interp(y,[260,331,409,488,596],xp),y,rail_z(y)]
  b.run(shift(p,z=-1.64),.31,3.3,'807c76')
  for h in [1.23,.58]:b.run(shift(p,z=h),.074,.072,'827d72:metal')
  b.bar(p,p+1.23*Z,.081,.081,'827d72:metal')
 y=np.arange(225.,695.,2.)
 a=np.interp(y,[240,330,409,488,596,690],[438,438,421,410,382,379]);v=np.interp(y,[240,330,409,488,596,690],[510,493,475,456,447,448])
 z=rail_z(y)-.46
 b.strip(np.c_[a,y,z],np.c_[v,y,z],"544b42:ballast")
 for edge in (a,v):
  b.strip(np.c_[edge,y,z],np.c_[edge,y,z-5.7],"746e68:concrete")
 b.save('Rail')
def coach(name,stripe,cab,powered=False):
 b=Batch()
 silver='b9bfc3:metal';iron='36383a:metal';glass='192830:glass'
 b.box((0,0,.72),(2.5,19.65,.64),iron)
 b.box((0,0,2.14),(2.87,19.42,2.99),silver)
 b.box((0,0,3.69),(2.69,19.35,.22),'9b9d9e:metal')
 b.box((0,0,3.83),(2.38,19.24,.147),'858381:metal')
 for s in (-1,1):
  b.box((s*1.432,0,2.37),(.034,19.24,1.157),glass)
  for y in [-7.1,-2.35,2.35,7.1]:
   b.box((s*1.45,y,2.05),(.054,1.56,2.57),'565657')
   for h in [-.37,.37]:
    b.box((s*1.49,y+h,2.05),(.03,.709,2.47),silver)
    b.box((s*1.507,y+h,2.37),(.02,.46,.87),glass)
  for y in [-8.8,-4.72,0.,4.72,8.8]:
   b.box((s*1.45,y,2.4),(.04,.1,1.29),'495056')
  for z,h in [(1.51,.277),(3.21,.106)]:
   b.box((s*1.45,0,z),(.059,19.4,h),stripe)
  for y in [-6.6,6.6]:
   b.box((0,y,.58),(2.85,3.7,.52),iron)
   for u in (-1.2,1.2):
    b.tube((-.86,y+u,.38),(.86,y+u,.38),.382,iron)
  for x in [.76,1.02,1.19]:
   b.box((s*x,0,3.927),(.035,19.33,.048),'aaa69e:metal')
  b.box((0,s*9.82,2.21),(1.56,.25,2.67),iron)
  for j in range(6):
   b.box((0,s*(2.6+j*1.21),3.927),(1.34,.082,.087),'cccac6:metal')
 b.box((0,0,4.047),(1.83,4.89,.32),'c3c5c3:metal')
 for y in [-1.1,1.1]:
  b.tube((0,y,4.204),(0,y,4.245),.664,'33373a',18)
  for u in np.arange(-.55,.56,.105):
   d=(.63**2-u*u)**.5
   b.box((u,y,4.26),(.037,d*2,.031),'787977:metal')
 if cab:
  b.box((0,9.82,2.13),(2.91,.38,3.02),'e6e8e5')
  b.box((0,10.021,2.69),(2.64,.068,1.66),glass)
  b.box((0,10.021,1.58),(2.91,.096,.38),stripe)
  b.box((0,10.021,.8),(2.7,.36,.66),'65605c')
  b.box((0,10.062,3.16),(.8,.03,.14),'e8732b:lamp')
  for s in [-1,1]:
   b.box((s*1.12,10.07,1.78),(.34,.08,.19),'fff7d3:lamp')
   b.box((s*.92,10.06,2.57),(.049,.046,1.35),iron)
 elif powered:
  for y in (7.1,):
   b.box((0,y,3.99),(1.35,1.38,.14),iron)
   b.bar([0,y+.6,4.04],[0,y-1,4.55],.095,.088,iron)
   b.bar([0,y-1,4.55],[0,y+.44,5.052],.084,.07,iron)
   b.box((0,y+.44,5.047),(1.74,.097,.066),iron)
 b.save(name)
def animate(name,path,s,frames,sign=1):
 d=np.r_[0,norm(np.diff(path,axis=0),axis=1).cumsum()]
 good=np.r_[True,np.diff(d)>.001]
 curve=CubicSpline(d[good],path[good],bc_type='natural')
 p=curve(s)
 v=unit(curve(s,1)*sign)
 moving[name].append(np.c_[frames,p,np.arcsin(v[:,2]),np.unwrap(np.arctan2(-v[:,0],v[:,1]))])
def trains():
 # Centre of lead vehicle at 16 s, signed speed, cars and OSM way order
 for name,paint,y0,speed,n,ways in [
  ('Chuo','f46822',367,-15.1,10,[8959,2476,8331,2548,2543,8950,2533]),
  ('Yamanote','98cf36',543,15.2,11,[2468,2469,2480,2477,2472]),
  ('Saikyo','009d7f',410,10.7,10,[3368,3366,3364,2687,2673,8970,8968]),
  ('Sobu','ffc731',555,-11.6,8,[2467,2465,2549,2553])]:
  parts=[]
  for i in ways:
   p=np.array(osm[i]['xy'])
   if p[0,1]>p[-1,1]:p=p[::-1]
   parts.append(p)
  xy=np.vstack(parts)
  p=np.c_[xy,rail_z(xy[:,1])]
  d=np.r_[0,norm(np.diff(p,axis=0),axis=1).cumsum()]
  f=np.arange(0,577,6)
  s=np.interp(y0,xy[:,1],d)+speed*(f/24-16)
  coach(name,paint,False)
  coach(name+'Cab',paint,True)
  coach(name+'Motor',paint,False,True)
  for j in range(n):
   a=s-j*20.05*np.sign(speed)
   animate(name+('Cab' if j in (0,n-1) else 'Motor' if j%2 else ''),p,a,f,np.sign(speed)*(-1 if j==n-1 else 1))
def vehicle(name,c,bus):
 b=Batch()
 w,l=(2.45,10.6) if bus else (1.78,4.38)
 black='17171a';gl='182934:glass'
 b.box((0,0,.68),(w,l,.78),c)
 b.box((0,0,1.81 if bus else 1.19),(w*.95,l*(.99 if bus else .61),1.57 if bus else .52),gl)
 b.box((0,-.11,2.64 if bus else 1.47),(w*.92,l*(.99 if bus else .49),.135),c)
 if bus:
  b.box((0,0,1.23),(2.48,10.56,.3),'4e894e')
  b.box((0,-1.66,2.89),(1.8,3,.38),'cecbba')
 for u in (-1,1):
  for y in (-l*.32,l*.32):
   x=u*w*.5;z=.44 if bus else .345
   b.tube([x*.82,y,z],[x*1.028,y,z],z,black,8)
  for y in (np.arange(-4.6,5,.99) if bus else [0]):
   b.box((u*w*.475,y,1.9 if bus else 1.19),(.071,.09,1.54 if bus else .54),c)
  b.box((w*.347*u,l*.5,.778),(.34,.044,.163),'f6f4ce:lamp')
  b.box((w*.347*u,-l*.5,.77),(.33,.043,.164),'aa1712')
 b.box((0,l*.5,.56),(.63,.042,.27),black)
 b.save(name)

def streets():
 b=Batch();rng=np.random.default_rng(865)
 cars=['f2f1ed','d2d0cd','454849','1c222c','913636','626b76','fffdfa','bbb7b2','edcb47','d3d7d4']
 for i,c in enumerate(cars):vehicle('Car%d'%i,c,False)
 vehicle('Bus','ebe6d6',True)
 lines={}
 for i,e in enumerate(osm):
  tag=e['tags'];road=tag.get('highway');xy=np.array(e['xy'])
  if road not in ('trunk','primary','secondary','tertiary','primary_link','secondary_link','unclassified','residential','service') or tag.get('tunnel') or len(xy)<2:continue
  main=road not in ('residential','unclassified','service')
  if not main and np.hypot(*(xy[0]-[120,214]))>620:continue
  if tag.get('bridge') or tag.get('layer','0')=='-1':continue
  lanes=int(str(tag.get('lanes','2' if main else '1'))[0]) if str(tag.get('lanes','2')).isnumeric() else 2
  w=lanes*3.03+.49 if main else 3.6
  p=profile(xy,3)
  p=np.c_[p,height(p)+(.19 if main else .12)+rng.uniform(0,.018)]
  path=norm(np.diff(p,axis=0),axis=1).sum()
  lines[i]=(p,w,lanes,path)
  def surface(dx,h=0):
   q=shift(p,dx,h)
   q[:,2]=height(q[:,:2])+p[0,2]-height(p[:1,:2])[0]+h
   return q
  for u in ([-1,1] if main else [1]):
   a=surface(-w*.5 if not main else min(0,w*.5*u));r=surface(w*.5 if not main else max(0,w*.5*u))
   b.strip(a,r,'535358:asphalt' if main else '797777:asphalt')
   if main and path>14:
    b.run(surface((w/2-.22)*u,.032),.135,.037,'d6d3c8')
    b.run(surface((w/2+.02)*u,.055),.25,.2,'aaa79a')
    if path>45 and norm(xy[0]-[130,210])<700:
     q=surface((w/2+.58)*u)[5:-1:11]
     b.bar(q,q+Z*7.37,.123,.145,'666968')
     tips=q+Z*7.66-np.c_[right(p)[5:-1:11]*u*1.6,np.zeros(len(q))]
     b.bar(q+Z*7.37,tips,.104,.133,'6a6e70')
     b.box(tips,(.65,.4,.246),'c3c6c4')
  if main and path>30:
   for k in range(1,lanes):
    q=surface(w*(k/lanes-.5),.04)
    b.bar(q[2:-3:3],q[3:-2:3],.13,.018,'eae3cc' if tag.get('oneway') else 'dc9943')
   if path>90:
    for k in (2,-3):
     x,y=right(p)[k]
     for u in np.arange(-w/2+.58,w/2,.91):
      mid=p[k]+[u*x,u*y,.062];v=np.array([-y,x,0])*1.9
      b.bar(mid-v,mid+v,.45,.033,'dad7ce')
 # Traffic on continuous carriageways, and vehicles queued on shorter streets.
 paths=[[2799,3318],[3393,3400],[1797,7632],[8204,3380,3382,3205],[3391,1054],[2515,8196,8477,3451],[7312,7309]]
 used=set(sum(paths,[]))
 paths.extend([i] for i,(p,w,n,l) in lines.items() if i not in used and l>72 and w>4)
 for ids in paths:
  if not all(i in lines for i in ids):continue
  p=np.vstack([lines[i][0] for i in ids])
  w,n=lines[ids[0]][1:3]
  oneway=osm[ids[0]]['tags'].get('oneway')=='yes'
  near=np.min(norm(p[:,:2]-[145,200],axis=1))<470
  length=norm(np.diff(p,axis=0),axis=1).sum()
  if not near and (length<120 or rng.random()<.38):continue
  for k in range(n):
   q=shift(p,w*((k+.5)/n-.5),.032)
   if not oneway and k>=n/2:q=q[::-1]
   q[:,2]=height(q[:,:2])+.24
   speed=min(rng.uniform(6,12),length*rng.uniform(.31,.59)/24)
   start=rng.uniform(6,23)
   f=np.arange(0,577,12)
   for a in np.arange(start,length-8-24*speed,rng.uniform(22,44) if near else 95.):
    bus=near and rng.random()<.096
    animate('Bus' if bus else 'Car%d'%rng.integers(10),q,a+speed*f/24,f)
 b.save('Streets')
 return lines
def greenery(lines):
 from PIL import Image
 rng=np.random.default_rng(20)
 xy=np.array([e['xy'][0] for e in osm if e['tags'].get('natural')=='tree'])
 # Add crowns at vegetation pixels in the orthophoto.
 ortho=np.asarray(Image.open('data/ortho.jpg').resize((1600,1450))).astype('f')
 r,g,b=ortho.transpose(2,0,1)
 sites=np.argwhere((g>r*1.10)&(g>b*1.003)&(r>25)&(g<143))
 sites=sites[(sites[:,0]%3==0)&(sites[:,1]%3==0)]
 extra=sites[:,::-1]*[2,-2]+[-1499,1499]+rng.uniform(-2,2,sites.shape)
 extra=extra[norm(extra-[0,20],axis=1)<980]
 from scipy.spatial import cKDTree
 lane=np.concatenate([np.c_[p[:,:2],np.zeros(len(p))+w/2] for p,w,n,l in lines.values()])
 dist,idx=cKDTree(lane[:,:2]).query(extra)
 extra=extra[dist>lane[idx,2]+.68]
 xy=np.vstack([xy,extra])
 x,y=xy.T
 yard=(y>20)&(y<800)&(x>np.interp(y,[20,260,380,530,750],[433,430,420,394,364]))&(x<np.interp(y,[20,260,380,530,750],[561,538,482,452,449]))
 xy=xy[~yard]
 p=np.c_[xy,height(xy)-.68]
 b=Batch()
 n=len(p);s=rng.uniform(5.1,11.7,(n,1))
 b.bar(p,p+Z*.8*s,.31,.29,'534333')
 sphere=[]
 for lat in np.linspace(.04,pi-.04,5):
  for a in np.arange(7)*pi*2/7:
   sphere.append([np.sin(lat)*np.cos(a),np.sin(lat)*np.sin(a),np.cos(lat)])
 j=np.arange(28);k=j//7*7+(j+1)%7
 faces=np.stack([j,j+7,k+7,k],1)
 for h in range(4):
  q=p+s*(np.array([np.sin(2.1*h),np.cos(2.1*h),0])*(0 if h==3 else .18)+[0,0,.84 if h==3 else .66])+rng.normal(0,.32,(n,3))
  a=q[:,None,:]+np.array(sphere)*[.221,.221,.314]*s[:,None]*rng.uniform(.73,1.26,(n,35,1))
  palette=['253f1e','365024','3d5929','46632a','344c22','507330','49672b','597432']
  idx=rng.integers(0,6,n)+(2 if h==3 else 0)
  for i,c in enumerate(palette):
   v=a[idx==i]
   b.add(v,faces+np.arange(len(v))[:,None,None]*35,c+':leaf')
 # Loose clusters along the outer canopy, where it crosses a building or pavement.
 near=norm(xy-[115,165],axis=1)<480
 for k in range(7):
  r=rng.uniform(.77,1.17,(near.sum(),1))
  a=rng.uniform(0,2*pi,(near.sum(),1))
  u=np.column_stack([np.cos(a)*.304*r,np.sin(a)*.304*r,rng.uniform(.56,.955,(near.sum(),1))])
  q=p[near]+u*s[near]
  pts=np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1.23],[0,0,-1.]])
  v=q[:,None]+pts*s[near,None]*rng.uniform(.09,.203,(len(q),6,1))
  fan=np.array([[0,1,4,0],[1,2,4,1],[2,3,4,2],[3,0,4,3],[1,0,5,1],[2,1,5,2],[3,2,5,3],[0,3,5,0]])
  b.add(v,fan+np.arange(len(q))[:,None,None]*6,palette[k]+':leaf')
 b.save('Trees')
 print(n,'trees',sum(len(a) for a in moving.values()),'vehicles')
def sections(tri,z):
 segments=[]
 for poly in tri[(tri[:,:,2].min(1)<z)&(tri[:,:,2].max(1)>z)]:
  a,b,c=poly
  points=[p+(q-p)*((z-p[2])/(q[2]-p[2])) for p,q in [(a,b),(b,c),(c,a)] if min(p[2],q[2])<z<max(p[2],q[2])]
  u,v=points
  if np.cross(v-u,Z)@np.cross(b-a,c-a)<0:u,v=v,u
  segments.append((u,v))
 merged=[]
 for a,b in segments:
  for i,(c,d) in reversed(list(enumerate(merged))):
   if unit(b-a)@unit(d-c)<.99975:continue
   if norm(d-a)<.03:a=c
   elif norm(b-c)<.03:b=d
   else:continue
   merged.pop(i)
  merged.append((a,b))
 return merged

def government(t):
 b=Batch();f=Batch()
 cream='c1bbae:concrete';stone='948f86:concrete';silver='babec0:metal'
 # Antenna equipment, fixed to the four faces seen during approach.
 for k,(p,q) in enumerate([
  ((-326.18,19.11),(-311.71,42.49)),((-314.63,-43.1),(-300.16,-20.52)),
  ((-325.05,12.88),(-302.48,-2.44)),((-312.45,-49.79),(-290.12,-65.13))]):
  u=np.r_[unit(np.subtract(q,p)),0]
  n=np.cross(u,Z)*(-1 if k<2 else 1)
  a=np.r_[(np.array(p)+q)*.5,0]
  def xyz(x,h,d):return a+u*x+n*d+Z*h
  def panel(x,h,d,w,H,D,c):
   b.bar(xyz(x-.5*w,h,d),xyz(x+.5*w,h,d),D,H,c)
  panel(0,261.08,.135,17.9,19.63,.26,'252728')
  panel(0,271.8,.46,19.98,1.27,1.15,cream)
  panel(0,271.15,.43,18.58,.19,1.33,'635e58:metal')
  panel(0,250.18,.62,19.95,1.36,1.45,stone)
  for x in (-9.1,9.1):
   panel(x,261,.52,.99,22.35,1.33,cream)
   for z in np.arange(251.37,271,1.48):
    panel(x,z,1.195,.99,.038,.033,'514f4a')
  for x in np.arange(-6.19,6.34,.714):
   offset=.82-.0136*x*x
   panel(x,260.98,offset,.55,20.82,.45,'919291:metal')
   panel(x+.23,260.98,offset+.19,.113,20.97,.287,silver)
  for j,(x,z,r) in enumerate([(-4,266,1.36),(-2,259.2,.98),(4,261,1.36),(3,267.5,.79),(.3,264.1,1.08)]):
   if k==3 and j>1:continue
   rad=r*(1.14 if k<2 else .91)
   bracket=xyz(x,z,1.82)
   for dz in (-1.13,1.13):
    panel(x,z+dz,1.05,1.18,.112,1.23,'484748:metal')
   b.bar(xyz(x,z-2,.25),bracket,.19,.21,'353437:metal')
   b.bar(xyz(x,z+2,.25),bracket,.19,.21,'353437:metal')
   face=unit(n+u*((-1)**j*.34)+Z*.036)
   b.tube(bracket,bracket+face*.362,rad,'b9b8b2:metal',20)
   b.tube(bracket+face*.36,bracket+face*.39,rad*.949,'e4e0d8',20)
 for a,q in sections(t,201.0):
  length=norm(q-a)
  if length<.72:continue
  u=unit(q-a);n=np.cross(u,Z)
  a[2]=q[2]=186.62
  # Narrow parapet and the corner piers of the two wings.
  b.bar(a,q,.30,.38,cream)
  if length>2:
   for v in [a,q]:
    b.bar(v,v+Z*38.68,.23,.23,stone)
  for j in range(10):
   h=j*3.917
   f.bar(a+Z*h+n*.042,q+Z*h+n*.042,.154,.14,cream)
  if max(a[1],q[1])>9 or min(a[1],q[1])<-36:continue
  # Joint covers, stone spandrels and metal surrounds inside the slot.
  cols=max(1,round(length/2.74))
  for j in range(10):
   h=j*3.917+.878
   for v,thick,c in [(h,.28,cream),(h+2.17,.24,stone),(h+1.68,.074,silver)]:
    f.bar(a+Z*v+n*.078,q+Z*v+n*.078,.135,thick,c)
   for col in range(cols):
    mid=a+(col+.5)*u*length/cols+Z*(h+1.05)
    f.bar(mid-Z*.992+n*.071,mid+Z*.99+n*.071,.064,.052,silver)
  for v in np.linspace(a,q,cols+1):
   f.bar(v+n*.124,v+n*.124+Z*39.08,.225,.24,cream)
 # Coping and guardrail along the connecting roof.
 for p,q in [((-317.78,1.47),(-311.82,-29.31)),((-284.48,7.79),(-278.68,-23.31))]:
  edge=np.linspace(np.r_[p,186.45],np.r_[q,186.45],23)
  b.run(edge,.42,.46,stone)
  b.bar(edge,edge+1.27*Z,.067,.072,silver)
  for h in [.66,1.28]:b.run(edge+h*Z,.065,.077,silver)
 b.save('Tocho')
 f.save('WindowTrim')

def cocoon(t):
 b=Batch();f=Batch()
 # Sample the tapered cladding directly on horizontal contours of the supplied tower.
 def side(z,angle):
  seg=sections(t,z)
  u=np.array([-np.sin(angle),np.cos(angle),0])
  n=np.cross(u,Z)
  center=np.array([176.2,221.6,z])
  broad=[p for a,c in seg if np.dot(unit(c-a),u)>.966 and np.dot(a-center,n)>3 for p in (a,c) if p[0]<202 and norm(p-center)<31]
  if not broad:return None
  pts=np.array(broad)
  pts=pts[np.argsort(pts@u)]
  return pts[0],pts[-1],n
 white='e2e4e1:metal'
 for k,angle in enumerate(np.deg2rad([-176.6,-57,65])):
  zvals=np.linspace(44,237.99,149)
  rows=[];zs=[]
  for z in zvals:
   v=side(z,angle)
   if v is not None and norm(v[0]-v[1])>17:
    rows.append(v)
    zs.append(z)
  rows=np.array(rows)
  def surf(t,z,d):
   a,c,n=np.array([[np.interp(z,zs,col) for col in u.T] for u in rows.transpose(1,0,2)])
   return a.T*(1-t[...,None])+c.T*t[...,None]+d*n.T
  def line(x,z):
   valid=(x>=0)&(x<=1)
   if k==0:valid&=((z-212.5)/16.3)**2+((x-.5)/.239)**2>1
   p=surf(x,z,.225)
   use=valid[1:]&valid[:-1]
   if use.any():b.bar(p[:-1][use],p[1:][use],.291,.286,white,.04)
  z=np.linspace(43,238,245)
  for s in [-1,1]:
   for j in range(-31,40):line((j+s*(z-43)/8.38)/6.,z)
  if k==0:
   a=np.linspace(0,2*pi,92)
   b.run(surf(.5+.238*np.cos(a),212.5+16.3*np.sin(a),.286),.38,.37,white)
  for x in [0.,1.]:b.run(surf(z*0+x,z,.25),.35,.34,white)
  for j in range(1,18):f.run(surf(z*0+j/18,z,.047),.071,.066,'818f96:metal')
  z=np.arange(46,237,3.96)
  f.bar(surf(z*0,z,.08),surf(z*0+1,z,.08),.117,.167,'68747b:metal')
 # Continue both families of braces onto the four triangular roof faces.
 for face in t[(t[:,:,2]>250).any(1)]:
  apex=face[face[:,2].argmax()]
  a,c=face[face[:,2]<250]
  n=unit(np.cross(c-a,apex-a))
  if n[2]<0:n=-n
  def brace(a,c):
   for f in np.linspace(0,1,round(norm(a-c)/3.8)+1)[:-1]:
    start=a+f*(c-a)
    end=apex+f*(c-apex)
    b.bar(start+n*.175,end+n*.175,.258,.243,white)
  brace(a,c)
  brace(c,a)
  b.bar(a+n*.173,c+n*.173,.24,.236,white)
 b.save('Cocoon')
 f.save('WindowFrames')
def landmarks():
 d=np.load('data/city.npz')
 v,t,ids=d['V'],d['T'],d['bld']
 government(v[t[ids==10627]].astype(float))
 cocoon(v[t[ids==11725]].astype(float))

def utilities():
 b=Batch()
 rng=np.random.default_rng(312)
 metal='928f87:metal';dark='393736:metal'
 # Cable ducts, access paths and switch cabinets on the untracked strips.
 for way,dx in ((2468,-3.25),(2473,2.5),(8950,3.0),(2479,2.4)):
  xy=profile(np.array(osm[way]['xy']),2)
  if xy[0,1]>xy[-1,1]:xy=xy[::-1]
  xy=xy[xy[:,1]>244]
  p=shift(np.c_[xy,rail_z(xy[:,1])],dx,-.268)
  b.run(p,.4,.228,'85817b:concrete')
  b.run(shift(p,.34,.03),.173,.18,'625c56')
 y=np.arange(510,691,2.)
 x=np.interp(y,[510,540,580,600,630,660,690],[422,418,412,409,406,402,400])
 p=np.c_[x,y,rail_z(y)-.16]
 b.run(p,3.9,.31,'99928a:ballast')
 for k in [-1,1]:
  b.run(shift(p,k*1.8,.225),.16,.24,'beb5a6:concrete')
  b.run(shift(p,k*1.36,.215),.34,.25,'67635c:concrete')
 for j,q in enumerate(p[12:-6:2]):
  q=q+Z*.12
  b.box(q,(1.93,1.65,.36),'8b8378:concrete')
  if j%5==1:continue
  h=rng.uniform(.84,1.84)
  b.box(q+Z*h*.5,(1.35,1.12,h),rng.choice(['d4cdc0','acb4b4','717574','dccfb4'])+':metal')
  b.box(q+Z*h,(1.5,1.27,.09),metal)
  for v in range(4):b.box(q+[0,-.565,h*.41+v*.085],(.87,.031,.036),dark)
 for i,(x,y) in enumerate([(441,278),(458.6,286),(498,299),(437,339),(472.1,352),(450.25,384.75),(423.75,449.5),(444.05,460.75),(420,519),(416,566),(434.3,519.75),(407,637)]):
  q=np.array([x,y,rail_z(y)-.3])
  a=q+Z*(4.6 if i%3==0 else 3.5)
  b.box(q,(.8,1.05,.45),'a7a195')
  b.tube(q,a,.102,'7d7b75:metal',7)
  b.box(a,(.54,.36,1.38),'1e2121')
  for k in range(3):
   mid=a+Z*(k-1)*.38
   c='272525' if k!=i%3 else ['eb4224:lamp','ffb130:lamp','2bfe82:lamp'][k]
   b.tube(mid-[0,.22,0],mid-[0,.257,0],.124,c,9)
   b.box(mid+[0,-.28,.15],(.3,.251,.034),'1b1716')
  b.box(a-Z*1.1,(.43,.09,.37),'e2d9ca')
 for left,right,y in [(443,496,282),(434,488,325),(426,474,379),(417,464,409),(411,458,471),(401,451,516),(393,447,556),(384,445,602)]:
  p=np.array([left,y,rail_z(y)+.012])
  q=np.array([right,y,rail_z(y)+.012])
  b.bar(p,q,.77,.038,'796b60:concrete')
 b.save('Track equipment')

def roofplant():
 b=Batch()
 d=np.load('data/city.npz')
 t=d['V'][d['T']].astype('f')
 ids=d['bld']
 city=np.array([11254,11206,10820,12334,16312,17448,10956,18761,16376,16595,11665,18748,10182,20638,16235,20117,21177,19559,11279,10669,18220,16619])
 mask=np.isin(ids,city)&(d['cls']==1)
 t,ids=t[mask],ids[mask]
 area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]*.5
 rng=np.random.default_rng(253)
 for i in np.flatnonzero((np.ptp(t[:,:,2],axis=1)<.03)&(area>88)&(t[:,0,2]>59)):
  tri=t[i].astype(float);edges=np.roll(tri,-1,axis=0)-tri
  lengths=norm(edges,axis=1)
  r=2*area[i]/sum(lengths)
  if r<2.48:continue
  mid=np.average(np.roll(tri,1,axis=0),axis=0,weights=lengths)
  e=unit(edges[np.argmax(lengths)])
  u=np.cross(Z,e)
  def box(x,y,z,w,l,h,c):
   a=mid+x*u+y*e+z*Z
   b.bar(a-e*l*.5,a+e*l*.5,w,h,c)
  n=max(1,min(5,int(r*.67)))
  for s in range(n):
   y=(s-(n-1)*.5)*2.45
   w=rng.uniform(1.64,2.15)
   box(0,y,.281,w+.38,2.33,.56,'999c97:concrete')
   box(0,y,1.16,w,2.17,1.26,'bfc5c4:metal')
   for sign in [-1,1]:
    box(sign*w*.5,y,1.17,.04,1.98,.9,'585858:metal')
    for z in [.86,1.16,1.46]:box(sign*w*.509,y,z,.045,2.05,.07,'aba8a1:metal')
   p=mid+y*e+Z*1.807
   b.tube(p,p+Z*.116,.707,'474748',12)
   for x in [-.42,-.21,0,.21,.42]:
    box(x,y,1.955,.058,2*(.68**2-x*x)**.5,.044,'ada9a4:metal')
  box(-1.41,0,.59,.5,n*2.25,.54,'9f9c95:metal')
  box(-.84,0,.59,1.21,.5,.48,'a9a8a6:metal')
 # Roof-edge rails on the station's west and east buildings.
 for p,q in [((351.9,131.4,70.5),(364.8,-22.5,70.5)),((391,120.82,79.6),(393,-17.9,79.6)),((401.65,231,70.1),(410.1,271.8,70.1)),((560.9,244.7,69.3),(568.3,143,69.3))]:
  points=np.linspace(p,q,int(norm(np.subtract(p,q))*.52)+2)
  b.run(points,.22,.4,'8f918f:metal')
  b.bar(points,points+Z*1.16,.073,.069,'82807e:metal')
  for h in [.74,1.15]:b.run(points+Z*h,.059,.061,'b8b7b1:metal')
 b.save('Plant')

def build():
 roofplant()
 utilities()
 landmarks()
 tracks()
 trains()
 greenery(streets())
 np.savez('build/details.npz',**pack,**{k+'_motion':np.array(v,dtype='f') for k,v in moving.items()},materials=list(mats))
if __name__=='__main__':build()

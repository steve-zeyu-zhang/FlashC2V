import numpy as np, json
from scipy.interpolate import make_interp_spline
FPS=24
N=577
FOV=85.
# Seconds, easting, northing, height above datum
route=[
(0,-537,-59,229),(1.8,-441,-40,223),(3.5,-358,-24,208),
(4.4,-317,-16,201),(4.94,-297,-11,197),(5.5,-275,-6,192),
(6,-244,4,187),(7,-168,68,175),(8,-77,134,156),(9,25,158,142),
(10,127,182,132),(10.5,177,187,128),(11.3,253,158,121),
(12.4,352,124,116),(13.2,423,137,114),(14,476,184,84),
(14.7,486,232,60),(15.4,478,285,55.5),(16.5,453,371,54.8),
(17.5,433,453,54.7),(18,425,493,57),(18.6,416,541,74),
(19.4,409,610,124),(20.4,415,691,201),(21.6,440,747,264),(22.4,453,761,282),(23,455,763,285)]
# Azimuth from east, elevation, positive bank left
aim=[
(0,11.5,-3.5,0),(1.7,11.6,3,1),(3.5,12,1,-1.5),(4.6,13,-5,0),
(5.25,15.5,-9,4),(6.3,30,-13,17),(7.1,32,-10,6),(8.05,20,-7,-14),
(9,22,-1,-3),(9.85,30,1,-14),(10.4,23,-6,-26),
(11.35,-17,-25,-10),(12.15,-4,-29,13),(13.1,31,-29,32),
(14.1,80,-23,23),(14.9,100,-14,5),(15.9,105,-14,-5),
(17.3,101,-13,-2),(18,100,-6,4),(18.8,111,-6,16),
(19.7,143,-10,26),(20.6,188,-15,20),(21.6,218,-14.5,7),(22.45,226,-13,1),(23,227,-12.8,0)]
def spline(table,vel):
 a=np.array(table)
 return make_interp_spline(a[:,0],a[:,1:],5,bc_type=([(1,vel),(2,[0]*3)],[(1,[0]*3),(2,[0]*3)]))(np.minimum(np.arange(N)/FPS,23))
P=spline(route,[42,8,-4])
Y,E,R=np.deg2rad(spline(aim,[0,1,0])).T
front=np.array([np.cos(Y)*np.cos(E),np.sin(Y)*np.cos(E),np.sin(E)]).T
h=np.array([np.sin(Y),-np.cos(Y),np.zeros(N)]).T
right=h*np.cos(R[:,None])+np.cross(h,front)*np.sin(R[:,None])
mat=np.stack([right,np.cross(right,front),-front],axis=2)
def write(filename,clearance):
 with open(filename,'w') as f:
  json.dump([dict(frame=i,position=p.tolist(),rotation_matrix=m.tolist(),hfov=FOV,clearance=c) for i,(p,m,c) in enumerate(zip(P,mat,clearance))],f,ensure_ascii=False,indent=1)

def check():
 from scipy.spatial import cKDTree
 city,g=np.load('data/city.npz'),np.load('data/ground.npz')
 v,t=city['V'],city['T']
 y,x=np.indices(g['z'].shape)
 ground=np.stack([x*g['step']+g['x0'],y*g['step']+g['y0'],g['z']],2).reshape(-1,3)
 k=x.shape[1]
 a=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
 tri=np.vstack((t,np.stack([a,a+1,a+k+1],1)+len(v),np.stack([a,a+k+1,a+k],1)+len(v)))
 points=np.vstack((v,ground))
 # Bound candidates by triangle circum-boxes and the closest vertex.
 u=points[tri]
 lo,hi=u.min(1),u.max(1)
 center=(lo+hi)*.5
 size=np.linalg.norm(hi-center,axis=1)
 buckets=[]
 for j in range(-1,12):
  ids=np.flatnonzero((size<=2.**j)&((size>2.**(j-1))|(j==-1)))
  if len(ids):buckets.append((2.**j,ids,cKDTree(center[ids])))
 assert max(size)<=2048
 dot=lambda x,y:(x*y).sum(-1)
 clearance=[]
 crossings=[]
 for i,(p,dr,bound) in enumerate(zip(P,np.diff(P,axis=0,append=P[-1:]),cKDTree(points).query(P)[0])):
  r=max(bound,np.linalg.norm(dr))+.001
  ix=np.concatenate([idx[tree.query_ball_point(p,r+s)] for s,idx,tree in buckets])
  delta=np.maximum(0,np.maximum(lo[ix]-p,p-hi[ix]))
  ix=ix[dot(delta,delta)<=r*r]
  A,B,C=u[ix].transpose(1,0,2)-p
  n=np.cross(B-A,C-A)
  nn=dot(n,n)
  inside=nn>1.e-17
  dist=np.full(len(n),np.inf)
  for a,b in ((A,B),(B,C),(C,A)):
   e=b-a
   d=a+e*(-dot(e,a)/np.maximum(1.e-20,dot(e,e))).clip(0,1)[:,None]
   dist=np.minimum(dist,dot(d,d))
   inside &= dot(np.cross(e,a),n)<=0
  dist[inside]=dot(n,A)[inside]**2/nn[inside]
  j=np.argmin(dist)
  clearance.append(float(np.sqrt(dist[j])))
  # Intersect forward segment with triangle planes, then test oriented edges.
  denom=dot(n,dr)
  h=dot(n,A)/np.where(denom!=0,denom,np.inf)
  ray=(denom!=0)&(h>=0)&(h<=1)
  for a,b in ((A,B),(B,C),(C,A)):
   ray &= dot(np.cross(b-a,dr*h[:,None]-a),n)>=0
  if ray.any():crossings.append(i)
 print("crossings",crossings,"min",min(clearance),np.argmin(clearance))
 assert np.all(abs(np.diff(clearance))<=np.linalg.norm(np.diff(P,axis=0),axis=1)+1e-5)
 assert not crossings and all(c>=(2.5 if 96<=i<=144 else 4) for i,c in enumerate(clearance))
 write('out/camera.json',clearance)
if __name__=='__main__':
 check()

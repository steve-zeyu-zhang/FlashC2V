import numpy as np
from mathutils.bvhtree import BVHTree
# Fixed city captures for off-screen specular rays. Azimuth wraps once per tile.
d=np.load('build/city.npz')
v,t=d['v'],d['t']
n=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])
n/=np.linalg.norm(n,axis=1).clip(.00001)[:,None]
tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
sun=np.array([-.26,-.602,.755])
diffuse=(n@sun).clip(0)
w,h=1280,640
alt,az=np.mgrid[:h,:w]
alt=(.5-(alt+.5)/h)*np.pi
az=((az+.5)/w-.5)*2*np.pi
rays=np.stack([np.cos(az)*np.cos(alt),np.sin(az)*np.cos(alt),np.sin(alt)],2).reshape(-1,3)
origins=np.array([[-350,-19,192],[-297,-11,205],[-135,66,159],[-66,182,157],[43,166,157],[139,184,133],[177,183,116],[322,186,92],[473,197,82],[474,325,63],[431,474,69],[420,686,175]],'f')
cast=tree.ray_cast
directions=rays.tolist()
maps=[]
faces=[]
coords=[]
def dot(a,b):return (a*b).sum(1)
# Store barycentric weights to sample the material after facade registration.

a=v[t[:,0]]
u=v[t[:,1]]-a
l=v[t[:,2]]-a
uu,ul,ll=dot(u,u),dot(u,l),dot(l,l)
det=(uu*ll-ul*ul).clip(.0000001)
U=(ll[:,None]*u-ul[:,None]*l)/det[:,None]
L=(uu[:,None]*l-ul[:,None]*u)/det[:,None]
for idx,org in enumerate(origins.tolist()):
 result=np.zeros(len(rays),'f')
 hits=np.full(len(rays),-1,'i')
 points=np.zeros_like(rays,dtype='f')
 for i,ray in enumerate(directions):
  pos,normal,j,dist=cast(org,ray,1750)
  if j is None:continue
  # Upper floors see the sky, low-rise walls see less of it.
  light=(.085+.225*min(1,max(0,(pos.z-33)/100)))
  if diffuse[j]>0 and cast(pos+normal*.04,sun,480)[0] is None:light+=2.7*diffuse[j]
  result[i]=light
  hits[i]=j
  points[i]=pos
 points-=a[hits]
 coords.append(np.stack([dot(U[hits],points),dot(L[hits],points)],1).reshape(h,w,2))
 faces.append(hits.reshape(h,w))
 print(idx,flush=True)
 maps.append(result.reshape(h,w))
np.savez('build/probes.npz',origins=origins,maps=np.stack(maps),rays=rays.reshape(h,w,3).astype('f'),hit=np.stack(faces),coords=np.stack(coords))

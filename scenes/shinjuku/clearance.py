import numpy as np,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector,Euler
from bpy import context as C
camera=json.load(open('out/camera.json'))
p=np.array([c['position'] for c in camera])
d=np.array([c['clearance'] for c in camera])
deps=C.evaluated_depsgraph_get()
def test(tree,x,idx,name):
 for i in idx:
  a=Vector(x[i])
  _,_,_,r=tree.find_nearest(a)
  if r is not None and r<d[i]:d[i]=r
  if i<576:
   v=Vector(x[i+1])-a
   if v.length>0:assert tree.ray_cast(a,v.normalized(),v.length)[0] is None,(name,i)
items={}
for ob in C.scene.objects:
 if ob.type!="MESH":continue
 if ob.animation_data:
  mesh=ob.data.name
  if mesh not in items:items[mesh]=BVHTree.FromObject(ob,deps)
  curves=list(ob.animation_data.action.fcurves)
  centers=np.array([[cu.evaluate(i) for cu in curves[:3]] for i in range(577)])
  idx=np.flatnonzero(np.linalg.norm(p-centers,axis=1)<d+20)
  if not len(idx):continue
  co=np.zeros_like(p)
  for i in np.unique(np.r_[idx,np.minimum(576,idx+1)]):
   co[i]=Euler(tuple(cu.evaluate(int(i)) for cu in curves[3:])).to_matrix().transposed()@Vector(p[i]-centers[i])
  test(items[mesh],co,idx,ob.name)
 else:
  test(BVHTree.FromObject(ob,deps),p,range(577),ob.name)
print('minimum',d.min(),d.argmin(),'rails',d[340:437].min(),d[340:437].argmin()+340,flush=True)
assert np.all(d>=4)
for c,a in zip(camera,d):c['clearance']=float(a)
json.dump(camera,open('out/camera.json','w'),indent=1)

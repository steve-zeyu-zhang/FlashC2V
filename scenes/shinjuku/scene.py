import bpy, numpy as np, json,sys,os
from mathutils import Matrix
from math import radians
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sys.path.insert(0,os.getcwd())
final=sys.argv[-1]=='final'
D=bpy.data
E=sc.eevee
r=sc.render
W,H,FPS,N=1920,1080,24,577
r.engine='BLENDER_EEVEE_NEXT'
r.resolution_x,r.resolution_y,r.fps=W,H,FPS
sc.frame_start,sc.frame_end=0,N-1
def obj(name,data):
 o=bpy.data.objects.new(name,data)
 sc.collection.objects.link(o)
 return o
def geometry(name,V,T):
 me=bpy.data.meshes.new(name)
 me.vertices.add(len(V))
 me.vertices.foreach_set('co',np.asarray(V,dtype='f').ravel())
 n,k=T.shape
 me.loops.add(n*k)
 me.loops.foreach_set('vertex_index',np.asarray(T,dtype='i').ravel())
 me.polygons.add(n)
 me.polygons.foreach_set('loop_start',np.arange(n,dtype='i')*k)
 me.update(calc_edges=True)
 return obj(name,me)
def terrain(name):
 d=np.load('data/'+name+'.npz')
 v,u=np.indices(d['z'].shape)
 elevation=d["z"].copy()
 if name=="far_ground":
  for y,x in np.argwhere(elevation>90):elevation[y,x]=np.median(elevation[max(0,y-3):y+4,max(0,x-3):x+4])
 V=np.stack([d["x0"]+u*d['step'],d['y0']+v*d['step'],elevation],2).reshape(-1,3)
 k=u.shape[1]
 a=np.arange(u.size,dtype='i').reshape(u.shape)[:-1,:-1].ravel()
 T=np.stack([a,a+1,a+k+1,a+k],1)
 if name=='far_ground':
  q=V[a,:2]
  T=T[(q[:,0]<-1520)|(q[:,0]>1660)|(q[:,1]<-1400)|(q[:,1]>1460)]
 return geometry(name,V,T)
cam=sc.camera=obj('Camera',bpy.data.cameras.new('Camera'))
cam.data.clip_start,cam.data.clip_end=.4,20000
cam.rotation_mode='QUATERNION'
q0=None
for c in json.load(open('out/camera.json')):
 f=c['frame']
 cam.data.angle=radians(c['hfov'])
 cam.location=c['position']
 q=Matrix(c['rotation_matrix']).to_quaternion()
 if q0 and q.dot(q0)<0:q.negate()
 cam.rotation_quaternion=q
 q0=q
 for k in ('location','rotation_quaternion'):cam.keyframe_insert(k,frame=f)
sun=obj('Sun',bpy.data.lights.new('Sun','SUN'))
sun.rotation_euler=(radians(37 if final else 24),radians(-19 if final else -12),0)
sun.data.specular_factor=.028 if final else 1.
sun.data.energy=8.6 if final else 3.0
sun.data.color=(1,.94,.85) if final else (1,1,1)
sun.data.angle=radians(.55)
sun.data.shadow_maximum_resolution= .028 if final else .065
E.shadow_pool_size='1024'
E.taa_render_samples=20 if final else 3
r.use_motion_blur=final
r.motion_blur_shutter=.52
E.motion_blur_max=144
E.motion_blur_steps=2 if final else 1
if final:
 sc.view_settings.look='AgX - Very High Contrast'
 E.use_raytracing=True
 E.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
 E.fast_gi_distance=9.
 E.fast_gi_ray_count=4
 E.fast_gi_quality=.75
 E.fast_gi_step_count=12
 E.ray_tracing_options.screen_trace_quality=.74
 E.ray_tracing_options.resolution_scale='2'
 E.ray_tracing_options.trace_max_roughness=.43
 E.ray_tracing_options.screen_trace_thickness=.6
else:
 sc.view_settings.view_transform='Standard'
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.compression=14
r.filepath='build/'+('final' if final else 'layout')+'/f'
def wire(socket,val):
 if isinstance(val,bpy.types.NodeSocket):socket.id_data.links.new(val,socket)
 else:socket.default_value=val
def node(kind,*args,**properties):
 n=tree.nodes.new('ShaderNode'+kind)
 for k,v in properties.items():setattr(n,k,v)
 for k,v in enumerate(args):
  if v is not None:wire(n.inputs[k],v)
 return n.outputs
def math(op,*v):return node('Math',*v,operation=op)[0]
def mul(a,b):return node('VectorMath',a,b,operation='MULTIPLY')[0]
def mix(f,a,b):return node('MixRGB',f,a,b)[0]
def const(r,g,b):return (r,g,b,1)
def picture(file,uv=None):
 im=D.images.load(os.path.abspath(file),check_existing=True)
 return node('TexImage',uv,image=im)[0]
def material(name,color=None,rough=.78,metal=0):
 global tree,bs
 m=D.materials.new(name)
 m.use_nodes=True
 tree=m.node_tree
 bs=tree.nodes['Principled BSDF']
 bs.inputs['Roughness'].default_value=rough if final else 1.
 bs.inputs['Metallic'].default_value=metal if final else 0.
 bs.inputs['Specular IOR Level'].default_value=.35 if final else 0.
 if color is not None:paint(color)
 return m
def paint(c):
 wire(bs.inputs['Base Color'],c)
world=sc.world=D.worlds.new('Midday')
world.use_nodes=True
tree=world.node_tree
if final:
 x,y,z=node('SeparateXYZ',node('TexCoord')['Generated'])
 u=math('MULTIPLY',math('ARCTAN2',x,y),1/(2*np.pi))
 v=math('MULTIPLY_ADD',z,1.25,.1)
 sky=picture('build/day.png',node('CombineXYZ',u,math('MINIMUM',.995,math('MAXIMUM',.005,v)),0)[0])
 white=node('Clamp',math('MULTIPLY_ADD',node('SeparateColor',sky)[0],2.42,-1.12))[0]
 sky=mul(sky,mix(white,const(1.20,1.52,1.77),const(2.47,2.64,2.98)))
 sky=mix(math('LESS_THAN',z,-.022),sky,const(.46,.51,.62))
 amb=const(.367,.410,.498)
else:
 sky=const(.405,.68,.925)
 amb=const(.60,.62,.66)
wire(tree.nodes['Background'].inputs[0],mix(node('LightPath')[0],amb,sky))
def assign(o,mats,ids=None,uv=None,color=None):
 me=o.data
 for m in mats:me.materials.append(m)
 if ids is not None:me.polygons.foreach_set('material_index',np.ascontiguousarray(ids,dtype='i'))
 if uv is not None:
  me.uv_layers.new(do_init=False).data.foreach_set('uv',np.ascontiguousarray(uv,dtype='f').ravel())
 if color is not None:
  a=me.attributes.new('tone','FLOAT_VECTOR','FACE')
  a.data.foreach_set('vector',np.ascontiguousarray(color,dtype='f').ravel())
 me.update()
 return o
def terrain_surface(far):
 name='far_ground' if far else 'ground'
 o=terrain(name)
 m=material(name,(.21,.224,.201,1) if far else (.26,.255,.235,1))
 if final:
  pos=node('NewGeometry')['Position']
  uv=node('VectorMath',mul(pos,(1/24000,1/24000,0) if far else (1/3200,1/2900,0)),(.5,.5,0) if far else (.46875,1400/2900,0),operation='ADD')[0]
  c=picture('build/distant.png' if far else 'data/ortho.jpg',uv)
  if far:
   # Keep detail from the satellite map beyond the last ward meshes.
   fine=mad(noise(mul(pos,(1,1,3.6)),.123),2.19,-.064)
   built=mul(c,fine)
   paint(mul(built,(.145,.145,.145)))
   wire(bs.inputs['Emission Color'],built)
   wire(bs.inputs['Emission Strength'],.73)
   bs.inputs['Specular IOR Level'].default_value=.02
  else:
   grit=noise(pos,2.45,3)
   l=node('RGBToBW',c)[0]
   revised=mul(c,mad(limit(scalar(l,2.1)),.49,.77))
   concrete=mul(revised,(.376,.337,.32))
   paint(mul(mul(concrete,mad(grit,1.29,.36)),cavity(2.8)))
   bump(grit,.036,.42)
 assign(o,[m])
def tone():return node('Attribute',attribute_name='tone')['Vector']
def scalar(a,b):return math('MULTIPLY',a,b)
def mad(a,b,c):return math('MULTIPLY_ADD',a,b,c)
def limit(v):return node('Clamp',v)[0]
def add(a,b):return node('VectorMath',a,b,operation='ADD')[0]
def attr(name):return node('Attribute',attribute_name=name)['Vector']
def noise(p,scale,detail=2):
 t=node('TexNoise',p)[0]
 t.node.inputs['Scale'].default_value=scale
 t.node.inputs['Detail'].default_value=detail
 return t
def bump(h,d,s):
 b=node('Bump',s,d,None,h)[0]
 wire(bs.inputs['Normal'],b)
def cavity(distance):
 occlusion=node('AmbientOcclusion',None,distance,samples=8)['AO']
 return mad(occlusion,.74,.26)
def aerial(i):
 c=mul(picture('data/atlas_%d.jpg'%i),tone())
 x,y,k=node('SeparateXYZ',attr('panel'))
 k=math('ROUND',k)
 # Repeat an 8 by 6 bay tile in each measured local coordinate system.
 u=mad(math('ADD',math('FRACT',scalar(x,1/8)),math('FLOORED_MODULO',k,4)),.25,0)
 v=mad(math('SUBTRACT',math('FRACT',scalar(y,1/6)),math('FLOOR',scalar(k,.25))),.25,.75)
 uv=node('CombineXYZ',u,v,0)[0]
 albedo=picture('build/panels.png',uv)
 maps=picture('build/finish.png',uv)
 maps.node.image.colorspace_settings.name='Non-Color'
 pane,height,blind=node('SeparateXYZ',maps)
 p=node('NewGeometry')['Position']
 wall=math('GREATER_THAN',k,-.5)
 roof=math('LESS_THAN',k,-1.5)
 rooms=node('CombineXYZ',math('FLOOR',x),math('FLOOR',y),k)[0]
 unique=node('TexWhiteNoise',rooms)[0]
 blind=mad(blind,.52,scalar(unique,.48))
 # Expand low contrast in the survey while retaining the colour of graphic panels.
 l=node('RGBToBW',c)[0]
 dark=limit(mad(l,-6.1,1.35))
 c=mul(c,attr('tint'))
 color=node('HueSaturation',.5,1.16,1,1,c)[0]
 lifted=mul(color,mad(limit(scalar(l,2.6)),1.2,.29))
 color=mix(roof,lifted,mul(color,(1.12,1.05,.98)))
 sign=node('Attribute',attribute_name='sign')['Fac']
 hsv=node('SeparateColor',c,mode='HSV')
 ink=scalar(sign,limit(mad(hsv[1],4.,-1.05)))
 poster=node('HueSaturation',.5,2.,1.14,1,c)[0]
 color=mix(ink,color,poster)
 decal=picture('build/graphics.png',node('UVMap',uv_map='decals')[0])
 alpha=decal.node.outputs['Alpha']
 fine=noise(p,10)
 stain=noise(mul(p,(2.8,2.8,.53)),.55)
 grain=mad(fine,1.1,.45)
 faded=mad(limit(scalar(l,2.6)),.24,.88)
 cladding=mul(albedo,scalar(faded,mix(pane,mad(unique,.112,.944),mad(unique,.86,.54))))
 # A minority of rooms have cream shades down. Vary them independently of the tile repeat.
 rooms_lit=scalar(math('GREATER_THAN',unique,.86),scalar(pane,math('LESS_THAN',k,7)))
 cladding=mix(scalar(rooms_lit,.29),cladding,const(.245,.245,.23))
 glass=mix(wall,scalar(dark,.53),pane)
 glass=scalar(glass,math('SUBTRACT',1,roof))
 # Reflected daylight on the shaded sides of city blocks.
 north=node('SeparateXYZ',node('NewGeometry')['Normal'])[1]
 bounce=scalar(limit(mad(north,1.2,.13)),math('SUBTRACT',1,roof))
 c=mix(wall,color,cladding)
 c=mul(c,mix(bounce,const(1,1,1),const(1.41,1.35,1.27)))
 c=mul(c,mix(roof,mad(stain,.255,.87),grain))
 c=mix(alpha,c,mul(decal,mad(stain,.24,.88)))
 glass=scalar(glass,math('SUBTRACT',1,alpha))
 glass=scalar(glass,mad(rooms_lit,-.42,1))
 paint(mul(c,cavity(2.5)))
 wire(bs.inputs['Roughness'],mix(glass,mad(fine,.24,.62),mad(blind,.073,.142)))
 wire(bs.inputs['Specular IOR Level'],mad(glass,.27,.125))
 wire(bs.inputs['Metallic'],scalar(glass,.21))
 bump(mix(wall,mix(roof,l,fine),height),.044,.52)
 # Use parallax-corrected static radiance for offscreen neighbours plus EEVEE screen traces.
 index=math('ROUND',node('Attribute',attribute_name='probe')['Fac'])
 ray=node('TexCoord')['Reflection']
 offset=node('VectorMath',p,attr('origin'),operation='SUBTRACT')[0]
 direction=add(add(ray,mul(offset,(.007,.007,.007))),mul(mad(blind,.052,-.026),(.48,.39,1.)))
 X,Y,Z=node('SeparateXYZ',node('VectorMath',direction,operation='NORMALIZE')[0])
 az=mad(math('ARCTAN2',Y,X),.1588,.5)
 el=mad(math('ARCSINE',Z),.318,.5)
 U=scalar(math('ADD',az,math('FLOORED_MODULO',index,4)),.25)
 V=mad(math('SUBTRACT',el,math('FLOOR',scalar(index,.25))),1/3,2/3)
 env=picture('build/reflections.png',node('CombineXYZ',U,V,0)[0])
 fresnel=node('Fresnel',1.58)[0]
 wire(bs.inputs['Emission Color'],mix(ink,mul(env,(.855,.97,1.04)),poster))
 wire(bs.inputs['Emission Strength'],math('ADD',scalar(scalar(glass,mad(blind,.57,.71)),mad(fresnel,.62,.08)),scalar(ink,.61)))

def buildings(far):
 name='horizon' if far else 'city'
 data=np.load('build/'+name+'.npz')
 o=geometry(name,data['v'],data['t'])
 mats=[]
 if final:
  if not far:
   for i in range(8):
    mats.append(material('Aerial.%d'%i))
    aerial(i)
   fields=np.load('build/materials.npz')
   for key in ('probe','sign'):
    a=o.data.attributes.new(key,'FLOAT','FACE')
    a.data.foreach_set('value',fields[key])
   for name,key in [('panel','layer'),('tint','tint'),('origin','origin')]:
    a=o.data.attributes.new(name,'FLOAT_VECTOR','CORNER' if name=='panel' else 'FACE')
    a.data.foreach_set('vector',fields[key].ravel())
  mats.append(material('Apartment walls',rough=.62))
  x,y,_=node('SeparateXYZ',node('TexCoord')['UV'])
  k=math('ROUND',math('MULTIPLY',y,.001))
  z=math('MULTIPLY',math('ADD',k,math('FRACT',y)),.125)
  bays=picture('build/bays.png',node('CombineXYZ',x,z,0)[0])
  paint(mul(mul(bays,tone()),(1.29,1.41,1.59) if far else (1.71,1.63,1.53)))
  mats.append(material('Gravel roof'))
  pos=node('NewGeometry')['Position']
  gravel=noise(pos,11)
  palette=(.55,.612,.71) if far else (.65,.66,.64)
  paint(mul(mul(tone(),palette),mad(gravel,1.7,.15)))
  bump(gravel,.026,.48)
  if not far:mats.append(mats[1])
  assign(o,mats,data['m'],data['uv'],data['rgb'][:,3:])
  if not far:
   o.data.uv_layers.new(name='decals',do_init=False).data.foreach_set('uv',fields['decal'].ravel())
   o.data.uv_layers[0].active_render=True
   o.data.uv_layers.active_index=0
 else:
  mat=material('Masonry')
  paint(tone())
  assign(o,[mat],color=data['rgb'][:,:3])
terrain_surface(True)
terrain_surface(False)
buildings(True)
buildings(False)
def detail_material(label):
 rgb,_,kind=label.partition(':')
 col=tuple((int(rgb[k:k+2],16)/255)**2.2 for k in (0,2,4))
 rough,metal={'metal':(.4,.46),'glass':(.18,.43)}.get(kind,(.79,0))
 m=material(label,col+(1,),rough,metal)
 if final and kind in ('ballast','asphalt','leaf','concrete'):
  p=node('NewGeometry')['Position']
  tex=node('TexNoise',p)
  tex[0].node.inputs['Scale'].default_value={'ballast':13,'asphalt':3,'leaf':4,'concrete':5}[kind]
  scale={'ballast':4.15,'asphalt':1.23,'leaf':4.62,'concrete':1.64}[kind]
  grain=math('MAXIMUM',.11,math('MULTIPLY_ADD',tex[0],scale,1.-.5*scale))
  factor={'ballast':(1.04,.75,.59),'asphalt':(1.05,1.04,1.),'leaf':(.57,.49,.35),'concrete':(.94,.93,.92)}[kind]
  if kind=='leaf':
   # Fine variation within each crown and darker lower slopes.
   nz=node('SeparateXYZ',node('NewGeometry')['Normal'])[2]
   leaf=noise(p,12,1)
   flecks=limit(mad(leaf,6,-2.74))
   grain=scalar(grain,mad(nz,.49,.98))
   grain=scalar(grain,mad(flecks,1.09,.43))
  else:grain=scalar(grain,cavity(1.8))
  paint(mul(mul(col,factor),grain))
  bump(tex[0],.065 if kind!='leaf' else .38,.6)
  if kind=='leaf':
   bs.inputs['Specular IOR Level'].default_value=.065
   wire(bs.inputs['Roughness'],mad(tex[0],.23,.73))
 if final and rgb=='919291':
  paint((.52,.50,.454,1))
  bs.inputs['Metallic'].default_value=.22
 if final and rgb=='babab6':
  paint((.76,.73,.67,1))
  bs.inputs['Roughness'].default_value=.21
 if final and kind=='lamp':
  bs.inputs['Emission Color'].default_value=col+(1,)
  bs.inputs['Emission Strength'].default_value=2.4
 return m
def details():
 data=np.load('build/details.npz')
 materials=[detail_material(s) for s in data['materials']]
 for k in data.files:
  if not k.endswith('_v'):continue
  label=k[:-2]
  if not final and label.startswith('Window'):continue
  o=geometry(label,data[k],data[label+'_t'])
  ix,m=np.unique(data[label+'_m'],return_inverse=True)
  assign(o,[materials[i] for i in ix],m.ravel())
  if label+'_motion' in data:
   for i,keys in enumerate(data[label+'_motion']):
    ob=obj(label,o.data) if i else o
    for f,x,y,z,tilt,yaw in keys:
     ob.location=(x,y,z)
     ob.rotation_euler=(tilt,0,yaw)
     ob.keyframe_insert('location',frame=f)
     ob.keyframe_insert('rotation_euler',frame=f)
details()

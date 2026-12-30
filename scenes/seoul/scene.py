import bpy,sys,os,numpy as np,json
from math import *
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
W,H,FPS,DUR=1920,1080,24,673/24
N=round(FPS*DUR)
mode=sys.argv[sys.argv.index('--')+1]
final=mode=='final'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='BLENDER_EEVEE_NEXT'
sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.resolution_percentage=100
sc.render.fps=FPS;sc.frame_start=0;sc.frame_end=N-1;sc.render.filepath=os.path.abspath('build/'+mode+'/f')
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.compression=6
sc.eevee.taa_render_samples=1
sc.view_settings.view_transform='Standard'
def obj(n,data):
 o=bpy.data.objects.new(n,data);sc.collection.objects.link(o);return o
cam=sc.camera=obj('Flight',bpy.data.cameras.new('FPV'));cam.data.angle=radians(86);cam.data.clip_start=.25;cam.data.clip_end=24000
cam.rotation_mode='QUATERNION'
flight=np.load('build/flight.npz');pos,rot=flight['p'],flight['R']
frozen=json.load(open('out/camera.json'))
assert np.array_equal(pos,[f['position'] for f in frozen])
assert np.array_equal(rot,[f['rotation_matrix'] for f in frozen]) and all(f['hfov']==86 for f in frozen)
for i,(p,R) in enumerate(zip(pos,rot)):
 cam.location=p;q=Matrix(R).to_quaternion()
 if i and q.dot(prev)<0:q.negate()
 prev=q;cam.rotation_quaternion=q
 for a in ('location','rotation_quaternion'):cam.keyframe_insert(a,frame=i)
world=sc.world=bpy.data.worlds.new('Seoul')
grid=np.load('build/grid.npz');z=grid['z'];x0,y0=float(grid['x']),float(grid['y'])
city=np.load('build/blocks.npz');base=city['base']
B,O,P=[json.load(open('data/'+k+'.json')) for k in ('buildings','osm','places')]
sun=obj('Key',bpy.data.lights.new('Key','SUN'));sun.rotation_euler=(.67,-.56,-.31)
sun.data.energy=.47 if final else 1.45;sun.data.use_shadow=final;sun.data.angle=.03
sun.data.color=(.55,.63,.81) if final else (1,.96,.92)
sc.eevee.taa_render_samples=9 if final else 2
sc.render.use_motion_blur=final;sc.render.motion_blur_shutter=.5
sc.eevee.motion_blur_max=72
if final:
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 sc.view_settings.exposure=.64
 ee=sc.eevee;ee.use_raytracing=True;ee.ray_tracing_method='SCREEN'
 ee.ray_tracing_options.resolution_scale='2';ee.ray_tracing_options.screen_trace_quality=.91
 ee.ray_tracing_options.trace_max_roughness=.62;ee.ray_tracing_options.screen_trace_thickness=.6
 ee.fast_gi_method='AMBIENT_OCCLUSION_ONLY';ee.fast_gi_distance=6.2;ee.fast_gi_quality=.6;ee.fast_gi_ray_count=3;ee.fast_gi_resolution='2'
 ee.shadow_pool_size='1024';ee.use_overscan=True;ee.overscan_size=9
 # Split the same shutter interval on the low pass over Namsan. At the
 # closest approach the camera travels several tree heights per frame.
 if 'probes.py' not in sys.argv:
  def shutter_samples(scene,*args):
   close=169<=scene.frame_current<=193
   scene.eevee.motion_blur_steps=4 if close else 1
   scene.eevee.taa_render_samples=12 if close else 9
  bpy.app.handlers.render_pre.append(shutter_samples)
 sc.use_nodes=True;sc.render.compositor_device='GPU'
 tree=sc.node_tree
 glare=tree.nodes.new('CompositorNodeGlare');glare.glare_type='FOG_GLOW';glare.quality='HIGH'
 for k,val in [('Size',.63),('Strength',.345),('Threshold',1.23),('Smoothness',.38)]:glare.inputs[k].default_value=val
 tree.links.new(tree.nodes.get('Render Layers').outputs[0],glare.inputs[0])
 tree.links.new(glare.outputs[0],tree.nodes.get('Composite').inputs[0])
materials={}
def setin(n,k,v):
 if isinstance(v,bpy.types.NodeSocket):n.id_data.links.new(v,n.inputs[k])
 else:n.inputs[k].default_value=v
def node(m,typ,inputs={},**kw):
 n=m.node_tree.nodes.new('ShaderNode'+typ)
 for k,v in kw.items():setattr(n,k,v)
 for k,v in inputs.items():setin(n,k,v)
 return n
def mathnode(m,op,a,b):return node(m,'Math',{0:a,1:b},operation=op).outputs[0]
def mix(m,a,b,t,op='MIX'):return node(m,'MixRGB',{0:t,1:a,2:b},blend_type=op).outputs[0]
def ramp(m,x,pts):
 n=node(m,'ValToRGB',{0:x});r=n.color_ramp;r.elements.remove(r.elements[1])
 for i,(p,col) in enumerate(pts):
  e=r.elements.new(p) if i else r.elements[0];e.position=p;e.color=(*col,1)
 return n.outputs[0]
def image(m,path,uv=None):
 path=os.path.abspath(path if '/' in path else 'build/'+path+'.png')
 return node(m,'TexImage',{0:uv} if uv else {},image=bpy.data.images.load(path,check_existing=True)).outputs[0]
def mat(name,col,rough=.6,metal=0,power=0,flat=None):
 m=materials[name]=bpy.data.materials.new(name);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF')
 if not final:col=flat or col;metal=0;rough=.85;power=1 if power else 0
 m.diffuse_color=(*col,1);setin(b,'Base Color',(*col,1));setin(b,'Metallic',metal);setin(b,'Roughness',rough)
 if power:
  em=node(m,'Emission',{0:(*col,1),1:power});setin(m.node_tree.nodes['Material Output'],0,em.outputs[0])
  return m,em
 return m,b
def animate(s,pairs):
 for t,v in pairs:s.default_value=v;s.keyframe_insert('default_value',frame=round(t*24))
world.use_nodes=True
back=node(world,'Background')
if final:
 a=node(world,'TexCoord').outputs['Normal']
 alt=mathnode(world,'MULTIPLY',node(world,'SeparateXYZ',{0:a}).outputs[2],-1.)
 sky=ramp(world,alt,[(0,(.085,.094,.157)),(.042,(.035,.052,.108)),(.086,(.018,.03,.072)),(.15,(.011,.02,.049)),(.22,(.006,.013,.032)),(.42,(.004,.009,.023)),(1,(.003,.007,.018))])
 sky.node.color_ramp.interpolation='B_SPLINE'
else:sky=(.024,.064,.167,1)
ambient=(.084,.098,.128,1) if final else (.46,.49,.56,1)
setin(back,0,mix(world,ambient,sky,node(world,'LightPath').outputs[0]))
setin(world.node_tree.nodes['World Output'],0,back.outputs[0])
static=[]
def mesh(n,v,f,m,uv=None,idx=None):
 me=bpy.data.meshes.new(n);o=obj(n,me)
 v=np.asarray(v,'f');f=np.asarray(f,'i')
 a,b=f.shape
 me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
 me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel())
 me.polygons.add(a);me.polygons.foreach_set('loop_start',np.arange(0,f.size,b,dtype='i'))
 for k in ([m] if isinstance(m,str) else m):me.materials.append(materials[k])
 if idx is not None:me.polygons.foreach_set('material_index',np.asarray(idx,'i'))
 if uv is not None:me.uv_layers.new().data.foreach_set('uv',np.asarray(uv,'f')[f].ravel())
 me.update()
 static.append((n,v,f))
 return o
grid=np.load('build/grid.npz');z=grid['z'];x0,y0=grid['x'],grid['y']
def terrain(x,y,z,step,m):
 j,i=np.indices(z.shape)
 k=(j*z.shape[1]+i)[:-1,:-1].ravel()
 a=z.shape[1];f=np.stack([k,k+1,k+a+1,k+a],1)
 mesh('Terrain',np.column_stack([(x+i*step).ravel(),(y+j*step).ravel(),z.ravel()]),f,m)
def h(x,y):
 a=np.clip((x-x0)/5,0,z.shape[1]-1.01);b=np.clip((y-y0)/5,0,z.shape[0]-1.01)
 i,j=np.int32(a),np.int32(b);u=a-i;v=b-j
 return (1-v)*((1-u)*z[j,i]+u*z[j,i+1])+v*((1-u)*z[j+1,i]+u*z[j+1,i+1])
def worldtex(m,scale):
 loc=node(m,'NewGeometry').outputs[0]
 return node(m,'VectorMath',{0:loc,3:scale},operation='SCALE').outputs[0]
def weather(m,b,k,scale=.06):
 if not final:return
 tex=image(m,'wet',worldtex(m,scale))
 r,g,blue=node(m,'SeparateXYZ',{0:tex}).outputs
 if k=='asphalt':
  setin(b,'Base Color',mix(m,(.013,.018,.022,1),(.09,.102,.116,1),g))
  setin(b,'Roughness',node(m,'Math',{0:r,1:.29,2:.071},operation='MULTIPLY_ADD').outputs[0])
  setin(b,'Normal',node(m,'Bump',{'Strength':.31,'Distance':.013,'Height':mix(m,r,g,.16)}).outputs[0])
 else:
  col=tuple(b.inputs['Base Color'].default_value)
  setin(b,'Base Color',mix(m,col,blue,.69,'MULTIPLY'))
mat('dark',(.031,.043,.057),.33,.36,flat=(.125,.142,.167))
mat('metal',(.34,.37,.415),.32,.73,flat=(.39,.4,.43))
mat('stone',(.71,.62,.48));mat('white',(.79,.79,.78),.39)
mat('glass',(.041,.101,.151),.135,.55,flat=(.16,.285,.36));mat('brick',(.58,.235,.118))
mat('red',(.53,.026,.021),.36,.1);mat('green',(.055,.23,.078));mat('bark',(.137,.085,.058))
for k,c,s in [('warm',(1,.51,.18),6),('gold',(1,.62,.25),2.4),('cool',(.64,.84,1),6),('blue',(.024,.225,1),4),('cyan',(.03,.74,1),6),('ruby',(1,.012,.008),11),('head',(.86,.94,1),26),('bulb',(1,.65,.29),18),('mint',(.019,1,.47),6)]:
 mat(k,c,power=s)
for k,col in [('asphalt',(.112,.129,.15)),('roof',(.285,.30,.33)),('paving',(.43,.4,.368)),('earth',(.256,.27,.26)),('park',(.084,.245,.082))]:
 m,b=mat(k,col,.28 if k=='asphalt' else .63,.22 if k=='asphalt' else .05)
 weather(m,b,k,.057 if k!='earth' else .008)
terrain(x0,y0,z,5,'earth')
d=np.load('data/far_ground.npz')
m,b=mat('Horizon',(.14,.24,.16))
if final:
 uv=node(m,'VectorMath',{0:worldtex(m,1/28000),1:(.5,.5,0)},operation='ADD').outputs[0]
 tex=image(m,'data/far_ortho.jpg',uv)
 setin(b,'Base Color',tex)
 setin(b,'Emission Color',image(m,'far',uv));setin(b,'Emission Strength',5.7)
far=d['z'].copy()
jj,ii=np.indices(far.shape);xs=ii*40-14000;ys=jj*40-14000
inside=(abs(xs-131)<2170)&(abs(ys)<3050);far[inside]=h(xs[inside],ys[inside])-8
terrain(-14000,-14000,far,40,'Horizon')
styles=[(.49,.28,.182),(.57,.55,.48),(.29,.38,.46),(.145,.232,.32),(.285,.30,.37),(.66,.255,.105),(.49,.485,.46),(.18,.345,.416),(.33,.26,.205)]
fronts=[]
for i,c in enumerate(styles):
 k='facade'+str(i);fronts.append(k)
 m,b=mat(k,c,.47,.1)
 if final:
  albedo=image(m,'surface'+str(i))
  setin(b,'Base Color',albedo)
rng=np.random.default_rng(41);rnd=rng.uniform;pick=rng.choice
def blocks(d,near):
 v,T,roof,uv=[d[k] for k in ('V','T','cls','UV')]
 if near:
  ids=d['bld'];ht=np.array([b['height'] for b in B])
  style=np.where(ht>30,pick([2,3,4,6,7],len(B)),pick([0,1,6,8],len(B)))
  for i,s in {9349:5,13689:3,13690:6,8337:7,13716:4,10059:3,13712:7,13711:7,13686:2,15172:4,13705:7,8325:6,13715:6,13677:6,10072:3}.items():style[i]=s
  bid=np.zeros(len(v),int);bid[T]=ids[:,None]
  for k,cap in [(9349,17.9),(10059,10)]:
   mask=bid==k
   v[mask,2]=np.minimum(v[mask,2],base[k]+cap)
   uv[mask,1]=np.minimum(uv[mask,1],cap)
  style[3741]=8
  index=style[ids]
  variance=np.random.default_rng(362)
  tint=np.array([[1,.84,.54],[.74,.9,1.04],[1,.72,.62],[.96,.89,.79],[1,.96,.91],[.8,.9,1],[1,.93,.7],[.89,1,.91]],'f')[variance.integers(8,size=len(B))]
  tint*=variance.uniform(.11,1.29,(len(B),1))**1.25
  tint[3741]=[.02]*3
  for k in [13689,13686,13711,13698,13713,13705,15172,15171,8337]:tint[k]*=.62
  tint[13716]=[.53,.43,.31];tint[9349]=[.85,.65,.39]
  tint=tint[bid]
  floors=np.maximum(1,np.rint(ht/3.52))
  for b in B:
   if b['floors'] and b['floors']>0:floors[b['id']]=b['floors']
  pitch=ht/floors
  uv[:,1]/=np.maximum(pitch[bid],2.8)
  uv[:,1]+=rng.integers(16,size=len(B))[bid]
  uv[:,0]=uv[:,0]/np.array([3.65,3.35,4.15,3.3,3.56,3.85,3.15,5.8,3.05])[style[bid]]+rng.integers(32,size=len(B))[bid]
 else:
  index=np.full(len(T),2);uv*=.29;tint=np.broadcast_to([.68,.49,.34],(len(v),3))
 uv/=[32,16]
 o=mesh('Seoul' if near else 'Beyond',v,T,fronts+['roof'],uv,np.where(roof,9,index))
 if final:o.data.attributes.new('Tint','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.array(tint,'f').ravel())
 if final and near:o.data.attributes.new('Height','FLOAT','POINT').data.foreach_set('value',(v[:,2]-base[bid]).astype('f'))
 if final and near:
  # Distances in metres to either jamb and the roof line, without changing the survey mesh.
  quads=T[roof==0][::2,0,None]+np.arange(4)
  span=np.zeros_like(v)
  side=v[quads[:,1],:2]-v[quads[:,0],:2]
  lengths=np.linalg.norm(side,axis=1)
  span[quads[:,[1,2]],0]=lengths[:,None]
  span[quads[:,[0,3]],1]=lengths[:,None]
  span[:,2]=np.maximum(0,base[bid]+ht[bid]-v[:,2])
  o.data.attributes.new('Span','FLOAT_VECTOR','POINT').data.foreach_set('vector',span.ravel())
  accent=np.zeros((len(B),3),'f')
  for j,b in enumerate(B):
   if b['height']>45 and (j%7 in (2,4) or j in (13716,13705,13689,13686)):
    accent[j]=[(.47,.67,1),(1,.68,.32),(1,.83,.61),(.16,.52,1)][j%4]
  o.data.attributes.new('Accent','FLOAT_VECTOR','POINT').data.foreach_set('vector',accent[bid].ravel())
blocks(city,True)
blocks(np.load('data/far_city.npz'),False)
V=[];F=[];MI=[];UV=[]
unituv=((0,0),(1,0),(1,1),(0,1))
def poly(m,points,uv=None):
 k=len(V);n=len(points)
 V.extend(points);UV.extend(uv if uv is not None else [(0.,0.)]*n)
 F.extend((k,k+i,k+i+1) for i in range(1,n-1));MI.extend([m]*(n-2))
def flush(name):
 keys=list(dict.fromkeys(MI));mp={v:i for i,v in enumerate(keys)}
 o=mesh(name,V,F,keys,UV,[mp[i] for i in MI])
 if final and any(k.startswith('facade') for k in keys):o.data.attributes.new('Tint','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.ones(len(V)*3,'f'))
 for a in [V,F,MI,UV]:a.clear()
 return o
def xy(x,y,u,w,a):
 return x+u*cos(a)-w*sin(a),y+u*sin(a)+w*cos(a)
def panel(m,x,y,g,w,d,a=0,uv=unituv):
 l,r=xy(x,y,-w/2,0,a),xy(x,y,w/2,0,a)
 poly(m,[(*l,g),(*r,g),(*r,g+d),(*l,g+d)],uv)
def loft(m,left,right,ends=False):
 n=len(left)
 for i in range(n):
  poly(m,[left[i-1],left[i],right[i],right[i-1]])
 if ends:poly(m,left[::-1]);poly(m,right)
def box(m,x,y,g,w,d,height,a=0):
 c,s=cos(a),sin(a);u,v=c*w*.5,s*w*.5;p,q=-s*d*.5,c*d*.5
 coords=((x-u-p,y-v-q),(x+u-p,y+v-q),(x+u+p,y+v+q),(x-u+p,y-v+q))
 loft(m,[(X,Y,g) for X,Y in coords],[(X,Y,g+height) for X,Y in coords],True)
def loop(x,y,g,r,n,sy=1):
 return [(x+r*cos(t*tau/n),y+r*sy*sin(t*tau/n),g) for t in range(n)]
def cyl(m,x,y,g,r,d,n=12,top=None,sy=1):
 loft(m,loop(x,y,g,r,n,sy),loop(x,y,g+d,r if top is None else top,n,sy),True)
def oval(m,x,y,g,w,d,height,n=8):
 rings=[loop(x,y,g+height*sin(a),w*cos(a),n,d/w) for a in [-1.48,-.57,.35,1.39]]
 for u,v in zip(rings,rings[1:]):loft(m,u,v)
 poly(m,rings[-1])
def beam(m,a,b,r,n=5):
 u=Vector(a);v=Vector(b);d=(v-u).normalized()
 i=d.orthogonal().normalized()*r;j=d.cross(i)
 p=[i*cos(k*tau/n)+j*sin(k*tau/n) for k in range(n)]
 loft(m,[tuple(u+x) for x in p],[tuple(v+x) for x in p],True)
def light(name,where,col,power,r=1):
 if not final:return
 o=obj(name,bpy.data.lights.new(name,'POINT'));o.location=where
 d=o.data;d.use_shadow=False;d.color=col;d.energy=power;d.shadow_soft_size=r
 return d
labels,shops,vertical,generic=json.load(open('build/type.json'))
for i,color in enumerate([(.99,.08,.14),(.09,.87,1),(.99,.62,.07),(.75,.09,.97),(.05,.86,.51),(.12,.26,.99),(.99,.17,.12),(.96,.84,.62)]):mat('label'+str(i),color,power=1)
def atlasmat(k,power):
 m,b=mat(k,(1,.84,.52),power=power)
 if final:setin(b,0,image(m,'type'))
atlasmat('sign',4.6);atlasmat('brand',2.6)
def board(word,x,y,g,w,d,a=0,vert=False,brand=False):
 u,v,color=labels[('|' if vert else '')+word]
 uv=[((u+3+i*506)/4096,1-(v+125-j*122)/4096) for i,j in unituv]
 if vert:uv=uv[1:]+uv[:1]
 idx=['#ff274a','#0cd5ff','#ffba40','#db38ff','#23ffc5','#4069ff','#ff5341','#ffdfae'].index(color)
 m=('brand' if brand else 'sign') if final else 'label'+str(idx if not brand else 7)
 panel(m,x,y,g,w,d,a,uv)
def led(k,lg):
 m,e=mat(k,(1,.014,.16) if lg else (.055,.27,1),power=2.65)
 uv=node(m,'TexCoord').outputs['UV']
 if final:
  clock=node(m,'Value').outputs[0];animate(clock,[(0,0),(28,3.14)])
  n=node(m,'TexNoise',{0:uv,'Scale':2.11,'Detail':2.5,'Roughness':.435,'Distortion':.32,'W':clock},noise_dimensions='4D')
  warp=node(m,'VectorMath',{0:n.outputs[1],3:.76},operation='SCALE').outputs[0]
  p=node(m,'VectorMath',{0:uv,1:warp},operation='ADD').outputs[0]
  river=node(m,'TexNoise',{0:p,'Scale':1.27,'Detail':1.35,'Roughness':.35,'W':mathnode(m,'MULTIPLY',clock,.44)},noise_dimensions='4D').outputs[0]
  wave=mathnode(m,'FRACT',mathnode(m,'ADD',mathnode(m,'MULTIPLY',river,3.94),mathnode(m,'MULTIPLY',clock,.75)),0)
  flowing=ramp(m,wave,[(0,(.003,.001,.024)),(.043,(.005,.015,.31)),(.112,(.001,.074,1.42)),(.141,(.003,.47,1.91)),(.159,(.19,1.71,2.54)),(.164,(.002,.35,1.6)),(.194,(.014,.019,.39)),(.266,(.002,.001,.037)),(.28,(.09,.008,.495)),(.333,(.52,.002,.98)),(.366,(1.7,.028,.74)),(.405,(.61,.001,.083)),(.47,(.057,.001,.013)),(.48,(.64,.001,.058)),(.57,(1.24,.004,.13)),(.632,(1.77,.12,.009)),(.701,(2.23,.79,.061)),(.72,(3.02,1.69,.49)),(.73,(1.75,.53,.022)),(.769,(1.03,.035,.002)),(.88,(.256,.001,.037)),(.916,(.63,.002,.35)),(.927,(.13,.003,.229)),(1,(.003,.001,.024))])
  flowing=node(m,'Gamma',{0:flowing,1:1.28}).outputs[0]
  flowing=node(m,'VectorMath',{0:flowing,3:.54},operation='SCALE').outputs[0]
  ridge=mathnode(m,'POWER',mathnode(m,'ABSOLUTE',mathnode(m,'SINE',mathnode(m,'MULTIPLY',wave,66.),0),0),15.)
  flute=mathnode(m,'MULTIPLY',ridge,.27)
  flowing=mix(m,flowing,(1.86,1.63,2.,1),flute,'MULTIPLY')
 else:flowing=(.67,.026,.28,1) if lg else (.08,.47,1,1)
 if lg:
  mask=node(m,'Value').outputs[0];animate(mask,[(0,0),(20.92,0),(21,1),(22.958,1),(23.042,0),(28,0)])
  logo=image(m,'lg',uv)
  if final:logo=node(m,'Gamma',{0:logo,1:1.3}).outputs[0]
  flowing=mix(m,flowing,logo,mask)
 setin(e,0,flowing);setin(e,1,1.91 if final else 1)
led('LUUX',True);led('pixels',False)
def ribbon(m,points,g,d):
 dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))];dist/=dist[-1]
 for p,q,u,v in zip(points,points[1:],dist,dist[1:]):
  poly(m,[(*p,g),(*q,g),(*q,g+d),(*p,g+d)],[(u,0),(v,0),(v,1),(u,1)])
mat('taxi',(.995,.27,.014),.26,.38);mat('silver',(.458,.49,.52),.26,.38);mat('denim',(.063,.091,.177))
for source in ('streets.py','landmarks.py','life.py'):
 exec(compile(open(source).read(),source,'exec'))
if final:
 baking='probes.py' in sys.argv
 exec(compile(open('finish.py').read(),'finish.py','exec'))
def check():
 bids=city['bld']
 dist=np.full(N,np.inf);cross=[];near=['']*N
 for name,v,f in static:
  if name=='Terrain' and len(v)==z.size:
   close=np.zeros(len(v),bool)
   for x,y,hgt in pos[::6]:
    a=int((x-x0)/5);b=int((y-y0)/5)
    close.reshape(z.shape)[max(0,b-100):b+101,max(0,a-100):a+101]=True
   f=f[close[f].any(1)]
  tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=f.shape[1]==3)
  for i,p in enumerate(pos):
   hit,n,j,d=tree.find_nearest(p)
   if d is not None and d<dist[i]:
    dist[i]=d;near[i]=name+(' '+str(bids[j]) if name=='Seoul' else '')
   if i:
    seg=Vector(p-pos[i-1])
    if seg.length>0 and tree.ray_cast(pos[i-1],seg.normalized(),seg.length)[0]!=None:cross.append((i,name))
  del tree
 print('Static clearance',dist.min(),'crossings',cross,flush=True)
 from mathutils import Euler
 templates={}
 for o,(_,v,f),name in cars:
  if name not in templates:templates[name]=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
  tree=templates[name]
  fc=list(o.animation_data.action.fcurves)
  xyz=np.array([[c.evaluate(i) for c in fc[:3]] for i in range(N)])
  local=pos-xyz
  for i in range(N):
   local[i]=Euler([c.evaluate(int(i)) for c in fc[3:]]).to_matrix().transposed()@Vector(local[i])
   hit,n,j,d=tree.find_nearest(local[i])
   if d<dist[i]:dist[i]=d;near[i]=name
   if i:
    seg=Vector(local[i]-local[i-1])
    if seg.length and tree.ray_cast(local[i-1],seg.normalized(),seg.length)[0]!=None:cross.append((i,name))
 print('clearance',dist.min(),'crossings',cross,flush=True)
 for i in np.where(dist<4.05)[0]:print(i,round(i/24,3),near[i],round(dist[i],2),pos[i])
 assert not cross and dist.min()>=4
 frozen=json.load(open('out/camera.json'))
 assert np.allclose([f['clearance'] for f in frozen],dist,atol=.0001)
if '-s' in sys.argv and sys.argv[sys.argv.index('-s')+1]=='0':check()
static.clear()

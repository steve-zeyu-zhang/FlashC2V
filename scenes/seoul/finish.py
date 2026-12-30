def bs(k):
 m=materials[k]
 return m,m.node_tree.nodes.get('Principled BSDF')
def projected(m,path,sz):
 a=image(m,path,worldtex(m,1/sz));a.node.projection='BOX'
 return a
def scaled(m,x,f):return mathnode(m,'MULTIPLY',x,f)
def plus(m,x,f):return mathnode(m,'ADD',x,f)
def source(b,key):return b.inputs[key].links[0].from_socket
def floorlight(m):
 uv=node(m,'VectorMath',{0:worldtex(m,1),1:(1/4330,1/6100,0),2:(2000/4330,.5,0)},operation='MULTIPLY_ADD').outputs[0]
 a=image(m,'pools',uv);a.node.extension='CLIP'
 return a
def normal(m,b,t,d,strength):
 setin(b,'Normal',node(m,'Bump',{'Height':t,'Strength':strength,'Distance':d}).outputs[0])
def flood(b,t,power):
 setin(b,'Emission Color',t);setin(b,'Emission Strength',power)
def sampleplan(m,key,origin,scale):
 uv=node(m,'VectorMath',{0:worldtex(m,1),1:(1/scale,1/scale,0),2:(-origin[0]/scale,-origin[1]/scale,0)},operation='MULTIPLY_ADD').outputs[0]
 tex=image(m,key,uv);tex.node.extension='CLIP'
 return tex
m,b=bs('asphalt')
geo=node(m,'NewGeometry').outputs
x,y,z1=node(m,'SeparateXYZ',{0:geo['Position']}).outputs
ita=mathnode(m,'LESS_THAN',y,0)
uv=mix(m,worldtex(m,.05),node(m,'CombineXYZ',{0:scaled(m,y,.05),1:scaled(m,x,-.05)}).outputs[0],ita)
r,p,g=node(m,'SeparateXYZ',{0:image(m,'asphalt',uv)}).outputs
setin(b,'Base Color',mix(m,(.006,.008,.009,1),(.14,.14,.136,1),r))
setin(b,'Roughness',plus(m,.104,scaled(m,p,.23)))
setin(b,'Metallic',.22)
normal(m,b,mix(m,r,g,.25),.021,.57)
flood(b,mix(m,r,floorlight(m),1,'MULTIPLY'),.14)
m,b=bs('avenue')
lamp=source(b,'Emission Color')
asph=image(m,'asphalt',worldtex(m,.052))
tint=mix(m,floorlight(m),asph,.47,'MULTIPLY')
y=node(m,'SeparateXYZ',{0:worldtex(m,1)}).outputs[1]
dive=node(m,'MapRange',{'Value':mathnode(m,'ABSOLUTE',plus(m,y,-1323),0),'From Min':10,'From Max':36,'To Min':.12,'To Max':.74},clamp=True).outputs[0]
farther=node(m,'MapRange',{'Value':node(m,'CameraData').outputs['View Distance'],'From Min':210,'From Max':472,'To Min':1.,'To Max':1.79},clamp=True).outputs[0]
flood(b,mix(m,mix(m,lamp,(1,.63,.27,1),1,'MULTIPLY'),tint,.91,'ADD'),scaled(m,dive,farther))
normal(m,b,asph,.019,.54)
for k in ['paving','roof','earth','park']:
 m,b=bs(k)
 slab,roof,dirt=node(m,'SeparateXYZ',{0:image(m,'slabs',worldtex(m,1/24))}).outputs
 a=slab if k=='paving' else dirt if k=='park' else mix(m,dirt,slab,.68)
 if k=='roof':
  a=image(m,'plant',worldtex(m,1/39))
  accent=image(m,'utility',worldtex(m,1/39))
  lightmap=mix(m,mix(m,a,floorlight(m),.88,'MULTIPLY'),accent,1,'ADD')
  flood(b,lightmap,.71)
  setin(b,'Base Color',mix(m,a,(.63,.7,.76,1),1,'MULTIPLY'))
  setin(b,'Roughness',plus(m,.25,scaled(m,dirt,.66)))
  normal(m,b,a,.16,.74)
  continue
 if k in ('paving','earth'):
  tile=sampleplan(m,'plaza',(-925,1256),256)
  inlay=sampleplan(m,'inlay',(-925,1256),256)
  a=mix(m,a,mix(m,tile,slab,.47,'MULTIPLY'),tile.node.outputs['Alpha'])
  flood(b,mix(m,mix(m,a,floorlight(m),.92,'MULTIPLY'),inlay,1,'ADD'),.78)
 else:flood(b,mix(m,a,floorlight(m),.9,'MULTIPLY'),.127)
 setin(b,'Roughness',plus(m,.206,scaled(m,dirt,.62)))
 setin(b,'Base Color',mix(m,tuple(b.inputs['Base Color'].default_value),a,.94,'MULTIPLY'))
 normal(m,b,a,.044,.46)
for k in ('stone','brick','copper','metal','dark','glass'):
 m,b=bs(k)
 tex=projected(m,'masonry' if k=='brick' else 'slabs',7.8 if k=='brick' else 22.)
 r,a,t=node(m,'SeparateXYZ',{0:tex}).outputs
 c=tuple(b.inputs['Base Color'].default_value)
 setin(b,'Base Color',tex if k=='brick' else mix(m,c,r if k=='stone' else t,.69 if k=='stone' else .31,'MULTIPLY'))
 setin(b,'Roughness',plus(m,.096 if k=='glass' else .212,scaled(m,t,.118 if k=='glass' else .54)))
 normal(m,b,r if k in ('stone','brick') else t,.024 if k in ('stone','brick') else .003,.31)
 if k=='glass':
  setin(b,'Coat Weight',.56);setin(b,'Coat Roughness',.09)
def vec(m,op,a,b=(0,0,0)):
 return node(m,'VectorMath',{0:a,3 if op=='SCALE' else 1:b},operation=op).outputs[0]
def dot(m,a,b):return node(m,'VectorMath',{0:a,1:b},operation='DOT_PRODUCT').outputs[1]
def product(m,a,b):return mix(m,a,b,1,'MULTIPLY')
def reflection(m,warp=None):
 geo=node(m,'NewGeometry').outputs
 d=vec(m,'REFLECT',vec(m,'SCALE',geo['Incoming'],-1),geo['Normal'])
 if warp is not None:
  offset=scaled(m,plus(m,warp,-.41),.034)
  d=vec(m,'ADD',d,node(m,'CombineXYZ',{0:offset,2:scaled(m,offset,.52)}).outputs[0])
 def local(site,pos,span):
  delta=vec(m,'SUBTRACT',geo['Position'],pos)
  r=vec(m,'SCALE',delta,1/span)
  r=vec(m,'MINIMUM',vec(m,'MAXIMUM',r,(-.72,-.72,-.56)),(.72,.72,.56))
  tex=bpy.data.images.load(os.path.abspath('build/'+site+'.exr'),check_existing=True)
  return node(m,'TexEnvironment',{0:vec(m,'ADD',d,r)},image=tex).outputs[0]
 x,y,z1=node(m,'SeparateXYZ',{0:geo['Position']}).outputs
 def fade(x,start,end):
  return node(m,'MapRange',{'Value':x,'From Min':start,'From Max':end},clamp=True).outputs[0]
 city=mix(m,local('crossing',(-866,1707,50),105),local('high',(-880,1852,99),158),fade(z1,48,89))
 city=mix(m,city,local('hotel',(-795,1325,79),85),fade(y,1500,1344))
 env=mix(m,city,local('shops',(513,-2063,61),52),fade(y,-1200,-1950))
 return vec(m,'MINIMUM',env,(3.,3.,3.))
def reflect(m,value,weight,warp=None):
 if baking:return value
 fres=node(m,'Fresnel',{'IOR':1.51}).outputs[0]
 return mix(m,value,reflection(m,warp),scaled(m,weight,plus(m,.08,scaled(m,fres,.65))),'ADD')
for k in fronts:
 m,b=bs(k);i=int(k[-1])
 a=source(b,'Base Color')
 data=image(m,'pane'+str(i));data.node.image.colorspace_settings.name='Non-Color'
 mask,relief,scatter=node(m,'SeparateXYZ',{0:data}).outputs
 tex=projected(m,'slabs',24.)
 r,t,g=node(m,'SeparateXYZ',{0:tex}).outputs
 cover=mix(m,a,t,.49,'MULTIPLY')
 if i in (0,5,8):
  patina=projected(m,'masonry',8.3)
  cover=mix(m,mix(m,cover,patina,.53,'MULTIPLY'),a,mask)
 setin(b,'Metallic',scaled(m,mask,.49))
 rough=mix(m,plus(m,.38,scaled(m,g,.28)),plus(m,.052,scaled(m,scatter,.148)),mask)
 setin(b,'Roughness',rough);setin(b,'Coat Weight',scaled(m,mask,.58));setin(b,'Coat Roughness',.08)
 normal(m,b,plus(m,relief,scaled(m,t,.047)),.055,.58)
 height=node(m,'Attribute',attribute_name='Height').outputs['Fac']
 falloff=ramp(m,scaled(m,height,.05),[(0,(1.,)*3),(.34,(.56,)*3),(1,(0,)*3)])
 side=product(m,floorlight(m),falloff)
 geo=node(m,'NewGeometry').outputs
 tangent=vec(m,'CROSS_PRODUCT',geo['Normal'],(0,0,1))
 view=dot(m,tangent,geo['Incoming'])
 elevation=node(m,'SeparateXYZ',{0:geo['Incoming']}).outputs[2]
 glass=node(m,'TexCoord').outputs['UV']
 grid=vec(m,'MULTIPLY',glass,(32,16,1))
 offset=node(m,'CombineXYZ',{0:scaled(m,view,.245),1:scaled(m,elevation,-.31)}).outputs[0]
 plane=vec(m,'ADD',vec(m,'FRACTION',grid),offset)
 plane=vec(m,'MINIMUM',vec(m,'MAXIMUM',plane,(.025,.025,0)),(.975,.975,1))
 uv=vec(m,'MULTIPLY',vec(m,'ADD',vec(m,'FLOOR',grid),plane),(1/32,1/16,1))
 interior=image(m,'rooms'+str(i),uv)
 tint=node(m,'Attribute',attribute_name='Tint').outputs[0]
 room=product(m,interior,tint)
 lamp=vec(m,'SCALE',room,2.88 if i in (2,3,4,7) else 3.26)
 dist=node(m,'CameraData').outputs['View Distance']
 weight=node(m,'MapRange',{'Value':dist,'From Min':145,'From Max':364,'To Min':.64,'To Max':.277},clamp=True).outputs[0]
 e=reflect(m,lamp,weight,scatter)
 emission=mix(m,product(m,e,mask),side,.74,'ADD')
 ends=node(m,'Attribute',attribute_name='Span').outputs[0]
 west,east,top=node(m,'SeparateXYZ',{0:ends}).outputs
 trim=mathnode(m,'MINIMUM',west,east)
 def feather(x,a,b):
  return node(m,'MapRange',{'Value':x,'From Min':a,'From Max':b},clamp=True).outputs[0]
 survey=feather(plus(m,west,east),0,.02)
 rim=scaled(m,survey,feather(trim,.23,.152))
 setin(b,'Base Color',mix(m,cover,(.091,.102,.114,1),rim))
 emission=mix(m,emission,(.004,.005,.006,1),rim)
 apron=scaled(m,feather(height,8.,.26),survey)
 uplight=scaled(m,apron,feather(trim,1.42,.28))
 emission=mix(m,emission,side,scaled(m,uplight,.7),'ADD')
 accent=node(m,'Attribute',attribute_name='Accent').outputs[0]
 stripe=scaled(m,feather(trim,.147,.092),feather(trim,.019,.053))
 band=scaled(m,feather(top,1.51,1.417),feather(top,1.12,1.23))
 watt=scaled(m,plus(m,stripe,band),scaled(m,feather(plus(m,west,east),9.,14.),1.49))
 emission=mix(m,emission,vec(m,'SCALE',accent,watt),1,'ADD')
 remote=feather(dist,105,465)
 # Secondary shop lighting along streets, restricted to glazing on the lowest two floors.
 entrances=scaled(m,feather(height,6.7,4),feather(height,.31,.86))
 store=projected(m,'retail',6.43)
 low=product(m,store,mix(m,side,(1.,.57,.31,1),.49,'MULTIPLY'))
 emission=mix(m,emission,product(m,low,mask),scaled(m,entrances,plus(m,.36,remote)),'ADD')
 emission=vec(m,'SCALE',emission,plus(m,1.,scaled(m,remote,.76)))
 flood(b,emission,1.)
for name,weight in [('glass',1.),('metal',.18),('dark',.22),('silver',.48),('pearl',.33),('taxi',.52),('bus',.4),('red',.44)]:
 m,b=bs(name)
 if not baking:flood(b,reflect(m,(0,0,0,1),weight),1.)
m,b=bs('asphalt')
if not baking:
 wet=source(b,'Emission Color')
 away=node(m,'MapRange',{'Value':node(m,'CameraData').outputs['View Distance'],'From Min':90,'From Max':338,'To Min':.12,'To Max':1.76},clamp=True).outputs[0]
 facing=node(m,'Fresnel',{'IOR':1.33}).outputs[0]
 bump=node(m,'SeparateXYZ',{0:image(m,'asphalt',worldtex(m,.05))}).outputs[1]
 env=reflection(m,scaled(m,bump,4.67))
 level=scaled(m,plus(m,.014,scaled(m,facing,.157)),plus(m,.54,scaled(m,bump,-.33)))
 flood(b,mix(m,vec(m,'SCALE',wet,away),env,level,'ADD'),1)
for name in ['cabin','backlight']:
 m,b=bs(name)
 flood(b,reflect(m,source(b,'Emission Color'),1.09),.91)
 setin(b,'Coat Weight',.26);setin(b,'Coat Roughness',.125)
for k in ('cafe','frost','gold','warm'):
 m=materials[k];b=m.node_tree.nodes['Emission']
 tex=projected(m,'retail',3.8)
 setin(b,0,mix(m,tuple(b.inputs[0].default_value),tex,.93,'MULTIPLY'))
 if k=='warm':setin(b,1,3.8)
for k in ('pixels','LUUX'):
 m=materials[k];e=m.node_tree.nodes['Emission']
 uv=node(m,'TexCoord').outputs['UV']
 cabinet=image(m,'diodes',vec(m,'MULTIPLY',uv,(6.5,6.0625,1)))
 cabinet.node.image.colorspace_settings.name='Non-Color'
 angle=node(m,'LayerWeight').outputs['Facing']
 shade=ramp(m,angle,[(0,(1.,)*3),(.25,(.84,)*3),(.50,(.59,)*3),(.82,(.18,)*3),(1,(.021,)*3)])
 front=product(m,product(m,source(e,0),shade),cabinet)
 setin(e,0,reflect(m,front,.068))
 setin(e,1,3.58 if k=='LUUX' else 2.36)
bpy.data.objects['Namsan canopy'].data.polygons.foreach_set('use_smooth',np.ones(len(bpy.data.objects['Namsan canopy'].data.polygons),bool))
for name in ('leaf0','leaf1','leaf2','leaf3','leaf4','sprays'):
 m,b=bs(name)
 leaves=source(b,'Base Color')
 if name!='sprays':
  texture=projected(m,'leaves',2.41);texture.node.projection_blend=.18
  dark=mix(m,leaves,texture,.71,'MULTIPLY')
  leaves=mix(m,dark,texture,.321,'ADD')
  normal(m,b,texture,.087,.77)
  setin(b,'Roughness',.54)
 else:leaves=mix(m,leaves,(.68,.69,.51,1),1,'MULTIPLY')
 y=node(m,'SeparateXYZ',{0:worldtex(m,1)}).outputs[1]
 mountain=node(m,'MapRange',{'Value':mathnode(m,'ABSOLUTE',plus(m,y,836),0),'From Min':608,'From Max':886,'To Min':1.,'To Max':0.},clamp=True).outputs[0]
 leaves=mix(m,leaves,(1.74,1.51,1.66,1),mountain,'MULTIPLY')
 setin(b,'Base Color',leaves)
 strength=plus(m,1.24,scaled(m,mountain,1.19))
 flood(b,mix(m,leaves,floorlight(m),.966,'MULTIPLY'),strength)
for j,t in enumerate(range(164,198,2)):
 x,y,_=pos[t];x+=(-1)**j*10.81
 light('Path',(x,y,h(x,y)+3.8),(1,.58,.27) if j%3 else (.46,.72,1),1270,1.4)
for o in bpy.data.lights:
 if o.name.startswith('Lantern'):o.energy*=1.31
 elif o.name.startswith('Shop'):o.energy*=1.24
 elif o.name.startswith('LUUX'):o.energy*=2.2
for j,q in enumerate(next(r['xy'] for r in O if r['tags'].get('name')=='서울광장')[:-1]):
 x,y=-795+(q[0]+795)*1.086,1401+(q[1]-1401)*1.086
 light('Ground lamp',(x,y,h(x,y)+.98),(1,.56,.29) if j%3 else (.39,.72,1),110,.45)
for x in range(-841,-753,15):
 for y in [1334,1351]:
  light('Square', (x,y,h(x,y)+5.1),(1,.62,.31) if y==1334 else (.63,.82,1),348,1.5)
for name in ['white','silver','taxi','pearl','denim','red','bus']:
 m,b=bs(name);setin(b,'Coat Weight',.43);setin(b,'Coat Roughness',.13)
# Falloff and colour response, before the display transform
comp=tree.nodes.get('Composite')
def effect(kind,prev,idx=0):
 n=tree.nodes.new('CompositorNode'+kind);tree.links.new(prev,n.inputs[idx]);return n
color=effect('HueSat',glare.outputs[0])
color.inputs['Saturation'].default_value=.91
fac=effect('RGBToBW',glare.outputs[0])
response=effect('MixRGB',fac.outputs[0]);response.use_clamp=False
tree.links.new(color.outputs[0],response.inputs[1]);tree.links.new(glare.outputs[0],response.inputs[2])
shade=tree.nodes.new('CompositorNodeImage')
shade.image=bpy.data.images.load(os.path.abspath('build/lens.png'))
lens=effect('MixRGB',response.outputs[0],1);lens.blend_type='MULTIPLY';lens.inputs[0].default_value=1
tree.links.new(shade.outputs[0],lens.inputs[2])
sc.render.dither_intensity=2.36
toe=effect('MixRGB',lens.outputs[0],1);toe.blend_type='SUBTRACT';toe.inputs[0].default_value=1
toe.inputs[2].default_value=(.00073,.00079,.00094,1)
tree.links.new(toe.outputs[0],comp.inputs[0])
for o in bpy.data.lights:
 if o.type!='POINT':continue
 if o.name.startswith(('Traffic','Headlight','Tail','Lantern')):
  o.specular_factor=.31;o.shadow_soft_size*=.45
 elif o.name.startswith(('LUUX','Stone','Hotel','Jongno','Minaret','Terra','Hamilton')):
  o.specular_factor=.32
 else:
  o.shadow_soft_size*=.39;o.specular_factor=.14
for c in ('head','ruby','bulb'):
 m=materials[c];b=m.node_tree.nodes['Emission'];b.inputs[1].default_value*=(.94 if c=='head' else 1.18) if c!='bulb' else 1.42
for o in bpy.data.lights:
 if o.type!='POINT':continue
 if o.name in ['Lantern.014','Lantern.020','Lantern.026','Lantern.058','Lantern.066','Lantern.070','Stone wash.002','Hotel entrance.002','Square.001']:
  o.use_shadow=True;o.use_custom_distance=True;o.cutoff_distance=16;o.shadow_maximum_resolution=.145
 if o.name.startswith(('Traffic','Tail','Headlight')):
  o.use_custom_distance=True;o.cutoff_distance=9
 if o.name.startswith(('LUUX','Shaft')):continue
 if o.energy<750:o.use_custom_distance=True;o.cutoff_distance=16
for ob in list(bpy.data.objects):
 if ob.type!='LIGHT' or not ob.name.startswith('Traffic'):continue
 rear=ob.location.y<0
 ob.data.type='AREA';l=ob.data;l.shape='ELLIPSE';l.size=.86;l.size_y=3.43 if rear else 5.6
 ob.location.y+=(-.83 if rear else 1.66);ob.location.z=.75
 l.energy=6 if rear else 14;l.specular_factor=.13
 loc=(0,-(5.43 if ob.parent.name.startswith('Bus') else 2.55) if rear else (5.47 if ob.parent.name.startswith('Bus') else 2.53),.624)
 bounce=light('Brake spill' if rear else 'Beam spill',loc,(1,.012,.004) if rear else (.7,.82,1),14 if rear else 44,.173)
 bounce.specular_factor=.51;bounce.use_custom_distance=True;bounce.cutoff_distance=6
 bpy.data.objects[bounce.name].parent=ob.parent
for k in ['paint','yellow']:
 m,b=bs(k)
 fleck=image(m,'asphalt',worldtex(m,.071))
 setin(b,'Base Color',mix(m,tuple(b.inputs['Base Color'].default_value),fleck,.53,'MULTIPLY'))
 setin(b,'Roughness',.34)
 normal(m,b,fleck,.008,.53)

# Short occlusion radius for joints, equipment feet, people and tyres.
for k in ['paving','roof','earth','asphalt','avenue','metal','brick']:
 m,b=bs(k)
 ao=node(m,'AmbientOcclusion',{'Distance':1.62 if k!='roof' else 3.5},samples=4).outputs['AO']
 for channel in ['Base Color','Emission Color']:
  if b.inputs[channel].is_linked:
   setin(b,channel,mix(m,source(b,channel),ao,.58,'MULTIPLY'))

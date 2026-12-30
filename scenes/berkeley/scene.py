import bpy,json,sys,os,math
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
R=s.render
R.engine='BLENDER_EEVEE_NEXT'
W,H,FPS,DUR=1920,1080,24,577/24
R.resolution_x=W;R.resolution_y=H;R.resolution_percentage=100;R.fps=FPS
s.frame_start=0;s.frame_end=round(FPS*DUR)-1
mode=sys.argv[-1]
final=mode=='final'
capture=final and '-a' not in sys.argv and '-f' not in sys.argv
R.image_settings.file_format='TARGA_RAW'
R.image_settings.color_mode='RGB'
R.filepath=os.path.abspath('.tmp/'+mode+'/f')
R.use_motion_blur=final
R.motion_blur_shutter=.52
E=s.eevee
E.taa_render_samples=8 if final else 3
E.shadow_pool_size='1024'
E.shadow_ray_count=2 if final else 1
E.shadow_step_count=6
E.motion_blur_max=148
if final:
    s.view_settings.look='AgX - High Contrast'
    s.view_settings.exposure=.10
    E.shadow_resolution_scale=.80
    E.use_raytracing=True
    E.ray_tracing_options.trace_max_roughness=.28
    E.ray_tracing_options.screen_trace_quality=.58
    E.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
    E.fast_gi_distance=3.8
    E.fast_gi_quality=.65
    E.gtao_quality=.64
else:
    s.view_settings.view_transform='Standard'
def link(name,data):
    ob=bpy.data.objects.new(name,data);s.collection.objects.link(ob)
    return ob
cam=link('Sproul to Sather',bpy.data.cameras.new('FPV'));s.camera=cam;cam.rotation_mode='QUATERNION'
cam.data.clip_start=.25;cam.data.clip_end=36000
fly=json.load(open('build/flight.json'))
last=None
for a in fly:
    n=a['frame'];cam.location=a['position']
    q=Matrix(a['rotation_matrix']).to_quaternion()
    if last and last.dot(q)<0:q.negate()
    last=q;cam.rotation_quaternion=q
    cam.data.angle=math.radians(a['hfov_deg'])
    cam.keyframe_insert('location',frame=n);cam.keyframe_insert('rotation_quaternion',frame=n);cam.data.keyframe_insert('lens',frame=n)
sun=link('Morning',bpy.data.lights.new('Morning','SUN'))
sun.rotation_euler=Vector((-.75,.68,-1.06)).to_track_quat('-Z','Y').to_euler()
if final:sun.rotation_euler=Vector((-.57,.816,-.786)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=6.45 if final else 2.18
sun.data.color=(1,.945,.858) if final else (1,.972,.94)
sun.data.angle=.008 if final else .032
sun.data.shadow_maximum_resolution=.003 if final else .018
def socket(node,name,v):
    if isinstance(v,bpy.types.NodeSocket):nodes.links.new(v,node.inputs[name])
    else:node.inputs[name].default_value=v
def node(kind,*args,**attrs):
    a=nodes.nodes.new('ShaderNode'+kind)
    for k,x in attrs.items():setattr(a,k,x)
    for i,v in enumerate(args):
        if v is not None:socket(a,i,v)
    return a
def op(mode,a,b):return node('Math',a,b,operation=mode).outputs[0]
def mix(f,a,b,mode='MIX'):return node('MixRGB',f,a,b,blend_type=mode).outputs[0]
def rgba(r,g,b):return (r,g,b,1)
def ramp(x,values):
    a=node('ValToRGB',x);els=a.color_ramp.elements
    els.remove(els[1])
    for i,(p,c) in enumerate(values):
        e=els.new(p) if i else els[0];e.position=p;e.color=(*c,1)
    return a.outputs[0]
def noise(p,scale,detail=3,rough=.63):
    a=node('TexNoise',p)
    for k,v in [('Scale',scale),('Detail',detail),('Roughness',rough)]:socket(a,k,v)
    return a.outputs[0]
def mul(a,b):return op('MULTIPLY',a,b)
def add(a,b):return op('ADD',a,b)
def vm(op,a,b):return node('VectorMath',a,b,operation=op).outputs[0]
world=s.world=bpy.data.worlds.new('Sky')
world.use_nodes=True;nodes=world.node_tree
bg=nodes.nodes.get('Background')
if final:
    d=node('TexCoord').outputs['Generated']
    h=mul(1,node('SeparateXYZ',d).outputs['Z'])
    sky=ramp(h,[(0,(.724,.905,1.194)),(.13,(.21,.455,.925)),(.37,(.04,.177,.54)),(.73,(.033,.148,.434)),(1,(.021,.09,.27))])
    sky.node.color_ramp.interpolation='B_SPLINE'
    uv=node('CombineXYZ',add(.5,mul(1/math.tau,op('ARCTAN2',node('SeparateXYZ',d).outputs[1],node('SeparateXYZ',d).outputs[0]))),mul(6/math.tau,op('ARCSINE',h,0)),0).outputs[0]
    clouds=bpy.data.images.load(os.path.abspath('build/clouds.png'))
    clouds.colorspace_settings.name='Non-Color'
    coverage,lighting,_=node('SeparateXYZ',node('TexImage',uv,image=clouds).outputs[0]).outputs
    cumulus=ramp(lighting,[(0,(.396,.47,.56)),(.318,(.645,.761,.888)),(.692,(1.893,1.995,2.219)),(1,(3.47,3.524,3.582))])
    sky=mix(mul(coverage,op('MINIMUM',mul(h,11),1)),sky,cumulus)
    socket(bg,'Color',mix(node('LightPath').outputs[0],rgba(.177,.202,.251),sky))
else:
    socket(bg,'Color',mix(node('LightPath').outputs[0],rgba(.548,.568,.601),rgba(.477,.741,.975)))
def material(k):
    global nodes
    m=bpy.data.materials.new(k);m.use_nodes=True;nodes=m.node_tree
    a=nodes.nodes.get('Principled BSDF')
    c=node('Attribute',attribute_name='albedo').outputs[0]
    p=node('NewGeometry').outputs['Position']
    if not final:
        socket(a,'Roughness',1);socket(a,'Specular IOR Level',0)
    else:
        rough={'glass':.146,'metal':.36,'water':.237,'tile':.53}.get(k,.79)
        socket(a,'Roughness',rough)
        if k in ['metal','glass']:socket(a,'Metallic',.54 if k=='metal' else .32)
        if k in ['field','far']:
            far=k=='far'
            uv=vm('MULTIPLY',vm('ADD',p,(24000,24000,0) if far else (721,532,0)),(1/48000,1/48000,0) if far else (1/1406,1/1174,0))
            img=bpy.data.images.load(os.path.abspath('data/'+('far_' if far else '')+'ortho.jpg'))
            pic=node('TexImage',uv,image=img).outputs[0]
            if far:
                h=node('SeparateXYZ',p).outputs[2]
                u,v,w=node('SeparateXYZ',p).outputs
                st=node('CombineXYZ',add(mul(.0012,u),mul(.00023,v)),add(mul(.0012,v),mul(-.00023,u)),0).outputs[0]
                atlas=bpy.data.images.load(os.path.abspath('build/grain.png'))
                atlas.colorspace_settings.name='Non-Color'
                grain=node('TexImage',st,image=atlas).outputs[0]
                spread=ramp(grain,[(.06,(.093,.171,.073)),(.379,(.356,.42,.328)),(.568,(.968,.96,.842)),(.79,(2.303,2.209,2.02)),(.96,(3.2,3.31,3.25))])
                land=mix(.071,pic,c)
                land=mix(.856,land,spread,'MULTIPLY')
                cells=node('VectorMath',vm('MULTIPLY',st,(157,192,1)),operation='FLOOR').outputs[0]
                chip=node('TexWhiteNoise',cells).outputs[0]
                n=noise(vm('MULTIPLY',st,(1.5,.85,1)),363,2,.56)
                texture=add(mul(n,.563),mul(chip,.437))
                contrast=ramp(texture,[(.29,(.053,.103,.041)),(.51,(.419,.52,.327)),(.619,(1.31,1.29,1.163)),(.804,(3.44,3.39,3.41))])
                land=mix(.932,land,contrast,'MULTIPLY')
                water=mix(.163,rgba(.017,.103,.202),pic,'ADD')
                water=mix(1,water,add(.765,mul(.423,noise(vm('MULTIPLY',p,(.221,1,1)),.007,4))),'MULTIPLY')
                c=mix(op('LESS_THAN',h,.29),land,water)
                c=mix(.112,c,rgba(.178,.285,.472),'SCREEN')
            else:
                r,g,b=node('SeparateXYZ',c).outputs
                lawn=ramp(add(.321,mul(4.25,op('SUBTRACT',g,r))),[(.162,(0,0,0)),(.477,(1,1,1))])
                patch=noise(p,.145,5,.627)
                grass=ramp(patch,[(.23,(.036,.068,.017)),(.42,(.039,.098,.021)),(.566,(.078,.132,.031)),(.669,(.141,.19,.044)),(.8,(.269,.23,.075))])
                grass=mix(1,grass,add(.511,mul(noise(p,8.7,3),.935)),'MULTIPLY')
                grass=mix(.24,grass,add(.59,mul(pic,1.723)),'MULTIPLY')
                c=mix(lawn,mix(.26,c,pic),grass)
                c=mix(.73,c,ramp(noise(p,1.44),[(.18,(.429,.484,.408)),(.74,(1.36,1.34,1.24))]),'MULTIPLY')
        if k=='bark':
            bark=noise(vm('MULTIPLY',p,(4,4,.51)),4,4)
            c=mix(1,c,ramp(bark,[(.29,(.17,.14,.109)),(.42,(.52,.439,.35)),(.66,(1.42,1.26,1.08)),(.76,(2.26,2.2,2.03))]),'MULTIPLY')
            bump=node('Bump');socket(bump,'Height',bark);socket(bump,'Strength',.6);socket(bump,'Distance',.055)
            socket(a,'Normal',bump.outputs[0])
        height=0
        geom=node('NewGeometry').outputs
        X,Y,Z=node('SeparateXYZ',p).outputs
        nx,ny,nz=node('SeparateXYZ',geom['Normal']).outputs
        U=add(mul(.959,X),mul(.283,Y));V=add(mul(.959,Y),mul(-.283,X))
        across=op('GREATER_THAN',op('ABSOLUTE',add(mul(.959,nx),mul(.283,ny)),0),op('ABSOLUTE',add(mul(.959,ny),mul(-.283,nx)),0))
        def pattern(x,y):
            return node('CombineXYZ',x,y,0).outputs[0]
        def brick(vec,w,h,line,lo,hi,mortar,offset=.5):
            t=node('TexBrick',vec,hi,lo,mortar)
            t.offset=offset
            for key,val in [('Scale',1),('Mortar Size',line),('Mortar Smooth',.32),('Brick Width',w),('Row Height',h)]:socket(t,key,val)
            return t.outputs
        def modulate(tex,amt=1):
            return mix(amt,c,tex,'MULTIPLY')
        if k=='district':
            sw=node('SeparateXYZ',c).outputs[0]
            along=op('ADD',mul(op('ABSOLUTE',ny,0),X),mul(op('ABSOLUTE',nx,0),Y))
            vec=pattern(mul(along,.34),mul(Z,.291))
            def strip(a,f,l):
                return op('LESS_THAN',op('ABSOLUTE',add(-.5,op('FRACT',mul(a,f),0)),0),l)
            pixel=node('TexWhiteNoise',node('VectorMath',vec,operation='FLOOR').outputs[0]).outputs[0]
            window=mul(op('LESS_THAN',nz,.4),mul(strip(along,.34,.314),strip(Z,.291,.289)))
            c=mix(window,c,mix(pixel,rgba(.013,.026,.038),rgba(.096,.112,.12)))
            c=modulate(rgba(.619,.769,.937))
            socket(a,'Emission Color',rgba(.004,.009,.018));socket(a,'Emission Strength',.796)
        if k=='tile':
            vec=pattern(mix(across,U,V),mix(across,V,U))
            r,g,b=node('SeparateXYZ',c).outputs
            clay=op('GREATER_THAN',op('SUBTRACT',r,g),.093)
            t=brick(vec,.182,.364,.009,rgba(.591,.586,.524),rgba(1.27,1.194,1.078),rgba(.178,.125,.091),.016)
            c=modulate(t[0],mul(clay,.685))
            dust=ramp(noise(p,.337,5),[(.274,(.383,.391,.36)),(.523,(.91,.952,.953)),(.724,(1.3,1.273,1.211))])
            c=modulate(dust,.463)
            gravel=noise(p,12,2,.7)
            c=modulate(add(.34,mul(1.25,gravel)),op('SUBTRACT',1,clay))
            height=mix(clay,gravel,t[0])
        if k in ['stone','wall','brick']:
            streak=noise(vm('MULTIPLY',p,(1,1,.09)),2.27,4)
            stain=mul(streak,noise(p,.61,4))
            c=modulate(ramp(stain,[(.07,(1.15,1.14,1.13)),(.286,(.971,.974,.967)),(.397,(.792,.743,.711)),(.51,(.389,.354,.311))]),.838)
            if k!='stone':
                vec=pattern(mix(across,U,V),Z)
                t=brick(vec,.236,.083,.004,rgba(.578,.516,.482),rgba(1.14,1.08,1.03),rgba(1.13,1.42,1.57)) if k=='brick' else brick(vec,1.587,.638,.009,rgba(.832,.819,.829),rgba(1.06,1.06,1.054),rgba(.294,.278,.246))
                c=modulate(t[0])
                height=t[0]
            else:
                quartz=noise(p,56,3)
                c=modulate(ramp(quartz,[(.31,(.41,.368,.298)),(.48,(.977,.966,.928)),(.66,(1.33,1.34,1.38))]),.46)
                height=quartz
        if k=='road':
            concrete=op('GREATER_THAN',node('SeparateXYZ',c).outputs[0],.35)
            patches=noise(p,.384,6,.68)
            aggregate=noise(p,39,3,.58)
            c=modulate(mix(concrete,rgba(.621,.659,.782),rgba(.877,.896,.921)))
            c=modulate(ramp(patches,[(.2,(.271,.269,.253)),(.51,(.92,.914,.873)),(.774,(1.39,1.42,1.451))]),.671)
            c=modulate(add(.191,mul(1.56,aggregate)),.633)
            vec=pattern(add(mul(.986,X),mul(.167,Y)),add(mul(.986,Y),mul(-.167,X)))
            slab=brick(vec,1.766,1.766,.009,rgba(.85,.839,.826),rgba(1.126,1.133,1.143),rgba(.197,.196,.164),0)
            c=modulate(slab[0],concrete)
            flow=vm('ADD',p,vm('MULTIPLY',node('TexNoise',p).outputs[1],(.182,.182,0)))
            cracks=node('TexVoronoi',flow,feature='DISTANCE_TO_EDGE')
            socket(cracks,'Scale',.244)
            mask=mul(op('LESS_THAN',cracks.outputs[0],.0037),op('GREATER_THAN',patches,.48))
            c=modulate(rgba(.308,.315,.334),mul(mask,op('SUBTRACT',1,mul(.68,concrete))))
            height=add(mul(concrete,slab[0]),op('SUBTRACT',aggregate,mask))
        if k=='metal':
            patina=ramp(noise(p,4.5,5),[(.14,(.156,.176,.115)),(.477,(.797,.852,.873)),(.77,(1.774,1.712,1.63))])
            c=mix(.52,c,patina,'MULTIPLY')
        if k in ['glass','pane']:
            geo=node('NewGeometry').outputs
            normal=geo['Normal']
            inc=geo['Incoming']
            rough=.122
            if k=='pane':
                st=node('TexCoord').outputs['UV']
                u,v,_=node('SeparateXYZ',st).outputs
                tree=node('TexWhiteNoise',vm('ADD',node('VectorMath',st,operation='FLOOR').outputs[0],c))
                seed=tree.outputs[0]
                def bars(x):
                    return op('ABSOLUTE',op('SUBTRACT',op('FRACT',x,0),.5),0)
                frame=op('GREATER_THAN',op('MAXIMUM',bars(u),bars(v)),.481)
                shade=node('TexWhiteNoise',vm('MULTIPLY',c,(.91,.782,1.335))).outputs[0]
                blind=mul(op('GREATER_THAN',shade,.746),op('GREATER_THAN',v,add(.57,mul(1.923,shade))))
                slat=add(.59,mul(.33,op('FRACT',mul(v,23),0)))
                c=mix(1,c,add(.098,mul(seed,.589)),'MULTIPLY')
                c=mix(.128,c,rgba(.021,.09,.12),'ADD')
                c=mix(blind,c,mix(1,rgba(.187,.184,.164),slat,'MULTIPLY'))
                c=mix(frame,c,rgba(.015,.018,.021))
                rough=add(.068,add(mul(.095,seed),mul(.37,frame)))
                wobble=vm('SUBTRACT',tree.outputs[1],(.5,.5,.5))
                normal=node('VectorMath',vm('ADD',normal,vm('MULTIPLY',wobble,(.034,.034,.053))),operation='NORMALIZE').outputs[0]
                socket(a,'Normal',normal)
            r=vm('REFLECT',vm('MULTIPLY',inc,(-1,-1,-1)),normal)
            if capture:
                light=rgba(.106,.153,.215)
            else:
                light=None
                x,y,z=node('SeparateXYZ',p).outputs
                for i,mask in enumerate([1,op('LESS_THAN',y,-69),op('LESS_THAN',y,-171),op('GREATER_THAN',x,-56)]):
                    im=bpy.data.images.load(os.path.abspath('build/probe%d.tga'%i),check_existing=True)
                    sky=node('TexEnvironment',r,image=im).outputs[0]
                    light=sky if light is None else mix(mask,light,sky)
            fresnel=node('Fresnel',1.51,normal).outputs[0]
            scale=add(.115,mul(1.25,fresnel))
            if k=='pane':scale=mul(scale,op('SUBTRACT',1,mul(frame,.946)))
            socket(a,'Emission Color',light);socket(a,'Emission Strength',scale)
            socket(a,'Metallic',.132)
            socket(a,'Roughness',rough)
            socket(a,'IOR',1.51)
        if k=='pave':
            vec=node('CombineXYZ',add(mul(.986,X),mul(.167,Y)),add(mul(.986,Y),mul(-.167,X)),0).outputs[0]
            t=brick(vec,.243,.115,.005,rgba(.668,.691,.684),rgba(1.065,1.039,1.04),rgba(.248,.281,.275))
            c=modulate(t[0]);height=t[0]
        if k in ['stone','metal','wall','road','tile','brick','pave']:
            n=noise(p,1.2,5)
            grit=noise(p,24,3)
            c=modulate(add(.376,add(mul(.66,n),mul(.495,grit))))
            socket(a,'Roughness',add(rough-.226,mul(n,.431)))
            bump=node('Bump')
            socket(bump,'Height',add(mul(grit,.42),height))
            socket(bump,'Strength',.37);socket(bump,'Distance',.034 if k=='tile' else .013)
            if k=='tile':
                top=node('VectorMath',mix(.457,geom['Normal'],rgba(0,0,1)),operation='NORMALIZE').outputs[0]
                socket(bump,'Normal',top)
            socket(a,'Normal',bump.outputs[0])
        if k in ['spray','canopy']:
            m.use_transparent_shadow=k=='canopy'
            tex=node('TexImage',node('TexCoord').outputs['UV'],image=bpy.data.images.load(os.path.abspath('build/leaves.png')))
            c=mix(.78,c,tex.outputs[0],'MULTIPLY')
            flicker=noise(p,9.45,3,.685)
            c=modulate(ramp(flicker,[(.302,(.191,.208,.224)),(.478,(.716,.762,.829)),(.665,(1.346,1.343,1.206))]))
            bump=node('Bump');socket(bump,'Height',flicker);socket(bump,'Distance',.094);socket(bump,'Strength',.784)
            socket(a,'Normal',bump.outputs[0])
            socket(a,'Specular IOR Level',.116)
            socket(a,'Emission Color',c);socket(a,'Emission Strength',.283)
            scatter=node('BsdfTranslucent',c)
            lit=node('MixShader',.28,a.outputs[0],scatter.outputs[0])
            surf=node('MixShader',mul(1.575,tex.outputs[1]),node('BsdfTransparent').outputs[0],lit.outputs[0])
            socket(nodes.nodes.get('Material Output'),'Surface',surf.outputs[0])
        if k not in ['far','spray','canopy','water','district']:
            ao=node('AmbientOcclusion');socket(ao,'Distance',2.85)
            c=mix(.93,c,ao.outputs['AO'],'MULTIPLY')
    socket(a,'Base Color',c)
    return m
lut=np.where((v:=np.arange(256)/255)<.04045,v/12.92,((v+.055)/1.055)**2.4).astype('f')
def geometry(key):
    q=np.load('build/'+key+'.npz')
    v,t,c=q['v'],q['t'],q['c']
    m=bpy.data.meshes.new(key)
    m.vertices.add(len(v));m.vertices.foreach_set('co',v.ravel())
    m.loops.add(t.size);m.loops.foreach_set('vertex_index',t.ravel())
    m.polygons.add(len(t));m.polygons.foreach_set('loop_start',np.arange(0,t.size,3,dtype='i'))
    attr=m.color_attributes.new('albedo','FLOAT_COLOR','POINT')
    col=np.ones((len(v),4),'f');col[:,:3]=lut[c]
    attr.data.foreach_set('color',col.ravel())
    if key=='fine_pane':
        xyz=v.reshape(-1,8,3)
        repeats=np.c_[np.linalg.norm(xyz[:,1]-xyz[:,0],axis=1)/.66,(xyz[:,4,2]-xyz[:,0,2])/1.08].round().clip(2)
        st=repeats[:,None,:]*np.array([[0,0],[1,0],[1,0],[0,0],[0,1],[1,1],[1,1],[0,1]],'f')
        uv=m.uv_layers.new(name='Sashes',do_init=False)
        uv.data.foreach_set('uv',st.reshape(-1,2)[t.ravel()].ravel())
    if key.endswith(('_spray','_leaf','_canopy')):
        uv=m.uv_layers.new(name='Leaf UV',do_init=False)
        ids=np.load('build/'+key+'.npy')
        st=np.c_[ids%4,3-ids//4].astype('f')
        base=np.array([[0,0],[1,0],[1,1],[0,0],[1,1],[0,1]],'f')*.966+.017
        uv.data.foreach_set('uv',((st[:,None,:]+base)*.25).ravel())
    m.update(calc_edges=True)
    m.polygons.foreach_set('use_smooth',np.full(len(t),key in ['leaves','far','field','tile'],bool))
    if final and key=='glass':
        globes=(v[t[:,0],1]<-188)&(v[t[:,0],1]>-200)&(v[t[:,0],2]>88)
        m.polygons.foreach_set('use_smooth',globes)
    ob=link(key,m);k=key.split('_')[-1];k='spray' if k=='leaf' else k
    m.materials.append(bpy.data.materials.get(k) or material(k))
    if key.endswith(('_grass','_leaf')):ob.visible_shadow=False

    print('Loaded',key,len(t),flush=True)
    return ob
traffic=json.load(open('build/traffic.json'))
walk=json.load(open('build/walk.json')) if final else {}
def walk_cycle(ob,path,offset,period,height):
    ob.scale=(height,)*3
    for i in range(0,577,6):
        x,y,z,theta=path[i]
        ob.location=x,y,z
        ob.rotation_euler.z=theta
        ob.keyframe_insert('location',frame=i)
        ob.keyframe_insert('rotation_euler',frame=i)
    ob.shape_key_add(name='Rest')
    for i,v in enumerate(np.load('build/'+ob.name+'.npy')):
        key=ob.shape_key_add(name=str(i),from_mix=False)
        key.data.foreach_set('co',v.ravel())
        for j in sorted(set([0,8,i-1,i,i+1])&set(range(9))):
            key.value=float(j%8==i)
            key.keyframe_insert(data_path='value',frame=j*period/8-offset)
    for curve in ob.data.shape_keys.animation_data.action.fcurves:
        for p in curve.keyframe_points:p.interpolation='LINEAR'
        curve.modifiers.new('CYCLES')

vehicles={}
for key in json.load(open('build/scene.json')):
    if key.startswith('fine_') and not final:continue
    ob=geometry(key)
    if key in walk:walk_cycle(ob,*walk[key])
    if key in traffic:
        vehicles[ob.name]=traffic[key]
        for i,(x,y,z,a,pitch) in enumerate(traffic[key]):
            if i%3:continue
            ob.location=(x,y,z);ob.rotation_euler=(0,pitch,a)
            ob.keyframe_insert('location',frame=i);ob.keyframe_insert('rotation_euler',frame=i)
s.frame_set(0)

def verify():
    points=np.array([a['position'] for a in fly])
    nearest=np.full(len(fly),1e5)
    labels=['']*len(fly)
    graph=bpy.context.evaluated_depsgraph_get()
    for ob in s.objects:
        if ob.type!='MESH' or ob.name in walk or ob.name.endswith('_district'):continue
        tree=BVHTree.FromObject(ob,graph)
        p=points
        if ob.name in vehicles:
            p=[]
            for pt,(x,y,z,a,r) in zip(points,vehicles[ob.name]):
                p.append(Matrix.Rotation(-r,3,'Y')@Matrix.Rotation(-a,3,'Z')@Vector(pt-[x,y,z]))
        last=None
        for i,pt in enumerate(p):
            v=Vector(pt)
            hit=tree.find_nearest(v,float(nearest[i]))[3]
            if hit!=None and hit<nearest[i]:
                nearest[i]=hit;labels[i]=ob.name
            if last!=None and (v-last).length>1e-8:
                assert tree.ray_cast(last,(v-last).normalized(),(v-last).length)[0]==None,(ob.name,i)
            last=v
    for i,d in enumerate(nearest):
        fly[i].update(clearance_m=float(d),nearest=labels[i],crossing=False)
        if d<4.07:print(i,round(d,3),labels[i],flush=True)
    limit=np.where((np.arange(len(fly))>=18)&(np.arange(len(fly))<=36),2.5,4.)
    assert np.all(nearest>=limit),(np.where(nearest<limit),np.min(nearest))
    print('Tightest clearance',min(nearest),'outside arch',min(nearest[limit==4]),flush=True)
    assert all(e['position']==o['position'] and e['rotation_matrix']==o['rotation_matrix'] and e['hfov_deg']==o['hfov_deg'] for e,o in zip(fly,json.load(open('out/camera.json'))))

def probes():
    # Render the environment at the glazing, for reflections outside the screen.
    rig=link('Probe capture',bpy.data.cameras.new('Cube face'));s.camera=rig
    N=512
    R.resolution_x=R.resolution_y=N
    rig.data.angle=math.pi/2;rig.data.clip_end=30000
    E.taa_render_samples=2;E.use_raytracing=False
    R.use_motion_blur=False
    f=os.path.abspath('.tmp/probe.tga')
    R.filepath=f
    y,x=np.mgrid[0:2*N,0:4*N]
    a=(.5-(x+.5)/(4*N))*math.tau;b=((y+.5)/(2*N)-.5)*math.pi
    d=np.stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)),2)
    axis=np.argmax(abs(d),2)
    env=np.empty((2*N,4*N,3),'u1')
    for i,point in enumerate([(-139,-34,99),(-172,-104,94),(-148,-201,88),(-23,1,121)]):
        rig.location=point
        for j in range(6):
            direction=np.eye(3)[j//2]*(-1 if j%2 else 1)
            rig.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
            bpy.ops.render.render(write_still=True)
            data=np.fromfile(f,'u1',count=N*N*3,offset=18).reshape(N,N,3)
            mask=(axis==j//2)&((d[:,:,j//2]>0)==(j%2==0))
            u,v,z=(d[mask]@np.array(rig.rotation_euler.to_matrix())).T
            ix,iy=[np.clip((N*.5*(1-t/z)).astype(int),0,N-1) for t in (u,v)]
            env[mask]=data[iy,ix]
        with open('build/probe%d.tga'%i,'wb') as o:
            header=bytearray(open(f,'rb').read(18))
            header[12:16]=np.array([4*N,2*N],'<u2').tobytes()
            o.write(header);env.tofile(o)
    s.camera=cam

if capture:
    verify()
    probes()

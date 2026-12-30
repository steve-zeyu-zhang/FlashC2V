ways=np.load('build/ways.npz')
for k,m in [('paving','paving'),('roads','asphalt'),('rails','metal'),('walls','stone')]:
 v=ways[k];mesh(k,v.reshape(-1,3),np.arange(v.size//3).reshape(-1,4),m)
 if k=='walls':
  for s,e in ((0,1),(2,3)):
   a=v[:,[e,s,s,e]].copy();a[:,:2,2]-=4.5
   mesh(k,a.reshape(-1,3),np.arange(a.size//3).reshape(-1,4),m)
ita=grid['ita']
def iy(x):return np.interp(x,*ita.T)
def centre(y):return np.interp(y,[1238,1324,1359,1510,1570,1710,1846,1902,1940,2046,2240],[-887,-870.5,-869.5,-868,-868,-871.5,-873,-871.5,-868,-862,-865])
def coord(d,u,se):
 return (centre(d)+u,d) if se else (d,iy(d)+u)
def street(d,u,se,hi=.25):
 x,y=coord(d,u,se);return (x,y,float(h(x,y))+hi)
def strip(m,p,q,w,d=.276):
 x,y=p;u,v=q;L=hypot(u-x,v-y)
 i=(v-y)*w*.5/L;j=(x-u)*w*.5/L
 poly(m,[(a,b,h(a,b)+d) for a,b in [(x+i,y+j),(u+i,v+j),(u-i,v-j),(x-i,y-j)]])
mat('yellow',(.98,.55,.058),.36);mat('paint',(.88,.872,.77),.39)
mat('signal',(.025,.035,.04),.38);mat('copper',(.42,.176,.062),.43,.64)
for se,lo,hi,extent,spacing,walks in [(0,315,835,7.2,23,[487,517,567,595,623,661,759]),(1,1314,2210,15.5,30,[1332,1360,1509,1545,1657,1760,1822,1874,1936,2050])]:
 def segment(m,d,u,w,length):
  strip(m,coord(d,u,se),coord(d+length,u,se),w)
 for d in range(lo,hi,3):
  ext=extent if not se or d<1880 else 12.5
  if min(abs(d-v) for v in walks)<4:continue
  for s in [-1,1]:
   segment('yellow',d,.19*s,.145,3.05)
   segment('paint',d,(ext-.35)*s,.18,3.05)
   if d%9==lo%9:
    for j in range(1, (5 if ext>14 else 4) if se else 2):segment('paint',d,s*j*(3.08 if se else 3.4),.155,4.2)
   if d%45==lo%45:
    for u in ([4.7,10.8] if se else [1.72]):
     u*=s;f=s if se else -s
     segment('paint',d,u,.28,3.3*f)
     for l in [-1,1]:strip('paint',coord(d+3.3*f,u,se),coord(d+2*f,u+.76*l,se),.26)
  if se and d<1885:
   segment('paint',d,13.28,.098,3)
 for d in walks:
  for u in np.arange(-extent+.5,extent-.3,1.1):segment('paint',d-2.1,u,.54,4.2)
  for s in [-1,1]:
   f=s if se else -s
   strip('paint',coord(d-4.6*f,.35*s,se),coord(d-4.6*f,(extent-.35)*s,se),.4)
   x,y,g=street(d+2*f,s*(extent+1),se)
   xx,yy=coord(d+2*f,s*(extent-(2.6 if se else .45)),se);a=0 if se else pi/2+.074
   cyl('metal',x,y,g-.24,.13,7.15,7,.079)
   beam('metal',(x,y,g+6.6),(xx,yy,g+6.6),.085)
   box('signal',xx,yy,g+5.84,1.65,.4,.6,a)
   for j in range(4):
    X,Y=xy(xx,yy,(j-1.5)*.38,-.215,a)
    oval('mint' if j==3 else 'dark',X,Y,g+6.14,.146,.145,.145,7)
   if se and s>0 and d in (1545,1657,1874):
    board('광화문   Gwanghwamun' if d!=1657 else '종로  Jongno',xx+4,yy-.1,g+5,5,1.58)
 for d in range(lo,hi,spacing):
  for s in [-1,1]:
   u=(extent+1.55)*s
   if se and s==1 and d<1385:continue
   x,y,g=street(d,u,se,.08)
   a,b=coord(d,u-1.82*s,se);r=10.3 if se else 7.66
   if min(abs(d-v) for v in walks)<4:continue
   cyl('metal',x,y,g,.119,r,8,.064);cyl('dark',x,y,g,.175,.87,8,.135)
   beam('metal',(x,y,g+r-.76),(a,b,g+r),.068)
   box('dark',a,b,g+r-.14,.96,.42,.23,0 if se else pi/2)
   box('bulb' if d%3 else 'head',a,b,g+r-.22,.88,.34,.11,0 if se else pi/2)
   light('Lantern',(a,b,g+r-.39),(1,.63,.34) if d%3 else (.65,.84,1),1200 if se else 810,.38)
 for s in [-1,1]:
  for d in range(lo,hi,2):
   if min(abs(d-v) for v in walks)<5:continue
   x,y,g=street(d,s*extent,se,.02)
   box('paving',x,y,g,.32,2.04,.32,.01 if se else pi/2+.07)
   if d%4==lo%4:
    cyl('dark',x,y,g+.28,.063,.84,6);cyl('yellow',x,y,g+.95,.067,.077,6)
for x,y,g in [(-889,1339,40),(-869,1654,40),(-869,1888,39)]:
 for a in np.arange(-14,15,3.5):box('paint',x+a,y,g,.3,1.4,.01)
flush('Curbs, lane paint and signals')
# Distant road lights, aligned to the mapped carriageways
def dots(name,p,r,m,idx):
 v=(p[:,None,:]+np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1.4],[0,0,-.7]])*r).reshape(-1,3)
 t=np.array([[i,(i+1)%4,4] for i in range(4)]+[[(i+1)%4,i,5] for i in range(4)])
 mesh(name,v,(np.arange(len(p))[:,None,None]*6+t).reshape(-1,3),m,idx=np.repeat(idx,8))
x,y=ways['lamps'].T
sel=~(((abs(x+868)<29)&(y>1250))|((x>310)&(x<838)&(abs(y-iy(x))<22)))
x,y=x[sel],y[sel]
dots('City lamps',np.stack((x,y,h(x,y)+6.4),1),.4,['bulb','head','warm'],pick([0,0,1,2],len(x)))
# Illumination along the arterial streets outside the foreground routes
rv=ways['roads']
center=rv.mean(1)
right=rv[:,0]-rv[:,3];width=np.linalg.norm(right[:,:2],axis=1)
x,y=center[:,:2].T
hero=((abs(x+869)<23)&(y>1284))|((x>310)&(x<838)&(abs(y-iy(x))<15))
broad=(width>7.1)&~hero
if final:
 m,b=mat('avenue',(.057,.061,.07),.24,.23)
 uv=node(m,'TexCoord').outputs['UV']
 s,t,_=node(m,'SeparateXYZ',{0:uv}).outputs
 edge=mathnode(m,'ABSOLUTE',mathnode(m,'SUBTRACT',s,.5),0)
 stripes=ramp(m,edge,[(0,(.94,.46,.15)),(.009,(.03,.03,.03)),(.235,(.026,.03,.04)),(.242,(.44,.43,.41)),(.252,(.034,.041,.05)),(.468,(.037,.041,.057)),(.476,(.82,.82,.71)),(.489,(.03,.031,.038))])
 setin(b,'Base Color',stripes)
 lamp=node(m,'TexWave',{0:uv,'Scale':1.73,'Distortion':.36},bands_direction='Y').outputs[0]
 tint=ramp(m,edge,[(0,(.022,.016,.009)),(.47,(.142,.084,.045))])
 setin(b,'Emission Color',mix(m,tint,lamp,.76,'MULTIPLY'));setin(b,'Emission Strength',1.1)
 delta=rv[:,1,:2]-rv[:,0,:2];norm=np.maximum(np.linalg.norm(delta,axis=1),.001)
 offset=(rv[:,0,:2]*delta).sum(1)/norm
 tex=np.stack((np.broadcast_to([0,0,1,1],(len(rv),4)),(offset[:,None]+norm[:,None]*[0,1,1,0])/40),2)
 o=bpy.data.objects['roads'];o.data.materials.append(m)
 o.data.uv_layers.new().data.foreach_set('uv',tex.astype('f').ravel())
 o.data.polygons.foreach_set('material_index',broad.astype('i'))
# Roadway edges and street lights near the plazas
for x,y in ways['lamps']:
 if (abs(x+839)<289 and 1170<y<2120 and abs(x+868)>30) or (350<x<933 and 22<abs(y-iy(x))<156):
  g=h(x,y);cyl('metal',x,y,g,.092,6.4,5,.065)
x,y,u,v=ways['flow'].T
sel=~(((abs(x+868)<31)&(y>1280))|((abs(x+790)<75)&(abs(y-1321)<19))|((x>310)&(x<838)&(abs(y-iy(x))<28)))
x,y,u,v=x[sel],y[sel],u[sel],v[sel]
close=(np.hypot(x+745,y-1690)<740)|((x>370)&(x<950)&(abs(y-iy(x))<150))
for s in [-1,1]:
 dots('Distant lights',np.stack([x+s*u*1.81,y+s*v*1.81,h(x,y)+1.37],1)[~close],.32,['head' if s==1 else 'ruby'],np.zeros(np.count_nonzero(~close),int))
for j in np.flatnonzero(close):
 X,Y=x[j],y[j];g=h(X,Y)+.235;a=atan2(v[j],u[j])
 body=['white','denim','silver','dark','taxi','silver','dark','white','dark'][j%9]
 box(body,X,Y,g+.18,4.26,1.87,.7,a)
 box('glass',*xy(X,Y,-.2,0,a),g+.86,2.75,1.74,.55,a)
 box(body,*xy(X,Y,-.27,0,a),g+1.4,1.75,1.56,.097,a)
 for k in [-1,1]:
  box('ruby',*xy(X,Y,-2.14,k*.56,a),g+.62,.113,.39,.179,a)
  box('head',*xy(X,Y,2.14,k*.56,a),g+.62,.113,.38,.153,a)
 if abs(X+839)<289 and 1260<Y<2010 and j%4==0:
  light('Tail wash',(*xy(X,Y,-2.51,0,a),g+.69),(1,.02,.01),35,.41)
  light('Headlight wash',(*xy(X,Y,2.61,0,a),g+.72),(.61,.78,1),59,.72)
for d in (1902,1918):
 for X in np.arange(-1104,-594,7.5):
  if X<-893 or X>-848:
   for s in [-1,0,1]:strip('paint',(X,d+s*3.48),(X+4.52,d+s*3.48),.146,.54 if abs(X+815)>130 else .285)
for s in [-1,1]:
 for d in np.arange(1895,1925,1.1):
  strip('paint',(-871+s*20.6,d),(-871+s*25.2,d),.54,.298)
 for X in np.arange(-1088,-604,19):
  if abs(X+871)>27:
   Y=1910+s*16
   light('Jongno',(X,Y,h(X,Y)+7),(1,.61,.27) if s>0 else (.71,.84,1),1380,.51)
flush('Cross streets')
# Irregular crowns in Namsan park and along the avenues
for i,c in enumerate([(.033,.12,.052),(.04,.172,.074),(.092,.218,.062),(.18,.29,.083),(.054,.145,.107)]):mat('leaf'+str(i),c)
trees=ways['trees'];x,y,g,r=trees.T
detail=((abs(y-iy(x))<24)&(x>375)&(x<780))|((abs(x+868)<45)&(y>1260)&(y<2120))
delta=np.min(((pos[160:205:2,None,:2]-trees[None,:,:2])**2).sum(2),0)
detail|=delta<14**2
distant=trees[~detail&((rnd(0,1,len(x))<.28)|(delta<215**2))]
n=len(distant)
rings=6
ring=np.arange(rings)*tau/rings
verts=np.array([(cos(a)*r,sin(a)*r,hgt) for r,hgt in [(.37,.33),(.53,.68),(.33,.9)] for a in ring]+[(0,0,1.09)])
faces=[]
for j in range(rings):
 k=(j+1)%rings
 for a in [0,6]:faces.extend([(a+j,a+k,a+j+6),(a+j+6,a+k,a+k+6)])
 faces.append((12+j,12+k,18))
v=distant[:,None,:3]+distant[:,None,3:]*(verts[None]+rnd(-.13,.13,(n,19,3)))
mesh('Namsan canopy',v.reshape(-1,3),(np.arange(n)[:,None,None]*19+faces).reshape(-1,3),['leaf'+str(i) for i in range(5)],idx=pick([0,0,0,1,1,2,3,4],len(faces)*n))
m,b=mat('sprays',(.055,.191,.062),.7)
m.use_transparent_shadow=False
if final:
 texture=image(m,'leaves');setin(b,'Base Color',texture)
 setin(b,'Alpha',mathnode(m,'GREATER_THAN',texture.node.outputs[1],.39))
 for idx in range(5):
  m=materials['leaf'+str(idx)]
  b=m.node_tree.nodes['Principled BSDF']
  tex=node(m,'TexNoise',{0:worldtex(m,1),'Scale':4.51,'Detail':4,'Roughness':.67}).outputs[0]
  col=tuple(b.inputs['Base Color'].default_value)
  setin(b,'Base Color',mix(m,col,ramp(m,tex,[(.3,(.06,.06,.06)),(.68,(1.3,1.44,1.14))]),.89,'MULTIPLY'))
  setin(b,'Normal',node(m,'Bump',{'Height':tex,'Strength':.74,'Distance':.21}).outputs[0])
spray=[]
for x,y,g,r in trees[detail]:
 cyl('bark',x,y,g-.25,r*.024,r*.64,6,r*.012)
 for j in range(9):
  a=j*2.4;u=x+cos(a)*r*.24;v=y+sin(a)*r*.24;t=g+r*rnd(.54,.92)
  beam('bark',(x,y,g+r*.33),(u,v,t),r*.012,4)
  oval('leaf'+str(rng.integers(5)),u,v,t,.162*r,.166*r,.163*r,6)
  for k in range(11):
   q,p=rnd(0,tau),rnd(-1.32,1.32)
   X,Y,Z=u+cos(p)*sin(q)*r*.152,v+cos(p)*cos(q)*r*.163,t+sin(p)*r*.183
   spray.append([X,Y,Z,r*rnd(.13,.201)])
flush('Avenue trees and branches')
p=np.array(spray)
n=len(p)
yaw=rnd(0,tau,n);el=rnd(-1.32,1.32,n)
a=(np.array([np.cos(yaw),np.sin(yaw),yaw*0])*p[:,3]).T
b=(np.array([-np.sin(yaw)*np.sin(el),np.cos(yaw)*np.sin(el),np.cos(el)])*p[:,3]).T
v=p[:,None,:3]+np.stack([-a-b,a-b,a+b,-a+b],1)
mesh('Leaves',v.reshape(-1,3),np.arange(n*4).reshape(-1,4),'sprays',np.tile(unituv,(n,1)))
# Cable car and paired suspension cables
for r in O:
 if r['tags'].get('aerialway')!='cable_car':continue
 line=r['xy']
 for a,b in zip(line,line[1:]):
  for s in [-1,1]:
   u,v=a;x,y=b
   beam('dark',(u+s*2,v,h(u,v)+11),(x+s*2,y,h(x,y)+11),.066)
 for x,y in line[1:-1]:cyl('metal',x,y,h(x,y),.54,11,8,.27)
 x,y=line[2];box('red',x-2,y,h(x,y)+6,2.6,3.2,1.25);box('glass',x-2,y,h(x,y)+7.25,2.6,3.2,1.36)
flush('Namsan cableway')

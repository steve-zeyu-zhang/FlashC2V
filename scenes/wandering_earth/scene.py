import bpy, sys, os, random
sys.dont_write_bytecode=True
import numpy as np
from math import *
from mathutils import Vector as V, Matrix as M
sys.path.insert(0,os.getcwd())
W,H,FPS,DUR=1920,752,24,55.375
N=round(FPS*DUR)
layout=sys.argv[-1]=='layout'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.resolution_x,sc.render.resolution_y,sc.render.fps=W,H,FPS
sc.frame_start,sc.frame_end=1,N
def obj(name,data):
 o=bpy.data.objects.new(name,data)
 sc.collection.objects.link(o)
 return o
cam=sc.camera=obj('Flight',bpy.data.cameras.new('Scope'))
cam.data.clip_start,cam.data.clip_end=.07,9000
def curve(t,rows):
 i=0
 while i<len(rows)-2 and t>rows[i+1][0]: i+=1
 a,b,c,d=[np.asarray(rows[j],float) for j in (max(0,i-1),i,i+1,min(len(rows)-1,i+2))]
 dt=c[0]-b[0]; u=min(1,max(0,(t-b[0])/dt))
 return ((1-u)**2*((1+2*u)*b+u*dt*(c-a)/(c[0]-a[0]))+u*u*((3-2*u)*c+(u-1)*dt*(d-b)/(d[0]-b[0])))[1:]
def rot(a,axis='Z'): return M.Rotation(a,4,axis)
def tr(p): return M.Translation(p)
def scale(k): return M.Scale(k,4)
def axes(yaw,pitch,roll=0): return rot(radians(yaw))@rot(radians(90-pitch),'X')@rot(radians(roll))
def ray(x,y,f=480): return V(((x-320)/f,(125.333-y)/f,-1))
# Tracking points in the 640 wide gate, then free flight over successive benches.
truckpath=[
 (0,86,-1,0,5.6,274,77,11,-2.35,1.93),(.65,82,-.6,0,5.4,334,81,11,-2.35,1.93),
 (1,77,0,0,5.7,426,85,11,-2.35,1.93),(1.5,65,2,0,6.65,510,119,11,-2.35,1.93),
 (2,51,4,0,8.4,545,162,11,-2.35,1.93),(2.5,35,5,0,12.3,460,132,10,-1.6,2.5),
 (3,21,5,0,16,404,130,8,-1,2.8),(3.5,9,5,0,23,317,129,4,0,3.2),
 (4,1,9,0,27.6,242,127,0,0,3.2),(4.5,-3,14,-1,35,269,125,0,0,3.2),
 (5,-5,22,-1,50,297,124,0,0,3.2),(5.5,-4,31,-1,68,315,122,0,0,3.2),
 (6,-3,39,0,93,344,114,0,0,3.2),(6.5,-2,43,0,130,355,114,0,0,3.2),
 (7,0,44,0,175,370,122,0,0,3.2),(7.5,0,41,0,233,392,126,0,0,3.2),(8,0,38,0,298,414,128,0,0,3.2)]
flight=[]
for t,y,p,r,d,u,v,x,j,z in truckpath:
 pos=V((21*t+x,j,z))-axes(y,p,r).to_3x3()@ray(u,v)*d
 flight.append((t,*pos,y,p,r,480))
flight += [
 (8.5,113,-303,213,1,35,0,480),(9,126,-375,245,2,33,-1,480),
 (10,162,-518,308,4,30,-2,480),(11,195,-670,379,5,29,-3,480),
 (12,225,-828,453,6,28,-4,480),(13,262,-992,530,6,27,-4,480),
 (14,302,-1160,615,7,26,-4,480),(15,344,-1328,697,7,25,-3,480),
 (16,388,-1495,772,8,24,-3,480),(17,384,-1660,835,10,25,-2,480),
 (18,435,-1830,892,9,22,-2,480),(18.5,484,-1920,918,7,19,-2,480),
 (19,501,-2020,947,6,17,-2,480),(20,535,-2240,933,5,10,-3,480),
 (21,574,-2475,942,4,8,-4,480),(22,640,-2730,973,3,9,-6,480),
 (23,739,-3050,1070,0,15,-8,480),(24,845,-3530,1340,-6,20,-8,480),(25,950,-4250,1720,-11,23,-6,480)]
reactor=[(23,1.0,30,120,145,0),(24,1.27,28,140,185,0),(25,1.51,26,215,157,0),(26,1.94,29,251,210,-1),(26.5,2.42,31,286,208,-2),(27,2.81,33,319,209,-4),(28,3.15,37,314,190,-9),(29,3.65,43,330,167,-14),(29.6,4.28,48,355,130,-19),(30,5.5,49,365,125,-22)]
# altitude in planetary radii, limb elevation, bank, surface travel
orbit=[(29,.006,-300,-8,-.035),(29.75,.009,-80,-7,-.02),(30,.01,4,-7,-.01),(30.5,.012,153,-6,0),(31,.014,232,-4,.009),(31.5,.016,258,-2,.016),(32,.018,240,1,.023),(32.5,.021,199,3,.03),(33,.024,162,4,.037),(33.5,.03,113,6,.046),(34,.04,22,8,.055),(34.5,.058,-119,9,.063),(35,.077,-288,10,.072),(35.5,.099,-386,11,.082),(36,.129,-380,12,.096),(36.5,.166,-254,14,.121),(37,.190,-102,17,.161),(37.5,.204,-38,19,.198),(38,.205,14,19,.22),(38.5,.284,47,14,.25),(39,.473,70,11,.29),(39.5,1.36,85,4,.31),(40,3.25,96,1,.33),(41,11.6,105,0,.35),(42,24,115,0,.36),(43,35,120,0,.37)]
station=[(42,32,525,-10,1,0,0),(43,24,407,-4,1,0,0),(43.45,14,356,-1,0,0,1),(44,16,301,-.8,0,0,2),(44.7,19,219,-3,0,0,3),(45.4,19,140,-1.8,-2,-.3,5),(46,15,68,-3,-2,-1,7),(46.7,14,-4,-6,-1,-3,9),(47.1,13,-38,-9,-2,-3,11),(47.5,6,-72,-15,-2,0,11),(47.75,-3,-109,-12.3,-1,0,9),(48,-14,-147,-10,-4,2,7),(48.5,-55,-203,-9,-10,2,6),(49,-102,-229,-6,-17,3,6),(50,-163,-271,-4,-24,4,7),(51,-224,-320,-3,-28,4,8),(52,-272,-362,0,-31,4,9),(53,-313,-388,3,-34,4,10),(54,-343,-401,6,-36,4,11),(55.4,-369,-411,9,-38,4,12)]
origin=V((-340,-1420,100))
# Change origin as the deck shrinks to a small part of the engine.
def camera(t):
 f=480
 if t<22.75:
  x,y,z,a,b,c,f=curve(t,flight); P=V((x,y,z)); A=axes(a,b,c)
 elif t<29.53:
  d,b,x,y,a=curve(t,reactor); A=axes(a,b); P=-(A.to_3x3()@ray(x,y))*d*100
  if t<25.17:
   X,Y,Z,yaw,pitch,r,f=curve(t,flight)
   k=(t-22.75)/2.42;k=k*k*(3-2*k)
   P=((V((X,Y,Z))-origin)/23).lerp(P,k)
   A=axes(yaw,pitch,r).lerp(A,k)
 elif t<40:
  h,l,r,j=curve(t,orbit)
  A=rot(-j,'X')@axes(0,degrees(acos(1/(1+h))+atan((125.33-l)/f)),-r)
  P=rot(-j,'X').to_3x3()@V((0,0,1000*(1+h)))
 else:
  x,y,z,a,b,c=curve(t,station); b-=min(4,max(0,(t-48)*1.1))
  a+=curve(t,[(42,0),(44,1),(45,-.5),(47,-1.5),(48,0),(49,1.27),(50,3.67),(51,4.56),(52,5.85),(53,7.12),(54,8.32),(55.4,9.51)])[0]
  dc,db=curve(t,[(42,0,0),(43,-1,0),(44,-17,0),(45,-19,-1),(46,-20,-1),(47,-29,-2),(47.6,-25,-3),(48,-14,-3.62),(48.5,-13,-2.2),(49,-13,-1.24),(50,-16,-1.7),(52,-18,-1.2),(55.4,-19,-.7)])
  P=V((x,y,z)); A=axes(a,b+db,c+dc)
 return tr(P)@A,f
def at(t,x,y,d):
 T,f=camera(t)
 return T@(ray(x,y,f)*d)
def pose(t):
 T,f=camera(t)
 cam.matrix_world=T
 if 20.6<=t<22.75:
  k=(t-20.6)/2.15
  reactor_body.matrix_world=tr(origin+V((0,0,-1540*(1-k*k*(3-2*k)))))@scale(23)
 else:reactor_body.matrix_world=M.Identity(4)
 if t>=22.75 and t<29.53:
  k=min(1,max(0,(t-23.17)/2.04))
  terrace.matrix_world=tr((0,0,-55*k*k*(3-2*k)))@scale(1/23)@tr(-origin)
  pit.matrix_world=tr((0,0,-78*min(1,(t-22.75)/1.18)))@scale(1/23)@tr(-origin)
 else:terrace.matrix_world=pit.matrix_world=M.Identity(4)
 cam.data.lens=f*36/640
 for o,fn,a,b in moving:
  if a<=t<=b: o.matrix_world=fn(t)
bpy.app.handlers.frame_change_pre.append(lambda s:pose((s.frame_current_final-1)/FPS))
parts=[];moving=[]
class Mesh:
 def __init__(self,name):
  self.name=name;self.v=[];self.f=[];self.col=[]
 def add(self,v,f,c,A=None):
  n=len(self.v)
  self.v.extend(v if A is None else [tuple(A@V(p)) for p in v])
  self.f.extend(tuple(n+i for i in face) for face in f)
  self.col.extend([c]*len(f))
 def use(self,T=M.Identity(4),start=0,end=23.999):
  if not hasattr(self,'data'):
   m=self.data=bpy.data.meshes.new(self.name)
   m.from_pydata(self.v,[],self.f);m.update()
   m.attributes.new('Surface','FLOAT_COLOR','FACE').data.foreach_set('color',np.array(self.col,np.float32).ravel())
   del self.v,self.f,self.col
  o=obj(self.name,self.data)
  if callable(T):moving.append((o,T,start,end))
  else:o.matrix_world=T
  parts.append((o,start,end))
  return o
 def box(self,p,s,c,A=None):
  x,y,z=p; a,b,d=[k*.5 for k in s]
  self.add([(x+i*a,y+j*b,z+k*d) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],cube,c,A)
 def tube(self,a,b,r,c,n=10,r2=None,A=None):
  u,v=V(a),V(b);w=(v-u).normalized();x=w.orthogonal().normalized();y=w.cross(x)
  if r2 is None:r2=r
  ring=[x*cos(i*tau/n)+y*sin(i*tau/n) for i in range(n)]
  self.add([tuple(p+k*q) for p,k in ((u,r),(v,r2)) for q in ring],sides(n),c,A)
 def bar(self,a,b,w,c,h=None,A=None):
  d=V(b)-V(a);B=tr((V(a)+V(b))*.5)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
  self.box((0,0,0),(w,h or w,d.length),c,B if A is None else A@B)
 def ring(self,r,y,w,d,c,n=96):
  self.add([(sin(i*tau/n)*(r+u*w),y+v*d,cos(i*tau/n)*(r+u*w)) for i in range(n) for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],[(4*i+j,4*i+(j+1)%4,4*((i+1)%n)+(j+1)%4,4*((i+1)%n)+j) for i in range(n) for j in range(4)],c)
def sides(n):return [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
cube=sides(4)
def C(rgb,k=0):return (*(v/255 for v in bytes.fromhex(rgb)),k)
steel=C('46515a'); iron=C('27313a');black=C('171f28');silver=C('919b9f');rubber=C('24282d');yellow=C('9e8150');snow=C('cad7d2',1);rock=C('464d50',2)
red=C('ff3b21',5);white=C('fff9ce',6);cyan=C('38eaff',5);amber=C('ffab4e',4)
sidesign=C('746040'); brass=C('aa8958');rim=C('b1ab92');glass=C('1a3343');pale=C('6d7b83')
def spanbox(m,profile,y,w,c,A=None):
 m.add([(x,y+k*w/2,z) for k in (-1,1) for x,z in profile],sides(len(profile)),c,A)
def ladder(m,x,y,z,h,w,r,A=None):
 for s in (-1,1):m.box((x,y+s*w,z+h/2),(r,r,h),iron,A)
 for i in range(round(h/(r*7))):m.box((x,y,z+i*r*7),(r,w*2,r*.65),steel,A)
def lattice(m,a,b,w,h,r,c,n,A=None):
 d=V(b)-V(a)
 B=tr(a)@d.to_track_quat('Z','Y').to_matrix().to_4x4()
 if A is not None:B=A@B
 L=d.length
 for s in (-1,1):
  for j in (-1,1):m.box((w*s,h*j,L/2),(r,r,L),c,B)
  for i in range(n):
   u,v=i*L/n,(i+1)*L/n;k=1-2*(i%2)
   m.bar((s*w,k*h,u),(s*w,-k*h,v),r*.62,c,A=B)
   m.bar((k*w,s*h,u),(-k*w,s*h,v),r*.55,c,A=B)
   if i%2==0:m.box((s*w,0,u),(r*.68,h*2,r*.68),c,B)
def truck(detail):
 m=Mesh('Ore tender')
 b=m.box
 b((-4.6,0,1.72),(11.9,4.34,.93),iron)
 b((4.1,0,1.77),(12.8,3.56,.79),black)
 b((-3.7,0,2.65),(12.4,4.49,.74),iron)
 b((6.7,0,2.48),(7.3,4.66,1.35),iron)
 b((-3.2,0,3.05),(12.2,4.95,.48),sidesign)
 bed=[(-11,5.87),(-10.87,4.27),(-9.4,2.87),(2.03,2.87),(3.08,4.57),(3.32,5.48),(4.67,5.71),(4.74,6.26),(-10.85,6.26)]
 spanbox(m,[(-11,6.16),(-11,4.12),(-9.35,2.95),(-9.11,3.11),(-10.46,6.16)],0,5.45,sidesign)
 spanbox(m,[(1.72,2.88),(2.11,2.94),(3.3,5.39),(4.65,5.71),(4.7,6.26),(3,6.26)],0,5.73,yellow)
 cab=[(4.13,2.45),(4.6,4.18),(6.3,4.52),(8.59,4.56),(10.6,4.13),(11.02,3.3),(10.74,2.39)]
 spanbox(m,cab,0,5.16,iron)
 b((7.34,0,4.57),(4.2,4.9,.32),steel)
 spanbox(m,[(5.75,4.46),(5.98,5.42),(7.84,5.42),(9.38,4.44)],0,3.98,glass)
 b((6.9,0,5.43),(2.36,4.27,.21),steel)
 b((10.69,0,2.04),(.73,5.63,.68),black)
 b((10.93,0,3.17),(.46,3.84,1.32),black)
 b((11.16,0,2.09),(.28,3.34,.6),steel)
 for s in (-1,1):
  y=s*2.66
  spanbox(m,bed,y,.47,sidesign)
  b((-3.2,y,6.21),(15.74,.64,.21),brass)
  b((-4.3,y,6.35),(13.64,.59,.101),rim)
  b((-4.07,y,3),(11.89,.52,.32),iron)
  b((-4.7,s*2.3,2.19),(11.52,.84,.27),pale)
  b((2.64,s*2.3,2.19),(4.36,.84,.27),steel)
  b((10.98,s*2.49,2.59),(.48,.62,1.82),iron)
  b((11.23,s*2.62,2.55),(.13,.18,.4),white)
  b((11.23,s*2.62,2.25),(.14,.18,.108),amber)
  for j in range(4):b((11.28,s*(1.75+.15*j),1.955),(.16,.133,.083),white)
  for x in (-9.6,-7.1,-4.6,-2.1,.4,2.9):
   b((x,y,2.09),(.21,.075,.08),red)
   b((x,y*1.1,6.08),(.22,.03,.064),amber)
  if detail and s==1:b((-4.7,2.77,2.14),(11.5,.07,.045),C('b53222',3))
  if not detail:
   for x in (-9.4,-7.51,-5.62,-3.73,-1.01,1.68,3.61,8.24):m.tube((x,s*1.42,.921),(x,s*2.7,.921),.91,rubber,10)
   continue
  for i in range(7):
   x=-10.3+i*1.97
   a=2.9*s
   b((x,a,4.84),(.22,.23,2.42),brass)
   m.bar((x,a,4.18),(x+.35,a,5.66),.116,steel)
   if i==6:continue
   spanbox(m,[(x+.22,4.21),(x+.33,3.76),(x+1.66,3.76),(x+1.75,5.14),(x+1.38,5.47),(x+.56,5.47)],a,.1,iron)
   b((x+1,a+s*.066,4.5),(.99,.06,1.12),sidesign)
   b((x+1,a+s*.12,4.2),(.76,.04,.31),steel)
   b((x+.96,a+s*.16,5.61),(1.75,.09,.14),yellow)
  for x,z,w in [(-4.17,3.37,11.63),(-3.38,5.83,14.31),(-5.02,2.03,10.6),(2.6,2.03,3.85)]:
   b((x,s*2.81,z),(w,.21,.12),iron)
  m.tube((-1.5,s*2.93,4.43),(1.86,s*2.52,2.18),.136,steel)
  m.tube((-1.5,s*2.93,4.43),(.28,s*2.73,3.23),.183,iron)
  for i in range(3):
   m.tube((3.5,s*(1.58+i*.35),2.35),(4.91,s*(1.58+i*.35),3.98),.156,black)
   b((6.3+i*1.44,s*2.62,3.2),(1.29,.2,1.46),steel)
   b((6.3+i*1.44,s*2.736,3.12),(1.1,.08,1.05),iron)
   b((6.3+i*1.44,s*2.78,3.46),(.47,.05,.09),black)
  for x in (5.64,6.71,7.75,8.9,10.13):
   b((x,s*2.68,4.38),(.066,.064,.67),pale)
   b((x,s*2.735,3.4),(.11,.2,1.46),iron)
  b((7.77,s*2.7,4.69),(4.91,.067,.067),pale)
  b((7.75,s*2.7,4.18),(5.12,.08,.11),black)
  b((9.88,s*2.61,3.87),(.12,.32,.08),red)
  b((6.34,s*2.7,2.41),(.82,.15,.054),cyan)
  b((5.14,s*2.67,2.3),(.22,.22,.11),red)
  b((8.1,s*2.06,4.97),(.11,.09,.79),iron)
  b((5.38,s*1.97,4.95),(.51,.68,.62),black)
  b((5.19,s*1.97,5.32),(.17,.17,.1),red)
  for x in (5.39,8.19,9.32,10.11):
   b((x,s*2.73,4.18),(.26,.16,.07),red if x<6 else silver)
  b((10.62,s*2.69,4.16),(.25,.34,.44),steel)
  for j in range(5):b((11.26,s*2.4,1.95-.11*(j//3)),(.16,.051,.05),amber)
  for j in range(3):
   m.bar((5.83+j*1.21,s*1.99,4.6),(6.13+j*.86,s*2.03,5.45),.063,iron)
  for x in (8,9):
   m.tube((x,s*2.46,4.2),(x,s*2.46,4.91),.06,silver)
  m.tube((7.09,s*2.26,4.81),(9.23,s*2.26,4.81),.103,black)
  for x in (-9.4,-7.51,-5.62,-3.73,-1.01,1.68,3.61,8.24):m.tube((x,0,.96),(x,s*2.32,.96),.34,iron)
 if detail:
  ladder(m,11.39,2.45,.49,3.21,.246,.038)
  for j in range(33):
   y=(j-16)*.094
   b((11.305,y,2.12),(.093,.052,.53),pale)
   b((11.193,y,3.33),(.093,.058,.85),iron)
  for j in range(3):b((11.25,0,2.95+j*.29),(.103,3.7,.043),steel)
  for j in range(7):b((9.94,0,4.32+.041*j),(.07,4,.061),iron)
  for j in range(9):
   x=-9.02+j*1.34
   b((x,0,3.28),(.13,4.91,.15),brass)
   m.tube((11,-1.41+j*.32,1.58-.42*sin(j*pi/9)),(11,-1.41+(j+1)*.32,1.58-.42*sin((j+1)*pi/9)),.025,rubber,5)
 return m
def mine():
 rng=random.Random(20)
 m=truck(True)
 m.use(lambda t:tr((21*t,0,0)),0,16.75)
 m.use(lambda t:tr((175-33*t,-10.8,0))@rot(pi),0,16.75)
 wheel=Mesh('Dual radial tire')
 for step in (-.286,.286):
  wheel.tube((0,step-.264,0),(0,step+.264,0),.875,rubber,24)
  for i in range(26):
   wheel.box((0,step,.875),(.119,.505,.072),C('30343a'),rot(tau*i/26,'Y')@rot(.13))
 for y,r,c in [(.55,.73,black),(.57,.63,rubber),(.614,.501,steel),(.63,.39,iron),(.655,.245,pale)]:
  wheel.tube((0,y-.075,0),(0,y,0),r,c,24)
 for j in range(8):
  wheel.box((0,.647,.334),(.065,.053,.081),silver,rot(j*pi/4,'Y'))
 for s in (-1,1):
  for x in (-9.4,-7.51,-5.62,-3.73,-1.01,1.68,3.61,8.24):
   wheel.use(lambda t,x=x,s=s:tr((21*t+x,s*2.12,.92))@rot(t*23.,'Y')@rot(0 if s==1 else pi),0,16.75)
 for x in (-9.4,-7.51,-5.62,-3.73,-1.01,1.68,3.61,8.24):
  wheel.use(lambda t,x=x:tr((175-33*t-x,-12.92,.92))@rot(-t*35.9,'Y')@rot(pi),1.5,12)
 m=truck(False)
 m.use(lambda t:tr((-24-5*t,10,0)),0,8)
 for i in range(9):
  for j in [0,1,3,4,6,7]:
   x=-494+i*136+rng.uniform(-24,24)
   y=[-97,-54,24,48,84,109,147,213][j]
   m.use(lambda t,x=x,y=y,j=j:tr((x+(1-2*(j%2))*t*14,y,0))@rot((j%2)*pi),0,13)
 m.use(lambda t:tr((231-20*t,15,0))@rot(pi),0,11)
 m.use(lambda t:tr((18+12*t,-30,0)),0,11)
 m.use(lambda t:tr((39+12*t,-72,0)),0,11)
 for i in range(3):
  m.use(tr((113+i*13,-72,0))@rot(pi/2),0,14)
 m.use(lambda t:tr((355-16*t,-212,76))@rot(pi),7,12)
 m.use(lambda t:tr((-68+21*t,-208,76)),7,12)
 g=Mesh('Haul road')
 g.box((120,40,-8),(2500,980,16),snow)
 for i in range(5):
  for j in range(11):
   x=-120+j*49+i*9;y=57-42*i;h=31 if i!=4 else 57
   if i==3 and j==5:h=36
   lattice(g,(x,y,0),(x,y,h),.52,.52,.086,steel,16)
   g.box((x,y,h),(1.31,1.44,1.05),iron)
   g.box((x,y,h+.68),(.66,.73,.51),red if j%4 else C('31ffa1',4))
   if i>0:
    for k in (-.61,.61):
     g.bar((x+k,y,h-.7),(x-9+k,y+42,30.3),.155,steel)
     g.bar((x+k,y,h-.4),(x-9+k,y+42,30.6),.115,silver)
   if j%3==0:
    g.bar((x,y,h),(x+24,y,h-3),.056,black)
    g.bar((x+24,y,h-3),(x+49,y,h),.056,black)
 for x in range(-85,350,38):
  for y in (-109,92,207):
   for j in range(6):
    a=x+j*5
    g.tube((a,y,.12),(a+rng.uniform(-2,3),y,8+rng.random()*6),11,rock,9,2)
   lattice(g,(x,y,1),(x+26,y,23),.63,.7,.16,iron,9)
   g.box((x+26,y,23),(2,3,1.6),yellow)
   g.box((x+26,y,24),(.76,.79,.6),red)
 for x,y in [(163,-112),(115,-72),(59,-39)]:
  lattice(g,(x,y,0),(x,y,64),.84,.84,.19,iron,19)
  g.box((x,y,64),(3.4,2.7,2.17),brass)
  g.box((x,y,65),(.6,.73,.76),red)
  g.bar((x,y,63),(x-32,y-79,56),.78,steel)
  g.bar((x+.55,y,63),(x-31.45,y-79,56),.65,pale)
 g.use(M.Identity(4),0,18)
 geology(rng,m)
 excavate(rng)
 works(rng)
def geology(rng,m):
 g=Mesh('Stepped basalt')
 def terrain(xs,ys,elev):
  grid=[]
  for y in ys:
   for x in xs:grid.append((x,y,elev(x,y)))
  n=len(xs)
  g.add(grid,[(i,i+n,i+n+1,i+1) for i in range(len(grid)-n) if (i+1)%n],snow)
 def level(x,y):
  u=-y
  h=.502*u-24-45*min(1,max(0,(u-1190)/231))
  h+=min(45,max(0,(x-375)*.51))*exp(-((u-1470)/216)**2)
  k=1 if u<1480 else max(0,(1780-u)/300)
  return h+min(17,u*.066)*sin(u*.051+x*.009)*k+7*cos(u*.021+x*.058)+3.2*cos(u*.1-x*.076)+rng.uniform(-3.8,3.8)+8*sin(x*.022)
 terrain(range(-820,1230,8),range(-1790,-73,5),level)
 for j in range(2):
  def cliffs(x,y):
   d=(y-248 if j==0 else -x-261)+12*sin(y*.027+x*.042)+5*sin(x*.136+y*.146)
   return d*.58+sin(d*.092)*9+sin(y*.056+x*.017)*5+sin(d*.29)*1.8+rng.uniform(-3.6,3.6)+max(0,d-315)*.52+max(0,d-517)*.18*sin(x*.035)
  terrain(range(-1330,1840,11) if j==0 else range(-1120,-180,5),range(198,1290,5) if j==0 else range(-690,378,9),cliffs)
 for i in range(9200):
  x=rng.uniform(-300,780);y=rng.uniform(-1680,-100);z=level(x,y)
  r=rng.uniform(1.,5.4)
  g.tube((x,y,z-r),(x+.28*r,y,z+.43*r),r,rock,5,r*.67)
 global pit
 pit=g.use(M.Identity(4),0,24.01)
 for j,(y,z) in enumerate([(-149,96),(-267,140),(-374,182),(-545,270),(-758,364),(-1050,522),(-1310,654),(-1450,714)]):
  g=Mesh('Ore heaps')
  for i in range(58):
   x=-330+i*18
   h=z+rng.uniform(-5,4)
   a=y+rng.uniform(-12,15)
   g.tube((x,y,h-46),(x,a,h),42,rock,13,rng.uniform(4,9))
   for l in range(10):
    v=rng.uniform(-26,24)
    g.tube((x,a+v,h-38),(x+rng.uniform(-10,9),a+v,h-abs(v)+rng.uniform(-4,5)),5,rock,5,2)
  for i in range(12):
   x=-170+i*63+rng.uniform(-14,14)
   lattice(g,(x,y+42,z-38),(x,y,z+9),1,1,.23,steel,11)
   g.box((x,y,z+10),(2,3,1.4),yellow)
   g.box((x,y,z+11),(.91,.86,.61),red)
   if i%2:
    lattice(g,(x,y,z+9),(x+82,y-46,z+48),.61,.58,.23,iron,16)
  g.use(M.Identity(4),j*.87+5,21.4)
  if j<6:
   for i in range(-7,8):m.use(tr((126+i*51,y+48,z-42))@rot((i%2)*pi),5+j*.87,17)
def cutter(m,r,n,A):
 u=r/23
 def sleeve(a,b,h,c):
  m.tube((a*u,0,0),(b*u,0,0),h*u,c,36,A=A)
 sleeve(-9,9,7.6,steel)
 sleeve(-7.4,7.4,18.5,iron)
 sleeve(-7.9,7.9,14.4,pale)
 sleeve(-8.5,8.5,11.4,iron)
 for j in range(n):
  B=A@rot(j*tau/n,'X')@scale(u)
  m.box((0,-1,21),(14,7,5),steel,B)
  m.box((0,-2,23.6),(13.4,6,.44),sidesign,B)
  m.box((0,1.3,25),(14,1.16,4.41),pale,B)
  for s in (-1,1):
   m.bar((s*6.8,-1.2,18),(s*7.66,2.8,25.72),1.62,steel,5.1,B)
   m.bar((s*7.89,-2.,8),(s*7.73,0,18.5),1.45,steel,1.96,B)
   m.box((s*6.9,0,22),(1.43,7.2,5.32),sidesign,B)
  for k in range(-3,4):m.box((k*2,1.04,27.51),(1.09,1.47,1.61),steel,B)
def reclaimer(rng,arm):
 m=Mesh('Walking excavator')
 for s in (-1,1):
  for j in (-1,1):
   m.box((s*13,j*11,-21),(10,17,9),black)
   for k in range(8):m.box((s*13,j*11-8+k*2,-20),(10.7,1.15,7.7),iron)
 for z,r,d,c in [(-15,19,7,iron),(-9,23,5,steel),(-5,20,21,iron),(8,22,1,steel),(15,18,1,silver),(16,15,6,steel),(22,11,4,black)]:
  m.tube((0,0,z),(0,0,z+d),r,c,32)
 for i in range(44):
  A=rot(i*tau/44)
  m.box((21,0,0),(1.3,2.65,12),steel,A)
  m.box((22,0,10),(.19,.19,3.5),silver,A)
  m.box((21.45,0,11.68),(.24,3.37,.23),brass,A)
  if i%2==1:m.box((22.52,0,7.32),(.39,1.6,.32),white,A)
  if i%3==1:m.box((21,0,-2.56),(1.3,2,.36),red,A)
 for x in (-7,7):
  lattice(m,(x,-2,16),(x,7,86),1.3,2,.66,iron,13)
  for y in (-6,6):
   m.bar((x,7+y*.24,82),(-86,y,16),.26,steel)
   m.bar((x,7+y*.24,80),V(arm)*.95+V((0,y,4)),.27,black)
  m.bar((x,7,80),(11+x,15,19),.88,steel)
  m.box((x,7,87),(1,1,1.2),red)
 m.bar((-7,7,85),(7,7,85),1,steel)
 lattice(m,(-3,0,14),(-107,0,14),8,5,.75,iron,15)
 for s in (-1,1):
  m.bar((0,s*7,19),(-103,s*7,19),.42,pale)
  m.bar((0,s*7,10),(-103,s*7,10),.45,brass)
  m.box((-52,s*8.15,20.8),(101,.16,.18),yellow)
  for i in range(34):
   m.box((-i*3,s*8.15,19.76),(.19,.2,2.12),iron)
   if i%6==2:m.box((-i*3,s*8.19,19.48),(.75,.46,.36),red)
 m.box((-56,0,13),(80,6,1),black)
 for x in (-84,-92,-100):
  m.box((x,0,16),(7.23,16,13),steel)
  m.tube((x,-9,16),(x,9,16),4.48,iron,14)
  m.tube((x,-9.31,16),(x,9.31,16),3,brass,14)
  for y in (-5,0,5):m.box((x,y,22),(6,4,rng.uniform(4,9)),sidesign)
 m.bar((-108,4,13),(-108,4,46),.68,steel)
 m.box((-108,4,46),(1.3,1.3,1.2),red)
 lattice(m,(4,9,15),arm,6,5,.86,iron,12)
 for i in range(100):
  x,y=rng.uniform(-16,16),rng.uniform(-15,14)
  m.box((x,y,20),(rng.uniform(1,4),rng.uniform(2,5),rng.uniform(4,20)),rng.choice([iron,steel,black,brass]))
 return m
def excavate(rng):
 for i,(t,x,y,d,size) in enumerate([(10,424,211,98,1),(11.85,416,184,190,1.04),(13,458,203,184,1.01),(14.94,500,156,151,1.18)]):
  a=at(t,x,y,d)
  if i==0:arm=V((94,-49,49))
  elif i==3:arm=rot(pi).to_3x3()@(at(16,375,24,85)-a)/size
  else:arm=V((-86,52,55)) if i==1 else V((99,56,45))
  m=reclaimer(rng,arm)
  m.use(tr(a)@scale(size)@rot(pi if i==3 else 0),7,20)
  if i!=3:
   e=Mesh('Bucket wheel')
   cutter(e,19,15,rot(-.86))
   e.use(lambda t,p=a+arm*size:tr(p)@rot(-t*.61,'X'),7,20)
   for j in range(6):
    dx=(j//2+1)*260*(1-2*(j%2))
    m.use(tr(a+V((dx,0,-8)))@scale(size)@rot(.23*j),8,19)
 m=Mesh('Triple cutting head')
 for x in (-30,0,30):cutter(m,22,14,tr((x,0,0)))
 m.tube((-42,0,0),(42,0,0),5.8,steel,24)
 P=at(16,375,24,85)
 m.use(lambda t:tr(P)@rot(.19)@rot(t*.87,'X'),13,20)
 g=Mesh('Conveyor')
 for s in (-1,1):
  a=at(15,64,-32,51)+V((0,14*s,0));b=at(15,785,40,72)+V((0,14*s,0))
  lattice(g,a,b,5,4,.77,iron,15)
  g.bar(a-V((0,0,4)),b-V((0,0,4)),1.65,black,11)
  g.bar(P+V((s*15,0,-1)),P+V((s*21,63,-32)),3.8,steel,7)
 P2=P+V((0,65,-18))
 lattice(g,P,P2,5,4,.84,iron,8)
 for s in (-1,1):
  lattice(g,P+V((s*15,0,0)),P2,2.,2.,1.,steel,8)
  g.bar(P+V((s*15,0,0)),P2+V((s*15,0,0)),3,steel)
  g.box(P2+V((s*14,0,0)),(8,19,7),steel)
 g.use(M.Identity(4),11,19.8)
 for j in range(4):
  m=Mesh('Scree')
  for i in range(154):
   x=rng.gauss(0,4);y=rng.gauss(0,3);r=rng.uniform(.08,.71)
   m.box((x,y,rng.uniform(-2,2)),(r,r,r*1.23),rock)
  def drop(t,j=j):
   u=(t-.22*j)%1.
   return tr(P+V((2,-19-7*u,-7-11*u-25*u*u)))@rot(-u*.43,'Y')
  m.use(drop,14,19)
def works(rng):
 g=Mesh('Engine terrace')
 g.box((540,-2490,837),(2200,1275,114),steel)
 for j in range(66):
  x=-489+j*32
  for i in range(12):
   y=-1912-i*104
   h=rng.uniform(1,7)
   g.box((x,y,894),(31.52,103,h*1.9),rng.choice([pale,iron,silver,steel]))
   for k in range(5):
    g.box((x+rng.uniform(-12,12),y+rng.uniform(-38,38),896+h),(rng.uniform(1,6),rng.uniform(3,25),rng.uniform(1,4)),rng.choice([pale,iron,steel,black]))
   for k in (-14,14):
    g.box((x+k,y,897+h),(1.07,103,1.1),pale)
    if j%2:g.box((x+k,y-22,898+h),(.68,2,.7),red)
 for i in range(94):
  x=rng.uniform(-200,1530);y=rng.uniform(-2970,-2050)
  r=rng.uniform(1.4,4.9)
  if abs(x-533)<59:r*=.55
  g.tube((x,y-121,903),(x,y+76,903),r,rng.choice([steel,iron,pale,silver]),12)
  for j in range(6):g.tube((x,y-119+32*j,903),(x,y-118+32*j,903),r*1.14,iron,12)
 for x,y,h in [(490,-2001,18),(575,-2275,14),(653,-2380,16),(498,-2607,19),(921,-2635,52),(342,-2480,47),(706,-2205,17),(535,-2490,10),(669,-2675,21)]:
  for i in range(55):
   u=x+rng.uniform(-30,30);v=y+rng.uniform(-21,21)
   z=h*rng.uniform(.55,1.05)+900
   g.box((u,v,(z+894)/2),(rng.uniform(4,9),rng.uniform(5,18),z-894),rng.choice([iron,steel,black,sidesign]))
   g.box((u,v,z),(4,8,.65),pale)
   if i%2:g.box((u,v-6,z-2),(.45,.54,.82),white)
 for x in (225,306,376,436):
  g.box((x,-2390,908),(47,1043,38),iron)
  for j in range(16):
   g.box((x,-1890-j*64,926),(42,50,9),steel)
   g.box((x+21,-1890-j*64,915),(3,46,8),black)
   for k in range(8):g.box((x+23,-1909-j*64+5*k,915),(1,2,.7),white)
 for s in (-1,1):
  x=507+s*14
  g.tube((x,-2180,908),(x,-1870,908),2.85,silver,14)
  for i in range(24):
   g.box((x,-1877-i*13,910),(3,1.6,3),iron)
   g.box((x,-1877-i*13,912),(.79,.95,.52),red)
  pos=at(20,334+s*55,95,73)
  lattice(g,(pos.x,pos.y,897),pos,1.42,1.44,.37,iron,6)
  g.box(pos,(4.,3.,4),iron)
  g.box(pos+V((0,-1.55,0)),(1.61,.81,2.36),red)
  for j in (-1,1):
   g.bar(pos+V((1.6*j,-2.1,-1.84)),pos+V((-1.6*j,-2.1,1.84)),.39,iron)
 for i in range(83):
  x=rng.uniform(337,723)
  g.box((x,-1861,897),(rng.uniform(3,11),22,rng.uniform(1,5)),rng.choice([iron,pale,black]))
  if i%4==0:g.box((x,-1869,900),(1,1,.32),white)
 for j in range(2):
  for i in range(70):
   x=466+j*84+rng.uniform(-18,18)
   y=rng.uniform(-2150,-1874)
   h=rng.uniform(2.5,9)
   g.box((x,y,899),(rng.uniform(2,9),rng.uniform(7,24),h),rng.choice([steel,iron,pale]))
   g.box((x,y,899+.5*h),(3,3,.34),silver)
 for x in (377,627,805):
  lattice(g,(x,-1940,912),(x,-1780,880),4,4,.86,steel,16)
 for i in range(35):
  g.box((102+36*i,-1610,758),(35,54,14),steel)
  g.box((102+36*i,-1610,766),(32,36,4),silver)
 g.box((507,-1990,905),(25,247,6),pale)
 for i in range(35):g.box((507,-1870-i*7,908.3),(22,6.28,1.),steel if i%3==0 else silver)
 for x in range(-900,2000,97):
  g.box((x,-1640,660),(96,77,172),iron)
  g.box((x,-1640,753),(88,83,14),pale)
  if x%3:
   lattice(g,(x,-1866,890),(x,-1670,781),7,5,1,steel,16)
 for x in range(-1100,2100,70):
  z=rng.uniform(895,1300)
  g.tube((x,1290,396),(x,1290,z+210),212,snow,9,24)
 for i in range(22):
  x=rng.uniform(30,922);y=rng.uniform(-2870,-2080)
  z=908 if abs(x-558)<82 else 923
  lattice(g,(x-87,y,z),(x+71,y,z),1.7,2.7,.42,iron,22)
  for j in range(11):g.box((x+j*13-72,y-3,z),(.78,.49,.45),white)
 for x in range(-1500,1910,47):
  g.box((x,1220,420),(46,230,966),iron)
  g.box((x,1220,913),(45,230,rng.uniform(7,29)),pale)
 global terrace
 terrace=g.use(M.Identity(4),4,25.6)
def bowl():
 rng=random.Random(82)
 m=Mesh('Combustion chamber')
 glow=C('ffb66c',3);hot=C('ffdda3',4);rust=C('9d563b');coal=C('402a2b')
 m.tube((0,0,-24),(0,0,-1.8),109,coal,128)
 for i in range(192):
  A=rot(i*tau/192)
  h=rng.uniform(29,35)
  m.box((0,101,h/2-3),(3.4,8,h+6),rng.choice([rust,coal,sidesign]),A)
  m.box((0,97,h/2),(2.53,1,h),rng.choice([rust,sidesign,steel]),A)
  m.box((1.3,96,h*.51),(.36,.5,h*.98),glow,A)
  m.box((0,101,h),(2.7,7,1.6),rim,A)
  m.box((0,97,h+1),(2.4,1.6,1.4),hot,A)
  if i%4==0:m.box((0,102,h+2),(.55,3,5),pale,A)
  for j in range(6):
   x=rng.uniform(16,92)
   m.box((0,x,.1),(x*.028,6,3),rng.choice([rust,coal,brass,iron]),A)
   if rng.random()<.36:m.box((0,x,1.98),(x*.023,3,.43),glow,A)
  if i%24==0:
   m.box((0,52,5),(13,86,10),coal,A)
   for s in [-1,1]:
    m.box((s*4.42,53,10),(1.18,86,.85),glow,A)
    m.box((s*6.54,53,6),(.74,86,4.7),rust,A)
   m.box((0,52,10),(4.7,85,1),hot,A)
   for j in range(11):
    m.box((0,20+7*j,10.55),(5,.39,.26),brass,A)
  if i%6==0:
   m.box((0,111,7),(10,12,22),iron,A)
   for j in range(6):m.box((j*1.8-4.5,119,6),(.51,25,12),steel,A)
 for z,w,r,c in [(0,9,20,iron),(8,6,17,coal),(13,2,15,brass),(15,2,12,coal),(17,3,7,rust),(19,1,4,glow)]:
  m.tube((0,0,z),(0,0,z+w),r,c,48)
 for j in range(49):
  A=rot(j*tau/49)
  m.box((0,16,10),(1.43,3,6+rng.random()*5),rng.choice([coal,iron,rust]),A)
  if j%3==0:m.box((0,13,15),(1.26,2,.21),glow,A)
 global reactor_body
 reactor_body=m.use(M.Identity(4),20.6,29.53)
def platform():
 rng=random.Random(533)
 m=Mesh('Spinal dock')
 enamel=C('b1b6ad');tile=C('384352');gray=C('747b7e')
 window=C('9ccacd',3);cabin=C('c4b5a4',3);dull=C('536a6d',3)
 led=C('de3e27',3)
 metal=[iron,black,pale,steel,tile]
 def cyl(y,h,r,c,r2=None,n=32,A=None):
  m.tube((0,y,0),(0,y+h,0),r,c,n,r2,A)
 def hoop(y,r,w,h,c,n=96):m.ring(r,y,w,h,c,n)
 def pod(y,r,length,A):
  B=A@tr((0,y,r))
  cyl(-length*.5,length,2.57,steel,None,16,B)
  for k in (-1,1):
   cyl(k*length*.375,1,2.86,silver,None,16,B)
   cyl(k*length*.504,.31,2.33,iron,None,16,B)
   cyl(k*length*.524,.33,1.6,pale,None,16,B)
  m.box((0,0,2.52),(1.2,length*.59,.16),black,B)
  m.box((0,0,2.61),(.44,length*.41,.19),cabin,B)
 for y,h,r,c in [(-85,33,6.2,black),(-52,66,4.82,iron),(14,44,6.3,black),(58,68,5.32,iron),(126,26,7.13,black),(152,54,4.65,iron),(206,42,6.47,steel),(248,96,4.03,black),(344,55,5.45,iron),(399,19,3.9,steel)]:
  cyl(y,h,r,c)
  for i in range(14):
   a=i*tau/14
   B=rot(a,'Y')
   m.box((0,y+h*.5,r),(rng.uniform(.61,1.81),h,.32),rng.choice(metal),B)
   m.box((.8,y+h*.5,r+.16),(.136,h,.12),silver,B)
   for j in range(6):
    b=y+h*(j+.5)/6
    m.box((0,b,r+.287),(1.66,h*.137,.46),rng.choice(metal),B)
    if rng.random()<.29:m.box((.15,b,r+.536),(.18,1,.054),cabin if i%2 else led,B)
  for j in range(7):
   z=y+(j+.4)*h/7
   cyl(z,.46,r+.79,rng.choice(metal))
   cyl(z+.46,.18,r+.85,silver)
 for y in (-62,-19,18,74,117,142,216,242,314,351,398):
  for k in range(3):
   cyl(y+1.83*k,1.58,7.15+k*.52,iron if k!=1 else gray)
   cyl(y+1.83*k,.22,7.41+k*.52,silver)
  for j in range(18):
   B=rot((j+.3)*tau/18,'Y')
   m.box((0,y+3,8.02),(1.74,3.66,1.25),rng.choice(metal),B)
   if j%3==0:m.box((0,y+2.44,8.74),(.57,1,.18),led if j%2 else cabin,B)
 for j in range(6):
  B=rot(j*tau/6+.36,'Y')
  for y in (105,266,384):pod(y,6.4,25,B)
  for k in range(12):
   y=34*k
   for a in (-1,1):
    m.box((a*(2.66+k%3*.51),y+5,6.72),(.48,14.75,1.26),rng.choice(metal),B)
    m.box((a*2.51,y+1,7.42),(.24,4.74,.23),enamel if k%3 else dull,B)
    m.bar((a*3.46,y+12,6.4),(a*5.46,y+18,6.91),.46,gray,A=B)
   m.box((1,y,6.92),(2.77,5.81,1.37),black,B)
   m.box((1.31,y,7.72),(.764,2.83,.26),gray,B)
   if k%4==1:m.box((1.19,y,7.81),(.42,1.86,.24),window,B)
  lattice(m,(0,352,6),(0,353,57),1.12,1.45,.22,gray,22,B)
  m.box((0,353,31),(1.3,2.3,51),iron,B)
  for s in (-1,1):
   m.box((s*1.16,353,33),(.21,3,49),steel,B)
   m.bar((0,345,8),(s*1.4,353,26),.67,pale,A=B)
  m.box((0,353,58),(.72,.75,.63),led,B)
 for j in range(5):
  A=rot(j*tau/5+.15,'Y')
  pod(140,11.66,29,A)
  m.box((0,141,9.45),(3.2,3.7,7.87),iron,A)
  D=A@tr((0,139,12))
  cyl(-17,39,1.72,pale,None,18,D)
  for a,r,c in [(-18,3.8,steel),(-19,3.31,iron),(-20,2.67,pale),(-21,2.29,steel),(-21.5,1.5,black),(-22,.95,gray)]:
   cyl(a,1.01,r,c,None,24,D)
  for k in range(17):
   d=D@rot(k*tau/17,'Y')
   m.box((0,-20.64,2.57),(.48,1.57,.61),rng.choice([steel,gray,iron,enamel]),d)
  m.bar((0,129,9),(0,52,6),1.34,gray,A=A)
  m.bar((0,151,9),(0,242,45),.83,steel,A=A)
 for y in (54,126,197):
  for j in range(4):
   B=rot(j*pi/2+1.12,'Y')
   m.box((0,y,8.51),(2.5,20,2.37),steel,B)
   m.box((0,y+5,9.79),(2,5.85,.22),cabin if j==0 else enamel,B)
 for j in range(5):
  B=rot(.09+j*tau/5,'Y')
  m.box((0,393,6.3),(4.17,25,2.8),gray,B)
  m.bar((0,403,7),(0,415,4.64),1.3,enamel,3.2,B)
  m.box((0,398,7.76),(1.8,8,.24),cabin,B)
 m.use(M.Identity(4),42.5,56)
 m=Mesh('Dockyard')
 for y,r,w,h in [(249,46,3.2,7),(-19,55,4.3,8),(-62,26,4.33,6.55)]:
  hoop(y,r,w,h,iron)
  for s in (-1,1):
   hoop(y+s*h*.51,r+w*.38,.81,.48,gray)
   hoop(y+s*h*.43,r-w*.61,.54,.4,steel)
   hoop(y+s*h*.31,r+w*.53,.41,.34,pale)
  for j in range(84):
   B=rot(tau*j/84,'Y')
   m.box((0,y-h*.53,r),(r*.064,.73,w*.63),rng.choice(metal),B)
   if j%2==0:
    m.box((0,y,r+w*.63),(1.2,h*.95,1.41),rng.choice(metal),B)
    if j%3==0:m.box((0,y-h*.61,r+w*.11),(.82,.44,w*.37),cabin if r!=26 else gray,B)
   m.box((0,y+h*.52,r),(1.33,.66,w*.81),rng.choice(metal),B)
  if r==55:
   for j in range(24):
    B=rot(j*tau/24,'Y')
    m.box((0,y-9,r-3),(9.58,12,3.44),rng.choice([steel,iron,black]),B)
    if j%4==0:m.box((0,y-15,r-3.4),(6.37,1,1.54),cabin,B)
  for j in range(6):
   B=rot(.26+j*pi/3,'Y')
   if r==55:
    m.bar((0,-48,9),(0,y,r-2),1.53,iron,3.4,B)
    m.bar((0,18,9),(0,y,r-2),1.26,pale,1.7,B)
   else:
    lattice(m,(0,y,6),(0,y,r-2),1,1.21,.28,gray,9,B)
    m.box((0,y,r*.55),(1.77,2,r*.83),steel,B)
    for s in (-1,1):m.box((s,y,r*.55),(.34,1.3,r*.83),pale,B)
   m.box((0,y,r),(3,h+1,w+1.1),steel,B)
 for z,r,h,c in [(-86,6,3,steel),(-87,5.6,1,black),(-87.4,4.1,1,iron),(-87.7,2.9,1,silver),(-88,2.64,1,black),(-88.12,1.59,.6,cabin)]:
  cyl(z,h,r,c)
 for i in range(6):m.box((0,-88.47,1),(.24,.12,2.12),iron,rot(i*pi/3,'Y'))
 for j in range(3):
  B=rot(1.018+j*tau/3,'Y')
  lattice(m,(0,-60,26),(0,-20,106),1.52,1.49,.4,pale,19,B)
  m.bar((0,-60,26),(0,-20,106),1.98,steel,2,B)
  for s in (-1,1):m.bar((s*1.31,-60,26),(s*1.36,-20,106),.19,enamel,A=B)
 m.use(M.Identity(4),42.65,56)
 m=Mesh('Habitat')
 for y,r,w,h,c in [(-30,103,4.6,5.9,iron),(-23,104,6.5,6,steel),(-14,106,3.4,4,iron),(7,109,4,6,iron),(14,106,1.7,2,steel),(-3,86,1.1,1.6,iron),(6,57,4.55,6,iron),(-31,47,3.32,5.5,steel)]:
  hoop(y,r,w,h,c,192)
  for s in (-1,1):
   hoop(y+h*.48,r+s*w*.5,.48,.53,pale,192)
   hoop(y-h*.51,r+s*w*.38,.28,.45,gray,192)
 for i in range(48):
  B=rot(i*tau/48+.18,'Y')
  for k in range(4):
   D=B@rot(k*tau/192,'Y')
   for r,y in [(103,-31),(106,-19),(109,7),(53,-19)]:
    m.box((0,y,r),(r*.028,5.64,5.67),rng.choice(metal),D)
   for s in (-1,1):
    m.box((0,-34.08,103+s*1.02),(2.69,.32,1.55),iron,D)
    for u in (-.94,-.18,.7):
     m.box((u,-34.38,103+s*1.06),(.52,.18,.59),rng.choice([window,dull,window,dull,steel]),D)
    m.box((0,-23+s*2,108),(2.23,1.03,.39),dull,D)
   m.box((0,-28,99.4),(1.62,5,.78),rng.choice([pale,steel,gray,black]),D)
   m.box((0,-24,47),(1.11,2,1.49),rng.choice([steel,dull,iron]),D)
   m.box((0,8,108),(1.46,12,3.31),rng.choice(metal),D)
   if i%5==0:
    m.box((0,-19,54),(1,10,2.67),cabin,D)
  m.bar((0,-28,99),(0,13,109),.69,pale,1.03,B)
  m.bar((0,-20,105),(13.7,9,108),.47,steel,A=B)
  m.bar((0,-24,105),(-13.7,9,108),.41,steel,A=B)
  if i%2==0:
   lattice(m,(0,-25,53),(0,-25,101),1.36,1.07,.22,steel,13,B)
   m.box((0,-25,76),(.87,1.55,50),pale,B)
   m.box((0,-26.6,76),(.41,.22,47),dull,B)
   m.bar((0,-28,61),(0,-28,88),.84,gray,A=B)
   for z in (62,67,82,89,92):
    m.box((0,-28.46,z),(.79,.78,2.22),rng.choice([dull,gray,cabin]),B)
   m.box((0,-25,98),(3.44,5.31,7.7),steel,B)
   m.box((0,-26.76,59),(1.3,1.18,3.2),gray,B)
   m.bar((0,0,55),(0,-22,100),.7,iron,A=B)
   m.box((0,-27.83,97),(1.51,1.21,1.84),cabin,B)
   m.box((0,8,84),(1.53,2,51),steel,B)
   for s in (-1,1):m.bar((0,-30,101),(s*7,7,56),.22,pale,A=B)
  else:
   m.bar((0,-26,54),(0,-22,104),.47,pale,A=B)
   m.bar((0,3,55),(0,9,106),.76,gray,A=B)
  for j in range(10):
   a=-29+j*4.44
   m.box((0,a,52),(3.53,3.61,rng.uniform(3.3,8.41)),rng.choice(metal),B)
   m.box((0,a,55.8),(.64,1.91,.55),cabin if j%4==0 else pale,B)
  if i%4==0:
   pod(-5,106,19,B)
   m.box((0,7,111),(.87,3.2,1.18),led,B)
 m.use(lambda t:rot((t-48.)*.064,'Y'),43,56)
mine();bowl();platform()
from gpu_render import movie
movie(sys.modules[__name__])

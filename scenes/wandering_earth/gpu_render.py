from ctypes import *
import subprocess, numpy as np, time
from mathutils import Vector as V,Matrix

e=CDLL('libEGL.so.1');g=CDLL('libGL.so.1')
e.eglGetDisplay.restype=e.eglCreateContext.restype=c_void_p
d=c_void_p(e.eglGetDisplay(0))
assert e.eglInitialize(d,0,0) and e.eglBindAPI(0x30A2)
c=c_void_p(e.eglCreateContext(d,0,0,0))
assert e.eglMakeCurrent(d,0,0,c)
g.glGetString.restype=c_char_p
print('Blender GL device',g.glGetString(0x1f01),flush=True)
def ptr(a):return c_void_p(a.ctypes.data)
def alloc(f):
 n=c_uint();f(1,byref(n));return n.value
def program(v,f):
 p=g.glCreateProgram()
 for stage,source in [(35633,v),(35632,f)]:
  s=g.glCreateShader(stage)
  g.glShaderSource(s,1,byref(c_char_p((header+source).encode())),None)
  g.glCompileShader(s)
  ok=c_int()
  g.glGetShaderiv(s,35713,byref(ok))
  if not ok:
   log=create_string_buffer(16384);g.glGetShaderInfoLog(s,16384,None,log)
   raise RuntimeError(log.value)
  g.glAttachShader(p,s)
 g.glLinkProgram(p)
 g.glGetProgramiv(p,35714,byref(ok))
 if not ok:
  log=create_string_buffer(16384);g.glGetProgramInfoLog(p,16384,None,log)
  raise RuntimeError(log.value)
 return p
def use(p,**kw):
 global active
 g.glUseProgram(p);active=p
 for k,v in kw.items():uniform(k,v)
def uniform(k,v):
 n=g.glGetUniformLocation(active,k.encode())
 if n<0:return
 if isinstance(v,Matrix):
  a=np.array(v,np.float32);g.glUniformMatrix4fv(n,1,1,ptr(a))
 elif np.isscalar(v):g.glUniform1f(n,c_float(v))
 else:getattr(g,'glUniform%df'%len(v))(n,*map(c_float,v))
def texture(slot,w,h,fmt,mips=1):
 n=alloc(g.glGenTextures);g.glActiveTexture(33984+slot);g.glBindTexture(3553,n)
 g.glTexStorage2D(3553,mips,fmt,w,h)
 for a,b in [(10241,9987 if mips>1 else 9729),(10240,9729),(10242,33071),(10243,33071)]:g.glTexParameteri(3553,a,b)
 return n
def target(slot,w,h,depth=False,mips=1,fmt=34842):
 n=alloc(g.glGenFramebuffers);g.glBindFramebuffer(36160,n)
 tex=texture(slot,w,h,fmt,mips)
 g.glFramebufferTexture2D(36160,36064,3553,tex,0)
 if depth:
  r=alloc(g.glGenRenderbuffers);g.glBindRenderbuffer(36161,r);g.glRenderbufferStorage(36161,36012,w,h)
  g.glFramebufferRenderbuffer(36160,36096,36161,r)
 assert g.glCheckFramebufferStatus(36160)==36053
 return n,w,h
def bind(f):
 n,w,h=f;g.glBindFramebuffer(36160,n);g.glViewport(0,0,w,h)
def upload(m):
 m.calc_loop_triangles()
 a=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',a.ravel())
 b=np.empty((len(m.polygons),4),'f');m.attributes['Surface'].data.foreach_get('color',b.ravel())
 i=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',i.ravel())
 j=np.empty(len(i),'i');m.loop_triangles.foreach_get('polygon_index',j)
 arr=np.empty((len(i),3,7),'f');arr[:,:,:3]=a[i];arr[:,:,3:]=b[j,None,:]
 n=alloc(g.glGenVertexArrays);g.glBindVertexArray(n);g.glBindBuffer(34962,alloc(g.glGenBuffers))
 g.glBufferData(34962,c_size_t(arr.nbytes),ptr(arr),35044)
 for l,size,ofs in ((0,3,0),(1,4,12)):
  g.glEnableVertexAttribArray(l);g.glVertexAttribPointer(l,size,5126,0,28,c_void_p(ofs))
 return n,len(j)*3
def draw(t):
 for o,start,end in scene.parts:
  if start<=t<=end:
   uniform('model',o.matrix_world)
   vao,count=buffers[o.data];g.glBindVertexArray(vao);g.glDrawArrays(4,0,count)
def screen():g.glDrawArrays(4,0,3)
def frame(t,ns):
 for i in range(ns):
  u=max(0,t+((i+.5)/ns-.5)*.55/24)
  scene.pose(u)
  T=scene.cam.matrix_world.copy();eye=T.translation
  f=scene.cam.data.lens*640/36
  P=Matrix(((f/320,0,((i*.75488)%1-.5)*1.98/W if ns>1 else 0,0),(0,f/125.333,((i*.56984)%1-.5)*1.98/H if ns>1 else 0,0),(0,0,-1.00001,-.14),(0,0,-1,0)))
  view=P@T.inverted()
  lit=V((-.53,.85,.69) if u<30 else (.74,.57,.46)).normalized()
  width=scene.curve(u,[(0,25),(4,39),(6,143),(9,380),(11,355),(16,281),(20,440),(23,1100),(25,236),(30,200),(43,180),(52,248)])[0]
  aim=eye-T.col[2].xyz*width*.6 if u<22.75 else V((0,0,0))
  if u>40:aim.y=max(0,eye.y-60)
  sunview=Matrix.Diagonal((1/width,1/width,-1/(width*4),1))@lit.to_track_quat('Z','Y').to_matrix().to_4x4().inverted()@Matrix.Translation(-aim)
  vp=dict(t=u,eye=eye,world=T,view=view,light=lit,sunview=sunview)
  if i==0 and (u<29.53 or u>42.5):
   bind(shadow);g.glEnable(2929)
   g.glClearColor(*map(c_float,[1,1,1,1]));g.glClear(16640)
   use(depth,view=sunview);draw(u)
  g.glEnable(2929)
  bind(geo)
  g.glClearColor(*map(c_float,[0,0,0,0]));g.glClear(16640)
  use(mesh,**vp);draw(u)
  g.glDisable(2929)
  bind(fx)
  if i:
   g.glEnable(3042);g.glBlendFunc(1,1)
  head=view@V((21*u+11,-2.35,1.93,1))
  spot=(320*(1+head.x/head.w),125.333*(1-head.y/head.w)) if head.w>0 else (-1000.,-1000.)
  use(comp,**vp,spot=spot,weight=1/ns,sun=scene.curve(u,sun),earth=scene.curve(u,earth),plume=scene.curve(u,plume))
  screen()
  if 29.53<=u<39.61:
   g.glEnable(3042);g.glBlendFunc(1,1)
   use(field,**vp,weight=1/ns)
   g.glDrawArrays(4,0,6*2800)
  g.glDisable(3042)
 bind(result)
 g.glActiveTexture(33985);g.glGenerateMipmap(3553)
 use(post,t=t,sun=scene.curve(t,sun));screen()
 g.glReadPixels(0,0,W,H,6407,5121,ptr(pixels))
 err=g.glGetError()
 if err:raise RuntimeError(hex(err))
 return pixels[::-1].tobytes()
sun=[(39,396,-160),(40,378,15),(40.5,365,69),(41,347,100),(42,327,123),(43,319,128),(44,315,132),(46,301,138),(47,291,143),(48,285,147),(49,267,151),(50,239,157),(51,207,162),(52,175,166),(53,147,167),(54,127,168),(55.4,115,169)]
earth=[(39,404,501,438),(39.5,341,310,226),(40,317,217,122),(40.5,303,171,67),(41,301,144,39),(42,300,133,19),(43,301,134,13),(44,298,136,11),(46,292,142,10),(48,278,149,10),(49,267,151,10),(50,254,153,10),(51,237,157,10),(52,232,161,10),(53,211,164,10),(54,191,165,10),(55.4,178,166,10)]
plume=[(29,341,50,300),(29.5,350,80,300),(29.8,372,98,300),(30,360,85,300),(31,319,34,300),(32,310,12,300),(33,310,5,300),(34,316,3.8,238),(35,320,1.8,181),(36,322,1.2,152),(37,322,.7,122),(38,317,.4,130)]
# All passes share the evaluated Blender transforms and triangle buffers.
def movie(s):
 global shadow,depth,scene,geo,fx,result,pixels,buffers,W,H,header,mesh,comp,post,field
 scene=s;W,H=s.W,s.H
 header,vert,frag,full,composite,finish,points,rays=open('flight.glsl').read().split('// PASS')
 header='#version 450\n#define FLAT %d\n#define SIZE vec2(%d,%d)\n'%(s.layout,W,H)+header
 mesh=program(vert,frag);comp=program(full,composite);post=program(full,finish);field=program(points,rays)
 depth=program(vert,'out float z;void main(){z=gl_FragCoord.z;}')
 shadow=target(3,4096,4096,True,fmt=33326)
 g.glActiveTexture(33988);g.glBindTexture(32879,alloc(g.glGenTextures))
 g.glTexStorage3D(32879,1,33321,128,128,128)
 noise=np.random.default_rng(177).integers(0,256,(128,128,128),dtype=np.uint8)
 g.glTexSubImage3D(32879,0,0,0,0,128,128,128,6403,5121,ptr(noise))
 g.glTexParameteri(32879,10241,9729)
 if not s.layout:
  texture(5,640,100,33321)
  g.glTexSubImage2D(3553,0,0,0,640,100,6403,5121,c_char_p(open('build/letters','rb').read()))
 buffers={m:upload(m) for m in set(o.data for o,_,_ in s.parts)}
 geo=target(0,W,H,True);fx=target(1,W,H,mips=8);result=target(2,W,H,fmt=32849)
 pixels=np.empty((H,W,3),np.uint8)
 export(s)
def export(s):
 target='layout' if s.layout else 'final'
 cmd='ffmpeg -loglevel error -y -f rawvideo -s 1920x752 -r 24 -pix_fmt rgb24 -i -'.split()
 if not s.layout:cmd+='-i build/audio.wav -c:a aac -b:a 256k'.split()
 cmd+='-vf scale=in_range=full:out_range=limited:out_color_matrix=bt709 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -threads 16 -preset fast -crf 16 -pix_fmt yuv420p -movflags +faststart'.split()
 tic=time.time()
 with subprocess.Popen(cmd+['build/'+target+'.mp4'],stdin=subprocess.PIPE) as enc:
  for i in range(s.N):
   t=i/s.FPS
   ns=22 if 2.6<t<3.77 or 9.45<t<10.75 or 14.13<t<16.22 or 18<t<21.81 or 43<t<48.65 else 10
   enc.stdin.write(frame(t,1 if s.layout else ns))
   if i%180==0:print(target,i,round(time.time()-tic,2),flush=True)
 if enc.returncode:raise RuntimeError(enc.returncode)
 print(target,'seconds per frame',(time.time()-tic)/s.N,flush=True)

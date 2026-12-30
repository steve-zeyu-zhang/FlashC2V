# Six EEVEE faces per site, resampled into linear latitude-longitude maps for off-screen reflections.
import bpy,numpy as np,os
from mathutils import Vector
sc=bpy.context.scene
probe=bpy.data.objects.new('Reflection capture',bpy.data.cameras.new('Cube'))
sc.collection.objects.link(probe)
sc.camera=probe
probe.data.angle=np.pi/2
probe.data.clip_end=3400
probe.data.clip_start=.32
sc.use_nodes=False
sc.render.use_motion_blur=False
sc.eevee.use_overscan=False
sc.eevee.use_raytracing=False
sc.eevee.taa_render_samples=3
n=512
sc.render.resolution_x=sc.render.resolution_y=n
sc.render.image_settings.file_format='OPEN_EXR'
sc.render.image_settings.color_depth='16'
sc.render.filepath=os.path.abspath('.tmp/capture.exr')
y,x=np.mgrid[:n*2,:n*4].astype('f')+.5
lat=(y/n-.999999)*np.pi/2;lon=(2-x/n)*np.pi/2
ds=np.stack([np.cos(lon)*np.cos(lat),np.sin(lon)*np.cos(lat),np.sin(lat)],-1)
face=np.argmax(abs(ds),axis=2)
im=bpy.data.images.new('Sphere',4*n,2*n,float_buffer=True)
im.file_format='OPEN_EXR'
for key,frame,eye in [('shops',45,(513,-2063,61)),('hotel',352,(-795,1325,79)),('crossing',421,(-866,1707,50)),('high',645,(-880,1852,99))]:
 sc.frame_set(frame);probe.location=eye
 pano=np.ones((2*n,4*n,4),'f')
 for i in range(3):
  for s in [-1,1]:
   pick=(face==i)&(ds[:,:,i]*s>0)
   q=Vector(np.eye(3)[i]*s).to_track_quat('-Z','Y')
   probe.rotation_euler=q.to_euler()
   bpy.ops.render.render(write_still=True)
   shot=bpy.data.images.load(sc.render.filepath,check_existing=False)
   pixels=np.empty(n*n*4,'f');shot.pixels.foreach_get(pixels)
   bpy.data.images.remove(shot)
   local=ds[pick]@np.array(q.to_matrix(),'f')
   a,b=np.clip((.5-.5*local[:,:2]/local[:,2:])*n,0,n-1).astype(int).T
   pano[pick]=pixels.reshape(n,n,4)[b,a]
 im.pixels.foreach_set(pano.ravel())
 im.filepath_raw=os.path.abspath('build/'+key+'.exr')
 im.save()

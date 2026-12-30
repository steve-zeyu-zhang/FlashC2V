import numpy as np,json
from PIL import Image,ImageDraw,ImageFilter,ImageChops
rng=np.random.default_rng(512)
rnd=rng.uniform
def write(name,a):
 Image.fromarray(np.clip(a,0,255).astype('uint8')).save('build/'+name+'.png',compress_level=1)
def noise(n,m):
 return np.asarray(Image.fromarray(rng.standard_normal((n,n),dtype='f')).resize((m,m),Image.Resampling.BICUBIC))
# Mean reflected radiance from nearby shopfronts, passing cars and overhead lanterns, in plan
def pools():
 d=np.load('build/ways.npz')
 roads=d['roads']; lamps=d['lamps'];cars=d['flow']
 size=(4330,6100)
 def origin(x,y):return round(2000+x),round(3050-y)
 def layer():
  a=Image.new('RGB',size)
  return a,ImageDraw.Draw(a)
 im,dr=layer()
 for road in roads:
  u,v,_=road[0]-road[3]
  w=u*u+v*v
  if w<13:continue
  dr.polygon([origin(x,y) for x,y,_ in road],fill=(76,48,26) if w>37 else (58,35,20))
 a,brush=layer()
 def spot(x,y,col,r=2):
  u,v=origin(x,y)
  brush.ellipse((u-r,v-r,u+r,v+r),fill=col)
 for x,y in lamps:
  spot(x,y,[(240,165,93),(255,191,137),(255,148,63),(195,217,255)][rng.integers(4)],3)
 for p in json.load(open('data/places.json')):
  x,y=p['xy']
  if p['kind'] in ('restaurant','pub','bar','cafe','convenience','clothes','fast_food','bakery','hotel'):
   spot(x,y,[(202,147,99),(181,136,111),(98,164,206),(226,101,78),(244,189,113),(245,180,135),(157,128,209)][rng.integers(7)],rng.integers(2,5))
 for y in range(1350,2300,23):
  for x in [-888,-850]:spot(x,y,(227,165,95),3)
 for t in np.arange(0,np.pi*2,.25):
  spot(-791+54*np.cos(t),1401+49*np.sin(t),(226,175,105),3)
 result=ImageChops.add(im.filter(ImageFilter.GaussianBlur(3)),a.filter(ImageFilter.GaussianBlur(5)))
 result=ImageChops.add(result,a.filter(ImageFilter.GaussianBlur(1.77)).point(lambda x:x*.51))
 a,brush=layer()
 for x,y,u,v in cars:
  spot(x+3*u,y+3*v,(123,151,194),1)
  spot(x-3*u,y-3*v,(131,35,21),1)
 result=ImageChops.add(result,a.filter(ImageFilter.GaussianBlur(1.5)))
 # Illuminate smaller lanes and the doors of businesses, leaving unoccupied roofs cool.
 a,brush=layer()
 for p in json.load(open('data/places.json')):
  if p['kind'] not in ('bar','cafe','pub','restaurant','bakery','fast_food','clothes','convenience'):continue
  x,y=p['xy']
  spot(x,y,[(255,124,65),(255,210,137),(129,163,235),(248,126,124)][rng.integers(4)],2)
 for x,y,w,r in d['trees']:
  if -1560<y<-180 and abs(x-.44*(-y))<143 and rng.random()<.162:spot(x,y,(255,183,84) if x%4<3 else (169,217,255),6)
 result=ImageChops.add(result,a.filter(ImageFilter.GaussianBlur(6)))
 # Light cast out of entries and service lanes, coloured by lamp type.
 a,brush=layer()
 for q in roads[::4]:
  x,y,z=q.mean(0)
  if (abs(x+868)<59 and y>1260) or (x>275 and abs(y+2060)<74):continue
  if abs(x+790)<135 and abs(y-1377)<88:continue
  if np.hypot(*(q[0]-q[-1])[:2])>7:continue
  spot(x,y,[(255,180,89),(236,139,61),(153,192,255),(255,200,137)][rng.integers(4)],2)
 result=ImageChops.add(result,a.filter(ImageFilter.GaussianBlur(3)))
 result.save('build/pools.png',compress_level=1)
pools()
# Street, roof and plaza finishes with grit, seams and repairs
n=2048
Y,X=np.indices((n,n),dtype='f')
def tiles(w,h):
 return rnd(.87,1.09,(n//h,n//w)).astype('f')[(Y//h).astype(int),(X//w).astype(int)]
grain=noise(n,n);damp=noise(9,n)+noise(38,n)*.56+noise(185,n)*.21
tile=(grain*9+noise(50,n)*7+damp*12+149)*tiles(64,32)
tile[(X%64<1)|(Y%32<1)]*=.42
tile[(X%256<2)|(Y%256<2)]*=.63
tile[(X%512<18)]*=.7
tile[(X%256==4)|(Y%256==4)]*=1.21
roof=(102+grain*17+damp*16+noise(84,n)*10)*tiles(256,512)
roof[(X%128<2)|(Y%512<4)]*=.56
roof[(X%128<5)|(Y%512<6)]*=1.22
write('slabs',np.stack([tile,roof,damp*28+grain*9+125],2))
mortar=(((X+32*((Y//20)%2))%64<3)|(Y%20<3))
brick=152+damp*12+grain*9+noise(86,n)*11
brick*=rnd(.62,1.13,(104,34)).astype('f')[(Y//20).astype(int),((X+32*((Y//20)%2))//64).astype(int)]
brick[mortar]=127+grain[mortar]*6
write('masonry',np.stack((brick*1.12,brick*np.where(mortar,.94,.57),brick*np.where(mortar,.84,.361)),2))
road=grain*17+damp*23+noise(37,n)*13+103
streaks=np.asarray(Image.fromarray(rng.standard_normal((68,550),dtype='f')).resize((n,n),Image.Resampling.BICUBIC))
road+=streaks*12
for j in range(5):
 for sign in [-1,1]:
  track=X-((j+.5)*n/5+sign*73+np.sin(Y/470)*6)
  road-=23*np.exp(-(track/19)**2)
extent=noise(10,n)
wet=161-extent*66+streaks*23+grain*14
wet[extent+grain*.07>.85]*=.29
for _ in range(2):
 a=Image.fromarray(np.clip(road,0,255).astype('uint8'))
 dr=ImageDraw.Draw(a)
 for j in range(12):
  x,y=rng.integers(n,size=2)
  for i in range(24):
   u,v=x+rng.integers(-16,14),y+rng.integers(-24,6)
   dr.line((x,y,u,v),fill=50,width=rng.integers(1,4));x,y=u,v
 for x,y in [(490,378),(1584,1162)]:
  for r,c in [(39,64),(36,152),(34,90),(28,71)]:
   dr.ellipse((x-r,y-r,x+r,y+r),fill=c)
  for j in range(-24,26,4):
   q=int(np.sqrt(26**2-j*j));dr.line((x+j,y-q,x+j,y+q),fill=125,width=2)
 road=np.array(a)
write('asphalt',np.stack((road,wet,grain*38+127),2))
# Glass shopfronts, shelves, seating, partitions, light bars
a=Image.new('RGB',(2048,1024),(36,34,30));dr=ImageDraw.Draw(a)
for i in range(32):
 u=i*64
 bright=rnd(.36,1)
 def c(v):return tuple(np.clip(np.array([v,v*.94,v*.79])*bright,1,255).astype(int))
 dr.rectangle((u,0,u+63,1024),fill=c(116))
 for j in range(3):
  y=170+j*225+rng.integers(-6,6)
  for k in range(7):
   x=u+k*9
   dr.rectangle((x,y-rng.integers(53,168),x+8,y),fill=c(rnd(36,217)))
  dr.rectangle((u,y,u+63,y+21),fill=c(30))
  dr.rectangle((u,y+22,u+63,y+29),fill=c(253))
 dr.rectangle((u,765,u+63,1024),fill=c(29))
 if i%4==0:dr.rectangle((u,0,u+13,1024),fill=c(16))
 if i%2==0:dr.rectangle((u+12,75,u+87,102),fill=(255,255,248))
a.save('build/retail.png')
# Roof access paths, runs of pipework and plant housings
def utilities():
 # Roof membrane, access walks, ductwork and equipment contact shadows.
 a=Image.fromarray(np.clip(roof*1.06,0,255).astype('uint8')).convert('RGB')
 d=ImageDraw.Draw(a)
 emit=Image.new('RGB',a.size);e=ImageDraw.Draw(emit)
 for y in (206,967,1664):
  d.rectangle((0,y,n,y+65),fill='#787b7a')
  for x in range(0,n,19):d.line((x,y,x,y+65),fill='#444748',width=2)
  for v in [y,y+65]:d.line((0,v,n,v),fill='#282933',width=5)
 for j in range(11):
  x,y=rng.integers(85,1340,2)
  w,h=rng.integers(178,524,2)
  for i in range(2+j%3):
   path=[(x+13*i,y),(x+13*i,y+h-13*i),(x+w,y+h-13*i)]
   for o,c,t in [(11,'#333239',14),(4,'#1c2027',12),(0,'#a3a7a6',10),(-2,'#dddddb',3)]:
    d.line([(u+o,v+o) for u,v in path],fill=c,width=t)
  for k in range(0,h-54,47):d.line((x-6,y+k,x+16+j%3*13+7,y+k),fill='#313136',width=4)
 for j in range(18):
  x,y=rng.integers(110,1690,2);w=rng.integers(75,190);h=rng.integers(64,159)
  d.rectangle((x-16,y-16,x+w+18,y+h+32),fill='#272832')
  d.rectangle((x,y,x+w,y+h),fill='#9c9e9c',outline='#cfc8b9',width=4)
  d.rectangle((x+7,y+7,x+w-7,y+h-7),fill='#414448')
  if j%2:
   for v in range(y+10,y+h-6,6):d.line((x+9,v,x+w-9,v),fill='#969794',width=3)
  else:
   for a1 in (0,1):
    u=x+w*(.28+.44*a1);v=y+h/2
    for r,c in [(w*.194,'#a6a7a4'),(w*.17,'#171822'),(w*.08,'#48474b'),(w*.04,'#161821')]:
     d.ellipse((u-r,v-r,u+r,v+r),fill=c)
  if j%3:
   e.line((x,y-7,x+27,y-7),fill=('#ffe6b6' if j%2 else '#cff7ff'),width=6)
 glow=emit.filter(ImageFilter.GaussianBlur(34)).point(lambda v:v*13)
 ImageChops.add(emit,glow).save('build/utility.png',compress_level=1)
 a.save('build/plant.png',compress_level=2)
utilities()
def plaza():
 n=4096
 a=Image.new('RGB',(n,n),'#6b6861');d=ImageDraw.Draw(a)
 emit=Image.new('RGB',a.size);e=ImageDraw.Draw(emit)
 def uv(x,y):return round((x+925)*16),round((1512-y)*16)
 def stripe(path,width,color,pen=d):
  pen.line([uv(*p) for p in path],fill=color,width=round(width*16),joint='curve')
 def dot(p,r,c,pen=d):
  x,y=uv(*p);r=round(r*16);pen.ellipse((x-r,y-r,x+r,y+r),fill=c)
 osm=json.load(open('data/osm.json'))
 for y in np.arange(1256,1512,4.8):
  stripe([(-923,y),(-671,y)],.22,'#353532')
  stripe([(-923,y+.26),(-671,y+.26)],.11,'#c1b9ab')
 for x in np.arange(-925,-670,6):stripe([(x,1256),(x,1512)],.19,'#494849')
 lawn=np.array(next(r['xy'] for r in osm if r['tags'].get('name')=='서울광장'))
 for f in range(22,0,-1):
  band=(lawn-[-795,1401])*(1+.034*f)+[-795,1401]
  stripe(band,1.86,'#a2a09c' if f%6 else '#474343')
  stripe(band,.09,'#413e37')
 for r in osm:
  t=r['tags'];x,y=r['xy'][0]
  if t.get('highway')=='footway' and not t.get('tunnel') and len(r['xy'])>1 and abs(x+790)<210 and abs(y-1400)<210:
   for w,c in [(4.4,'#393735'),(3.94,'#b2aea7'),(3.39,'#6e6b67')]:stripe(r['xy'],w,c)
   stripe(r['xy'],.16,'#c8aa70')
 for j,p in enumerate(lawn[:-1]):
  q=(p-[-795,1401])*1.086+[-795,1401]
  for r,c in [(1.3,'#4b4945'),(.99,'#bab19b'),(.74,'#24252c')]:dot(q,r,c)
  dot(q,.42,'#ffcd84',e)
 for y in [1312,1333,1348]:
  for w,c in [(1.93,'#343432'),(1.62,'#89887f'),(.23,'#d8af6a')]:stripe([(-855,y),(-758,y)],w,c)
  for x in np.arange(-854,-757,6):
   for radius,c in [(1.35,'#aea89c'),(1.13,'#262728'),(.91,'#353535'),(.66,'#161615')]:dot((x,y),radius,c)
   for j in range(8):
    offset=j*.176-.6
    stripe([(x+offset,y-.54),(x+offset,y+.54)],.064,'#5b5854')
   if y!=1312:
    stripe([(x+1.43,y),(x+4.62,y)],.145,'#f9cc7d' if y==1333 else '#9acfff',e)
 for q in osm:
  x,y=q['xy'][0]
  if q['tags'].get('natural')=='tree' and abs(x+798)<95 and abs(y-1400)<103:
   for radius,c in [(1.9,'#302e2c'),(1.44,'#776e61'),(1.35,'#1a2115')]:dot((x,y),radius,c)
 a.save('build/plaza.png',compress_level=1)
 emit=ImageChops.add(emit,emit.filter(ImageFilter.GaussianBlur(9)))
 emit.save('build/inlay.png',compress_level=1)
plaza()
j,i=np.mgrid[-1:1:1080j,-1:1:1920j]
write('lens',255-41*((i*i+j*j*.39)/1.39)**1.37)
# LED diodes and cabinet tolerances, filtered by the mip levels as the camera pulls back.
pitch=16
diode=np.clip(1.11-((X%pitch-7.5)**2+(Y%pitch-7.5)**2)/87,.1,1.)
diode*=rng.uniform(.937,1.056,(16,16))[(Y//128).astype(int),(X//128).astype(int)]
diode[(X%128<2)|(Y%128<2)]*=.24
write('diodes',np.stack([np.roll(diode,j,axis=1) for j in [-1,0,1]],2)*269)
# Lenses, recessed projector bowls, brake LED strips, vehicle glass and number plates.
def trim():
 from PIL import ImageFont
 for rear in (0,1):
  im=Image.new('RGB',(384,160),'#100509' if rear else '#0f1415');d=ImageDraw.Draw(im)
  d.rounded_rectangle((7,8,376,151),29,fill='#5d0509' if rear else '#363e46',outline='#943623' if rear else '#a3aeaa',width=7)
  if rear:
   for k in [0,1,2]:
    d.rounded_rectangle((31+k*13,29+k*13,350-k*13,133-k*13),27,outline=['#ff0d03','#db0102','#ae0006'][k],width=9)
   for x in range(80,321,20):
    d.line((x,65,x,98),fill='#ff2e12',width=13)
  else:
   for x in [105,245]:
    for r,c in [(67,'#1b1f28'),(59,'#859eaf'),(54,'#e6f0ff'),(42,'#434958'),(34,'#afcfe8'),(26,'#ffffff')]:
     d.ellipse((x-r,79-r,x+r,79+r),fill=c)
   d.rounded_rectangle((15,15,369,144),24,outline='#bfddff',width=10)
   d.rectangle((323,41,345,119),fill='#fc9c1d')
  im.save('build/'+('brake' if rear else 'projector')+'.png')
 im=Image.new('RGB',(416,112),'#e8e9df');d=ImageDraw.Draw(im)
 d.rectangle((1,1,414,110),outline='#19191d',width=6);d.rectangle((5,5,36,106),fill='#225b94')
 d.text((54,4),'61  9083',font=ImageFont.truetype('DejaVuSans-Bold.ttf',84),fill='#1b2022')
 im.save('build/plate.png')
 im=Image.new('RGB',(512,212),'#1a242e');d=ImageDraw.Draw(im)
 for x in [118,373]:
  d.rounded_rectangle((x-95,125,x+95,202),35,fill='#111115')
  d.rounded_rectangle((x-52,65,x+51,161),20,fill='#050608')
 d.rectangle((216,13,296,41),fill='#0a0909')
 for y in range(58,199,14):d.line((5,y,506,y),fill='#282729')
 d.rectangle((0,0,511,211),outline='#0a1012',width=11)
 im.save('build/cabin.png')
trim()

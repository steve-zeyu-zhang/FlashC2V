import numpy as np, json
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.interpolate import CubicSpline

B,O,P=[json.load(open('data/'+s+'.json')) for s in ['buildings','osm','places']]
d=np.load('data/ground.npz')
x0,y0=float(d['x0']),float(d['y0'])
Y,X=np.mgrid[:1199,:831]*5.
X+=x0; Y+=y0
z=gaussian_filter(d['z'],1.8)
def blend(v,a,b):
 t=np.clip((v-a)/(b-a),0,1)
 return 1-t*t*(3-2*t)
ita=np.array([[101.56,-2094.56],[166.22,-2088.23],[215.83,-2086.94],[373.8,-2072.55],[516.89,-2062.91],[567.91,-2060.76],[607.17,-2058.43],[761,-2046.38],[905,-2035],[941,-2030],[967,-2021]])
def itay(x):return np.interp(x,*ita.T)
def itaheight(x):return CubicSpline([100,325,400,475,510,560,610,680,744,820,900,967],[57,56,53.8,53.5,53.1,54,56,56.3,60,62.4,71,82])(x)
def seheight(y):return CubicSpline([900,1150,1320,1410,1550,1680,1810,1940,2070,2240,2560,2800],[49,44,40,38,40,40,39,40,39,40,39,43])(y)
for w,h in [
 (blend(abs(X+815),125,290)*blend(abs(Y-1840),590,820),seheight(Y)),
 (blend(abs(Y-itay(X)),14,50)*blend(abs(X-517),350,448),itaheight(X)),
 (blend(np.hypot(X-108,Y+203),35,110),np.minimum(z,243))]:z+=w*(h-z)
def ground(x,y):
 a,b=np.broadcast_arrays(x,y)
 return map_coordinates(z,[(b.ravel()-y0)/5,(a.ravel()-x0)/5],order=1,mode='nearest').reshape(a.shape)
np.savez('build/grid',z=z,x=x0,y=y0,ita=ita)
g=np.array([b['ground'] for b in B])
x,y=np.array([b['centre'] for b in B]).T
w=np.maximum.reduce((blend(abs(x+815),125,290)*blend(abs(y-1840),590,820),blend(abs(y-itay(x)),20,55)*blend(abs(x-517),350,448),blend(np.hypot(x-108,y+203),40,100)))
base=g+w*(ground(x,y)-g)
base[9349]=56
d=np.load('data/city.npz')
v,uv,T,ids=[d[s] for s in ('V','UV','T','bld')]
bid=np.zeros(len(v),int);bid[T]=ids[:,None]
v[:,2]+= (base-g)[bid]
wall=np.zeros(len(v),bool);wall[T[d['cls']==0]]=True
low=wall&(uv[:,1]<.1)
v[low,2]=np.minimum(v[low,2],ground(*v[low,:2].T)-2)
uv[low,1]=v[low,2]-base[bid[low]]
np.savez('build/blocks',V=v,UV=uv,T=T,bld=ids,cls=d['cls'],base=base)
t=np.arange(673)/24
def path(points):
 p=np.array(points,float)
 return CubicSpline(p[:,0],p[:,1:],bc_type='natural')(t.clip(p[0,0],p[-1,0]))
pos=path([
 (0,437,-2069,60.8),(1,474,-2066.15,60.4),(2,512,-2062.75,59.9),(2.8,542,-2061.5,60.8),
 (3.6,574,-2061.5,62.4),(4.45,609,-2059.04,63.1),(4.8,625,-2057.2,64),(5,637,-2055.26,68),
 (5.38,703,-2059,102),(5.72,809,-2068,122),(6,863,-2021,133),(6.34,836,-1812,148),
 (6.72,733,-1495,143),(7,625,-1308,108),(7.25,522,-1095,140),(7.5,432,-890,151),
 (7.8,321,-660,158),(8,251,-523,184),(8.25,185,-381,233),(8.55,144,-262,307),
 (8.8,133,-213,343),(9.02,119,-175,363),(9.35,65,-112,375),(9.8,-31,44,373),
 (10.5,-118,397,353),(11.3,-243,812,307),(12.05,-381,1110,254),(12.66,-522,1327,217),
 (13.18,-659,1300,181),(13.62,-734,1283,151),(13.96,-761,1299,137),
 (14.23,-772,1311,132),(14.47,-780,1315,124),(14.98,-798,1315,92),
 (15.42,-816,1314,66),(15.72,-837,1320,56),(16,-861,1348,50.3),
 (16.32,-868,1406,47),(16.7,-868,1484,47.5),(17,-868,1546,48.4),
 (17.42,-870,1610,48.2),(18,-874,1653,48),(18.65,-867,1686,47.2),(19.4,-863,1719,47.5),(20.25,-866,1757,48.7),
 (20.75,-860,1774,52),(21.2,-853,1786,61),(21.75,-848,1796,77),
 (22.3,-847,1807,93),(22.9,-850,1826,111),(23.45,-855,1861,129),
 (24,-879,1928,154),(24.6,-932,1985,179),(25.25,-998,2013,189),
 (25.95,-1003,1974,176),(26.6,-991,1937,156),(27,-990,1935,154),
 (27.3,-990,1935,154),(28,-990,1935,154)])
# Yaw measured east through north. Positive bank lowers the left wing.
angles=path([
 (0,3,1,-4),(1,7,1,3),(2,10,3,4),(2.9,24,11,6),(3.55,40,15,-2),
 (4.1,37,14,-11),(4.8,2,6,-9),(5.2,-13,0,-3),(5.62,-42,-11,2),(5.86,-56,-12,9),
 (6.26,29,-5,28),(6.65,99,1,16),(7,116,3,2),(7.42,117,6,-7),(8,110,17,-4),
 (8.35,111,31,12),(8.66,126,39,22),(8.9,137,10,29),(9.25,128,-11,13),
 (9.9,109,-18,-9),(10.6,107,-17,1),(11.5,118,-16,6),(12.25,128,-15,12),
 (12.75,160,-17,20),(13.28,173,-19,-6),(13.8,144,-32,-18),
 (14.3,132,-72,-10),(14.68,169,-88,3),(15.1,188,-81,-4),
 (15.46,162,-61,-24),(15.88,101,-21,-24),(16.23,53,2,-13),(16.49,39,9,5),
 (16.88,69,7,16),(17.36,85,4,5),(17.92,79,4,-3),(18.6,78,5,5),(19.4,72,9,4),(20.2,60,16,-2),
 (20.8,51,23,-5),(21.3,46,26,-3),(21.85,42,14,0),(22.45,24,-12,-8),
 (22.95,-2,-37,-15),(23.5,-39,-42,-20),(24.2,-54,-39,-23),(25,-47,-22,-17),
 (26,-44,-13,-8),(26.7,-44,-9,-1),(27,-44,-9,0),(27.3,-44,-9,0),(28,-44,-9,0)])
pos[t>=27]=pos[648];angles[t>=27]=angles[648]
a,b,c=np.radians(angles.T)
cs,sn=np.cos,np.sin
f=np.array([cs(a)*cs(b),sn(a)*cs(b),sn(b)]).T
right=np.array([sn(a),-cs(a),a*0]).T
up=np.cross(right,f)
r=right*cs(c[:,None])+up*sn(c[:,None])
R=np.stack([r,np.cross(r,f),-f],axis=2)
np.savez('build/flight',p=pos,R=R)

from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops,ImageColor
import glob,shutil,os
rng=np.random.default_rng(924)
rnd=rng.uniform
def save(name,v):
 Image.fromarray(np.clip(v,0,255).astype('uint8')).save('build/'+name+'.png',compress_level=2)
def turbulence(n):
 a=0
 for i,s in enumerate([8,32,100,250,512,n]):
  a+=np.asarray(Image.fromarray(rng.normal(size=(s,s)).astype('f')).resize((n,n),Image.Resampling.BICUBIC))*(1,.9,.7,.53,.5,.9)[i]
 return a
q=turbulence(1536)
save('wet',np.stack((np.clip(q*33+126,0,255),rng.normal(128,51,q.shape),turbulence(1536)*29+131),2))
# Aligned wall, glazing and recessed room maps, generated one floor at a time.
def elevation(k):
 r=np.random.default_rng(3918+k)
 wall,rx,ry,bars,density,brick=[
  ((147,86,57),.20,.23,2,.4,1),((164,157,147),.145,.21,3,.41,0),
  ((99,113,125),.038,.16,3,.40,0),((45,58,74),.016,.092,2,.33,0),
  ((95,91,84),.082,.135,3,.46,0),((192,105,70),.31,.244,1,.50,1),
  ((160,166,159),.094,.177,2,.37,0),((55,83,95),.015,.096,4,.43,0),
  ((103,85,71),.15,.2,3,.42,1)][k]
 tall=k in (2,3,4,7)
 N=128 if tall or k==5 else 96
 diffuse,lights,glazing=[np.zeros((16*128,32*N,3),'uint8') for _ in range(3)]
 y,x=np.mgrid[:128,:32*N];i=x//N;u=(x%N+.5)/N;v=(y+.5)/128;bar=u*bars%1
 shades=np.array([[255,187,117],[255,220,172],[255,153,71],[189,222,255],[255,245,209],[167,215,255],[244,232,189],[212,242,223]],'f')
 def room(a=0,b=1):return r.uniform(a,b,32)[i]
 def group(n):return r.random(32//n)[i//n]
 for row in range(16):
  sl=slice(row*128,(row+1)*128)
  dx=.5-abs(u-.5)-rx;dy=.5-abs(v-.448)-ry
  edge=np.minimum(dx,dy);pane=edge>.013
  barside=np.minimum(bar,1-bar)
  mullion=(barside<.019)|((abs(v-(.25 if k!=3 else .61))<.008)&(not brick and k!=2))
  if k==7:mullion|=abs(v-.78)<.008
  if brick:
   shift=x+(y//4%2)*6
   weight=r.uniform(.78,1.12,(32,350))[y//4,shift//12]+.13*((y%4==0)|(shift%12==0))
  else:
   weight=1.-.26*((y%32==0)|(barside<.013))-.22*(v>.97)+room(-.06,.06)
   weight*=np.where(y<2,1.18,1)*np.where(v>.895,.79,1)
   if k in (2,3,7):weight*=np.where((v<.12)|(v>.83),.67,1.)
  shade=np.clip(weight,0,1.3)*np.where(edge<-.047,1,np.maximum(.42,-edge*18))
  a=np.array(wall)*(shade+r.standard_normal(x.shape)*.018)[:,:,None]
  a[edge>-.014]=[37,40,44]
  a[(v>.48)&(dy<dx)&(edge>-.029)&(edge<-.012)]=[154,155,151]
  a[pane]=[14,26,32]
  a[pane&mullion]=[44,48,51]
  a[pane&(barside>.018)&(barside<.027)]=[75,79,81]
  pane&=~mullion
  f=r.random();wing=group(4);section=group(2)
  if tall:
   on=(f>.81)|((f>.114)&((wing>.79)|((section>.59)&(wing>.35))|((wing<.29)&(room()<density*.54))))
   hue=(r.integers(8)+np.floor(group(4)*1.38)+(room()<.07)*r.integers(8))%8
   power=(.53+wing*.29)*room(.69,1.05) if f>.81 else (.13+.9*group(2))*room(.57,1.08)
  else:
   on=room()<density+r.uniform(-.24,.24);hue=room(0,7)
   power=room(.19,1.02)
  interior=np.clip(1-(v-.34)*.91-.17*np.sin(u*np.pi*4)*room(-1,1),.26,1.13)
  # Glowing bars in suspended ceilings and their pools on partition walls.
  soffit=(.19 if tall else .29)+group(2)*.09
  interior*=np.where(v<soffit,.59,.91)
  interior*=np.where((abs(u-room())<.019)|(abs(u-.5)<.008),.33,1)
  fixture=((abs(v-soffit+.023)<.016)|(abs(v-soffit+.087)<.01))&(bar>.14)&(bar<.85)
  interior+=fixture*r.uniform(.53,1.55)
  interior+=.26*np.exp(-((v-soffit-.075)*7)**2)*(.5+.5*np.sin(u*np.pi*4))
  # Tables, monitors on stands and file cupboards.
  top=r.uniform(.47,.8,256)[x*8//N]
  interior*=np.where(v>top,.35,1)
  center=room(.24,.69)
  screen=(abs(u-center)<room(.06,.14))&(abs(v-room(.51,.68))<.071)
  interior*=np.where((screen|((abs(u-center)<.018)&(v>.56)))&(room()>.34),.15,1)
  if not tall:
   interior*=np.where(abs(u-.5)>room(.07,.39),.5+.29*np.sin(x*.93),1)
   interior+=np.exp(-((v-.52)**2+(u-room(.3,.7))**2)*94)*room(.03,.48)
  blinds=room(-.55,1.)
  interior=np.where(v<blinds,(.27+.38*room())*(.78+.18*np.cos(y*2.07)),interior)
  intensity=np.where(on,power*interior,.008+room(.008,.068)*interior)
  light=shades[hue.astype(int)]*intensity[:,:,None]
  # The entire cell is a back wall. The aperture stays on the glass as the eye moves.
  light*=np.clip(.32+np.minimum.reduce([u,v,1-u,1-v])*5,.31,1)[:,:,None]
  diffuse[sl]=np.clip(a,0,255)
  lights[sl]=np.clip(light,0,255)
  relief=np.where(pane,.21,np.where(edge>.005,.53,.69+weight*.22))
  rough=r.uniform(.26,.79,32*bars)[(x*bars//N)]
  glazing[sl]=np.clip(np.stack([pane,relief,rough],2)*255,0,255)
 for key,atlas in [('surface',diffuse),('rooms',lights),('pane',glazing)]:
  Image.fromarray(atlas).save('build/%s%d.png'%(key,k),compress_level=1)
for i in range(9):elevation(i)
fonts=glob.glob(os.path.realpath(shutil.which('blender')+'/../../blender/4.5/datafiles/fonts/*CJK*'))
if not fonts:fonts=glob.glob(os.path.dirname(shutil.which('blender'))+'/../blender/4.5/datafiles/fonts/*CJK*')
from functools import lru_cache
fontload=lru_cache(None)(ImageFont.truetype)
def lettering(word,size,vert=False):
 korean=any(ord(c)>10000 for c in word)
 font=fontload(fonts[0] if korean else 'DejaVuSans-Bold.ttf',126)
 word='\n'.join(word) if vert else word
 a=Image.new('L',(10,10));draw=ImageDraw.Draw(a)
 rect=draw.multiline_textbbox((0,0),word,font=font,spacing=5,align='center',stroke_width=3 if korean else 0)
 a=Image.new('L',(int(rect[2]-rect[0]+4),int(rect[3]-rect[1]+4)))
 ImageDraw.Draw(a).multiline_text((2-rect[0],2-rect[1]),word,font=font,fill=255,align='center',spacing=5,stroke_width=3 if korean else 0)
 return a.crop(a.getbbox()).resize(size,Image.Resampling.LANCZOS)
lg=Image.new('RGB',(2048,2048),(128,0,19))
lg.paste('white',(762,739,1454,1309),lettering('LG',(692,570)))
lg.save('build/lg.png')
ortho=np.array(Image.open('data/far_ortho.jpg').convert('RGB').resize((4096,4096)),dtype='f')
a,b,c=ortho.transpose(2,0,1)
urban=np.clip((a+c-b*2+14)*.05,0,1)*np.clip((c-49)*.018,0,1)
light=urban**2*(rng.random(a.shape)<.141)*rnd(.18,.99,a.shape)
save('far',light[:,:,None]*np.array([252,193,146]))
# Shared typographic atlas, in 512 x 128 cells
rng=np.random.default_rng(141)
words=['HAMILTON   HOTEL','해밀톤 호텔','이태원역   Itaewon','서울도서관','SEOUL   CITY   HALL','THE  PLAZA','LOTTE  HOTEL','Cheil','GRAND  HYATT','동아일보','LUUX','교보생명','KT','ILMIN','일민미술관','PRESS  CENTER','KOREANA','SEOUL  FINANCE  CENTER','광화문   Gwanghwamun','서울역   Seoul Stn','الله أكبر','경복궁   Gyeongbokgung','이태원','N   SEOUL   TOWER','광화문','한남동  Hannam-dong','명동   Myeong-dong','택시  TAXI','402   서울역','143   이태원','종로  Jongno','세종대로  Sejong-daero']
vertical='노래방 호프 BAR PUB 재즈 맥주 24시 뮤직 바 포차 커피 LIVE'.split()
generic=['호프','BEER  &  PUB','포장마차','PUB','COFFEE','맥주','24시  노래방','한식','BAR','서울  식당','LIVE  JAZZ','치킨','카페','COCKTAILS','이태원 포차','호프  맥주','PIZZA','재즈 바','수제맥주']
shops=[p for p in P if 300<p['xy'][0]<910 and abs(p['xy'][1]-itay(p['xy'][0]))<125 and p['kind'] in ('pub','bar','cafe','restaurant','wine','bakery')]
for p in shops:
 p['word']=(p.get('name_en') or p['name']).split('(')[0].strip().upper()
shops=[p for p in shops if 1<len(p['word'])<17 and p['word'] not in ['STARBUCKS','PARIS BAGUETTE']]
atlas=Image.new('RGB',(4096,4096))
labels={}
palette=['#ff274a','#0cd5ff','#ffba40','#db38ff','#23ffc5','#4069ff','#ff5341','#ffdfae']
style=np.random.default_rng(7521)
def sign(word,vert=False,plain=False):
 key=('|' if vert else '')+word
 if key in labels:return
 n=len(labels);x=n%8*512;y=n//8*128
 w,h=(128,512) if vert else (512,128)
 color=rng.choice(palette);ink=rng.choice(['white',color,color,'#ffe2ad'])
 kind=rng.integers(5)
 bg='#08080b' if kind<3 else color if kind==3 else '#ffeedd'
 if kind==3:ink='white'
 if kind==4:ink=rng.choice(['#151122','#cd103a','#112292'])
 if plain:
  ink,bg='white','#06080b'
  if n in [2,18,19,21,25,26,30,31]:bg='#025f40'
  if n==20:ink='#48ff16'
 im=Image.new('RGB',(w,h),bg);dr=ImageDraw.Draw(im)
 margin=(24,32) if vert else (25,23)
 if plain:margin=(14,14)
 aa,bb=margin
 text=lettering(word,(w-aa*2,h-bb*2),vert)
 if not plain:
  neon=style.random()>.29
  if neon:
   im=Image.new('RGB',(w,h),style.choice(['#080807','#09090C','#071318','#170a0d','#180e0a']))
   ink=color if style.random()>.35 else style.choice(['#ffeed4','#eafffc','#fff0e4'])
   if kind in [0,1,4]:
    ImageDraw.Draw(im).rounded_rectangle((11,11,w-12,h-12),11,outline=color,width=3)
   if kind in [1,2]:
    text=ImageChops.subtract(text,text.filter(ImageFilter.MinFilter(5)))
   if kind==3:
    for j in range(13,w-6,15):
     for row in (9,h-10):ImageDraw.Draw(im).ellipse((j-2,row-2,j+2,row+2),fill='#ffd486')
  else:
   ink=style.choice(['#ffdabd','#feeeee','#f4eadb'])
   im=Image.new('RGB',(w,h),style.choice(['#920d11','#10426a','#85172a','#0d261a','#15104d','#182366','#61165b']))
  dr=ImageDraw.Draw(im)
  for j,border in enumerate(['#09090a','#343334','#0f151c','#171a20','#020306']):
   a=j+3
   dr.rectangle((a,a,w-a-1,h-a-1),outline=border)
  rgb=np.array(ImageColor.getrgb(ink))
  if neon:im.paste(tuple(np.minimum(255,rgb*.69).astype(int)),(aa,bb,w-aa,h-bb),text.filter(ImageFilter.GaussianBlur(5)))
 im.paste(str(ink),(aa,bb,w-aa,h-bb),text)
 if not plain:
  trim=ImageDraw.Draw(im)
  for sx in [10,w-11]:
   for sy in [10,h-11]:
    trim.ellipse((sx-2,sy-2,sx+2,sy+2),fill='#989482')
    trim.line((sx-2,sy,sx+2,sy),fill='#373737')
  if not vert and n%4==3:
   trim.line((27,h-13,w-28,h-13),fill=str(color),width=2)
  U,V=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h))
  power=style.uniform(.64,1.16)*np.clip(1.05-.22*U**2-.18*V**2,.5,1)
  im=Image.fromarray(np.minimum(255,np.asarray(im)*power[:,:,None]).astype('uint8'))
 if vert:im=im.transpose(Image.Transpose.ROTATE_90)
 atlas.paste(im,(x,y))
 labels[key]=[x,y,color]
for word in words:sign(word,plain=True)
for word in vertical:sign(word,True)
for word in generic+[p['word'] for p in shops]:
 if len(labels)<256:sign(word)
atlas.save('build/type.png')
json.dump((labels,shops,vertical,generic),open('build/type.json','w'))

from scipy.spatial import cKDTree
# PCG64 state at the start of the layout's road, traffic and canopy placement.
placement=np.random.default_rng(924)
placement.bit_generator.state=dict(placement.bit_generator.state,state=dict(state=223659639662759751352889652294348639952,inc=123556026242873074474847761550126100011))
rnd=placement.uniform
rng=np.random.default_rng(109)
forest=Image.new('L',(4330,6100));draw=ImageDraw.Draw(forest)
def coords(pts):return [(int(x+2000),int(y+3050)) for x,y in pts]
def ways():
 for r in O:
  if r['type']=='way' and len(r['xy'])>1:yield r['tags'],r['xy']
for tags,pathxy in ways():
 if tags.get('natural')=='wood' or tags.get('leisure')=='park':
  draw.polygon(coords(pathxy),255 if tags.get('natural')=='wood' or tags.get('name')=='남산공원' else 37)
for b in B:draw.polygon(coords(b['footprint']),0)
road=[];sides=[];rails=[];walls=[];spots=[];flow=[]
def segs(p,q,width,level,step,target):
 x,y=p;u,v=q
 length=np.hypot(u-x,v-y)
 if length<.2:return
 a=(v-y)*width*.5/length;b=(x-u)*width*.5/length
 for k in range(n:=int(length/step)+1):
  A=x+(u-x)*k/n;B=y+(v-y)*k/n;C=A+(u-x)/n;D=B+(v-y)/n
  target.append([(A+a,B+b,level),(C+a,D+b,level),(C-a,D-b,level),(A-a,B-b,level)])
classes={'trunk':19,'primary':16,'secondary':11,'tertiary':8,'residential':5,'living_street':4,'unclassified':5,'service':3.6,'pedestrian':4,'track':3,'busway':4}
for tags,pathxy in ways():
 highway=tags.get('highway','').split('_link')[0]
 if tags.get('tunnel') in ('yes','building_passage') or str(tags.get('layer','0')).startswith('-'):continue
 if tags.get('railway')=='rail':
  for p,q in zip(pathxy,pathxy[1:]):
   for offset in (-.72,.72):
    x,y=np.subtract(q,p)
    if x*x+y*y<.01:continue
    delta=np.array([y,-x])/np.hypot(x,y)*offset
    segs(p+delta,q+delta,.18,.59,7,rails)
   segs(p,q,3.35,.49,7,sides)
 if tags.get('barrier')=='city_wall':
  for p,q in zip(pathxy,pathxy[1:]):segs(p,q,1.65,3,4,walls)
 if highway not in classes:continue
 width=classes[highway]
 if 'lanes' in tags and tags['lanes'].isdigit():width=min(17,int(tags['lanes'])*3.36+1)
 if '_link' in tags.get('highway'):width=min(7,width)
 if tags.get('name')=='이태원로' and highway=='secondary':width=14.4
 draw.line(coords(pathxy),0,width=int(width+4))
 for p,q in zip(pathxy,pathxy[1:]):
  X,Y=np.mean([p,q],axis=0)
  downtown=abs(X+867)<130 and 1260<Y<2400
  itaewon=280<X<850 and abs(Y-itay(X))<26
  sejong=tags.get('name')=='세종대로' and downtown and highway=='primary' and abs(X+871)<40
  main=sejong or (itaewon and tags.get('name')=='이태원로' and highway=='secondary')
  wide=(highway in ('primary','secondary','trunk','tertiary') and width>6)
  w=(16.6 if Y<1886 else 13.3) if sejong else width
  if main or (downtown or itaewon) and w>6:segs(p,q,w+(12.5 if itaewon else 19),.081,3,sides)
  near=downtown or itaewon
  segs(p,q,w, (.244 if main else .17 if wide else .126) if near else .46+(1.45 if 'bridge' in tags else 0),3 if near else 6,road)
  if not wide or main:continue
  x,y=p;u,v=q;L=np.hypot(u-x,v-y)
  if L<1:continue
  for dist in np.arange(rnd(0,22),L,23):
   for s in (-1,1):
    spots.append([x+((u-x)*dist+(v-y)*s*w/2)/L,y+((v-y)*dist-(u-x)*s*w/2)/L])
  for j in np.arange(rnd(0,11),L,11):
   s=rng.choice([-1,1]);d=rnd(.08,.39)*w*s
   flow.append([x+((u-x)*j+(v-y)*d)/L,y+((v-y)*j-(u-x)*d)/L,(u-x)*s/L,(v-y)*s/L])
def drape(a):
 v=np.array(a,'f');v[:,:,2]+=ground(v[:,:,0],v[:,:,1])
 return v
y,x=np.nonzero(np.asarray(forest)[::8,::8]>0)
x=x*8-2000+rnd(-3.7,3.7,len(x));y=y*8-3050+rnd(-3.7,3.7,len(y))
w=rnd(0,1,len(x))<np.asarray(forest)[(y+3050).astype(int).clip(0,6099),(x+2000).astype(int).clip(0,4329)]/255
trees=[(x,y,rnd(6.1,12)) for x,y in zip(x[w],y[w])]
for r in O:
 t=r['tags'];x,y=r['xy'][0]
 if t.get('natural')=='tree':trees.append((x,y,rnd(3,7.5)))
 if t.get('highway')=='street_lamp':spots.append((x,y))
for x in np.arange(317,830,23):
 for s in (-1,1):
  if min(abs(x-608),abs(x-567),abs(x-661),abs(x-518))>10:trees.append((x,itay(x)+s*9.5,rnd(4.4,6.4)))
for y in np.arange(1340,2250,15):
 if 1790<y<1842 or 1880<y<1940 or 1370<y<1440:continue
 for x in ((-894,-848) if y<1890 else (-889,-845)):
  trees.append((x+rnd(-1,1),y,rnd(5.8,9)))
x,y,size=np.array(trees).T;g=ground(x,y)
t=cKDTree(np.linspace(pos[:-1],pos[1:],18).reshape(-1,3))
clear=t.query(np.stack([x,y,g+size*.77],1))[0]>4.8+size*.54
trees=np.stack([x,y,g,size],1)[clear]
np.savez('build/ways',roads=drape(road),paving=drape(sides),rails=drape(rails),walls=drape(walls),trees=trees,lamps=np.array(spots),flow=np.array(flow))

# Foliage clusters on small branches at the edge of the canopy
rng=np.random.default_rng(431)
leaf=Image.new('RGBA',(1024,1024));ld=ImageDraw.Draw(leaf)
for j in range(200):
 a=rnd(0,2*np.pi);r=rnd(.12,.9)**.64*456
 x,y=512+np.cos(a)*r,512+np.sin(a)*r
 ld.line((512,512,x,y),(58,65,34,255),width=4)
 for k in range(17):
  t=rnd(.49,1.1)
  q,p=512+(x-512)*t,512+(y-512)*t
  c,s=np.cos(a+k*3.18),np.sin(a+k*3.18)
  light=rnd(.26,1.18)*(.7+.4*t);color=np.array([rnd(58,110),rnd(101,156),rnd(43,81)])*light
  angle=a+rnd(-1.3,1.3);c,s=np.cos(angle),np.sin(angle)
  size=rnd(.42,1.28)
  ld.polygon([(q+size*(u*c-v*s),p+size*(u*s+v*c)) for u,v in [(0,0),(12,-10),(25,-8),(42,0),(24,11),(11,10)]],tuple(color.astype(int))+(255,))
leaf.save('build/leaves.png')

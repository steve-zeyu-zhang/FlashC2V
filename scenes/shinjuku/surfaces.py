import numpy as np, json
from PIL import Image
from scipy.ndimage import gaussian_filter

# Fields in the cladding atlas are albedo, glass coverage, relief and pane variation.
def panels():
 rng=np.random.default_rng(149)
 size=1152
 albedo,params=[np.empty((4*size,4*size,3),'B') for _ in range(2)]
 def noise(scale):
  n=int(size/scale)
  return np.asarray(Image.fromarray(rng.standard_normal((n,n),dtype='f')).resize((size,size),Image.Resampling.BICUBIC))
 for style,(masonry,glass,margin,base,top,div) in enumerate([
   ('a19c91','30414a',.082,.25,.78,2), # Tocho granite
   ('bdb9b2','233748',.065,.14,.89,2),
   ('afa898','243745',.075,.22,.80,2),
   ('c6c0b8','37434c',.079,.225,.81,2), # Keio
   ('222c32','0b1b25',.016,.16,.77,1), # Mitsui
   ('886d61','253037',.25,.195,.83,1), # Center
   ('aaaaa6','263738',.23,.16,.875,2),
   ('344450','132d40',.021,.095,.955,1), # Cocoon
   ('2b4854','132732',.013,.123,.934,1),
   ('939391','152934',.013,.31,.70,1),
   ('a09e97','3c474a',.21,.22,.74,1),
   ('9a9891','16334a',.017,.04,.95,2),
   ('b1aca0','1c2632',.307,.21,.79,1),
   ('cecbc2','1b2b30',.128,.018,.978,2),
   ('4d5151','283436',.017,.033,.968,1),
   ('c1bcb4','263d43',.005,.33,.68,1)]):
  y,x=np.indices((size,size),dtype='f');y=(size-y-.5)/192;x=(x+.5)/144
  col,row=x.astype(int),y.astype(int)
  a,b=x%1,y%1
  def rgb(s):return np.array(list(bytes.fromhex(s)),'f')
  def rand(rc=row,cc=col):return rng.random((rc.max()+1,cc.max()+1),dtype='f')[rc,cc]
  granite=style in (0,1,2)
  tileX,tileY=(3,4) if granite else (2,3)
  tone=1+.135*(rand((y*tileY).astype(int),(x*tileX).astype(int))-.5)
  fine=noise(1)
  tone+=.016*noise(13)+.024*noise(80)+.026*fine
  tone-=.17*np.exp(-b*10)*abs(noise(8))
  joint=((a*tileX%1)<.025)|((b*tileY%1)<.027)
  tone[joint]*=.62
  if granite:tone[(b<.193) | (b>.90)]*=.72
  if style in (3,5,6):tone[a<margin*.6]*=.80
  color=tone[:,:,None]*rgb(masonry)
  height=.69+fine*.017-.12*joint
  if style==0:
   # Outer bay mullions flank narrower tripartite windows in the central pair.
   center=((col%4==1)|(col%4==2))
   color[(b<.205)&~center]*=.69
   color[(abs(b-.864)<.023)]*=.55
  if style==5:
   reveal=abs(a-.5)<.37
   color[reveal]*=.62
   height[reveal]=.45
  if style==10:
   # Glazed tile, with inset ventilation panels.
   color*=np.where(((x*6)%1<.055)|((y*8)%1<.07),.86,1.)[:,:,None]
  gap=np.minimum((np.minimum(a,1-a)-margin)*.72,np.minimum(b-base,top-b))
  if style==10:gap=np.where(((col%7)!=0)|(row%3==0),-1,gap)
  if style==0:
   gap=np.where(center,gap,np.minimum((np.minimum(a,1-a)-.026)*.72,np.minimum(b-.345,.76-b)))
  if style==2:gap=np.minimum((np.minimum(a,1-a)-.048)*.72,np.minimum(b-.052,.927-b))
  def layer(mask,c,h):
   color[mask]=rgb(c)
   height[mask]=h
  layer(gap>-.009,'333134',.43)
  layer(gap>0,'bbbcb4' if style not in (4,7,8,14) else '71777a',.6)
  layer(gap>.012,'191f24',.26)
  within=(a-margin)/(1-2*margin)
  rel=(b-base)/(top-base)
  isglass=gap>.018
  cell=(x*div).astype(int)
  density=rand(row,cell)
  shade=(.61+rand()*.55+.28*density)
  shade*=(1-.57*np.exp(-gap.clip(0)*19))
  depth=rand()
  blinds=(rel>np.maximum(.08,depth*3.0))&(style not in (4,7,8,9,10))
  streaks=.52+.36*(rel*36%1)
  tint=rgb(glass)*shade[:,:,None]
  tint[blinds]+=((21+47*density)*streaks)[blinds,None]*[1,.96,.89]
  if style in (0,3,6,13):
   curtain=(density<.235)&((within<.18)|(within>.82))
   tint[curtain]+=(38+12*np.cos(67*within))[curtain,None]*[1,.91,.82]
  tint+=noise(22)[:,:,None]*2
  color[isglass]=tint[isglass];height[isglass]=.22
  cross=((np.minimum(within*div%1,1-within*div%1)<.015*div)&(div>1))
  if style==0:
   cross=np.where(center,(abs(a-.36)<.031)|(abs(a-.64)<.031),abs(a-.5)<.017)
   cross|=abs(b-.67)<.014
  if style in (1,2,3,11):cross|=abs(rel-.74)<.019
  layer(isglass&cross,'abaeab' if style!=11 else '52565a',.50)
  isglass&=~cross
  if style==4:
   color[abs(b-.014)<.017]*=1.52
  if style==3:
   # Hotel piers with an inset vertical seam between each pair of rooms.
   band=(x%8<.25)|(x%8>7.75)
   color[band]*=.90
   layer(band,'a19c93',.88)
   isglass[band]=False
   layer((a>.973),'6e706d',.44)
   color[(a<.07)&(x>.25)]*=.79
  if style==5:
   color[((a>.1)&(a<.20))]*=.74
   color[(b>.81)&reveal]*=.69
   color[(a>.9)]*=1.10
  if style==6:
   color[(b>.875)]*=.86
   layer((b<.017),'606263',.3)
   layer((a>.91)&(a<.95),'c3bfba',.78)
  if style==14:
   spandrel=(b<.178)|(b>.77)
   color[isglass&spandrel]*=.47
   layer(abs(b-.79)<.015,'4d5357',.51)
  if style in (4,7,8):
   shadow=(b>.73)&isglass
   color[shadow]*=.62
   layer(abs(b-.79)<.011,'30373d',.43)
   layer(a<.035,'464c4f',.37)
  layer((abs(b-base+.008)<.009)&(abs(a-.5)<.5-margin+.01),'d1d0c6',.78)
  if style in (3,5,6,12):layer((a<.025),'b8b7b1',.85)
  iy,ix=divmod(style,4);region=np.s_[iy*size:(iy+1)*size,ix*size:(ix+1)*size]
  albedo[region]=color.clip(1,254)
  params[region]=np.stack([isglass,gaussian_filter(height,.63),density],2)*255
 for a,name in [(albedo,'panels'),(params,'finish')]:
  Image.fromarray(a).save('build/'+name+'.png',compress_level=1)

def graphics(v,b,n):
 # Repaint the plaques in the survey's wall coordinates, without moving the faces.
 from PIL import ImageDraw,ImageFont
 size=4096
 im=Image.new('RGBA',(size,size))
 pen=ImageDraw.Draw(im)
 uv=np.zeros((len(v),3,2),'f')
 def label(x,y,w,h,text,col,font='Sans-Bold'):
  face=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVu'+font+'.ttf',180)
  l,t,r,bot=face.getbbox(text)
  mask=Image.new('L',(r-l,bot-t))
  ImageDraw.Draw(mask).text((-l,-t),text,font=face,fill=255)
  im.paste(col,(x,y,x+w,y+h),mask.resize((w,h),Image.Resampling.LANCZOS))
 def wall(i,left,top,x,y,s):
  axis=np.cross([0,0,1],n[i])
  q=np.where(b==b[i])[0]
  q=q[(n[q]@n[i]>.9997)&(abs((v[q].mean(1)-v[i,0])@n[i])<.2)]
  uv[q,:,0]=(x+(v[q]@axis-left)*s)/size
  uv[q,:,1]=1-(y+(top-v[q,:,2])*s)/size
 navy='#092044';white='#eaeae4'
 wall(316520,-96.55,82.18,40,40,24)
 pen.rectangle((40,40,3890,320),'#b1afa4')
 for x in range(40,3890,36):pen.line((x,42,x,320),'#727173',2)
 for y in range(40,320,32):pen.line((40,y,3890,y),'#92938c',2)
 for x,w in [(580,360),(2750,1050)]:
  pen.rectangle((x,75,x+w,128),'#38393b')
  for i in range(4):pen.line((x,81+i*12,x+w,81+i*12),'#888982',3)
 pen.rectangle((1416,50,2024,248),'#114667',navy,5)
 label(1473,90,495,55,'Keio Sky Garden',white,'Serif')
 pen.line((1475,191,1946,191),'#82b845',7)
 pen.line((40,290,3888,290),'#555451',18)
 wall(316603,-411.24,85.66,60,384,45)
 pen.rectangle((66,393,806,1060),'#b9b8b4')
 pen.rectangle((75,405,800,516),white)
 label(95,423,285,72,'KEIO',navy,'Sans-Bold')
 label(426,441,355,36,'SHINJUKU',navy)
 pen.rectangle((195,557,647,995),white,navy,6)
 pen.ellipse((258,584,585,834),navy)
 pen.line([(307,777),(303,649),(358,729),(420,632),(482,729),(543,649),(537,777)],white,17)
 label(250,860,342,98,'Keio',navy,'Serif-Bold')
 wall(457542,-114.17,82.01,1000,392,32)
 pen.rectangle((1000,404,1640,692),'#d6d6ca','#45484a',7)
 label(1035,496,565,83,'LUMINE EST','#222c47','Sans')
 # Tiled west elevation with two staggered strips of vents over the station entrance.
 wall(358843,-348.0,102.20,44,1200,32)
 pen.rectangle((44,1200,3770,3240),'#969894')
 for x in range(44,3771,16):pen.line((x,1200,x,3240),'#858885',1)
 for y in range(1200,3241,16):pen.line((44,y,3770,y),'#797b79',1)
 for x in range(44,3771,96):pen.line((x,1200,x,3240),'#68696a',2)
 for y in range(1200,3241,96):pen.line((44,y,3770,y),'#6e716f',2)
 for y in [2655,2920]:
  pen.rectangle((44,y,3770,y+61),'#454853')
  for x in range(44,3771,58):pen.rectangle((x+4,y+13,x+55,y+53),'#182529')
  pen.line((44,y+61,3770,y+61),'#c1c0b5',6)
 for x in [323,1569,2897]:
  for j,y in enumerate(range(1680,3140,56)):
   a=x+j%2*58
   pen.rectangle((a,y,a+55,y+54),'#34434f','#696b69',3)
   pen.line((a+5,y+48,a+50,y+48),'#989b98',3)
 for x in range(44,3771,57):pen.rectangle((x,3080,x+51,3260),'#172328')
 for x,w,word,col in [(552,498,'SHINJUKU','#028049'),(1200,224,'WEST','#1a4388'),(2100,476,'Odakyu','#194987')]:
  pen.rectangle((x,2986,x+w,3073),col)
  label(x+24,3005,w-48,45,word,white)
 # Tenant index bands on the commercial buildings along the tracks.
 wall(745295,346.655,82.7,300,3330,13)
 pen.rectangle((302,3384,345,3940),'#f4f2eb')
 for j,(fg,bg) in enumerate([(navy,'#f3bc19'),(white,'#277050'),(white,'#bd1425'),(white,navy),(navy,'#c4b58d'),(white,'#177fa4'),(white,'#ba2531'),(white,'#165aa2')]):
  y=3401+65*j
  pen.rectangle((305,y,342,y+59),bg)
  label(311,y+9,26,14,str(8-j)+'F',fg)
  for k in range(3):pen.line((310,y+31+6*k,334,y+31+6*k),fg,2)
 wall(798660,362.50,87.5,1684,390,12)
 # Metal service screen on the blank south elevation, below the roof lettering.
 pen.rectangle((1684,440,1860,1038),'#818586')
 for x in range(1685,1860,8):pen.line((x,441,x,1038),'#666966',1)
 for y in range(460,1038,47):
  pen.line((1684,y,1860,y),'#454b4c',1)
  pen.rectangle((1727,y-10,1738,y+10),'#373937')
 # Four by two folded metal panels over the bridge, from the small patch in atlas 4.
 atlas_x,atlas_y=2010,422
 width=360
 o,a,c=v[282153]
 q=v[282153:282155]-a
 horiz=o-a
 vert=c-a
 uv[282153:282155,:,0]=(atlas_x+4*width*(q@horiz)/(horiz@horiz))/size
 uv[282153:282155,:,1]=1-(atlas_y+2*width*(q@vert)/(vert@vert))/size
 pen.rectangle((atlas_x-4,atlas_y-4,atlas_x+1444,atlas_y+724),'#373b40')
 for j in range(2):
  for col in range(4):
   x=atlas_x+col*width+180
   y=atlas_y+j*width+180
   corners=[(x-169,y-169),(x+169,y-169),(x+169,y+169),(x-169,y+169)]
   pen.rectangle((x-178,y-178,x+178,y+178),'#767a7b','#a6a7a5',3)
   for k,tint in enumerate(['#8b9598','#778284','#a5a8a8','#c6c5bd']):
    pt=corners[k]
    end=corners[(k+1)%4]
    pen.polygon([pt,end,(x,y)],tint,'#454847',5)
    for step in (1,2,3):
     bx,by=[(b*step+a*(4-step))//4 for a,b in zip(pt,end)]
     pen.line([(bx,by),(x,y)],'#464d50',3)
     pen.line([(bx+1,by+1),(x+1,y+1)],'#c5c5ba',1)
   for pt in corners:pen.line([pt,(x,y)],'#ded9cd',3)
   pen.rectangle((x-8,y-8,x+8,y+8),'#727272','#bbb9b2',3)
   for k in range(4):
    px,py=corners[k]
    pen.ellipse((px-3,py-3,px+3,py+3),'#c4c1bd')
 # Restrict a patina to the solid parts, leaving the photo layer visible elsewhere.
 a=np.array(im)
 grain=np.random.default_rng(96).standard_normal((size,size),dtype='f')
 scale=1+.028*grain+.11*gaussian_filter(grain,(13,1.1))+.45*gaussian_filter(grain,(44,7))
 a[:,:,:3]=np.clip(a[:,:,:3]*scale[:,:,None],0,255)
 Image.fromarray(a).save('build/graphics.png',compress_level=1)
 return uv

def radiance(probes,layer):
 city=np.load('build/city.npz')
 m,uv,rgb=city['m'],city['uv'],city['rgb']
 m[m==10]=1
 image=np.asarray(Image.open('build/panels.png'))
 ray=probes['rays']
 x,y,z=ray.transpose(2,0,1)
 sky=np.asarray(Image.open('build/day.png'))
 az=(np.arctan2(x,y)/(2*np.pi)*sky.shape[1]).astype(int)%sky.shape[1]
 el=((.72-z)*sky.shape[0]/.8).astype(int).clip(0,sky.shape[0]-1)
 sky=(sky[el,az]/np.float32(255))**2.2*[1.22,1.46,1.75]
 sky[z<0]=[.099,.095,.091]
 h=probes['hit']
 q=probes['coords']
 maps=probes['maps']
 result=np.broadcast_to(sky,h.shape+(3,)).astype('f',order='C')
 j=h.ravel()
 active=np.flatnonzero(j>=0)
 dst=result.reshape(-1,3)
 def interp(field,idx):
  u,v=q.reshape(-1,2)[idx].T
  a,b,c=field[j[idx]].transpose(1,0,2)
  return a+(b-a)*u[:,None]+(c-a)*v[:,None]
 dst[active]=rgb[j[active],:3]
 picked=layer[j[active],0,2]>=0
 selected=active[picked]
 a,b,k=interp(layer,selected).T
 k=k.round()
 u=(a/8%1+k%4)*image.shape[1]/4
 v=(1-b/6%1+k//4)*image.shape[0]/4
 dst[selected]=(image[v.astype(int)%image.shape[0],u.astype(int)%image.shape[1]]/np.float32(255))**2.2
 rest=active[~picked]
 for i in range(8):
  idx=rest[m[j[rest]]==i]
  if not len(idx):continue
  a,b=interp(uv,idx).T
  tex=np.asarray(Image.open('data/atlas_%d.jpg'%i))
  c=tex[((1-b)*8192).astype(int).clip(0,8191),(a*8192).astype(int).clip(0,8191)]
  dst[idx]=(c/np.float32(255))**2.2*rgb[j[idx],3:]
 dst[active]*=maps.ravel()[active,None]
 return gaussian_filter(result.clip(0,1),(0,.95,.95,0))

def distant_ground():
 # Restore contrast at the scale of the satellite pixels (12 metres).
 # The dark canopy of the parks benefits from separate colour correction.
 source=Image.open('data/far_ortho.jpg')
 raw=np.asarray(source,dtype='f')
 y=raw@[.27,.62,.11]
 shade=gaussian_filter(y,2.4)
 positive=(y>shade)
 high=gaussian_filter(positive.astype('f'),.46)
 value=np.clip(.52*y+71+60*(high-.5)+.29*(y-shade),45,212)
 chroma=np.clip(raw/(y[:,:,None]+5),.6,1.3)
 base=(.36+.64*chroma)*value[:,:,None]*[.92,1.,1.098]
 park=np.clip((61-shade)/27,0,1)*np.clip((80-y)/43,0,1)
 green=value[:,:,None]*[.64,.83,.59]+np.clip(raw[:,:,1]-raw[:,:,0],-8,9)[:,:,None]*[.2,.81,.2]
 base=base*(1-park[:,:,None])+green*park[:,:,None]
 small=Image.fromarray(np.uint8(np.clip(base,0,255)))
 texture=np.asarray(small.resize((4000,4000),Image.Resampling.BICUBIC),dtype='f')
 rng=np.random.default_rng(242)
 # Fine dapple in canopy and on varied roofing, with no change to the height field.
 texture*=rng.normal(1,.158,(4000,4000,1)).astype('f')
 Image.fromarray(np.uint8(np.clip(texture,0,255))).save('build/distant.png',compress_level=2)

def mapping():
 d=np.load('data/city.npz')
 v,b,kind=d['V'][d['T']],d['bld'],d['cls']
 n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
 n/=np.linalg.norm(n,axis=1).clip(.00001)[:,None]
 orient=np.arctan2(n[:,1],n[:,0])
 z=v[:,:,2]
 mid=v.mean(1)
 ids=np.arange(b.max()+1)
 random=np.random.default_rng(112).random((len(ids),3))
 # The horizontal axis follows the bearing of each surveyed wall.
 origin=np.zeros_like(random)
 for x in json.load(open('data/buildings.json')):origin[x['id']]=(np.array(x['min'])+x['max'])/2
 u=((v[:,:,:2]-origin[b,None,:2])*np.stack([-np.sin(orient),np.cos(orient)],1)[:,None]).sum(2)
 wall=((kind==0)|(b==11725)|(b==18748))&(abs(n[:,2])<.36)
 layer=np.full_like(v,0)
 layer[:,:,2]=-1
 roof=((kind==1)|(kind==2))|((n[:,2]>.77)&(kind==3))
 roof&=~wall
 layer[roof,:,2]=-2
 tint=np.ones_like(mid)
 roof_tones=np.array([[.68,.65,.6],[.54,.68,.65],[.39,.58,.45],[.88,.78,.68],[.57,.59,.63],[.83,.85,.8],[.78,.38,.29],[.52,.54,.5],[.46,.44,.4],[.97,.96,.93]])
 tint[roof]=roof_tones[(random[b[roof],0]*len(roof_tones)).astype(int)]
 tint[roof&((b==10627)|(b==10820)|(b==11254)|(b==12334))]=[.65,.63,.58]
 tint[roof&(kind>1)]=[.28,.27,.25]
 tint[roof&(b==21982)]=[.25,.244,.21]
 # Subtract the cool sky cast, preserving brick, coloured tile and advertising.
 walls=np.array([[1.18,1.07,.97],[1.15,1.1,1.05],[1.05,1.07,1.1],[1.27,.955,.78],[1.2,1.12,1.02],[1.09,1.08,1.035],[1.15,1.1,1.05],[1.22,1.16,1.04]])
 tint[wall]=walls[(random[b[wall],1]*len(walls)).astype(int)]*(.78+.38*random[b[wall],2,None])
 def setgrid(mask,style,width,pitch,start=0,offset=0):
  mask=mask&wall
  layer[mask,:,0]=(u[mask]-offset)/width+.5
  layer[mask,:,1]=(z[mask]-start)/pitch+.5
  layer[mask,:,2]=style
 # Pitches measured in rectified PLATEAU facade strips.
 for i,s,w,h,phase in [
  (10627,0,3.20,4,3.56),(10819,0,3.2,4,3.56),(11206,3,2.286,3.30,1.42),
  (17448,4,1.60,3.68,2.21),(16312,5,3,3.92,2.45),(11665,6,2.98,3.745,1.54),
  (10956,6,3.2,3.836,3.24),(11725,7,1.54,3.96,0.46),(18761,9,1.95,3.83,3.77),
  (16376,6,1.67,3.8,3.77),(10669,8,1.63,3.81,1.97),(10182,4,1.82,3.96,2.11),
  (10820,11,2.305,3.575,.18),(11254,10,2.305,3.575,.18),(12334,9,2.21,3.34,.57),
  (11358,15,2.43,3.68,2.29),(11279,3,3.65,3.99,3.26),(16595,4,1.80,4.09,1.34),
  (12978,8,1.79,4.40,.03),(16841,14,3.61,4.47,.82),(19436,7,1.6,3.61,.32),
  (17088,12,2.54,2.99,1.34),(17765,4,2.81,3.39,3.0),(12386,14,3.71,3.76,.35),
  (19862,11,1.925,4.2,2.79),(20638,14,2.83,3.01,1.13),(17140,15,2.734,3.96,2.25),(20117,8,2.14,4.46,4.35)]:
  setgrid((b==i)&(z.max(1)> (76 if i==11725 else 46)),s,w,h,phase)
 # Steeply curved lower Sompo walls have the roof class in the original mesh.
 sompo=b==18748
 setgrid(sompo&(abs(n[:,0])>.73)&(z.max(1)>75),13,3.,3.99,.19)
 setgrid((b==18405)&(n[:,0]>.7),14,1.21,4.49,2.88)
 setgrid((b==16235)&(z.max(1)<71)&(n[:,0]>.6),10,2.9,3.8,2.39)
 for id,top in [(11206,202.),(17448,243.),(16312,255.),(18761,157.)]:
  layer[(b==id)&wall&(z.min(1)>top-1.),:,2]=-1
 # Narrow stone piers run continuously up to the radio equipment.
 tocho=(b==10627)
 ux=(v[:,:,1]+11)*.982-(v[:,:,0]+297)*.19
 face=tocho&(abs(n[:,0])>.95)
 setgrid(face&(np.abs(np.abs(ux.mean(1))-20)<4.8)&(z.max(1)>186),12,.81,4,3.56)
 setgrid(face&(np.abs(np.abs(ux.mean(1))-46)<4.6)&(z.max(1)>186),12,.81,4,3.56)
 layer[face,:,0]=ux[face]/3.2+.03
 slit=face&(layer[:,0,2]==12)
 layer[slit,:,0]=ux[slit]/.81
 layer[tocho&(z.min(1)>273),:,2]=-1
 setgrid((b==10627)&(abs(mid[:,1]+11)<17)&(abs(n[:,0])>.96)&(z.max(1)<188),2,3.2,3.96,1.26)
 setgrid((b==10627)&(abs(mid[:,1]+11)<20)&(abs(n[:,0])<.94)&(z.max(1)>186),1,2.74,3.917,188.54)
 setgrid((b==11725)&(z.max(1)>76)&(np.abs((np.rad2deg(orient)+236.6)%120-60)>14),8,1.612,3.745,2.17)
 setgrid((b==11254)&(z.max(1)<66),9,2.305,3.575,.18)
 probes=np.load('build/probes.npz')
 loc=probes['origins']
 # Prefer a capture in the exterior half-space of each facade.
 dist=np.empty((len(n),len(loc)),'f')
 for j,p in enumerate(loc):
  delta=p-mid
  dist[:,j]=np.linalg.norm(delta,axis=1)+140*((delta*n).sum(1)<0)
 capture=dist.argmin(1).astype('f')
 capture[b==11725]=np.where(n[b==11725,0]<-.86,5,6)
 capture[b==17448]=3
 capture[b==11206]=2
 capture[face]=0
 # Concentrate colour correction on actual commercial panels near the tracks.
 sign=np.isin(b,[17719,19198,18059,16235,18405,17765,19070,17963,19524,18100,20117,16226,21025,17786,19785])
 tint[sign&wall]=[1.1,.985,.935]
 labels=graphics(v,b,n)
 refl=radiance(probes,layer)
 img=refl.reshape(3,4,*refl.shape[1:]).transpose(0,2,1,3,4).reshape(3*refl.shape[1],4*refl.shape[2],3)
 Image.fromarray(np.uint8(255*np.clip(img,0,1)**(1/2.2))).save('build/reflections.png')
 np.savez('build/materials.npz',layer=layer,tint=tint,decal=labels,sign=(sign&wall).astype('f'),probe=capture,origin=loc[capture.astype(int)])
if __name__=='__main__':
 panels()
 distant_ground()
 mapping()

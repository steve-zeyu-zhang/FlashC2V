def edges(i,minimum=0):
 p=B[i]['footprint']
 for (x,y),(u,v) in zip(p,p[1:]+p[:1]):
  L=hypot(x-u,y-v)
  if L>=minimum:yield (x+u)*.5,(y+v)*.5,atan2(v-y,u-x),L
def outline(i,m,z,d,over=.1,lim=0):
 for x,y,a,L in edges(i,lim):box(m,x,y,z,L+over,.14+over*2,d,a)
def front(m,x,y,g,L,H,a,k=0):
 panel(m,x,y,g,L,H,a,[(u*L/110,v*H/56+k) for u,v in unituv])
def logo(t,x,y,g,w,d,a=0):
 box('dark',x,y,g,w,.24,d,a)
 board(t,*xy(x,y,0,-.14,a),g,w,d,a,brand=True)
# LUUX, Dong-A and the crossing
g=base[13689]
for i in range(21):
 t=g+i*4.86
 outline(13689,'metal',t,.35,.26)
 for dz in [.48,.79,1.1]:outline(13689,'metal',t+dz,.088,.32)
for j in range(3):
 cyl('glass',-820,1834.1,g+89.2+4.7*j,9.9-j*.64,4.68,48)
 for k in range(4):cyl('metal',-820,1834.1,g+89.4+4.7*j+k*.35,10.35-j*.64,.2,48)
for i in range(40):
 a=tau*i/40
 cyl('metal',-820+9.95*cos(a),1834.1+9.95*sin(a),g+89.5,.12,6,5)
cyl('metal',-820,1834.1,g+103,9.7,1.2,48)
cyl('dark',-820,1834.1,g+104.2,8,.5,48)
logo('동아일보',-804,1824.94,g+97.1,13.8,3.9,-.075)
points=[(-815,1844.95)]+[(-820+10.92*cos(a),1834.15+10.92*sin(a)) for a in np.linspace(pi/2,1.5*pi,51)]+[(-795,1821.58)]
ribbon('LUUX',points,g+21,60)
for t in [20.45,81.02]:
 for p,q in zip(points,points[1:]):beam('dark',(*p,g+t),(*q,g+t),.38,6)
for x,y in (points[0],points[-1]):cyl('metal',x,y,g+20.2,.28,61.2,6)
for x,y,H in [(-828,1818,30),(-835,1835,43),(-814,1812,57),(-847,1811,12),(-850,1797,7)]:
 l=light('LUUX bounce',(x,y,g+H),(1,.03,.215),13000 if H>20 else 3800,7)
 if final:
  for tm,col in [(0,(.22,.16,1)),(18,(.074,.12,1)),(20,(1,.013,.22)),(20.8,(.26,.04,.98)),(21,(1,.006,.04)),(23,(1,.005,.04)),(23.17,(.27,.05,1)),(25,(1,.03,.3)),(28,(.16,.32,1))]:
   l.color=col;l.keyframe_insert('color',frame=round(tm*24))
for i in (13690,13686,13677):
 g=base[i]
 for j in np.arange(0,B[i]['height'],4):outline(i,'stone' if i!=13677 else 'metal',g+j,.68,.15,2)
g=base[13690]
box('dark',-830,1868,g+18,14.6,32.6,10)
ribbon('pixels',[(-822.4,1884.6),(-837.5,1884.6),(-837.5,1851.7)],g+18.5,9)
logo('ILMIN',-837.64,1869,g+14,10,2,-pi/2)
g=base[13677];box('dark',-825,2120,g+10,.86,42,23)
panel('pixels',-825.6,2120,g+10,41,23,-pi/2)
logo('KT',-825,2099,g+53,8,4,-pi/2)
logo('교보생명',-820.7,1994,base[13686]+81,19,4,-pi/2)
for i,title in [(13705,'SEOUL  FINANCE  CENTER'),(13698,'KOREANA'),(13713,'PRESS  CENTER'),(15172,'LOTTE  HOTEL'),(8337,'Cheil')]:
 g=base[i];H=B[i]['height']
 outline(i,'metal',g+H,.93,.22)
 for u in np.arange(3.7,H,3.7):outline(i,'metal',g+u,.27,.2,4)
 for x,y,a,L in edges(i,9):
  if L>=(30 if i in [8337,15172] else 19):logo(title,*xy(x,y,0,-.39,a),g+H-4.3,min(L*.85,23),3,a)
  for u in np.arange(-L/2,L/2,4.8 if i!=15172 else 3.4):box('metal',*xy(x,y,u,-.18,a),g,.24,.42,H,a)
# The Jangchung hillside
g=base[10059]
outline(10059,'stone',g+10,.75,.35)
for j in range(30):
 a=.48+(j-15)*.027
 x=898+194*(sin(a)-sin(.48));y=-1520-194*(cos(a)-cos(.48))
 box('glass',x,y,g+10,5.52,24,62,a)
 for s in [-1,1]:
  front('facade3',*xy(x,y,0,s*12.18,a),g+10,5.46,62,a if s<0 else a+pi,.159*j)
 box('metal',x,y,g+72,5.55,24,.5,a)
logo('GRAND  HYATT',904,-1532,g+72.5,25,3.6,.48)
g=base[10074]
cyl('brick',1035,-1605,g,8.4,15.5,40,11.6)
for j in range(20):cyl('copper',1035,-1605,g+j*.78,8.52+j*.16,.1,40)
outline(10072,'dark',base[10072]+7,6,.9)
# Broad glass wave above the old stone library
g=base[13711]
def knot(i,t):
 return (-810+2.55*i,1494.45-10*t**3-3*t*sin(i*.21),g+t*(46+7*cos(i*.154)))
for j in range(41):
 for k in range(11):
  u=k/11;v=(k+1)/11
  poly('facade7',[knot(j,u),knot(j+1,u),knot(j+1,v),knot(j,v)],[(j/62,u*.73),((j+1)/62,u*.73),((j+1)/62,v*.73),(j/62,v*.73)])
  beam('metal',knot(j,u),knot(j,v),.114)
  beam('metal',knot(j,u),knot(j+1,u),.089)
 p,q=knot(j,1),knot(j+1,1)
 beam('cool',p,q,.169,6)
 poly('metal',[p,q,(q[0],1505,g+42),(p[0],1505,g+42)])
g=base[13715];outline(13715,'stone',g+27,2.9,.62)
for x,y,a,L in edges(13715,3):
 for j in np.arange(-L/2,L/2,3):
  box('stone',*xy(x,y,j,-.4,a),g,.78,1.26,27,a)
 box('gold',*xy(x,y,0,-.95,a),g+26.7,L,.11,.135,a)
box('stone',-806,1461,g,18,5,33)
for u in [-9.3,-8.7,8.7,9.3]:box('stone',-806+u,1458.14,g, .57,1,33.3)
for k in range(7):box('stone',-806,1450+k,g,20,.98,k*.32+.33)
for k in [1,4,9,15,22,28,31]:box('stone',-806,1458.13,g+k,18.1,.6,.52)
beam('cool',(-806,1457,g+31),(-806,1458,g+31),1.87,32)
beam('dark',(-806,1456.85,g+31),(-806.62,1456.85,g+32.18),.105)
beam('dark',(-806,1456.85,g+31),(-805,1456.85,g+30.72),.081)
for j in range(-2,3):box('glass',-806+3*j,1458.4,g+3,2,.3,21)
logo('서울도서관',-806,1458.17,g+25,11,2)
cyl('copper',-806,1466,g+33,8.2,6,12,5.8)
cyl('gold',-806,1466,g+39,6,.4,12)
for x in range(-840,-759,14):light('Stone wash',(x,1456,g+6),(1,.59,.206),2240,2.2)
for tags in O:
 if tags['tags'].get('name')!='서울광장':continue
 path=tags['xy']
 for (x,y),(u,v) in zip(path,path[1:]):
  poly('park',[(-794,1401,h(-794,1401)+.46),(u,v,h(u,v)+.46),(x,y,h(x,y)+.46)])
  beam('paving',(x,y,h(x,y)+.44),(u,v,h(u,v)+.44),.21,5)
  cyl('metal',x,y,h(x,y)+.15,.137,.63,6)
  cyl('gold',x,y,h(x,y)+.78,.141,.11,6)
# Plaza Hotel roof and mullions
g=base[13716];H=B[13716]['height']
outline(13716,'stone',g+H,.9,.3)
for k in range(22):
 outline(13716,'metal',g+k*H/22,.22,.18,4)
 if k%6==0:outline(13716,'gold',g+k*H/22+.25,.064,.215,9)
for x,y,a,L in edges(13716,8):
 for i in np.arange(-L/2,L/2,1.78):
  box('metal',*xy(x,y,i,-.18,a),g,.14,.36,H,a)
  if i%5<1.5:box('stone',*xy(x,y,i,-.275,a),g,.16,.44,H,a)
logo('THE  PLAZA',-786,1305.4,g+78,19,3.6,pi-.085)
for i in range(12):
 x=-794+i*3;y=1297+rnd(-1,1);G=g+H
 box('metal',x,y,G,2.6,3.4,1.75,-.07);cyl('dark',x,y,G+1.75,1.04,.2,18)
 for j in range(-4,5):box('metal',x+j*.2,y,G+1.95,.034,1.5,.064)
for i in range(3):beam('metal',(-803,1300+i*.39,G+.54),(-769,1297+i*.39,G+.54),.135,8)
# The Hamilton Hotel and shopping wing
g=base[9349];a=.082
# The high slab follows the back edge of the mapped shopping podium.
for U,VV,A,L in [(602,-2024.4,a,63.6),(602,-2009.32,a+pi,63.6),(570.35,-2019.42,a-pi/2,15.2),(633.61,-2014.32,a+pi/2,15.2)]:
 front('facade5',U,VV,g+17.8,L,17.45,A)
 box('brick',U,VV,g+35.25,L,.55,.78,A)
 for j in np.arange(-L/2,L/2,3.93):
  box('brick',*xy(U,VV,j,-.09,A),g+17.8,.32,.31,17.71,A)
box('roof',602,-2016.86,g+35,63.6,15.27,.31,a)
for j in range(4):box('metal',579+12*j,-2017+j,g+35.2,7,4,rnd(1,2),a)
for U,VV,A,L in edges(9349,8):
 box('copper',U,VV,g+17.87,L,.47,.49,A)
 box('gold',U,VV,g+17.96,L,.56,.143,A)
for x,y,A,L in edges(9349,10):
 if y< -2015:continue
 box('brick',*xy(x,y,0,-.085,A),g+34,L,.3,1.39,A)
 for d in np.arange(-L/2,L/2,3.8):box('brick',*xy(x,y,d,-.06,A),g+2,.38,.36,32,A)
x,y=587.17,-2042.66
for t in [0,4,10.6,17.5]:box('copper',x,y,g+t,35.6,.86,.44,a)
box('brick',x,y,g+4,35.29,.65,13.5,a)
for j in range(22):
 for k in range(5):
  u,v=xy(x,y,(j-10.5)*1.59,-.357,a)
  box('copper' if (j*17+k*41)%11 in (3,7) else 'brick',u,v,g+4.47+k*1.37,1.56,.089,1.32,a)
for j in range(14):
 u,v=xy(x,y,2.5*j-16,-.38,a)
 box('glass',u,v,g+.22,2.36,.26,3.32,a)
 box('metal',*xy(u,v,1.2,-.19,a),g+.05,.11,.08,3.44,a)
 box('copper',*xy(u,v,0,-.22,a),g+2.12,2.41,.07,.13,a)
 if j%3!=0:
  panel('gold',*xy(u,v,0,-.162,a),g+.13,1.96,1.91,a)
  for k in range(8):
   box('dark',*xy(u,v,-.87+k*.239,-.19,a),g+.06,.21,.021,.63+((7*k+2*j)%5)*.17,a)
 box('gold',*xy(u,v,0,-.17,a),g+3.21,2.21,.06,.095,a)
box('dark',*xy(x,y,0,-.43,a),g+11.4,35.2,.73,5.62,a)
panel('pixels',*xy(x,y,0,-.82,a),g+11.6,35,5.22,a)
logo('HAMILTON   HOTEL',*xy(x,y,0,-.76,a),g+6,27,2.3,a)
for s in [-1,1]:
 u,v=xy(x,y,s*16.9,-.68,a)
 box('metal',u,v,g,1,.55,11,a)
 board('이태원',*xy(u,v,0,-.304,a),g+8.34,1,1.27,a)
 for k in range(24):box('bulb',*xy(u,v,0,-.33,a),g+4.14+k*.245,.058,.051,.054,a)
for j in range(3):
 u,v=xy(x,y,(j-1)*11.38,-1.23,a)
 box('dark',u,v,g+3.38,11.22,2.42,.32,a)
 for k in range(19):box('bulb',*xy(u,v,k*.58-5.22,-1.25,a),g+3.45,.069,.063,.071,a)
logo('HAMILTON   HOTEL',570.01,-2019.42,g+31.6,14.9,1.73,-pi/2+a)
logo('HAMILTON   HOTEL',588.4,-2025.91,g+32.36,26,1.95,a)
for j in range(5):
 X,Y=xy(x,y,j*7-14,14,a)
 light('Terra cotta',(X,Y,g+21),(1,.504,.154),1100,3.2)
for j in range(6):
 box('copper',569.83,-2042.44+j*2.6,g+.35,.92,.36,16.95,a)
 box('warm',569.27,-2042.47+j*2.6,g+3.3,.12,.094,12.9,a)
logo('해밀톤 호텔',619.7,-2023.2,g+31.5,15,2.54,a)
for j in range(5):
 X,Y=xy(x,y,j*7-14,-4,a);light('Hamilton wash',(X,Y,g+5),(1,.42,.13),850,2)
flush('Architecture')
# Minarets and portal on the north-west elevation
g=base[8325];a=pi+.385
u,v=929,-2156.3
def local(x,y):return xy(u,v,x,y,a)
for i in range(14):
 box('stone',*local(0,-6.8+i*.39),g-.2,15,.44,.22+i*.206,a)
box('stone',*local(0,.2),g,22,3.2,13.7,a)
box('dark',*local(0,-1.52),g+2.92,8,.68,12.73,a)
for s in [-1,1]:
 x,y=local(s*10.38,-1.93)
 for t,r,d,m,top in [(0,1.82,14,'stone',1.45),(14,1.58,1.49,'stone',2.05),(15.5,1.86,.51,'gold',1.8),(16,1.25,11.6,'white',1.13),(27.6,1.45,1.36,'stone',2.02),(28.96,1.97,2.72,'cool',1.93),(31.68,2.13,1.37,'stone',.04)]:
  cyl(m,x,y,g+t,r,d,8,top)
 for j in range(8):
  X=x+cos(j*pi/4)*1.945;Y=y+sin(j*pi/4)*1.945
  cyl('dark',X,Y,g+28.9,.145,2.81,5)
 for t in range(3,14):cyl('copper',x,y,g+t,1.84-t*.026,.054,8)
 light('Minaret',(x-2,y+1,g+16),(1,.81,.5),5400,1.4)
 for j in range(9):
  for i in range(6):panel('dark',*local(s*(4.63+.59*i)+j%2*.24,-1.48),g+7+j*.6,.27,.24,a)
for j in range(3):
 x=-2.45+2.45*j
 for k in [-1,1]:
  X,Y=local(x+k*1.14,-2.06)
  cyl('stone',X,Y,g+2.9,.13,4.9)
  beam('white',(X,Y,g+7.8),(*local(x,-2.06),g+9.7),.17)
 light('Arch',(*local(x,-3.2),g+6.2),(1,.67,.245),1450,1)
logo('الله أكبر',*local(0,-2),g+13.25,8.7,2.45,a)
oval('white',930,-2172,g+12,6.8,6.8,6.5,32);cyl('gold',930,-2172,g+18,.12,2.1)
# Concrete shaft, public decks and antenna
x,y,g=108,-203,243
m,b=mat('shaft',(.034,.125,.94),.46)
if final:
 a=node(m,'LayerWeight').outputs['Facing']
 intensity=ramp(m,a,[(0,(.006,.077,.72)),(.61,(.022,.14,1)),(.88,(.024,.084,.35)),(1,(.009,.124,.83))])
 setin(b,'Emission Color',intensity);setin(b,'Emission Strength',1.49)
 noise=node(m,'TexNoise',{0:worldtex(m,.39),'Scale':4.52,'Detail':3.}).outputs[0]
 setin(b,'Normal',node(m,'Bump',{'Height':noise,'Strength':.12,'Distance':.031}).outputs[0])
mat('shaft2',(.018,.39,1),power=2.25)
cyl('shaft',x,y,g,6.78,124,64,5.34)
for j in range(10,121,2):cyl('metal',x,y,g+j,6.824-.0116*j,.065,64)
for j in range(36):
 a=tau*j/36
 beam('glass',(x+6.82*cos(a),y+6.82*sin(a),g+11),(x+5.32*cos(a),y+5.32*sin(a),g+118),.021,4)
tiers=[(117,6,7,15,'shaft'),(124,15,1,15.6,'shaft2'),(125,15.6,3.3,15.5,'glass'),(128.3,15.7,.4,15.7,'cyan'),(128.7,15.2,3.45,15.2,'gold'),(132.15,15.7,1.4,15.7,'dark'),(133.55,15.62,3.2,15.62,'warm'),(136.75,15.8,.66,15.8,'dark'),(137.41,15.3,3.6,14.7,'glass'),(141.01,15.1,1,15.1,'cyan'),(142.01,13,5,12.4,'blue'),(147.01,12.6,.47,12.6,'shaft2'),(147.48,12.5,2.5,6.4,'metal')]
for t,r,d,top,m in tiers:cyl(m,x,y,g+t,r,d,64,top)
for j in range(64):
 a=tau*j/64
 def spoke(r,t):return (x+r*cos(a),y+r*sin(a),g+t)
 beam('dark',spoke(6.27,117),spoke(15.18,124),.103,5)
 for d in range(1,7):
  r=6.44+d*1.28
  beam('dark',spoke(r,117+d), (x+r*cos(a+.099),y+r*sin(a+.099),g+117+d),.055,4)
 beam('dark',spoke(15.675,124),spoke(15.675,141.3),.153,5)
 if not j%4:beam('shaft2',spoke(6.3,117.3),spoke(15.45,124),.11,4)
for j in range(13):
 t=149+6.74*j;r=4.84-j*.33
 m='red' if j%2==0 else 'white'
 cyl('warm' if j<4 else m,x,y,g+t,r*.42,6.74,12)
 for k in range(6):
  a=tau*k/6
  beam(m,spoke(r,t),spoke(r-.33,t+6.74),.2)
  beam('gold' if j<5 else m,spoke(r,t),spoke(r+.09,t+6.3),.058)
  p=spoke(r,t);a+=tau/6
  beam(m,p,spoke(r-.33,t+6.74),.097)
 cyl('ruby' if j%3==0 else 'metal',x,y,g+t,r+.38,.32,16)
cyl('ruby',x,y,g+235.75,.54,.95,12)
for a in np.arange(0,tau,.98):light('Shaft wash',spoke(8,22),(.025,.184,1),6500,3)
# Palace gate and the statue on the pedestrian axis
x,y=-899,2546;g=base[13581]
box('stone',x,y,g,48,14.5,9)
for i in [-10,0,10]:
 box('dark',x+i,2538.37,g,5.5,.52,4)
 oval('dark',x+i,2538.28,g+4,2.75,.23,2.75)
 light('Gate',(x+i,2530,g+6),(1,.62,.18),6400,3)
for t,w in [(9,39),(15,31)]:
 box('red',x,y,g+t,w-5,13.4,5)
 for u in np.arange(-w*.5+3,w*.5-2,3):box('gold',x+u,y-6.78,g+t+.6,2,.22,2.42)
 for j in range(6):box('green' if j<2 else 'dark',x,y,g+t+3.45+j*.5,w-j*1.5,18-j*2.9,.53)
 for j in [-1,1]:beam('gold',(x-w*.5,y+9*j,g+t+4),(x+w*.5,y+9*j,g+t+4),.082)
x,y=-888,1994.26;g=h(x,y)
box('metal',x,y,g,6.8,6.8,1.4);box('stone',x,y,g+1.4,3.5,3.5,9.8)
box('metal',x,y,g+11,4.5,4.5,.68)
cyl('copper',x,y,g+11.7,1.31,3.7,12,.78)
oval('copper',x,y,g+15.64,1.2,.73,1.4)
oval('copper',x,y,g+17.17,.57,.63,.79)
cyl('dark',x,y,g+17.6,.88,.76,12,.22)
beam('copper',(x+1,y,g+16),(x+1.6,y-.8,g+14),.42)
beam('metal',(x+1.55,y-.85,g+15),(x+1,y-1,g+11.7),.13)
for s in [-1,1]:
 light('Admiral',(x+s*3,y-2,g+7),(.42,.62,1),1900,2)
 for i in range(34):cyl('cyan',x+s*7,y-i*1.5,g,.086,rnd(.43,1.5),5,.031)
flush('Tower mosque and square')
# Roof plant, setbacks and parapets on the aerial route
rng=np.random.default_rng(2741)
for i,b in enumerate(B):
 x,y=b['centre'];H=b['height']
 if i in (10059,9349,3734,3741,13716,13711,13715,8325,13690,13581) or b['area']<135:continue
 localroof=((x+530)**2+(y-1390)**2<780**2 or (x-807)**2+(y+1850)**2<345**2)
 if H<49 and not (localroof and H>12):continue
 if H<25 and rnd()<.55:continue
 g=base[i]+H
 if localroof or H>84:
  for u,v,a,L in edges(i,3):
   box('metal' if H>42 else 'paving',u,v,g-.06,L+.14,.27,.59,a)
   if H>65 and L>22 and i%3:
    box(['cyan','gold','warm','blue','cool'][i%5],*xy(u,v,0,-.21,a),g-.27,L,.088,.16,a)
   if L>32 and H>70:
    X,Y=xy(u,v,L*.49,0,a)
    cyl('dark',X,Y,g,.084,1.6,5)
    cyl('ruby',X,Y,g+1.6,.184,.29,6)
    if localroof:
     for s in [-1,1]:box('metal',*xy(u,v,s*L*.462,-.26,a),g-H,.81,.57,H,a)
 a=max(edges(i),key=lambda w:w[3])[2]
 roof=b['footprint']
 def onroof(x,y):
  return sum((Y>y)!=(V2>y) and x<X+(y-Y)*(U-X)/(V2-Y) for (X,Y),(U,V2) in zip(roof,roof[1:]+roof[:1]))%2
 for j in range(6 if localroof else 2):
  u,v=xy(x,y,rnd(-.45,.45)*sqrt(b['area']),rnd(-.35,.35)*sqrt(b['area']),a)
  w,d=rnd(2,5.4),rnd(2.4,6.)
  if not all(onroof(*xy(u,v,w*q,d*r,a)) for q,r in [(-.5,-.5),(-.5,.5),(.5,-.5),(.5,.5)]):continue
  t=rnd(.79,2.98)
  box('metal' if j%3 else 'paving',u,v,g,w,d,t,a)
  if localroof:
   cyl('dark',u,v,g+t,w*.218,.19,9)
   for m in (-1,0,1):box('metal',*xy(u,v,.083*w*m,0,a),g+t+.2,.069,w*.38,.068,a)
   if j%3==0:box('metal',*xy(u,v,0,1.46,a),g+.21,w*.23,3,.22,a)
flush('Plant, rails and crown lighting')

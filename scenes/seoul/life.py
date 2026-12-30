rng=np.random.default_rng(340)
# Retail frontages, including the back lanes
for i,(k,col) in enumerate([('awning',(.31,.045,.062)),('skin',(.632,.352,.221)),('charcoal',(.032,.023,.024)),('bus',(.018,.178,.62)),('pearl',(.85,.81,.694))]):mat(k,col,.26 if i>2 else .59,.38 if i>2 else 0)
mat('cafe',(1,.45,.132),power=1.16);mat('frost',(.49,.77,1),power=.91)
def neon(x,y,g,L,a,text,blade):
 name=pick(vertical) if blade else text
 ow=1.35 if blade else L-.1;H=rnd(3.7,5.42) if blade else rnd(.93,1.44)
 if blade:
  X,Y=x,y
  for t in [g+.3,g+H-.3]:box('metal',*xy(x,y,0,.83,a),t,.125,.75,.13,a)
  if final:
   for t in (g+.29,g+H-.34):
    beam('metal',(*xy(x,y,0,.29,a),t),(*xy(x,y,0,1.05,a),t+.27),.046)
   beam('dark',(*xy(x,y,0,.48,a),g+H-.46),(*xy(x,y,0,.89,a),g+H-1.1),.029)
  a+=pi/2
 box('dark',x,y,g,ow+.09,.26,H+.09,a)
 for s in ([-1,1] if blade else [1]):board(name,*xy(x,y,0,-s*.142,a),g+.035,ow,H,a if s==1 else a+pi,blade)
 if final and abs(y-iy(x))<20:
  variant=int(abs(x*61+y*37+g*5))%7
  if variant<5:
   tone=labels[('|' if blade else '')+name][-1]
   tube='Tubing'+tone
   if tube not in materials:
    rgb=tuple((int(tone[n:n+2],16)/255)**2.2 for n in (1,3,5))
    mat(tube,rgb,power=5.2)
   # Bent glass, with separate opaque clips on the lower and upper sections.
   for face in (-1,1) if blade else (1,):
    def t(u,v):return (*xy(x,y,u,face*-.172,a),g+v)
    for side in [-1,1]:
     l=side*(ow*.5-.069)
     if variant in (1,2,3):
      beam(tube,t(l,.13),t(l,H-.072),.017,6)
      for zclip in [.28,H-.25]:beam('metal',t(l,zclip),t(l,zclip+.034),.023,6)
     if variant in (0,1,4):
      line=.099 if side<0 else H-.046
      beam(tube,t(-abs(l)+.055,line),t(abs(l)-.055,line),.017,6)
 if blade:
  for s in [-1,1]:
   for j in range(10):
    xx,yy=xy(x,y,s*ow*.52,0,a)
    box('gold',xx,yy,g+H*(j+.5)/10,.047,.312,.047,a)
  color=labels['|'+name][-1]
  light(name,(*xy(x,y,-1.,.04,a),g+.24),tuple((int(color[i:i+2],16)/255)**2.2 for i in (1,3,5)),164,.92)
 elif final and abs(y-iy(x))<19:
  color=labels[name][-1]
  light('Tube',(*xy(x,y,0,-.74,a),g+.49),tuple((int(color[i:i+2],16)/255)**2.2 for i in (1,3,5)),94,.74)
def store(x,y,g,L,a,name):
 def p(u,d):return xy(x,y,u,-d,a)
 box('dark',*p(0,.086),g,L,.23,3.74,a)
 color=pick(['cafe','gold','frost','glass','warm'])
 for i in range(n:=max(3,int(L/1.1))):
  u=(i+.5-n/2)*L/n;ww=L/n-.094
  panel(color,*p(u,.213),g+.59,ww,2.17,a)
  for j in range(rng.integers(3,9)):
   box('copper' if j%2 else 'dark',*p(u+rnd(-.3,.3)*ww,.229),g+.53,rnd(.09,.34),.018,rnd(.32,1.16),a)
  panel('glass',*p(u,.265),g+2,ww,.12,a)
  if i==n//2:
   box('metal',*p(u,.34),g+.056,ww,.13,2.79,a)
   panel('glass',*p(u,.42),g+.08,ww*.89,2.47,a)
   box('gold',*p(u+.29,.46),g+.87,.039,.04,.38,a)
 neon(*p(0,.32),g+3.01,L,a,name,False)
 if rnd()<.69:
  box(pick(['awning','denim','dark','green']),*p(0,.71),g+2.6,L,1.16,.34,a)
  for j in range(int(L/.45)):box('bulb',*p(j*.45-L*.5+.22,1.32),g+2.57,.073,.085,.075,a)
 if rnd()<.84:neon(*p(-L*.44,1.03),g+rnd(4.7,5.6),L,a,name,True)
 if rnd()<.58:neon(*p(0,.2),g+rnd(7.53,8.34),L,a,pick(generic),False)
 light('Shop',(*p(0,1.96),g+3.21),(1,.46,.2) if color!='frost' else (.25,.63,1),rnd(120,510),1.6)
def streetdetail(x,y,g,L,a,idx):
 def p(u,d,t):return (*xy(x,y,u,-d,a),g+t)
 w=L*.465
 # Conduits, service boxes, tensioned feed cables, awning struts.
 for side in [-1,1]:
  beam('metal',p(w*side,.265,.1),p(w*side,.265,7.5),.054)
  box('dark',*p(w*side,.36,3.9),.27,.15,.43,a)
  for t in [4.3,7.4]:beam('dark',p(w*side,.18,t),p(w*side,.79,t),.058)
 for j in range(2+idx%2):
  span=[p((u*2-1)*w,.59+j*.08,7.4-.14*j-(.3+.13*(idx%3))*sin(pi*u)) for u in np.linspace(0,1,9)]
  for l,r in zip(span,span[1:]):beam('charcoal',l,r,.018+.006*j,4)
 if idx%3==0:
  box('dark',*p(0,.66,4.45),2*w,1.16,.126,a)
  for t in [4.61,5.38]:beam('metal',p(-w,1.21,t),p(w,1.21,t),.043)
  for u in np.linspace(-w,w,max(4,int(w*3))):beam('dark',p(u,1.21,4.5),p(u,1.21,5.42),.035)
  for s in [-1,1]:beam('metal',p(s*w,1.21,5.38),p(s*w,.09,5.38),.043)
  for u in np.arange(-w,w,.66):oval('bulb',*p(u,1.1,4.41),.058,.056,.046,6)
 elif idx%3==1:
  # A vent grille and wall-mounted condenser between sign brackets.
  box('metal',*p(w-.71,.29,5.27),1.14,.45,.79,a)
  for j in range(9):box('dark',*p(w-.71,.533,5.36+.072*j),.89,.042,.039,a)
  beam('metal',p(w-1.18,.27,5.3),p(w-1.34,.24,4.36),.037)
 if idx%6 or L<3.65:return
 # Parked delivery scooter in the recess beside the shop door.
 u=w-1.32
 def q(v,t,b=0):return p(u+v,1.14+b,t+.16)
 for v in [-.64,.64]:
  beam('charcoal',q(v,.24,-.108),q(v,.24,.108),.239,12)
  beam('metal',q(v,.24,-.115),q(v,.24,.115),.138,10)
  beam('dark',q(v,.24,-.127),q(v,.24,.127),.048,8)
 box('dark',*q(-.18,.23),1.08,.445,.099,a)
 box('red' if idx%12 else 'denim',*q(-.41,.38),.84,.464,.28,a)
 box('charcoal',*q(-.34,.66),.86,.487,.116,a)
 box('dark',*q(-.73,.79),.48,.48,.4,a)
 beam('metal',q(.64,.24),q(.39,1.033),.058)
 beam('dark',q(.4,1.,-.37),q(.4,1.,.37),.037)
 box('pearl',*q(.49,.76),.26,.436,.29,a)
 box('glass',*q(.62,.92),.13,.29,.139,a)
 for s in [-1,1]:
  beam('metal',q(.4,1,s*.19),q(.43,1.26,s*.34),.013)
  oval('dark',*q(.43,1.26,s*.34),.075,.051,.059,6)
sites=[]
for i,b in enumerate(B):
 x,y=b['centre']
 if not(345<x<831 and -2110<y<-1955) or i==9349:continue
 for x,y,a,L in edges(i,3.32):
  side=y-iy(x)
  close=abs(side)<18.75 and cos(a)*side>0
  lane=-2035<y<-1960 and 420<x<705
  if not (close or lane):continue
  for j in range(n:=max(1,int(round(L/6)))):
   X,Y=xy(x,y,(j+.5-n/2)*L/n,0,a)
   sites.append((X,Y,L/n,a,close))
assigned={}
for p in shops:
 x,y=p['xy']
 dist,j=min((hypot(x-u,y-v),k) for k,(u,v,*_) in enumerate(sites))
 if dist<15 and p['word'] in labels and (j not in assigned or assigned[j][0]>dist):assigned[j]=(dist,p['word'])
for j,(x,y,L,a,close) in enumerate(sites):
 g=h(x,y);name=assigned.get(j,(0,pick(generic)))[1]
 if close:
  store(x,y,g,L,a,name)
  if final:streetdetail(x,y,g,L,a,j)
 elif j in assigned:neon(*xy(x,y,0,-.25,a),g+3.3,L,a,name,False)
 elif j%5==0:neon(*xy(x,y,0,-1.12,a),g+4,L,a,name,True)
for x in [553,613,642]:
 y=iy(x)+9.7;g=h(x,y)
 cyl('metal',x,y,g,.153,4.3,7)
 logo('이태원역   Itaewon',x,y,g+3.3,3.15,.94,.076)
for i in (13698,13713,13705,13689,13686):
 g=base[i]
 for x,y,a,L in edges(i,7):
  if abs(sin(a))<.45 and i!=13689:continue
  for j in range(n:=int(L/3.4)):
   u,v=xy(x,y,(j+.5-n/2)*L/n,-.51,a)
   panel(pick(['gold','cafe','glass','frost']),u,v,g+.35,L/n-.14,3.77,a)
   box('metal',u,v,g+2,L/n,.17,.12,a)
  box('metal',x,y,g+4.3,L,3.5,.27,a)
  box('gold',*xy(x,y,0,-1.77,a),g+4.3,L,.059,.072,a)
flush('Itaewon storefronts and signs')
wardrobe=np.random.default_rng(134)
def dressed(x,y,g,a,s,coat,pants,stride,hair,pack):
 pick=wardrobe.choice
 stance=wardrobe.integers(7)
 if stance==3:stride*=.26
 shift=wardrobe.uniform(-.08,.075)
 lean=wardrobe.uniform(-.1,.032)
 def p(u,v,t):
  f=max(0,t-.87)
  return (*xy(x,y,(u+shift*f)*s,(v+lean*f)*s,a),g+t*s)
 def ring(t,w,d):
  return [p(w*cos(i*pi/4),d*sin(i*pi/4),t) for i in range(8)]
 w=wardrobe.uniform(.186,.25)
 if stance==6:coat=pick(['denim','charcoal','dark','awning'])
 for k in [-1,1]:
  knee=p(k*.104,k*stride*.55-.063,.485)
  beam(pants,p(k*.096,0,.91),knee,.093*s,7)
  beam(pants,knee,p(k*.128,k*stride,.085),.071*s,6)
  box('white' if a<.29 else 'charcoal',*p(k*.128,k*stride-.043,.013),.147*s,.269*s,.085*s,a)
  elbow=p((w+.044)*k,-k*stride*.54,1.09)
  if stance in (0,1,2) and k==1:
   hand=p(.104,-.313,1.22 if stance<2 else 1.36)
   box('dark',*hand,.09,.05,.17,a)
   if stance==1:panel('frost',*p(.104,-.345,1.29),.066,.118,a)
  elif stance==4:hand=p(.109*k,-.172,1.064)
  else:hand=p((w+.045)*k,-k*stride-.116,.875)
  beam(coat,p(w*.78*k,.007,1.346),elbow,.081*s,7)
  beam(coat if stance!=5 else 'skin',elbow,hand,.064*s,6)
  oval('skin',*hand,.052,.049,.084,5)
  if k<0 and stance in [1,3]:
   box(pick(['copper','dark','pearl']),hand[0],hand[1],hand[2]-.37,.184,.31,.267,a)
   beam('dark',hand,(hand[0],hand[1],hand[2]-.16),.019)
 torso=[ring(t,r,d) for t,r,d in [(.65 if stance==6 else .835,w*.99,.153),(1.096,w*.79,.137),(1.338,w,.152),(1.412,w*.68,.094)]]
 for top,bot in zip(torso,torso[1:]):loft(coat,top,bot)
 beam('skin',p(0,0,1.34),p(0,-.013,1.526),.074*s)
 oval('skin',*p(0,-.036,1.555),.117*s,.128*s,.163*s,8)
 oval(hair,*p(0,.008,1.621),.134*s,.152*s,.122*s,8)
 if stance in (2,5):oval(hair,*p(0,.096,1.493),.143*s,.114*s,.185*s,7)
 if stance==4:box('dark',*p(0,-.125,1.63),.251,.226,.038,a)
 if pack:
  oval('dark',*p(0,.181,1.12),.198*s,.127*s,.237*s,7)
  for k in (-1,1):beam('dark',p(.132*k,-.08,1.396),p(.148*k,-.139,1.071),.029)
def person(x,y,g,a):
 s=rnd(.88,1.105);coat=pick(['dark','charcoal','awning','denim','white','pearl','copper','dark','red'])
 pants=pick(['denim','charcoal','dark','dark','stone'])
 def p(u,v,t):return (*xy(x,y,u*s,v*s,a),g+t*s)
 stride=rnd(-.26,.26)
 if final:return dressed(x,y,g,a,s,coat,pants,stride,'charcoal' if rnd()<.81 else 'copper',rnd()<.35)
 for k in [-1,1]:
  knee=p(k*.106,k*stride*.5-.06,.51)
  beam(pants,p(k*.102,0,.95),knee,.102*s)
  beam(pants,knee,p(k*.128,k*stride,.1),.078*s)
  box('white' if a<.32 else 'dark',*p(k*.128,k*stride-.05,.011),.14*s,.276*s,.101*s,a)
  elbow=p(.259*k,-k*stride*.45,1.087)
  beam(coat,p(.161*k,0,1.365),elbow,.084*s)
  beam(coat,elbow,p(.26*k,-k*stride-.07,.884),.062*s)
  oval('skin',*p(.26*k,-k*stride-.07,.846),.051,.048,.08,4)
 cyl(coat,x,y,g+.777*s,.189*s,.584*s,6,.242*s,.71)
 oval(coat,*p(0,0,1.335),.237*s,.15*s,.15*s,6)
 oval('skin',*p(0,-.032,1.555),.118*s,.135*s,.165*s,6)
 oval('charcoal' if rnd()<.81 else 'copper',*p(0,.014,1.623),.138*s,.14*s,.134*s,6)
 if rnd()<.35:box('dark',*p(0,.165,.959),.34,.21,.39,a)
for s in [-1,1]:
 for d in np.arange(404,735,1.15):
  for j in range(rng.integers(1,3)):
   x,y,g=street(d+rnd(-.52,.52),s*rnd(7.8,10.5),False,.1);person(x,y,g,rnd(-pi,pi))
 for d in np.arange(1308,1942,5.6):
  x,y,g=street(d,s*rnd(17.4,21),True,.1);person(x,y,g,rnd(-pi,pi))
flush('Pavements')
# Road vehicles, each a single animated mesh
if final:
 for name,power in [('brake',11.),('projector',24.)]:
  m,e=mat(name,(1,1,1),power=1)
  variation=node(m,'ObjectInfo').outputs['Random']
  lum=node(m,'Math',{0:variation,1:power*.84,2:power*.62},operation='MULTIPLY_ADD').outputs[0]
  setin(e,0,image(m,name));setin(e,1,lum)
 for name in ('plate','cabin','backlight'):
  m,b=mat(name,(.05,.07,.08),.19 if name=='cabin' else .43,.17)
  tex=image(m,'cabin' if name=='backlight' else name);setin(b,'Base Color',tex);setin(b,'Emission Color',tex)
  if name=='backlight':
   uv=node(m,'TexCoord').outputs['UV']
   u,v,_=node(m,'SeparateXYZ',{0:uv}).outputs
   mid=mathnode(m,'ABSOLUTE',mathnode(m,'SUBTRACT',u,.5),0.)
   bar=mathnode(m,'MULTIPLY',mathnode(m,'LESS_THAN',mid,.146),mathnode(m,'GREATER_THAN',v,.87))
   setin(b,'Emission Color',mix(m,tex,(12.,.06,.01,1),bar))
  setin(b,'Emission Strength',.82 if name=='cabin' else .23)
def lampbox(material,detail,*v):
 box(detail if final else material,*v)
 if final:UV[-24:]=unituv*6
def vehicle(col):
 bus=col=='bus'
 def section(w,b,f,g,r):
  return [(-w+r,-b,g),(w-r,-b,g),(w,-b+r,g),(w,f-r,g),(w-r,f,g),(-w+r,f,g),(-w,f-r,g),(-w,-b+r,g)]
 if bus:
  box(col,0,0,.28,2.46,10.3,2.68)
  box('glass',0,0,1.29,2.48,10.33,1.31)
  box('white',0,0,2.94,2.36,10.26,.17)
  box('metal',0,0,3.09,1.83,4.6,.23)
  for s in (-1,1):
   for j in range(9):
    box('frost' if j%4 else 'gold',s*1.25,j*1.069-4.28,1.54,.018,.97,.98)
    box('dark',s*1.28,j*1.069-4.28,1.47,.021,.81,.34)
   box('white',s*1.25,0,1.1,.03,10.21,.164)
   box('dark',0,s*5.17,2.52,2.3,.06,.425)
   board('402   서울역' if s<0 else '143   이태원',0,s*5.21,2.56,1.83,.33,pi if s>0 else 0,brand=True)
 else:
  low=section(.844,2.2,2.21,.16,.19);mid=section(.956,2.35,2.29,.605,.175)
  belt=section(.914,2.27,2.16,.854,.19);foot=section(.889,1.783,1.14,.861,.18);roof=section(.726,.94,.46,1.425,.214)
  loft('dark',low,mid,True);loft(col,mid,belt,True);loft('cabin' if final else 'glass',foot,roof)
  if final:
   UV[-32:]=unituv*8
   MI[-14:-12]=['backlight']*2
  loft(col,roof,section(.65,.865,.37,1.48,.24),True)
  for j in [0,1,3,4,5,6]:beam(col,foot[j],roof[j],.043)
  for s in [-1,1]:
   beam('dark',(.73*s,-.31,1.405),(.9*s,-.31,.862),.041)
   box('metal',s*.936,-.189,.754,.017,.235,.035)
   box(col,s*1.,.76,.938,.183,.219,.115)
  if col=='taxi':
   box('dark',0,-.27,1.48,.53,.33,.057)
   box('gold',0,-.27,1.539,.49,.264,.149)
 for s in (-1,1):
  r=.5 if bus else .316
  for u in [-1,1]:
   x=s*(1.157 if bus else .843);y=u*(3.42 if bus else 1.506)
   beam('charcoal',(x-.144,y,r),(x+.144,y,r),r,12)
   beam('metal',(x-.15,y,r),(x+.15,y,r),r*.626,10)
   beam('dark',(x-.155,y,r),(x+.155,y,r),r*.296,8)
  x=s*(.92 if bus else .601)
  lampbox('head','projector',x,5.19 if bus else 2.246,.612,.37,.124,.172)
  lampbox('ruby','brake',x,-5.19 if bus else -2.306,.648,.45,.156,.176)
 lampbox('pearl','plate',0,-5.168 if bus else -2.337,.4,.52,.044,.138)
 box('dark',0,5.16 if bus else 2.294,.426,.93,.043,.158)
 o=flush('Bus' if bus else 'Sedan');parts=static.pop();return o,parts
cars=[];models={}
for se,lo,hi,T0,lanes in [(False,347,816,2.5,2),(True,1260,2200,18,5)]:
 for lane in range(1,lanes+1):
  for direction in [-1,1]:
   speed=rnd(6,11.9);shift=rnd(0,16);step=rnd(21,34)
   for j,D in enumerate(np.arange(lo+shift,hi,step)):
    if rnd()<.15:continue
    u=(lane-.5)*(3.055 if se else 3.4)*direction*(1 if se else -1)
    isbus=lane==lanes and j%6==2
    color='bus' if isbus else pick(['taxi','pearl','dark','silver','denim','white','taxi','red','charcoal'])
    if color in models:
     proto,parts=models[color];o=obj(proto.name,proto.data)
    else:
     o,parts=models[color]=vehicle(color)
    cars.append((o,parts,color))
    for f in range(0,N,12):
     d=D+speed*direction*(f/FPS-T0)
     if se:d=np.clip(d,1220,2330)
     else:d=np.clip(d,280,945)
     p=np.array(street(d-1,u,se));q=np.array(street(d+1,u,se));vv=(q-p)*direction
     o.location=(p+q)*.5
     o.rotation_euler=(atan2(vv[2],hypot(*vv[:2])),0,(0 if se else -pi/2)+(pi if direction<0 else 0)+(atan2(q[1]-p[1],q[0]-p[0])-(pi/2 if se else 0)))
     o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    if final and ((not se and 365<D<695) or (se and 1320<D<1910)):
     for s in (1,-1):
      l=light('Traffic',(0,s*(5.56 if isbus else 2.69),.55),(1,.007,.003) if s<0 else (.63,.76,1),25 if s<0 else 83,.48)
      bpy.data.objects[l.name].parent=o
# Sogong-ro seen vertically below the dive
for s in [-1,1]:
 for d in np.arange(-851,-772,8):
  strip('paint',(d,1323+s*3.24),(d+4.3,1323+s*3.24),.14)
  strip('yellow',(d,1323+s*.14),(d+8.08,1323+s*.14),.12)
 for d in np.arange(-852,-778,14):
  x=d+rnd(0,3);y=1323+s*4.5;g=h(x,y)+.26
  c=pick(['pearl','silver','denim','charcoal','taxi'])
  box(c,x,y,g+.21,4.36,1.84,.7)
  box('glass',x+.34*s,y,g+.93,2.66,1.72,.6)
  box(c,x+.34*s,y,g+1.52,1.63,1.57,.11)
  for k in [-1,1]:
   box('ruby',x+s*2.19,y+.55*k,g+.62,.1,.37,.23)
   box('head',x-s*2.19,y+.55*k,g+.6,.1,.39,.22)
  for p in [-1,1]:beam('charcoal',(x+1.37*p,y-.976,g+.36),(x+1.37*p,y+.976,g+.36),.312,8)
for x in np.arange(-836,-760,15):
 y=1313;g=h(x,y)
 for j in range(8):person(x+rnd(-5.8,5.8),y+rnd(-2,2),g+.19,rnd(0,tau))
 light('Hotel entrance',(x,1311,g+4.31),(1,.65,.32),1450,1.22)
for j in range(6):
 for s in [-1,1]:
  x=-794+s*34;y=1350+j*14;g=h(x,y)
  for k in range(5):person(x+rnd(-3,3),y+rnd(-5,5),g+.17,rnd(0,tau))
for y in np.arange(1956,2170,8):
 for s in [-1,1]:
  x=-892+s*10;g=h(x,y)
  box('metal',x,y,g,.74,4.6,.6)
  box('gold',x,y,g+.61,.3,4.6,.146)
  for k in range(3):person(x+rnd(-5,5),y+rnd(-6,6),g+.2,rnd(0,tau))
flush('Hotel arrivals and plaza')

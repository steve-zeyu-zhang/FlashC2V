import json,sys
final=sys.argv[-1]=="final"
import numpy as np
from math import sin,cos,atan2,pi,hypot,ceil,sqrt
from collections import defaultdict
from functools import lru_cache
from scipy.spatial import ConvexHull,cKDTree
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image,ImageDraw
from flight import pos

tau=2*pi
rng=np.random.default_rng(718)
buildings,trees,ways=[json.load(open('data/'+name+'.json')) for name in ['buildings','trees','osm']]
ground=np.load('data/ground.npz')['z']
def elev(x,y):
    return map_coordinates(ground,[np.asarray(y).ravel()+532,np.asarray(x).ravel()+721],order=1,mode='nearest').reshape(np.shape(x))
def color(c):
    return np.array([c>>16,c>>8&255,c&255]) if isinstance(c,int) else np.asarray(c)
def tint(c,f):return (color(c)*f).clip(0,255).astype(np.uint8)
parts=defaultdict(list)
def emit(key,v,f,c,local=True):
    if local:v=np.asarray(v)@axes+origin
    if isinstance(c,int):c=color(c)
    parts[key].append((np.asarray(v,'f'),np.asarray(f,'i'),np.broadcast_to(c,np.shape(v)).astype('uint8')))
def save():
    for key,L in parts.items():
        offsets=np.cumsum([0]+[len(v) for v,f,c in L[:-1]])
        V=np.concatenate([v for v,f,c in L]);T=np.concatenate([f+k for k,(v,f,c) in zip(offsets,L)]).astype('i')
        C=np.concatenate([c for v,f,c in L])
        print(key,len(T),flush=True)
        np.savez('build/'+key+'.npz',v=V,t=T,c=C)
    parts.clear()
def axis(x=0,y=0,z=0,a=0):
    global origin,axes
    origin=np.array([x,y,z]);axes=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
axis()
@lru_cache(None)
def rings(n,m,caps=True):
    a=np.arange(n*(m-1));b=a+1-(a%n==n-1)*n
    f=np.vstack((np.c_[a,b,b+n],np.c_[a,b+n,a+n]))
    if caps:
        i=np.arange(1,n-1);l=(m-1)*n
        f=np.vstack((f,np.c_[i*0,i+1,i],np.c_[i*0+l,i+l,i+1+l]))
    return f.astype('i')
def band(k,c,A,B):
    emit(k,np.vstack((A,B)),rings(len(A),2),c)
def quad(k,c,a,b,d,e):emit(k,[a,b,d,e],[[0,1,2],[0,2,3]],c)
rect=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])
def box(k,c,x,y,z,w,d,h,W=None,D=None,dx=0,dy=0):
    a=rect*(w,d)+(x,y);b=rect*(w if W==None else W,d if D==None else D)+(x+dx,y+dy)
    emit(k,np.array([[*p,z] for p in a]+[[*p,z+h] for p in b]),rings(4,2),c)
def line(k,c,a,b,r,n=6,r2=None):
    a=np.array(a);b=np.array(b);u=b-a;u=u/np.linalg.norm(u)
    v=np.array([-u[1],u[0],0]) if abs(u[2])<.99 else np.array([1,0,0])
    v=v/np.linalg.norm(v);w=np.cross(u,v)
    P=circle(n)[:,:2]@np.array([v,w])
    band(k,c,a+r*P,b+(r if r2==None else r2)*P)
@lru_cache(None)
def circle(n):
    a=np.arange(n)*tau/n
    return np.c_[np.cos(a),np.sin(a),a*0]
def lathe(k,c,x,y,z,profile,n=12):
    v=np.concatenate([circle(n)*r+(x,y,z+u) for u,r in profile])
    emit(k,v,rings(n,len(profile)),c)
def ball(k,c,x,y,z,r,n=12,stretch=1):
    lathe(k,c,x,y,z,[(stretch*r*sin(a),r*cos(a)) for a in np.linspace(-1.55,1.55,n//2+1)],n)
def arc(k,c,x,y,z,r,t,d,a=0,b=pi,n=18):
    v=[]
    for th in np.linspace(a,b,n+1):
        for dr,dy in rect*(t,d):
            v.append([x+(r+dr)*cos(th),y+dy,z+(r+dr)*sin(th)])
    emit(k,v,rings(4,n+1),c)
def relief(k,c,p,y,d):
    emit(k,[[x,yy,z] for yy in (y+d*.5,y-d*.5) for x,z in p],rings(len(p),2),c)
def rail(x1,x2,y,z,h,c,k='stone',step=.3):
    w=x2-x1;x=(x1+x2)*.5
    box(k,c,x,y,z,w,.32*h,.11*h)
    box(k,c,x,y,z+h*.86,w,.38*h,.14*h)
    n=round(w/step)
    for i in range(n):
        lathe(k,c,x1+(i+.5)*w/n,y,z,[(u*h,r*h) for u,r in [(.11,.103),(.18,.105),(.25,.067),(.4,.101),(.49,.098),(.72,.045),(.8,.085),(.88,.09)]],8)
stone=0xd9d5cc; trim=0xede8df; pale=0xe5e1d8; seam=0x928d83
bronze=0x42645a;ox=0x679585;black=0x1f2729;gold=0xaa8d50
def tower(side=0):axis(-1.29,6.47,98.55,.267+side*pi/2)
def dial():
    z=55.38;y=-4.67
    for i,word in enumerate('XII I II III IV V VI VII VIII IX X XI'.split()):
        a=i*pi/6
        def point(x,z0):
            return (x*cos(a)+(2.43+z0)*sin(a),y-.021+.0078*(x*sin(a)-(2.43+z0)*cos(a)),z-x*sin(a)+(2.43+z0)*cos(a))
        for j,g in enumerate(word):
            x=(j-(len(word)-1)*.5)*.197
            for lo,hi in {'I':[(0,0)],'X':[(-.075,.075),(.075,-.075)],'V':[(0,-.085),(0,.085)]}[g]:
                line('metal',black,point(x+lo,-.282),point(x+hi,.282),.029,7)
                for u,v in [(lo,-.282),(hi,.282)]:line('metal',black,point(x+u-.048,v),point(x+u+.048,v),.014)
        a+=pi/12
        ball('metal',bronze,2.43*sin(a),y-.02,z+2.43*cos(a),.029,6)
    for i,(a,L,w) in enumerate([(-1.5,1.99,.15),(.84,2.84,.088)]):
        def hand(x,v):return (x*cos(a)+v*sin(a),z+v*cos(a)-x*sin(a))
        for j,c in enumerate([0x191f1b,0x7e844c]):
            t=w*(1-.62*j)
            relief('metal',c,[hand(x,v) for x,v in [(-t*.65,-.82),(t*.65,-.82),(t*.75,L*.69),(t*1.4,L*.78),(0,L),(-t*1.4,L*.78),(-t*.75,L*.69)]],y-.139-i*.074-j*.048,.065)
        u,v=hand(0,-.79);arc('metal',black,u,y-.139-i*.074,v,w+.032,.078,.09,0,tau,18)
    line('metal',black,(0,y,z),(0,y-.33,z),.247,32)
    line('metal',bronze,(0,y-.33,z),(0,y-.37,z),.175,24)
    ball('metal',gold,0,y-.37,z,.085)
def campanile():
    tower()
    box('stone',0xbdb9b1,0,0,-1,10.65,10.65,3.1)
    box('stone',0xb4b1a9,0,0,2,10.04,10.04,56.96,9.18,9.18)
    def half(z):return 5.18-.0079*z
    for side in range(4):
        tower(side)
        slots=[4.7,12.35,20,27.65,35.3,42.95,50.6]
        for j in range(111):
            z=2+j*.51;s=half(z);r=s-1.59
            for x0,x1,L in [(-s,-r,0),(r,s,0),(-r,r,.089)]:
                cuts=[x0,x1]
                if L:cuts=[x0]+[x+.018*sin(j*71+x) for x in np.arange(-2.15+(j%2)*.72,r-.36,1.44)]+[x1]
                for l,u in zip(cuts,cuts[1:]):
                    y=-s+L
                    c=tint(stone,rng.uniform(.946,1.038))
                    box('stone',c,(l+u)/2,y+.115,z,u-l-.014,.23,.497,dy=.004)
            for sign in [-1,1]:
                for off,d,w in [(0,.028,.16),(-.14,-.002,.08),(.197,.045,.216)]:
                    box('stone',pale,sign*(r+off),-s+d,z,w,.118,.498,dy=.004)
        for z in slots:
            y=-half(z)+.085
            box('stone',seam,0,y-.016,z-.81,.36,.044,1.62)
            box('glass',0x1e2428,0,y-.04,z-.775,.268,.03,1.54)
            box('stone',trim,0,y-.032,z-.825,.44,.15,.079)
            for x in [-.165,.165]:box('stone',stone,x,y-.025,z-.775,.045,.11,1.54)
        for h,d in [(58.12,.16),(58.32,.09)]:box('stone',trim,0,-4.69,h,6.45,d,.089)
        dial()
        for i in range(13):
            x=(i-6)*.74
            arc('stone',trim,x,-4.889,59.06,.305,.071,.11,0,tau,18)
            ball('stone',stone,x,-4.84,59.06,.218,10)
            for dz in [-.25,.25]:box('stone',pale,x+.35,-4.91,59.02+dz,.08,.09,.08)
        for x in [-3.83,3.83]:
            box('stone',stone,x,-3.87,60.02,1.64,1.54,8.04)
            for i in range(15):box('stone',tint(pale,rng.uniform(.91,1.012)),x,-4.59,60.08+i*.52,1.585,.19,.505)
            for a in [-.72,.72]:box('stone',trim,x+a,-4.68,60.1,.085,.105,7.81)
        for x in (-1.03,1.03):
            box('stone',pale,x,-4.29,59.97,.54,.77,1.44)
            lathe('stone',trim,x,-4.31,61.35,[(0,.301),(.1,.301),(.18,.229),(.25,.275),(.34,.216),(4.69,.182),(4.73,.26),(4.82,.232),(5.11,.34),(5.22,.35)],24)
            box('stone',trim,x,-4.31,66.49,.655,.79,.137)
            for u in [-.17,.17]:arc('stone',pale,x+u,-4.633,66.33,.1,.066,.11,0,tau)
        for x in [-2.06,0,2.06]:
            rail(x-.88,x+.88,-4.41,60.17,1.214,pale,step=.32)
            for i in range(16):
                a,b=i*pi/16,(i+1)*pi/16
                def edge(t):return (x+.84*cos(t),66.52+.84*sin(t))
                relief('stone',stone,[edge(a),edge(b),(edge(b)[0],68.13),(edge(a)[0],68.13)],-4.27,.75)
            arc('stone',trim,x,-4.68,66.52,.897,.177,.22)
            arc('stone',0xbebbae,x,-4.776,66.52,.965,.038,.055)
            for u in np.arange(-.71,.8,.18):
                h=66.55+sqrt(.84**2-u*u)
                line('metal',0x414441,(x+u,-4.147,61.2),(x+u,-4.147,h),.018,5)
            for h in [62.1,64.75,66.37]:box('metal',black,x,-4.124,h,1.77,.057,.048)
        for i in range(9):
            x=(i-4)*1.024
            ball('stone',stone,x,-4.74,68.65,.295,10)
            for u in (-1,1):arc('stone',trim,x+u*.24,-4.82,68.68,.228,.091,.14,pi,2*pi,9)
            box('stone',pale,x+.5,-4.78,68.26,.103,.172,.774)
        for j in range(24):box('stone',trim,(j-11.5)*.42,-4.945,69.18,.189,.31,.218)
        for x in [-2.5,0,2.5]:
            box('stone',pale,x,-4.434,70.19,2.412,.415,.318)
            for xx in [x-1.072,x+1.072]:box('stone',stone,xx,-4.424,70.42,.23,.414,1.2)
            box('stone',trim,x,-4.423,71.51,2.51,.465,.235)
            arc('stone',stone,x,-4.428,70.997,.499,.099,.32,0,tau)
            for i in range(3):
                a=i*tau/3
                arc('stone',pale,x+.227*sin(a),-4.412,71+.227*cos(a),.203,.086,.275,0,tau,12)
            for u in [-1,1]:arc('stone',stone,x+u*.7,-4.45,71,.27,.126,.27,-pi/2,pi/2) if u<0 else arc('stone',stone,x+u*.7,-4.45,71,.27,.126,.27,pi/2,pi*1.5)
        x=y=-4.07
        box('stone',pale,x,y,70.15,1.214,1.214,1.77)
        for h,w,l,w2 in [(71.8,1.247,.21,1.22),(72,1.04,3.79,.49),(75.73,.608,.185,.54),(75.9,.47,.395,.32)]:
            box('stone',stone,x,y,h,w,w,l,w2,w2)
        for i in range(6):
            w=1.07-.089*i
            box('stone',pale,x,y,72.01+i*.623,w,w,.076)
        lathe('metal',bronze,x,y,76.2,[(0,.166),(.129,.198),(.26,.127),(.412,.217),(.53,.185),(1.03,.015)])
        box('stone',seam,0,-3.75,72.04,1.07,.142,1.24)
        box('metal',black,0,-3.847,72.04,.866,.115,1.094)
        for u in (-1,1):
            line('stone',trim,(u*3.59,-3.74,75.02),(u*.38,-.47,88.47),.094)
            line('stone',pale,(u*3.18,-3.741,75.07),(u*.21,-.49,88.45),.048)
    tower()
    for h,w,l,w2,c in [(58.52,9.56,.16,9.79,pale),(58.68,9.7,.74,9.7,stone),(59.4,9.86,.13,9.94,pale),(59.53,10.18,.465,10.18,trim),(60,9.84,.184,9.83,pale),(67.72,9.36,.2,9.38,pale),(67.92,9.56,.23,9.6,trim),(68.15,9.45,1.03,9.45,stone),(69,9.66,.13,9.67,pale),(69.36,9.8,.26,10.37,stone),(69.61,10.56,.28,10.56,trim),(69.88,10.3,.206,10.22,pale),(70.04,9.57,.288,9.57,stone),(70.28,7.46,4.11,7.46,stone),(74.07,7.63,.48,7.94,pale),(74.54,8.02,.268,8.02,trim),(74.8,7.76,.238,7.76,stone),(75,7.45,13.53,.87,0xf6f5ed),(88.47,1,.41,1.2,pale),(88.87,1.24,.19,1.24,pale),(89.06,1.12,.49,.93,stone)]:
        box('stone',c,0,0,h,w,w,l,w2,w2)
    for x in (-2,2):
        for y in (-2,2):box('metal',black,x,y,60.13,.195,.195,7.72)
    for z in [61.1,64.23,66.84,67.78]:
        for y in [-2,0,2]:box('metal',0x3c3531,0,y,z,6.5,.19,.228)
        for x in [-2,2]:box('metal',black,x,0,z,.211,6.8,.207)
    for y in [-2,0,2]:
        for x in [-2,0,2]:
            for z,r in [(64.25,.94 if (x==0 or y==0) else .696),(66.83,.55)]:
                lathe('metal',0x705632,x,y,z,[(h*r,u*r) for h,u in [(-1.93,.84),(-1.925,1.04),(-1.81,.995),(-1.68,.846),(-1.36,.718),(-.61,.553),(-.42,.56),(-.23,.49),(-.12,.23),(0,.167)]],28)
                ball('metal',black,x,y,z-1.989*r,.132*r)
    lathe('metal',0x384b45,0,0,89.53,[(0,.443),(.25,.51),(.34,.46),(1.91,.6),(2.05,.693),(2.15,.554),(2.31,.193),(2.69,.067),(4.07,.022)],8)
    for j in range(8):
        u=cos(j*pi/4);v=sin(j*pi/4)
        line('metal',0x242524,(u*.48,v*.48,89.8),(u*.613,v*.613,91.51),.052)
        if j%2==0:line('metal',black,(u*.577,v*.577,91.47),(u*.843,v*.843,92.12),.063,7,.018)
campanile()
axis()
def stroke(paths,T,c,r=.015,k='metal'):
    for path in paths:
        for a,b in zip(path,path[1:]):line(k,c,T(*a),T(*b),r,6)
def gate():
    axis(-148.65,-195.34,82.65,.167)
    c=0x729e8f;edge=0xa3c1ae;dark=0x315a53;g=0xbebbb6
    for sign in (-1,1):
        for x in [4.85*sign,9.44*sign]:
            for z,w,h,w2 in [(-1.28,1.14,1.68,1.14),(.4,.995,4.48,.995),(4.88,1.02,.145,1.155),(5.025,1.16,.078,1.16),(5.103,1.232,.15,1.265),(5.253,1.32,.078,1.32),(5.33,.96,.205,.96)]:
                box('stone',g,x,0,z,w,w,h,w2,w2)
            for z in [1.07,2.16,3.25,4.4]:box('stone',0x9e988f,x,-.496,z,.983,.01,.012)
            box('stone',trim,x,-.517,3.58,.602,.064,1.18)
            box('stone',0xc8c3bd,x,-.549,3.614,.56,.014,1.1)
            for j in [-1,1]:
                line('stone',trim,(x,-.553,4),(x+.21*j,-.558,4.43),.058,8,.026)
            ball('stone',pale,x,-.557,4.19,.109,10,1.7)
            lathe('metal',c,x,0,5.535,[(0,.356),(.092,.347),(.147,.192),(.28,.125),(.395,.215),(.445,.213)])
            ball('glass',0x738285,x,0,6.37,.433,24,1.06)
            lathe('metal',c,x,0,6.37,[(-.057,.444),(-.036,.462),(.046,.461),(.066,.443)],28)
            lathe('metal',c,x,0,6.814,[(0,.197),(.056,.136),(.114,.054),(.19,.073),(.274,.016)])
            for j in range(6):
                a=j*pi/3
                stroke([[(.452*cos(u),6.371+.481*sin(u)) for u in np.linspace(-1.44,1.44,16)]],lambda r,z:(x+r*cos(a),r*sin(a),z),bronze,.022)
            for j in range(19):ball('metal',edge,x+.452*cos(j*.33),.452*sin(j*.33),6.373,.021,6)
        for x in [3.914*sign,5.802*sign,8.463*sign]:
            box('stone',g,x,0,-.12,.816,.787,.5,.687,.703)
            for u in (-.281,.281):
                box('metal',c,x+u,0,.38,.067,.301,4.18)
                box('metal',edge,x+u,-.159,.38,.033,.044,4.18)
            for z in [.402,3.406,3.99,4.526]:box('metal',c,x,0,z,.605,.297,.067)
            for j in range(8):
                z=.611+.35*j
                for u in (-1,1):
                    arc('metal',c,x+.123*u,-.027,z+.043,.097,.036,.108,-pi*.453,pi*1.38,11)
                    line('metal',ox,(x,0,z-.27),(x+.194*u,0,z-.026),.025)
            for z in [3.734,4.286]:
                arc('metal',ox,x,0,z,.205,.04,.127,0,tau)
                for j in range(4):
                    a=j*pi/2
                    ball('metal',c,x+.111*cos(a),-.05,z+.111*sin(a),.082,6)
        for z in [3.994,4.536,4.923,5.017]:box('metal',c,sign*7.127,0,z,2.234,.258,.073)
        for i in range(7):
            x=sign*(6.242+.297*i)
            arc('metal',c,x,0,4.764,.124,.046,.205,0,tau,14)
            for u in [-1,1]:arc('metal',c,x,0,4.308+.111*u,.09,.055,.141,0,tau,11)
        for x in [6.095,8.167]:box('metal',c,sign*x,0,4.48,.069,.244,.598)
    def arch(x):return 5.394-.082*x*x
    def ribbon(width,lo,hi,c,y=0,d=.26):
        pts=[]
        for x in np.linspace(-width,width,55):
            pts.extend([(x,y+dy,arch(x)+.5*(hi+lo)+dz) for dy,dz in rect*(d,hi-lo)])
        emit('metal',pts,rings(4,55),c)
    for w,a,b in [(3.86,0,.076),(3.86,.521,.614),(2.41,1.004,1.097),(2.46,1.09,1.144)]:
        ribbon(w,a,b,c);ribbon(w,a+.009,a+.038,edge,-.147,.036)
    ribbon(2.31,.076,.524,c,0,.134)
    for u in [-1,1]:
        box("metal",c,3.884*u,0,4.473,.098,.286,.332)
        box("metal",c,3.696*u,0,4.482,.078,.284,.414)
        box("metal",ox,4.072*u,0,4.746,.506,.283,.082)
        for j in range(4):
            x=u*(1.514+j*.147)
            for v in [-1,1]:line("metal",edge,(x,-.1,arch(x)+.311),(x+.116*u,-.106,arch(x)+.288+.086*v),.023)
        for x in [2.32,2.83]:box('metal',c,u*x,0,arch(x),.057,.284,.6)
        box('metal',c,2.326*u,0,arch(2.326)+.567,.078,.269,.485)
        for i in range(6):
            x=u*(.719+i*.283)
            arc('metal',ox,x,0,arch(x)+.81,.131,.044,.184,0,tau)
        for i in range(4):
            x=u*(2.499+i*.319)
            arc('metal',c,x,0,arch(x)+.297,.138,.053,.171,0,tau)
        for j in range(8):
            a=j*.272-.9;x=u*(cos(a)*.503);z=6.773+sin(a)*.731
            relief('metal',ox,[(x-.083,z-.116),(x+.087,z+.084),(x+.05*u,z+.179),(x-.136*u,z-.036)],-.16,.119)
    # Sunburst and open laurel crest
    for j in range(17):
        a=j*tau/17
        line('metal',edge,(0,-.132,6.72),(.374*cos(a),-.132,6.72+.568*sin(a)),.029,5,.012)
    for r in [.41,.45]:
        stroke([[(r*cos(a),6.72+1.516*r*sin(a)) for a in np.linspace(0,tau,33)]],lambda x,z:(x,-.157,z),c,.04)
    for j in range(5):
        a=j*tau/5
        relief('metal',edge,[(-.138*cos(a),6.83+.138*sin(a)),(.14*cos(a),6.83-.14*sin(a)),(.35*sin(a),6.83+.35*cos(a))],-.218,.102)
    font={'T':['0868','3830'],'H':['0800','6860','0464'],'E':['68080060','0454'],'R':['00085866644504','3460'],'G':['68580800606434']}
    font.update(A=['003860','1454'],S=['685818070514546360501000'])
    for i,ch in enumerate('SATHER GATE'):
        if ch==' ':continue
        x=(i-5)*.294
        for st in font[ch]:
            path=np.fromiter(st,int).reshape(-1,2)
            stroke([path],lambda u,v:(x+(u-3)*.028,-.103,arch(x+(u-3)*.028)+.18+v*.03),dark,.015)
    # Paved deck over Strawberry Creek
    for y0,y1,h0,h1,c0 in [(-4.2,1,.056,.088,0xa45b49),(1,17.5,.088,1.16,0xc5b49f),(17.5,30,1.16,1.64,0xbeb1a0)]:
        box('pave' if y0<0 else 'road',c0,0,(y0+y1)/2,h0-.483,16.14,y1-y0,.483)
        def slab(x0,x1,a,b,c,k='road',offset=0):
            def point(x,y):return (x,y,h0+(h1-h0)*(y-y0)/(y1-y0)+offset)
            quad(k,c,point(x0,a),point(x1,a),point(x1,b),point(x0,b))
        slab(-8.26,8.26,y0,y1,c0,'pave' if y0<0 else 'road',.003)
        if y0>=0:
            for x in [-7.52,-3.436,0,3.436,7.52]:slab(x-.149,x+.149,y0,y1,0x9e5745,'pave',.017)
            for v in np.arange(1,30,3.361):
                if y0<=v<y1:slab(-8.2,8.2,v,v+.263,0xa15a46,'pave',.021)
        for sign in [-1,1]:
            x=sign*8.14
            if y0<0:continue
            line('stone',stone,(x,y0,h0+1.13),(x,y1,h1+1.13),.194,8)
            for v in np.arange(y0,y1,.296):
                z=h0+(h1-h0)*(v-y0)/(y1-y0)
                lathe('stone',g,x,v,z,[(0,.129),(.41,.093),(.558,.11),(.93,.064),(1.07,.138)],7)
            for v in np.linspace(y0,y1,4):
                z=h0+(h1-h0)*(v-y0)/(y1-y0)
                box('stone',g,x,v,z-.29,.647,.772,1.47)
                box('stone',pale,x,v,z+1.16,.721,.844,.186)
gate()
axis()
ortho=np.array(Image.open('data/ortho.jpg'))[::-1]
def aerial(v):
    return ortho[np.clip(np.rint((v[:,1]+532)*1959/1174).astype(int),0,1959),np.clip(np.rint((v[:,0]+721)*2346/1406).astype(int),0,2346)]
def city():
    q=np.load('data/city.npz')
    V=q['V'];F=q['T'];C=q['cls'];B=q['bld'];rgb=q['rgb']
    roof=aerial(V).astype(float)
    r,g,b=roof.T
    red=np.minimum((r-g-7)/28,(r-b-9)/36).clip(0,1)
    for layer,k in enumerate(['wall','tile']):
        a=(C==layer)&(B!=12)
        idx,t=np.unique(F[a],return_inverse=True)
        v=V[idx];t=t.reshape(-1,3);ids=np.zeros(len(v),'i')
        ids[t]=B[a,None]
        c=rgb[idx].astype(float)
        if layer:
            u=red[idx,None]**.426
            clay=np.array([158,72,45])
            c=(1-u)*np.minimum(c*.662+roof[idx]*.162,[197,194,183])+u*(clay+(roof[idx,:1]-208)*.31)
            c[ids==14]=[89,89,86]
            c[np.isin(ids,[605,567])]=roof[idx[np.isin(ids,[605,567])]]*.83
        else:
            c[ids==14]=[148,79,60];c[ids==52]=[186,162,136];c[ids==615]=[218,211,197];c[ids==591]=[214,202,181]
        for i,bottom,top in [(615,105.72,117.6),(591,105.65,109.6),(13,105.52,116.4),(14,107.27,114.1),(7,120.5,126.6)]:
            jj=(ids==i)&(v[:,2]>buildings[i]['ground']+.01 if not layer else True)
            v[jj,2]=np.clip(v[jj,2],bottom,top)
        for i,eaves in [(591,105.97),(615,106.56),(13,106.56),(14,107.275),(7,122.54)]:
            jj=(ids==i)
            poly=np.array(buildings[i]['footprint'])
            u=v[jj,:2]
            d=np.full(len(u),np.inf)
            for a,e in zip(poly,np.roll(poly,-1,0)):
                l=e-a
                d=np.minimum(d,np.linalg.norm((u-a)-((u-a)@l/(l@l)).clip(0,1)[:,None]*l,axis=1))
            if i==615:eaves=eaves+1.21*(u[:,1]>.29*u[:,0]+84)
            v[jj,2]=np.minimum(v[jj,2],eaves+d*(2.3 if i==14 else .61))
        for i in [29,35,51,53,55,62,67,68,69,73,74,93,143,148,216,218,329,330,331,594]:
            jj=(ids==i)
            cap=buildings[i]['ground']+buildings[i]['roof_median_height']+3.72
            v[jj,2]=np.minimum(v[jj,2],cap)
        if final:
            M=np.random.default_rng(129)
            base=np.array([o['roof_rgb'] for o in buildings],float)
            clay=((base[:,0]-base[:,1]>24)&(base[:,0]-base[:,2]>33))
            clay[[13,15,16,25,27,28,29,591,598,615,7]]=True
            clay[[14,52,614,6,51,605,567]]=False
            if layer:
                palette=np.where(clay[:,None],np.array([143,77,54])*M.uniform(.86,1.05,(len(base),1)),
                                 np.minimum(base*[.607,.635,.651],157)*M.uniform(.782,1.072,(len(base),1)))
                palette[14]=[76,77,80];palette[614]=[120,116,105];palette[52]=[100,95,89];palette[51]=[131,122,110]
                c=palette[ids]
            else:
                shade=M.uniform(.72,.973,(len(base),1))
                shade[[615,591,13,7,15,25,14,6,598]]=.97
                c*=shade[ids]
        emit(k,v,t,c,False)
city()

def window(x,z,w,h,deep,archtop=False,border=0xb5a78e):
    d=-.04
    c=tint([57,72,76],rng.uniform(.66,1.32))
    k='fine_glass'
    if archtop:
        arc('stone',border,x,-.19,z+h,w/2+.071,.157,.36,0,pi,15)
        relief(k,c,[(x+w*.5*cos(t),z+h+w*.5*sin(t)) for t in np.linspace(0,pi,17)],-.095,.072)
    if final:
        reveal=deep or np.linalg.norm(origin[:2]-[-81,-69])<195
        ck='fine_pane'
        box(ck,c,x,d,z,w,.174,h)
        if reveal:
            for u in [-1,1]:
                box('fine_metal',0x373332,x+u*(w*.5-.041),-.148,z,.072,.095,h)
                box('fine_metal',0x433c38,x,-.148,z+h*.5+u*(h*.5-.041),w,.095,.082)
                if not deep:
                    box('fine_stone',border,x+u*(w*.5+.076),-.064,z-.12,.175,.405,h+.254)
            if not deep:
                box('fine_stone',tint(border,1.16),x,-.09,z-.135,w+.47,.569,.144)
                box('fine_stone',border,x,-.067,z+h,w+.38,.437,.125)
        if deep:
            for u in [-1,1]:
                box('fine_stone',tint(border,.74),x+u*(w*.5-.019),-.232,z,.047,.231,h)
            box('fine_stone',tint(border,.73),x,-.206,z+h-.03,w,.228,.054)
            box('fine_stone',tint(border,1.06),x,-.253,z-.187,w+.391,.349,.052)
    else:box(k,c,x,d,z,w,.174,h)
    if deep:
        for u in [-1,1]:
            box('fine_stone',border,x+u*(w+.19)*.5,-.135,z-.08,.208,.4,h+.142)
            box('fine_metal',0x514539,x+u*w*.49,-.148,z,.079,.064,h)
        box('fine_stone',border,x,-.179,z-.147,w+.58,.488,.169)
        if not archtop:box('fine_stone',border,x,-.161,z+h,w+.498,.461,.17)
        for j in range(1,max(2,round(w/.66))):
            box('fine_metal',0x615649,x-w*.5+j*w/max(2,round(w/.66)),-.16,z,.049,.056,h)
        for j in range(1,max(2,round(h/1.08))):
            box('fine_metal',0x776650,x,-.161,z+h*j/max(2,round(h/1.08)),w,.068,.064)
def column(x,d,z,h,r):
    k='stone'
    lathe(k,pale,x,d,z,[(0,1.29*r),(.13,1.29*r),(.23,1.13*r),(.31,1.24*r),(.47,r),(h-.947,.846*r),(h-.87,r),(h-.73,.95*r),(h-.286,r*1.37),(h-.22,1.29*r)],16)
    box(k,trim,x,d,z+h-.236,2.855*r,2.855*r,.243)
    for u in [-.68,.68]:
        ball(k,stone,x+u*r,d-r*.78,z+h-.53,r*.317,8)
def campus():
    for b in buildings:
        i=b['id'];p=np.array(b['footprint'])
        cx,cy=np.mean(p,axis=0);near=hypot(cx+70,cy+45)
        if i in (12,14,614,605,567) or b['roof_median_height']<5.7:continue
        if np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))<0:p=p[::-1]
        def unit(v):return v/np.linalg.norm(v,axis=1)[:,None].clip(.001)
        p=p[np.linalg.norm(unit(p-np.roll(p,1,0))-unit(np.roll(p,-1,0)-p),axis=1)>.062]
        bottom=b['ground']
        for a,e in zip(p,np.roll(p,-1,0)):
            x,y=(a+e)*.5;dx,dy=e-a;w=hypot(dx,dy)
            if w<2.24:continue
            axis(x,y,0,atan2(dy,dx))
            deep=i in [615,13,591,15,25,6,7,598]
            doe=i==615;wh=i==591
            h={615:106.45 if dx>0 or abs(dx)<abs(dy) else 107.57,13:106.48,591:105.75,15:95.52,25:95.64,6:117.3,7:121.85,598:97.46,52:105.49}.get(i,bottom+b['roof_median_height']-1.57)
            granite=0xd2c9b6 if not doe else 0xddd6c9
            if deep:
                if w<5.8:continue
                box('wall',granite,0,.16,bottom-2.67,w,.352,h-bottom+2.629)
                for z,ht,d,c in [(bottom+2.62,.28,.44,stone),(bottom+2.9,.11,.545,pale),(h-1.617,.16,.535,stone),(h-.83,.23,.64,stone),(h-.53,.309,.92,pale),(h-.23,.216,1.225,trim),(h-.022,.189,1.26,0x527669 if doe or i==13 else 0x9c8e72)]:
                    box('stone',c,0,-d*.218,z,w+d*.728,d,ht)
                for j in range(int(w/.594)):
                    box('fine_stone',stone,-w*.5+.212+j*.594,-.33,h-.69,.24,.495,.19)
                for j in range(7):box('fine_stone',0xb3a897,0,-.029,bottom-1.97+.662*j,w,.053,.029)
                for sign in [-1,1]:
                    box('wall',stone,sign*(w*.5-.653),-.153,bottom+2.98,1.34,.43,h-bottom-4.61)
                if i in (591,615,13,7,15,25) and w>9:
                    slope=3.84 if wh else 5.45
                    high=2.09 if wh else 2.763
                    quad('tile',0x9f4c30,(-w*.5,-.49,h+.174),(w*.5,-.49,h+.174),(w*.5-slope*.65,slope,h+high),(-w*.5+slope*.65,slope,h+high))
                    line('tile',0xa05538,(-w*.5+.65*slope,slope,h+high),(w*.5-.65*slope,slope,h+high),.146)
            if deep and (doe or wh or i==13) and w>=9:
                n=max(1,round((w-3.2)/(5.34 if doe else 4.08 if wh else 3.88)))
                step=(w-3.38)/n
                row=h-12.19 if doe else h-12.826
                if wh:row=h-11.92
                for j in range(n):
                    U=step*(j-(n-1)/2)
                    if doe:
                        window(U,row,step*.619,8.34,True,False,0xc4b8a2)
                        if dy<0 and abs(dx)<abs(dy) and w<30:continue
                        if j==0:column(U-step*.5,-.51,row-1.19,11.26,.564)
                        column(U+step*.5,-.51,row-1.19,11.26,.564)
                        box('stone',granite,U,-.172,row-1.59,step,.625,1.395)
                    else:
                        window(U,row-.135,step*.622,7.29 if wh else 6.51,True,False,0xd0c3ab)
                        box('wall',stone,U+step*.5,-.256,row-1.87,.652,.638,h-row+.232)
                        box('stone',pale,U+step*.5,-.305,h-2.13,.921,.773,.425)
                        window(U,h-3.754,step*.433,1.501,False)
                    window(U,bottom-.277,step*.564,max(1.996,row-bottom-2.1),True,False,0xbfb19a)
                if w>30 and ((wh and dx>20) or (doe and dx<-20)):
                    for u in [-4.2,-2.8,2.8,4.2]:column(u,-1.392,bottom-.073,h-bottom-1.46,.516)
                    for j in range(11):box('stone',granite,0,-(11-j)*.316,bottom-.54+j*.153,10.31,.633,.187)
            else:
                levels=int(b['tags'].get('building:levels','0').split(';')[0]) if str(b['tags'].get('building:levels','0')).isdigit() else 0
                n=max(1,round(w/(3.06 if near<330 else 3.93)))
                count=round((h-bottom)/3.994) if levels<1 or levels>11 else levels
                count=max(1,min(count,max(1,int((h-bottom)/2.96))))
                story=(h-bottom-.6)/count
                k0=0xbbac99 if deep else 0xaaa090
                for j in range(n):
                    u=(j-(n-1)/2)*w/n
                    for l in range(count):
                        if near>356:
                            z=bottom+l*story+.234*story
                            quad('fine_glass',tint([69,82,86],rng.uniform(.67,1.357)),(u-w/n*.27,-.089,z),(u+w/n*.27,-.089,z),(u+w/n*.27,-.089,z+story*.54),(u-w/n*.27,-.089,z+story*.54))
                        else:window(u,bottom+(l+.174)*story,w/n*.496,story*.597,deep,False,k0)
                if near<230 and not deep:
                    box('wall',0xc6bda9,0,0,h-.187,w+.38,.782,.362)
campus()
def south():
    p=np.array(buildings[14]['footprint'])
    for a,e in [(p[0],p[1]),(p[1],p[2]),(p[3],p[5]),(p[6],p[7]),(p[7],p[8]),(p[8],p[0])]:
        x,y=(a+e)*.5;dx,dy=e-a;w=hypot(dx,dy)
        axis(x,y,0,atan2(dy,dx))
        box('brick',0x984f3b,0,.016,94.57,w,.149,12.74)
        box('wall',0x918578,0,.034,90,w,.239,5.051)
        for z,d,h in [(94.91,.962,.275),(100.582,.78,.213),(106.32,1.023,.297),(106.661,1.291,.532)]:
            box('stone',0xc5aa89,0,-d*.264,z,w+.748*d,d,h)
        for j in range(round(w/.56)):
            box('stone',0xa48d72,-w*.5+.196+j*.56,-.458,105.948,.225,.607,.496)
        n=round(w/3.03)
        for j in range(n):
            X=w*(j+.5)/n-w*.5
            for z,h in [(92.46,1.638),(95.727,3.38),(101.15,3.841)]:
                window(X,z,1.348,h,True,h>3,0xb2997a)
                if h>3:box('stone',0xd7c3a1,X,-.38,z+h+.618,.279,.213,.297)
        for u in [-1,1]:
            for t in [0,.398]:box('brick',0x854838,(w/2-.19-t)*u,-.163,95.157,.391,.383,11.139)
        box('wall',0x575457,0,1.177,107.17,w,3.34,3.823,w-2.38,1.929,dy=1.15)
        for j in range(round(w/5.3)):
            u=w*(j+.5)/round(w/5.3)-w*.5
            box('wall',0xb8a186,u,.261,107.155,1.68,1.23,2.448,dy=.26)
            box('fine_glass',0x32353b,u,-.362,107.396,1.14,.134,2.003)
            arc('stone',0xc3ad90,u,-.275,109.393,.698,.27,1.134)
        if w>15:
            for j in [-1,1]:
                u=j*(w*.5-2.792)
                box('brick',0x964936,u,1.64,107.22,1.424,1.24,5.964)
                for z in [111.62,112.49,113.1]:box('brick',0xa87156,u,1.64,z,1.696,1.44,.179)
        if w>37:
            box('stone',0xc1ab90,0,-1.6,94.898,6.333,3.22,.58)
            for u in [-2.41,2.41]:column(u,-2.717,95.437,5.21,.342)
            box('stone',0xcdb89c,0,-1.801,100.652,6.031,3.66,.453)
            for j in range(19):box('stone',0xac9881,0,-3.32-(19-j)*.282,91.952,4.844,.304,(j+1)*.184)
south()
def rooftops():
    # Long roof lights, the central lantern and copper ridges of Doe Library
    axis(0,0,0,.287)
    for x in [-158,-137,-116]:
        box('glass',0x759284,x,91.416,111.827,13.45,4.716,.884,13.32,1.928)
        for X in np.linspace(x-6.69,x+6.69,21):
            for u in [-1,1]:line('metal',0x587161,(X,91.416+u*2.37,111.894),(X,91.416+u*.976,112.827),.059)
        for u in [-1,1]:box('metal',0x6c7566,x,91.416+u*.923,112.71,13.436,.132,.127)
    for i in range(4):
        a=i*pi/2
        axis(-146.46,11.297,0,.287+a)
        quad('tile',0x9e4e32,(-17.19,-17.19,111.556),(17.19,-17.19,111.556),(8.02,-8.02,114.562),(-8.02,-8.02,114.562))
        quad('metal',0x88a599,(-8.53,-8.53,114.548),(8.53,-8.53,114.548),(.131,-.131,117.328),(-.131,-.131,117.328))
        line('tile',0x97402b,(-17.31,-17.3,111.56),(-8.09,-8.09,114.685),.144)
        for j in range(15):
            line('metal',0x55796c,(-8.445+j*1.206,-8.51,114.655),(0,0,117.391),.056)
        box('metal',0x657969,0,-8.29,114.518,17.2,.388,.22)
    axis(0,0,0,.287)
    for x,y,z,w,d in [(-220,51,100.62,6.65,41),(-220.44,-20,98.31,7,9),(-86,50,115.257,9.51,19.21)]:
        box('glass',0x8b9992,x,y,z,w,d,.964,w*.83,d*.921)
        for t in np.arange(y-d*.451,y+d*.451,.855):box('metal',0x566963,x,t,z+.94,w*.88,.066,.107)
    for x,y,z,n in [(-138,-29.81,109.21,8),(-131,-54.21,109.19,6),(-160,46.54,108.345,4),(-112,46.28,108.533,5),(-140,74.7,108.269,6),(-77,40,115.41,3)]:
        for j in range(n):
            X,Y=x+(j-n*.5)*2.09,y
            h=rng.uniform(.38,1.034)
            box('wall',0xaea89d,X,Y,z-.397,1.519,1.322,h+.456)
            box('metal',0x817d72,X,Y,z+h,1.397,1.214,.126)
            lathe('metal',0x4e5152,X,Y,z+h+.112,[(0,.454),(.064,.454)],12)
    axis()
rooftops()
axis()
def surface(x,y,z,mat,col):
    p=np.stack((x,y,z),-1).reshape(-1,3)
    a=np.arange(x.size,dtype='i').reshape(x.shape)[:-1,:-1].ravel()
    w=x.shape[1]
    t=np.concatenate((a[:,None]+[0,1,w],a[:,None]+[1,w+1,w]))
    emit(mat,p,t,col,False)
def terrain():
    def samples(a,b,c,d):
        return np.unique(np.r_[np.arange(a,d,4),d,np.arange(b,c)])
    x,y=np.meshgrid(samples(-721,-238,78,685),samples(-532,-226,65,642))
    z=ground[y+532,x+721].copy()
    m=(abs(.986*(x+148.65)+.166*(y+195.34))<8.39)&(y<-162)&(y>-201)
    s=-.166*(x+148.65)+.986*(y+195.34)
    z[m]=np.minimum(z[m],82.63+s[m]*.052)
    pix=aerial(np.c_[x.ravel(),y.ravel()])
    r,g,b=pix.astype(float).T
    c=np.where(((g>b+8)&(g>r*.875))[:,None],[91,115,55],[149,143,129])
    lawns=Image.new('1',(1407,1175))
    draw=ImageDraw.Draw(lawns)
    for way in ways:
        if way['tags'].get('landuse')=='grass' and len(way['xy'])>=3:
            draw.polygon([(u+721,v+532) for u,v in way['xy']],fill=1)
    c[np.asarray(lawns)[y+532,x+721].ravel()]=[103,131,57]
    if final:
        lawn=((x<-139)&(x>-220)&(y>-162)&(y<-45))
        c[lawn.ravel()]=[96,117,55]
    surface(x,y,z,'field',c)
    q=np.load('data/far_ground.npz')
    u=np.unique(np.r_[np.arange(0,1201,3),np.arange(522,679)])
    x,y=np.meshgrid(u,u);z=q['z'][y,x].copy()
    x=x*40-24000;y=y*40-24000
    h=np.minimum.reduce((x+721,685-x,532+y,642-y))
    z-=np.clip((h+82)/70,0,1)*26
    z=np.maximum(z,-.16)
    i=np.array(Image.open('data/far_ortho.jpg'))[::-1]
    rgb=i[np.rint((y+24000)*1999/48000).astype(int),np.rint((x+24000)*1999/48000).astype(int)]
    c=np.where((z<1)[:,:,None],[62,120,150],np.where((rgb[:,:,1]>rgb[:,:,0])[:,:,None],[87,106,67],[144,139,128]))
    surface(x,y,z,'far',c.reshape(-1,3))
terrain()
def lamp(x,y,z):
    axis()
    lathe('metal',0x374e46,x,y,z,[(0,.189),(.294,.176),(.311,.123),(.886,.118),(1,.094),(4.008,.059),(4.09,.128),(4.22,.116)],10)
    lathe('glass',0xe8dcba,x,y,z,[(4.196,.133),(4.87,.276)],8)
    lathe('metal',0x354f47,x,y,z,[(4.849,.326),(4.921,.322),(5.078,.115),(5.198,.039)],8)
    for i in range(4):
        a=i*pi/2
        line('metal',black,(x+.13*cos(a),y+.13*sin(a),z+4.157),(x+.266*cos(a),y+.266*sin(a),z+4.88),.024)
def drape(p,w,k,c,boost=.067):
    A=p[:-1];delta=np.diff(p,axis=0);L=np.linalg.norm(delta,axis=1)
    s=np.r_[0,np.cumsum(L)]
    t=np.unique(np.r_[s,np.arange(0,s[-1],1.46)])
    if len(t)<2:return
    x,y=[np.interp(t,s,j) for j in p.T]
    b=np.arctan2(np.gradient(y),np.gradient(x))
    v=np.linspace(-.5*w,.5*w,1+ceil(w/1.21))
    X=x[:,None]-np.sin(b[:,None])*v
    Y=y[:,None]+np.cos(b[:,None])*v
    z=elev(X,Y)+boost
    surface(X,Y,z,k,c)
def roads():
    for m,a in enumerate(ways):
        p=np.array(a['xy']);tag=a['tags'];name=tag.get('name');typ=tag.get('highway');fence=tag.get('barrier')
        if abs(p[:,0].mean())>742 or abs(p[:,1].mean())>654:continue
        if typ=='street_lamp':lamp(*p[0],float(elev(*p[0])))
        if len(p)<2:continue
        if fence in ['wall','retaining_wall','hedge','fence','kerb']:
            for A,B in zip(p,p[1:]):
                dx,dy=B-A;w=hypot(dx,dy)
                if w<.04:continue
                x,y=(A+B)/2;z=float(elev(x,y))
                h=.21 if fence=='kerb' else 1.06
                axis(x,y,z,atan2(dy,dx))
                box('wall',0x526232 if fence=='hedge' else 0xb9b09f,0,0,-.55,w,.34,h+.5)
                if fence=='wall':
                    box('stone',pale,0,0,h-.12,w,.464,.128)
                    if hypot(x,y)<28:rail(-w*.5,w*.5,0,h,.764,pale)
            axis()
        if tag.get('tunnel') or tag.get('area')=='yes' or tag.get('indoor')=='yes' or tag.get('covered')=='yes':continue
        if tag.get('waterway')=='stream':
            drape(p,3.27,'water',0x4e7869,.113);continue
        if not typ or typ in ['construction','corridor','platform'] or (tag.get('bridge') and name=='Sather Road'):continue
        major=typ in ['residential','unclassified','secondary','tertiary','secondary_link','tertiary_link']
        w={'footway':1.78,'steps':2.62,'service':4.95,'pedestrian':5.316,'tertiary':9.04,'secondary':11.231,'residential':7.49,'unclassified':7.328}.get(typ,2.02)
        if name in ['Sather Road','Campanile Way','Sproul Plaza']:w=8.74 if name!='Sproul Plaza' else 11.51
        c=0x64625e if major else 0x797570 if typ=='service' or name in ['Sather Road','Campanile Way'] else 0xbab3a5
        high=.095 if major else .064+(m%7)*.0021
        drape(p,w,'road',c,high)
        if typ=='steps':
            for A,B in zip(p,p[1:]):
                w1=hypot(*(B-A))
                if w1<.22:continue
                count=round(w1/.41)
                for j in range(count):
                    x,y=A+(B-A)*(j+.5)/count
                    axis(x,y,float(elev(x,y)),atan2(*(B-A)[::-1]))
                    box('stone',0xb0a494,0,0,-.225,w1/count,2.68,.377)
                axis()
        if major or name in ['Sather Road','Campanile Way']:
            n=p[1:]-p[:-1];t=np.arctan2(n[:,1],n[:,0]);t=np.r_[t,t[-1]]
            for u in [-1,1]:drape(p+np.c_[-np.sin(t),np.cos(t)]*(w/2*u),.219,'road',0xd1c8b9,high+.052)
            if major and 'oneway' not in tag:drape(p,.129,'road',0xd2ac64,.136)
roads()
def terrace():
    tower()
    for j in range(18):
        box('pave',0x9d5441,-26.85+.337*j,0,-4.739,.352,7.49,.576+j*.231)
    for u in [-1,1]:
        box('stone',stone,-20.72,u*4.216,-3.991,1.186,1.008,4.876)
        box('stone',trim,-20.72,u*4.216,.863,1.248,1.061,.202)
        line('metal',black,(-26.85,3.55*u,-3.12),(-21,3.55*u,.81),.039)
        for j in range(6):
            line('metal',black,(-26.85+1.103*j,3.55*u,-4.016+.744*j),(-26.85+1.103*j,3.55*u,-3.11+.744*j),.033)
    axis()
    for u in (-1,1):
        for j in range(4):
            x=-166.17+23.521*j;y=-43.214+6.817*j+5.587*u
            lamp(x,y,float(elev(x,y)))
terrace()
def leaf_atlas():
    u=np.random.default_rng(413).uniform
    sheet=Image.new('RGBA',(2048,2048))
    for sp in range(4):
        for variation in range(4):
            im=Image.new('RGBA',(512,512));draw=ImageDraw.Draw(im)
            def stem(x,y,ang,L,depth):
                X=x+cos(ang)*L;Y=y+sin(ang)*L
                draw.line((x,y,X,Y),fill=(137,112,78,255),width=(1,2,4)[depth])
                count=(6 if sp!=1 else 9,6,6)[depth]
                for i in range(count):
                    t=(i+u(.3,1))/count
                    angle=ang+(-1)**i*u(.31,1.28)
                    a=x+t*(X-x);b=y+t*(Y-y)
                    if depth:
                        stem(a,b,angle,L*u(.34,.57),depth-1)
                        continue
                    if sp==2:angle=.52*angle+.48*(-4.71 if angle<-1.57 else 1.57)
                    l=u(14,31)*[1,.89,1.29,1.12][sp]
                    w=l*u(.143,.347)*[1,.46,.55,1.27][sp]
                    f=u(.36,1.32);bend=u(-.24,.24)
                    for sign in [1,-1]:
                        pts=[(a+l*k*cos(angle)-w*(sign*j+bend*k)*sin(angle),b+l*k*sin(angle)+w*(sign*j+bend*k)*cos(angle)) for k,j in [(0,0),(.35,.88),(.63,1),(.84,.59),(1,0)]]
                        col=tuple(tint([235,238,207],f*(1+sign*.119)))+(255,)
                        draw.polygon(pts,fill=col)
            for ang in [-2.22,-1.58,-.85]:
                stem(256,397,ang+u(-.16,.16),u(163,213),2)
            # Fade stray tips before the atlas boundary.
            y,x=np.ogrid[-1:1:512j,-1:1:512j]
            edge=np.clip((1-x*x-y*y)*9,0,1)
            im.putalpha(Image.fromarray((np.array(im.getchannel('A'))*edge).astype('u1')))
            sheet.paste(im,(variation*512,sp*512))
    sheet.save('build/leaves.png')
leaf_ids=[]
leaf_rng=np.random.default_rng(616)
def foliage(mid,rad,centers,sz,tall,tier,green,thick,bark):
    U=leaf_rng.uniform
    sp=1 if tall else leaf_rng.choice([0,2,3],p=[.46,.22,.32])
    foliage_color=.26*green+.74*np.array([[100,116,75],[78,103,75],[100,119,95],[115,133,73]][sp])*U(.83,1.16)
    count=[53,33,21,14,10,6,4,4][tier]
    n=len(centers)*count
    q=leaf_rng.standard_normal((n,3))
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    d=centers.repeat(count,axis=0)
    r=sz.repeat(count,axis=0)
    vec=q*r
    if tier<3:
        other=cKDTree(centers[:12]).query(centers[12:])[1]
        for i,j in enumerate(other):
            line('bark',bark,centers[j],centers[i+12],min(.044,thick*.2),4,.011)
    side=np.cross(q,leaf_rng.standard_normal((n,3)))
    side/=np.linalg.norm(side,axis=1,keepdims=True).clip(.001)
    width=[.54,.68,.82,.93,1.08,1.17,1.23,1.27][tier]
    side*=r*width*U(.74,1.19,(n,1))
    t=[.627,.675,.716,.76,.812,.941,1,1][tier]
    d=d+vec*U(.22,.885,(n,1))
    scale=np.minimum(r,r[:,:2].mean(1,keepdims=True)*1.639)/r
    side*=scale*t
    d0=d-vec*.681*t*scale
    d1=d+vec*U(.742,1.154,(n,1))*t*scale
    face=np.stack([d0-side,d0+side,d1+side,d1-side],axis=1)
    delta=(face-mid)/rad
    face=mid+rad*delta/np.maximum(1,np.linalg.norm(delta,axis=2,keepdims=True)/1.06)
    if tier==0:
        v=face.reshape(-1,3)
        distances,ids=route.query(v)
        keep=(distances>4.53).reshape(-1,4).all(1)
        face=face[keep];n=len(face)
    ao=np.linalg.norm((face-mid)/rad,axis=2)
    f=(.638+ao*.449+.153*(face[:,:,2]-mid[2])/rad[2])*U(.82,1.218,(n,1))
    col=f[:,:,None]*foliage_color
    leaf_ids.append(leaf_rng.integers(4,size=n,dtype='i')+sp*4)
    emit('fine_spray',face.reshape(-1,3),replicate(np.array([[0,1,2],[0,2,3]]),n,4),col.reshape(-1,3).clip(0,255),False)
    if tall and tier<4 and rad[2]>rad[0]*2.65:
        # Narrow conifers need a continuous leader between the upper sprays.
        h=rad[2];w=rad[0]
        zmax=face[:,:,2].max()
        high=(zmax-mid[2])/h
        line('bark',bark,mid,[mid[0],mid[1],zmax-.065],.103,6,.013)
        n=85
        a=np.arange(n)*2.39996
        z=np.linspace(.24,high-.018,n)
        length=(.128+.419*(high-z))[:,None]*w
        span=length*np.c_[np.cos(a),np.sin(a),a*0]
        edge=length*np.c_[-np.sin(a),np.cos(a),a*0]*.637
        base=mid+np.c_[z*0,z*0,z*h-.179]
        tips=base+span+[0,0,.221]
        v=np.stack([base-edge,base+edge,tips+edge,tips-edge],1)
        if route.query(v.reshape(-1,3))[0].min()>4.4:
            leaf_ids.append(4+np.arange(n,dtype='i')%4)
            emit('fine_spray',v.reshape(-1,3),replicate(np.array([[0,1,2],[0,2,3]]),n,4),foliage_color,False)
route=cKDTree(pos)

@lru_cache(None)
def hull(n):
    i=np.arange(n);a=i*2.39996;z=(i+.5)*2/n-1
    v=np.c_[np.cos(a)*np.sqrt(1-z*z),np.sin(a)*np.sqrt(1-z*z),z]
    t=ConvexHull(v).simplices
    p,q,r=v[t].transpose((1,0,2))
    b=np.sum(p*np.cross(q,r),1)<0;t[b]=t[b,::-1]
    return v,t
def replicate(f,n,v):
    return (np.arange(n)[:,None,None]*v+f[None]).reshape(-1,3)
def wood():
    random=np.random.default_rng(120)
    U=random.uniform
    def unit(n):
        a=random.normal(size=(n,3));return a/np.linalg.norm(a,axis=1,keepdims=True)
    path=cKDTree(pos)
    for tree in trees:
        x,y,z,h,r=[tree[k] for k in ['x','y','ground','height','crown_radius']]
        if x in (-149.8,-143.8) and abs(y+195)<1:
            # The two laser peaks are on the cast leaf panels at the bridge entrance.
            axis(-148.65,-195.34,82.65,.167)
            for side in [-1,1]:
                for j in range(9):
                    X=side*(.505+.092*j) if x<-148 else side*(5.559+.037*j)
                    Z=6.551-j*.033 if x<-148 else 3.472+j*.063
                    relief('metal',tint(ox,U(.83,1.16)),[(X-.132,-.072+Z),(X+.011,Z+.065),(X+.225,Z+.129),(X+.1,Z-.017)],-.182,.048)
            axis()
            continue
        tall=(h>19 and r<h*.24)
        f=.374 if tall else U(.283,.364)
        mid=np.array([x,y,z+(1-f)*h]);rad=np.array([r,r,h*f])
        dist=path.query(mid)[0]
        if dist<35 and y<-168 and x<-152 and x>-159:r=min(r,2.5);rad[:2]=r
        tier=np.searchsorted([20,38,66,105,175,300,470],dist)
        random=np.random.default_rng(round(x*11+y*47+56013));U=random.uniform
        lobes=[98,69,43,27,15,9,5,3][tier]
        size=[.239,.276,.338,.389,.452,.544,.653,.774][tier]
        B=U(0,1)
        green=(np.array([65,88,40])*(1-B)+np.array([117,136,58])*B)
        if tall or U(0,1)<.17:green=np.array([54,83,48])*U(.72,1.22)
        green=.8*green+.2*color(tree['rgb'])*[.66,.849,.513]
        thick=np.clip(h*.018,.084,.52)
        base=np.array([x,y,z-.417]);bark=tint([97,79,64],U(.71,1.25))
        if x==-156.8 and y==-183.2:base+=(-3.137,-.529,0)
        top=mid+[U(-.12,.12)*r,U(-.12,.12)*r,0]
        if x==-156.8 and y==-183.2:top+=(-1.98,-.321,0)
        line('bark',bark,base,top,thick,7 if tier<4 else 4,thick*.47)
        if tier<4:
            line('bark',bark,base,base+(top-base)*.21,thick*1.49,7,thick*.78)
        a=unit(lobes)*U(.42,1,(lobes,1))*(1-size*.74)
        a[0,:]=[0,0,1-size]
        if tall:a[:,:2]*=.85-.53*a[:,2,None]
        centers=mid+rad*a;sz=rad*size*U(.676,1.17,a.shape)
        if tier<5:
            branches=min(lobes,12 if tier<3 else 5)
            for j in range(branches):
                join=base+(top-base)*U(.411,.764)
                end=centers[j];elbow=.48*(join+end)+.04*mid+[0,0,-h*.046]
                line('bark',bark,join,elbow,thick*.513,5,thick*.337)
                line('bark',bark,elbow,end,thick*.338,5,.039)
                if tier<3:
                    ids=np.argpartition(np.linalg.norm(centers-end,axis=1),4)[:4]
                    for k in ids[1:]:line('bark',bark,elbow,centers[k],.058,4,.027)
        sphere,F=hull(16 if tier<4 else 10)
        v=centers[:,None,:]+sz[:,None,:]*sphere[None]*U(.596,1.101,(lobes,len(sphere),1))
        factor=(.681+.274*a[:,2:])*U(.774,1.158,(lobes,1))
        c=green[None,None,:]*(factor[:,None,:]+.166*sphere[None,:,2:])*U(.764,1.191,(*v.shape[:2],1))
        if final:foliage(mid,rad,centers,sz,tall,tier,green,thick,bark)
        else:emit('leaves',v.reshape(-1,3),replicate(F,lobes,len(sphere)),c.reshape(-1,3).clip(0,255),False)
        # Advance the frozen layout generator past its old twig draws.
        n=[9,6,4,2,0,0,0,0][tier]*lobes
        if n:
            unit(n);U(1.294,1.61,(n,1));unit(n);U(.55,1.21,(n,1));U(1.16,1.783,(n,1))

def tiles(v,step):
    a,b=np.round(v[:,:2].T/step).astype('i')
    ids=np.clip(a,-3,3)*10+np.clip(b,-3,3)
    for k in np.unique(ids):yield ids==k

def district():
    q=np.load('data/far_city.npz')
    v,t,cl=q['V'],q['T'],q['cls']
    # Overture blocks have a closed loop at grade, another at the eaves and a roof.
    starts=t[np.r_[True,cl[1:]<cl[:-1]],0]
    sizes=np.diff(np.r_[starts,len(v)])
    n=len(starts)
    assert (sizes%3==0).all()
    R=np.random.default_rng(814)
    tone=R.uniform(.81,1.03,(n,1))
    wall=R.choice([[211,199,179],[169,157,143],[214,212,205],[183,184,176],[137,121,113],[170,161,138],[211,201,188],[178,126,98]],size=n,axis=0)*tone
    roof=R.choice([[108,108,109],[126,118,104],[88,88,86],[98,92,89],[144,137,126],[174,173,163],[181,179,178],[150,91,72],[119,124,135],[138,130,119],[201,200,188]],size=n,axis=0)*tone
    c=np.stack((wall*.54,wall,roof),1).reshape(-1,3).repeat(np.repeat(sizes//3,3),0)
    region=tiles(v[starts],608)
    for j,select in enumerate(region):
        keep=select.repeat(sizes)
        polys=keep[t[:,0]]
        emit('fine%d_district'%j,v[keep],(keep.cumsum()-1)[t[polys]],c[keep],False)
    block=Image.new('1',(6400,8300))
    draw=ImageDraw.Draw(block)
    xy=np.round((v[:,:2]+[9100,9100])*.5).astype('i')
    for j,k in zip(starts,sizes//3):
        draw.polygon(xy[j:j+k].ravel().tolist(),fill=1)
    a=v[starts,:2];b=v[starts+1,:2]
    d=b-a
    normal=d[:,::-1]*[1,-1]/np.linalg.norm(d,axis=1,keepdims=True).clip(.01)
    pts=a+R.uniform(-.32,1.32,(n,1))*d+normal*R.uniform(4.1,9.4,(n,1))
    x,y=pts.T
    ok=(np.hypot(x,y)<R.uniform(1500,6600,n))&((abs(x+18)>706)|(abs(y-55)>596))
    mask=np.asarray(block)
    for u,w in ((0,0),(2,0),(-2,0),(0,2),(0,-2)):
        ok &= ~mask[((y+9100+w)*.5).astype(int),((x+9100+u)*.5).astype(int)]
    x=x[ok];y=y[ok]
    z=map_coordinates(np.load('data/far_ground.npz')['z'],[y/40+600,x/40+600],order=1)
    n=len(x)
    H=R.uniform(4.7,14.7,(n,1))
    A=R.uniform(0,pi,(n,1))+np.arange(3)*pi/3
    p=np.c_[x,y,z][:,None,:]
    side=np.stack((np.cos(A),np.sin(A),A*0),2)*H[:,None,:]*R.uniform(.296,.515,(n,1,1))
    lo=p+H[:,None,:]*[0,0,.137];hi=p+H[:,None,:]*[0,0,1.03]
    vs=np.stack((lo-side,lo+side,hi+side,hi-side),2)
    col=R.choice([[82,109,70],[107,126,70],[67,89,66],[122,132,80]],n,axis=0)
    cs=col[:,None,None,:]*R.uniform(.76,1.14,(n,3,1,1))*np.array([.52,.52,1.24,1.24])[None,None,:,None]
    leaf_ids.append(R.integers(0,16,3*n,dtype='i'))
    emit('fine_spray',vs.reshape(-1,3),replicate(np.array([[0,1,2],[0,2,3]]),3*n,4),cs.reshape(-1,3),False)

wood()
if final:
    district()
    leaf_atlas()
    ids=np.concatenate(leaf_ids)
    cards=parts.pop('fine_spray')
    v=np.vstack([item[0] for item in cards]).reshape(-1,4,3)
    c=np.vstack([item[2] for item in cards]).reshape(-1,4,3)
    dist=np.linalg.norm(v[:,0,:2]-[-88,-56],axis=1)
    # Full leaf-shadow cutouts on the bridge, reduced shadow casters beyond it.
    gate=np.linalg.norm(v[:,0,:2]-[-150,-183],axis=1)<24
    select=leaf_rng.random(len(v))<np.where(gate,.396,np.interp(dist,[0,200,520,950],[.194,.227,.308,.379]))
    for section,kind,step in [(select&gate,'canopy',27),(select&~gate,'spray',137),(~select,'leaf',180)]:
        subset=np.flatnonzero(section)
        for j,mask in enumerate(tiles(v[subset,0],step)):
            indices=subset[mask]
            k='fine%d_'%j+kind
            np.save('build/'+k+'.npy',ids[indices])
            emit(k,v[indices].reshape(-1,3),replicate(np.array([[0,1,2],[0,2,3]]),len(indices),4),c[indices].reshape(-1,3),False)
def traffic():
    axis()
    motions={}
    routes=[(264,5.4,44,1.59,0xd9dad6),(264,-4.563,140,1.68,0x363d48),(1474,3.5,8,.26,0x9a4833),(324,4.34,7,.32,0xc4b099)]
    for idx in [294,310,340,384,636,749,755,1397,1620,2470,266,277,740,3688,2313,819,2296,273]:
        p=np.array(ways[idx]['xy']);length=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
        for j in range(max(1,int(length/75))):
            s=1 if ways[idx]['tags'].get('oneway')=='yes' or j%2==0 else -1
            start=7+j*21
            routes.append((idx,s*min(9.37,(length-22-j*21)/24),start if s>0 else length-start,1.57,int(rng.choice([0xbdbfbc,0xebebe4,0x3c536d,0x942e24,0x2e333f]))))
    for j,(idx,v,start,off,c) in enumerate(routes):
        k='vehicle'+str(j)+'_metal'
        p=np.array(ways[idx]['xy'])
        u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        t=start+np.arange(577)*(v/24)
        x,y=[np.interp(t,u,l) for l in p.T]
        a=np.unwrap(np.arctan2(np.gradient(y),np.gradient(x)))
        x+=off*np.sin(a);y-=off*np.cos(a)
        z=elev(x,y)+.134
        pitch=-np.arctan2(np.gradient(z),abs(v/24))
        motions[k]=np.c_[x,y,z,a,pitch].tolist()
        box(k,black,0,0,.19,4,1.69,.239)
        box(k,c,0,0,.356,4.44,1.872,.57,4.396,1.816)
        box(k,0x2d3e4b,-.196,0,.93,3.016,1.77,.68,1.795,1.482,dx=-.092)
        box(k,c,-.291,0,1.608,1.847,1.522,.074)
        for h in [-1,1]:
            box(k,c,-.358,h*.803,.89,.123,.102,.714,dy=-h*.047)
            box(k,0xe4dfba,2.205,h*.609,.673,.057,.411,.167)
            box(k,0xa01313,-2.208,h*.631,.636,.062,.478,.208)
            for X in [-1.389,1.395]:
                line(k,black,(X,h*.718,.328),(X,h*.973,.328),.328,12)
                line(k,0x8b8983,(X,h*.957,.328),(X,h*.99,.328),.197,10)
    json.dump(motions,open('build/traffic.json','w'))
traffic()
def grain():
    # Mipmapped colour variation for the 24 metre Sentinel pixels.
    rand=np.random.default_rng(821)
    n=2048
    def field(w,h):
        a=rand.standard_normal((h,w)).astype('f')
        return np.asarray(Image.fromarray(a).resize((n,n),Image.Resampling.BICUBIC))
    a=field(119,91)*.53+field(367,322)*.31+field(701,753)*.185
    a+=.61*(field(336,492)>.76)+.21*field(1144,996)
    fine=rand.standard_normal(a.shape)
    a+=fine*.211
    b=gaussian_filter(a,4.3,mode='wrap')
    a+=.71*(b-np.roll(np.roll(b,6,1),6,0))
    Image.fromarray(np.clip(112+66*a,8,253).astype('uint8')).save('build/grain.png')
grain()
def walkers():
    r=np.random.default_rng(27)
    people={}
    positions=[]
    paths=[(854,[15,58,95,98,119,120,148,163,179,188,191,193,205]),
           (954,[204,248,262,263,279,280,294,309,320,331,341,342]),
           (298,[22,26,54,56]),(2750,[22,25,36]),(1077,[18]),(2193,[21]),(519,[19]),
           (1588,[24,53]),(469,[43]),(358,[19,55,58,75]),(361,[18,37,58]),(321,[19]),
           (1808,[59,77]),(1812,[18]),(567,[18]),(568,[21,46])]
    cam=np.asarray(pos)
    for idx,distances in paths:
        p=np.array(ways[idx]['xy'])
        curve=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        for dist in distances:
            for attempt in range(10):
                period=int(r.choice([24,26,28,30]))
                speed=r.choice([-1,1])*r.uniform(1.035,1.368)
                margin=12*abs(speed)+1
                t=np.clip(dist,margin,curve[-1]-margin)+(np.arange(577)-288)*speed/24
                x,y=[np.interp(t,curve,l) for l in p.T]
                a=np.unwrap(np.arctan2(np.gradient(y),np.gradient(x)))
                lane=r.uniform(1.14,3.44) if idx in [854,954] else r.uniform(-.614,.614)
                x+=lane*np.sin(a);y-=lane*np.cos(a)
                z=elev(x,y)+.075
                loc=np.c_[x,y,z]
                if np.linalg.norm(loc+[0,0,1.6]-cam,axis=1).min()<9:continue
                if positions and np.min(np.linalg.norm(np.array(positions)-loc,axis=2))<.71:continue
                positions.append(loc)
                break
            else:continue
            key='fine_student%02d_cloth'%len(positions)
            people[key]=[np.c_[loc,a].tolist(),int(r.integers(0,period)),period,float(r.uniform(.91,1.08))]
            pick=lambda *colors:int(r.choice(colors))
            hair=pick(0x261b15,0x2e2320,0x7c4f29,0x392a20,0x37251f,0xc5995c)
            skin=pick(0xde9871,0xc48158,0x704332,0xedb38a,0x8e5b41)
            shirt=pick(0x374e81,0x922d22,0xccc6bc,0x1a2d4a,0x29384a,0xa6c3ce,0xd6a438,0xe3e0dc,0x323136,0x8d8a80,0x337f81)
            trouser=pick(0x292b30,0x192232,0x344158,0x50627a,0x9b825e,0x423b37)
            boot=pick(0x232224,0xe1dad2,0x36393e)
            pack=pick(0x2e3037,0x29425c,0x6c4237,0x353532)
            long=r.random()<.35
            bag=r.random()<.74
            phases=[]
            for j in range(8):
                axis()
                angle=j*pi/4
                hip=.926-.029*cos(2*angle)
                for sign in (-1,1):
                    y=sign*.091
                    step=(j/8+(sign==1)*.5)%1
                    reach=abs(speed)*period/96
                    dx=reach*(1-4*step if step<.5 else -cos(step*tau-pi))
                    lift=max(0,-sin(step*tau))
                    ankle=.096+.11*lift
                    bend=sqrt(max(0,.456**2-((hip-ankle)**2+dx**2)/4))
                    knee=(dx*.5+bend,y,(hip+ankle)*.5+dx*bend)
                    line(key,trouser,(0,y,hip),knee,.104,7,.079)
                    line(key,trouser,knee,(dx,y,ankle),.08,7,.062)
                    box(key,boot,dx+.065,y,ankle-.091,.254,.126,.098,.19,.102,dx=-.038)
                    box(key,0xb9b7b1,dx+.065,y,ankle-.092,.259,.128,.024)
                    elbow=(.02-dx*.48,sign*.219,hip+.189)
                    wrist=(.054-dx*.914,sign*.212,hip-.071+abs(dx)*.347)
                    line(key,shirt,(.021,sign*.17,hip+.486),elbow,.085,7,.059)
                    line(key,skin,elbow,wrist,.056,6,.037)
                    ball(key,skin,*wrist,.048,6,1.42)
                lathe(key,shirt,.02,0,hip,[(-.069,.177),(.22,.157),(.46,.206),(.54,.156),(.574,.097)],10)
                line(key,skin,(.04,0,hip+.5),(.078,0,hip+.691),.069,7)
                ball(key,skin,.088,0,hip+.727,.122,10,1.198)
                ball(key,hair,.068,0,hip+.792,.132,10,.898)
                if long:ball(key,hair,-.012,0,hip+.675,.106,8,1.5)
                if bag:
                    box(key,pack,-.178,0,hip+.071,.174,.32,.365,.159,.298,dx=.014)
                    box(key,pack,-.257,0,hip+.089,.066,.268,.194)
                pose=parts.pop(key)
                v=np.vstack([item[0] for item in pose])
                v[:,1]+=.019*sin(angle)
                phases.append(v)
            np.save('build/'+key+'.npy',np.array(phases))
            parts[key]=pose
    json.dump(people,open('build/walk.json','w'))
    axis()
def turf():
    R=np.random.default_rng(132)
    # Individual blades along the low portion of the flight.
    sample=pos[:193:2]
    p=sample[R.integers(0,len(sample),620000),:2]+R.uniform(-23,23,(620000,2))
    x,y=p.T
    a=aerial(p).astype('f')
    mask=(a[:,1]>a[:,2]+11)&(a[:,1]>.91*a[:,0])&(y>-166)
    x,y=p[mask].T
    z=elev(x,y)
    n=len(x)
    center=np.c_[x,y,z-.015]
    yaw=R.uniform(-pi,pi,n)
    side=np.c_[np.cos(yaw),np.sin(yaw),yaw*0]*R.uniform(.004,.014,(n,1))
    tip=center+R.uniform([-.025,-.034,.036],[.036,.018,.07],(n,3))
    v=np.stack([center-side,center+side,tip],1)
    c=R.uniform(.74,1.16,(n,1,1))*np.array([[55,73,28],[56,72,36],[126,156,66]])
    emit('fine_grass',v.reshape(-1,3),np.arange(n*3).reshape(-1,3),c.reshape(-1,3),False)
def services():
    R=np.random.default_rng(1201)
    U=R.uniform
    k='fine_metal'
    axis(0,0,0,.287)
    # Pipe runs and grilles under the existing rows of condensers.
    for x,y,z,n in [(-138,-29.81,109.21,8),(-131,-54.21,109.19,6),(-160,46.54,108.345,4),(-112,46.28,108.533,5),(-140,74.7,108.269,6),(-77,40,115.41,3)]:
        box('fine_wall',0x676864,x-1.04,y,z-2,n*2.09,1.74,1.69)
        for h in [-1,1]:
            Y=y+h*1.203
            line(k,0x99968e,(x-n*1.05,Y,z-.154),(x+n*1.05,Y,z-.154),.119)
            for j in range(n):
                X=x+(j-n*.5)*2.09
                line(k,0x9c9990,(X,Y,z-.154),(X,y,z-.154),.073)
                for o in range(4):box(k,0x50555a,X,y+h*.672,z-.135+o*.115,1.167,.033,.048)
    # Low skylights and guards above the service courts.
    for x,y,z,n in [(-153,-42,108.4,7),(-121,-42,108.46,8),(-120,52,111.94,9),(-154,52,111.94,9),(-75,53.6,115.66,8)]:
        L=n*3.477
        box(k,0x63655e,x,y,z-1.676,3.067,L,1.675)
        box('fine_glass',0x4c7276,x,y,z,3.145,L,.591,.728,L)
        for sgn in [-1,1]:
            X=x+sgn*1.592
            for yy in np.linspace(y-L/2,y+L/2,n*3+1):
                line(k,0x6e7067,(X,yy,z),(x+sgn*.355,yy,z+.628),.054)
            box(k,0x514f46,X,y,z-.07,.204,L,.15)
            for h in (.35,.827):box(k,0x677878,X+.21*sgn,y,z+h,.045,L,.047)
            for yy in np.linspace(y-L/2,y+L/2,n+1):
                box(k,0x606964,X+.21*sgn,yy,z-1,.046,.046,1.831)
    for x,y,h0,h1,s in [(-137,-15.33,105.92,107.9,1),(-137,25.46,106.68,108.95,-1)]:
        for X in np.linspace(x-26,x+26,12):
            Y=y+1.05*s
            box(k,0x414b4a,X,Y,h0+.575,1.35,1.896,1.183,1.236,1.196,dy=-.262*s)
            box('fine_glass',0x485550,X,y+1.751*s,h0+.69,1.146,.117,.976,dy=-.328*s)
            box(k,0x81968b,X,Y-.275*s,h1-.219,1.5,1.934,.154)
            box(k,0x9c9982,X,y+1.719*s,h0+.665,.075,.143,1.024,dy=-.324*s)
    # Preserve the mapped envelope. Place plant only on large level roof interiors.
    V,F,C=parts['tile'][0]
    z=V[:,2]
    grey=(C[:,0].astype(int)-C[:,1]<21)&(C[:,0]>102)
    tree=cKDTree(V[:,:2])
    candidates=np.where(grey&(np.linalg.norm(V[:,:2],axis=1)<570))[0]
    placed=[]
    for j in R.choice(candidates,min(5300,len(candidates)),replace=False):
        x,y,h=V[j]
        if h<88 or abs(x)<8 and abs(y-6)<8:continue
        d,ix=tree.query([[x+u,y+v] for u in (-2.7,2.7) for v in (-2,2)])
        if max(d)>1.8 or abs(z[ix]-h).max()>.74:continue
        if placed and np.linalg.norm(placed-V[j],axis=1).min()<8:continue
        placed.append(V[j])
        axis(x,y,h,.287)
        w=U(1.64,3.772);ht=U(.54,1.336)
        box('fine_wall',0x848682,0,0,-.64,w+.15,1.975,.894)
        box(k,int(R.choice([0x99978c,0xc5c4b8,0xafaea7,0x818886])),0,0,.16,w,1.781,ht)
        box(k,0xc5c4ba,0,0,ht+.149,w+.136,1.949,.117)
        for X in (-w*.234,w*.234):
            rad=min(w*.21,.72)
            lathe(k,0x343b3e,X,0,ht+.256,[(0,rad),(.061,rad)],12)
            for t in np.linspace(-rad*.7,rad*.7,4):box(k,0x939695,X,t,ht+.324,rad*1.57,.033,.026)
        for o in (-1,1):
            line(k,0x75776e,(-w*.5-1,o*1.17,.22),(w*.5+1,o*1.17,.22),.106,6)
        if len(placed)>=370:break
    axis()

def sky():
    # Optical thickness of small sunlit cumulus banks, in longitude and elevation.
    R=np.random.default_rng(111)
    U=R.uniform
    w=8192
    h=w//6
    img=np.zeros((h,w,3),dtype='u1')
    for i in range(91):
        lon=U(0,tau)
        alt=U(.022,.762)**1.56
        pw=(.021+.086*min(1,3*alt))*U(.39,1.6)*w/tau
        radius=ceil(1.03*pw)
        x,y=np.meshgrid(np.arange(-radius,radius),np.arange(-radius,radius))
        def wind():
            result=0
            for n,amp in ((7,.048),(17,.022),(38,.0123),(70,.0082),(124,.0047)):
                grid=Image.fromarray(R.standard_normal((n,n)).astype('f'))
                result+=amp*np.array(grid.resize(x.shape,Image.Resampling.BICUBIC))
            return result
        a=x/pw+wind()*1.46
        b=y/pw*U(.93,1.61)+wind()*.663
        tau0=np.zeros_like(a);z0=np.zeros_like(a)
        for j in range(19):
            X=U(-.417,.417)
            scale=U(.037,.223)*(1.06-1.446*abs(X))
            Y=scale*U(.37,.986)+U(-.046,.024)
            r=scale**2-((a-X)*U(.71,1.03))**2-((b-Y)*U(.891,1.33))**2
            t=np.sqrt(r.clip(0))
            z0=np.maximum(z0,t)
            tau0+=t
        turb=wind()
        density=(tau0+np.minimum(tau0*3,.087)*(turb*31-.529)).clip(0)
        opacity=(1-np.exp(-density*6.31))*np.clip((b+.153)*6.13,0,1)*U(.64,1)
        direction=sin(lon+1.046)
        m=max(1,int(pw*.034))
        shade=((np.roll(z0,m,0)-z0)+direction*(np.roll(z0,m,1)-z0))/.178
        lum=(.346+1.795*b+.516*shade+.14*z0+1.037*turb).clip(0,1)
        opacity=gaussian_filter(opacity,.63)
        y=(y+int(alt*w/tau)).clip(0,h-1);x=(x+int(lon*w/tau))%w
        mask=opacity>0
        a=opacity[mask];l=lum[mask]
        dest=y[mask],x[mask]
        value=np.c_[a*255,l*255,np.full(len(a),127)]
        img[dest]=np.where((img[dest][:,0]<value[:,0])[:,None],value,img[dest])
    Image.fromarray(img[::-1]).save('build/clouds.png')

if __name__=='__main__':
    if final:
        walkers()
        services()
        turf()
        sky()
    json.dump(list(parts),open('build/scene.json','w'))
    save()

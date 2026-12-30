uniform mat4 world,view,model;
uniform vec3 eye,light;
uniform float t,weight;
uniform vec2 sun;
uniform vec3 earth,plume;
layout(binding=0) uniform sampler2D surface;
layout(binding=1) uniform sampler2D beauty;
const float pi=3.14159265;
float sat(float f){return clamp(f,0.,1.);}
float sq(float f){return f*f;}
float hash(vec2 p){
 vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
 p3+=dot(p3,p3.yzx+19.19);
 return fract((p3.x+p3.y)*p3.z);
}
uniform mat4 sunview;
uniform vec2 spot;
layout(binding=3) uniform sampler2D shadow;
layout(binding=4) uniform sampler3D randoms;
layout(binding=5) uniform sampler2D title;
float noise(vec3 x){return textureLod(randoms,(x+.5)/128.,0.).x;}
float fb(vec3 p){
 float n=.0;
 for(int i=0;i<6;i++){ n+=exp2(-1.-float(i)*.88)*noise(p); p=p.yzx*2.047+17.37;}
 return n-.54;
}
float pulse(float a,float b,float s){return smoothstep(a-s,a+s,t)*smoothstep(b+s,b-s,t);}
vec3 sunColor=vec3(1.,.99,.82);
// PASS
layout(location=0) in vec3 pos;
layout(location=1) in vec4 rgba;
out vec3 coord;
flat out vec4 mat;
void main(){
 coord=(model*vec4(pos,1)).xyz;mat=rgba;gl_Position=view*vec4(coord,1);
}
// PASS
in vec3 coord;
flat in vec4 mat;
out vec4 color;
float shade(vec3 n){
 vec3 pos=(sunview*vec4(coord,1)).xyz*.5+.5;
 vec2 p=pos.xy;
 float vis=0.;
 for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++)
 vis+=smoothstep(-.000085,.00001,texture(shadow,p+vec2(i,j)/4096.).r-pos.z+.000046+.000081*(1.-abs(dot(n,light))));
 return mix(1.,vis/9.,smoothstep(1.,.8,max(abs(p.x-.5),abs(p.y-.5))*2.));
}
void main(){
 vec3 n=normalize(cross(dFdx(coord),dFdy(coord)));
 vec3 c=mat.rgb;
 float z=1./gl_FragCoord.w;
#if FLAT
 c*=mat.a>=3.?1.25:.58+.1*n.z+.45*max(0.,dot(n,light))*mix(.24,1.,shade(n));
#else
 float vis=shade(n),l=max(0.,dot(n,light))*vis;
 vec3 v=normalize(eye-coord);
 float spec=pow(max(0.,dot(normalize(v+light),n)),47.)*vis;
 float rim=pow(1.-sat(dot(v,n)),3.);
 vec3 p=coord;
 float grit=noise(p*8.)-.5;
 if(mat.a==1.||mat.a==2.){
  float rough=fb(p*.135)+grit*.24;
  float rock=fb(p*.77)+grit*.32;
  float a=fb(p*vec3(.042,.77,.19));
  float road=abs(fract((p.y+3.9*sin(p.x*.031+.031*p.y+1.5)+.56*rough)*.131)*2.-1.);
  float tracks=(smoothstep(.09,.0,abs(road-.27))+.42*smoothstep(.17,.0,abs(road-.74)))*smoothstep(12.,.0,p.z);
  float snow=mat.a==1.?smoothstep(.31,.65,n.z+.48*rough):smoothstep(.08,.4,rock+.32*rough);
  if(p.z>24.)snow*=smoothstep(-.52,-.19,rough+.24*rock);
  vec3 albedo=mix(vec3(.24,.27,.29)*(.97+.8*rock),vec3(.83,.865,.83),snow);
  float wear=fb(p*vec3(.019,.057,.1))+.33*noise(p*.78)-.159;
  albedo*=.995+.345*rough+.27*rock+.33*a-.244*tracks+.32*wear;
  if(mat.a==2.)albedo*=1.+.62*(fb(p*2.05)+grit);
  c=albedo*(vec3(.326,.4,.46)+vec3(.83,.784,.694)*l)+.18*spec;
 }else if(mat.a>=3.){
  c*=1.15+.47*(mat.a-3.); if(t>42.)c*=1.27;
 }else{
  float weather=fb(p*.9)+grit*.31;
  vec3 mp=p*(t<5.?1.8:.45);
  vec3 panel=abs(fract(mp)-.5);
  float seam=1.-smoothstep(.002,.021,min(dot(1.-abs(n),panel),min(panel.x+abs(n.x),min(panel.y+abs(n.y),panel.z+abs(n.z)))));
  float variation=1.+.54*weather-.25*seam;
  float bounce=.5+.5*n.z;
  if(t>40.){
   vec3 refl=reflect(-v,n);
   float reflection=pow(abs(dot(refl,normalize(vec3(.68,-.36,.34)))),14.);
   
   float radius=length(p.xz);
   float glint=sq(sat(.29+.63*weather+.246*grit+.12*noise(floor(p*.22))-.075))*sq(dot(n,normalize(vec3(-.52,-.8,.45))));
   float sky=pow(sat(dot(refl,normalize(vec3(.44,-.525,.71)))),8.);
   float leak=smoothstep(43.,44.4,t)*smoothstep(45.,44.,t)*.66;
   float hull=smoothstep(12.,47.,radius);
   float highlight=.66*glint+.105*sky+.15*reflection+leak*pow(sat(n.z),4.)+.065*rim;
   highlight+=.32*pow(sat(dot(refl,normalize(vec3(-.69,.54,.48)))),37.);
   if(p.y>155.)highlight*=.32;
   highlight+=pulse(43.1,44.5,.54)*(.39*sat(dot(n,normalize(vec3(.9,.38,.32))))+.13*max(0.,n.z))*(.7+1.84*weather);
   c=c*variation*(.145+.163*bounce+1.13*l)+vec3(.037,.04,.044)+vec3(.88,.93,.98)*(highlight*(.98+.28*hull)+.82*spec);
   c*=.84+.28*hull;
   c*=1.-.39*smoothstep(150.,305.,p.y);
   c+=vec3(.046,.042,.034)*smoothstep(9.,34.,radius)*pulse(47.45,48.37,.4);
  }else if(t>=24.){
   c=c*(.46+.72*l)*variation+vec3(.16,.055,.04)+vec3(1,.63,.4)*(.12*rim+.42*spec);
  }else{
   c=c*variation*(vec3(.335,.389,.443)*(.62+.44*bounce)+1.05*l)+vec3(.029,.042,.052)+vec3(.54,.71,.86)*(.09*rim+.52*spec);
   if(n.z>.65&&weather>.1)c+=smoothstep(.1,.38,weather)*(.1+.4*l);
  }
 }
#endif
 color=vec4(max(c,vec3(.001)),z);
}
// PASS
out vec2 uv;
void main(){
 uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(uv*2.-1.,0,1);
}
// PASS
in vec2 uv;
out vec4 color;
vec3 stars(vec2 p){
 vec2 a=p-sun;
 a.y+=max(0.,40.-t)*80.;
 vec3 bg=vec3(.081,.085,.071);
 float d=abs(a.x+.79*a.y-91.);
 float dust=fb(vec3(a*.011,8.));
 float galaxy=exp(-d*.012)*max(0.,dust+.11)*(1.+fb(vec3(a*.046,4.))*2.3);
 bg+=vec3(.294,.291,.314)*galaxy+vec3(.11,.105,.08)*max(0.,fb(vec3(a*.057,55.)))*galaxy;
 for(int i=0;i<3;i++){
  float size=vec3(9.,18.,69.)[i];
  vec2 coord=a/size+vec2(53.83*i);
  vec2 cell=floor(coord);
  float f=hash(cell);
  float l=length((fract(coord)-.08-.83*vec2(hash(cell+10.),hash(cell+75.)))*size);
  float k=vec3(.26,.4,1.05)[i];
  vec3 tint=mix(vec3(.75,.87,1),vec3(1.,.95,.82),f);
  bg+=tint*(exp(-l*l/(k*k))+.071*exp(-l/k*.21))*pow(f,i==2?12.:5.)*(.34+1.62*galaxy);
 }
 return bg;
}
float cumulus(vec3 p,float strength){
 float h=(length(p)-1.)*540.;
 vec3 loc=p*375.;
 float detail=fb(loc*3.);
 float bank=fb(loc*.45+.3*detail);
 float main=-.01+bank+.31*detail+strength-h*.52;
 return smoothstep(-.12,.08,main)*smoothstep(-.12,.12,h);
}
vec3 weather(vec3 n,vec3 rd,float q,vec2 p){
 vec3 v=n*340.;
 float ground=fb(v*.21)+.31*fb(v*1.41);
 vec3 under=mix(vec3(.092,.183,.219),vec3(.312,.305,.246),smoothstep(-.17,.19,ground))*(1.+.59*ground);
 under+=vec3(.8,.72,.56)*smoothstep(.81,.98,noise(v*31.))*smoothstep(.02,.08,ground)*smoothstep(.28,.18,ground);
 float strength=fb(v*.054)*.64+.34*fb(v*.159)+.135*smoothstep(.02,.105,n.x)-.027;
 strength+=.059*exp(-sq((n.x+.036)*15.))*pulse(33.69,36.39,.63);
 float len=sqrt(q+.004)-sqrt(q);
 float count=26.;
 float stepSize=len/count;
 float trans=1.;
 vec3 col=vec3(0.);
 vec3 sd=normalize(vec3(.74,.81,.135));
 float jit=hash(gl_FragCoord.xy);
 for(int i=0;i<26&&trans>.012;i++){
  vec3 pos=n-rd*(len-(float(i)+jit)*stepSize);
  float density=cumulus(pos,strength);
  if(density>.002){
   float shade=.41*cumulus(pos+sd*.00042,strength)+.33*cumulus(pos+sd*.00104,strength)+.26*cumulus(pos+sd*.0021,strength);
   float h=sat((length(pos)-1.)*645.);
   vec3 tint=mix(vec3(.162,.222,.28),vec3(.906,.828,.715),sat(.643-.62*shade+.21*h+.28*strength));
   float alpha=1.-exp(-stepSize*9400.*density);
   col+=alpha*trans*tint;
   trans*=1.-alpha;
  }
 }
 vec3 c=col+under*trans;
 c=mix(c,vec3(.123,.302,.392),.18*smoothstep(.05,-.06,n.x));
 float fade=smoothstep(36.75,39.1,t);
 float sunset=smoothstep(37.,39.7,t);
 float horizon=smoothstep(.64,-.05,sqrt(q));
 float light=smoothstep(.07,.42,.63+(.16+.21*fade)*n.x+.28*n.y-.78*sqrt(q)-.57*sunset);
 c*=mix(vec3(1.),mix(vec3(.34,.47,.61),vec3(1.16,1.01,.86),light),fade);
 c*=mix(vec3(1),vec3(.57,.81,.94),smoothstep(35.,37.,t)*smoothstep(.038,-.14,n.x));
 c=mix(c,vec3(.76,.843,.808),max(horizon,.38*smoothstep(35.2,33.1,t))*(1.-fade)*.87);
 c+=vec3(.87,.733,.51)*horizon*fade*(.1+.35*light);
 c=mix(c,vec3(.128,.19,.239),.44*fade*(1.-light));
 c=mix(c,vec3(.5,.563,.513)+.32*fb(v*vec3(2.28,7.4,1.4)+.93*fb(v*3.42)),smoothstep(31.5,30.,t)*.9);
 return c;
}
vec3 planet(vec2 p,vec3 rd){
 vec2 r=(p-earth.xy)/earth.z;
 vec3 ro=eye*.001;
 float b=dot(ro,rd),q=b*b-dot(ro,ro)+1.;
 bool faraway=t>=40.;
 if(faraway){q=1.-dot(r,r);b=-1.;}
 else q=mix(q,1.-dot(r,r),smoothstep(39.27,40.,t));
 float air=smoothstep(37.7,39.9,t);
 vec3 c=vec3(.065,.079,.092);
#if !FLAT
 c=mix(c,stars(p),smoothstep(36.,39.5,t));
 float proximity=mix(abs(q)*mix(1350.,225.,smoothstep(34.,39.,t)),abs(q)*earth.z*.5,air);
 float thin=exp(-mix(.042,.134,air)*proximity);
 float haze=exp(-mix(.014,.048,air)*proximity);
 float lit=mix(1.,pow(sat(dot(normalize(r),normalize(sun-earth.xy))),3.),smoothstep(39.55,40.2,t));
 c+=smoothstep(.042,-.083,b)*mix(vec3(.012,.26,.33),vec3(.15,.216,.28)*(.22+lit)*(.54+1.65*fb(vec3(p*.027,t*.05))),air)*(thin+.48*haze);
#endif
 if(q>0.&&b<0.){
  vec3 n=faraway?vec3(r.x,-sqrt(q),-r.y):normalize(ro+rd*(-b-sqrt(q)));
#if FLAT
  c=mix(vec3(.28,.4,.47),vec3(.82,.805,.75),smoothstep(-.13,.17,fb(n*40.)));
  c=mix(c,vec3(.078,.096,.108),smoothstep(37.,40.,t));
  c+=vec3(.37,.54,.65)*exp(-sqrt(q)*8.);
#else
  if(!faraway){
   c=weather(n,rd,q,p);
   c+=vec3(.057,.204,.236)*thin*(1.-air)*smoothstep(30.,31.,t);
   c=mix(c,vec3(.065,.075,.079),air*air);
   c+=vec3(.14,.186,.204)*air*(thin+.13*haze);
  }else{
   float f=fb(n*16.);
   c=vec3(.069,.074,.067)+.022*f;
   c+=vec3(.45,.574,.79)*(.22+.75*lit)*exp(-sqrt(q)*5.8)+vec3(.63,.6,.43)*lit*exp(-sqrt(q)*10.);
  }
#endif
 }
#if FLAT
 if(distance(p,sun)<6.)c=vec3(1,.99,.8);
 if(t<39.&&abs(p.x-plume.x)<plume.y&&p.y<plume.z)c=vec3(.67,.96,1.);
#else
 if(t<38.){
  float x=(p.x-plume.x+.032*(p.y-125.)*cos(t*1.4))/plume.y;
  float w=abs(x)+.044*fb(vec3(x*60.,p.y*.01,t*2.));
  float core=smoothstep(1.14,.72,w);
  vec3 beam=vec3(.577,.63,.538)*core+vec3(.056,.211,.289)*exp(-w*.84);
  beam+=vec3(.036,.09,.27)*exp(-w*.42)*smoothstep(30.,31.,t);
  beam*=1.+.326*fb(vec3(x*38.,.005*p.y+t*2.,t));
  beam*=1.-.174*exp(-sq((x+.06+.025*sin(t*4.))*22.));
  c=mix(c,vec3(.056,.187,.246),min(1.,core*.68+.32*exp(-w*.8))*smoothstep(plume.z+8.,plume.z-2.,p.y)*smoothstep(38.,35.,t));
  c+=beam*smoothstep(plume.z+8.,plume.z-2.,p.y)*smoothstep(38.,35.,t);
 }
#endif
 return c;
}
vec3 fogged(vec3 c,vec3 rd,vec2 p,float z){
 if(t>=22.75&&t<24.)z*=23.;
 float depth=z<=0.?2400.:z;
 float occlusion=0.;
 for(int i=0;i<12;i++){
  float a=float(i)*2.4;
  float l=.001+.00081*i;
  float dz=1.-texture(surface,uv+vec2(cos(a)*.392,sin(a))*l).a/depth;
  occlusion+=smoothstep(l*.49,l*2.,dz)*smoothstep(.24,.026,dz);
 }
 c*=1.-.033*occlusion;
 if(t>42.){
  vec3 corner=texture(surface,uv+vec2(.00068,.0008)).rgb;
  float edge=sat(length(corner-c)-.13);
  return c+edge*.067;
 }
 if(t>=24.)return c;
 float dust=0.;
 float dist=mix(98.,620.,smoothstep(3.,10.,t));
 
 for(int i=1;i<=8;i++){
  vec3 v=eye+rd*(min(depth,dist)*float(i)*.125);
  float n=noise(v*.026+vec3(0,t*.24,0))+.44*noise(v*.081-t*.35);
  dust+=smoothstep(.62,1.3,n)*.155;
 }
 float haze=1.-exp(-(depth/dist)*.70*(.48+1.8*dust));
 vec3 fog=mix(vec3(.486,.561,.567),vec3(.66,.75,.75),smoothstep(0.,4.,t));
 fog=mix(fog,vec3(.45,.556,.599),.67*smoothstep(15.,20.,t));
 haze*=1.-.29*pulse(0.,1.8,.45)-.25*pulse(18.,21.5,.67);
 if(z<.1)c=fog;
 c=mix(c,fog,haze);
 float snow=pulse(-.5,2.62,.45)*(.35+.38*fb(rd*3.+t*.55));
 c=mix(c,vec3(.393,.516,.603),snow);
 c=mix(c,vec3(.62,.7,.7),dust*.18*pulse(6.4,22.,1.5));
 if(t<8.){
  vec3 cloud=vec3(21.*t-4.,-2.7,1.34);
  vec3 e=vec3(10.,1.7,1.47);
  vec3 rel=(cloud-eye)/e;
  vec3 D=rd/e;
  float travel=clamp(dot(rel,D)/dot(D,D),.1,depth);
  vec3 d=travel*D-rel;
  float swirl=fb((eye+rd*travel-cloud)*.69+t*1.3);
  float steam=exp(-dot(d,d)*.67)*sat(.55+swirl*1.63);
  c=mix(c,vec3(.65,.709,.722),steam*.87);
  if(t<3.2){
   float k=pulse(.45,2.86,.48);
   float pool=exp(-sq((p.x-303.)*.003)-sq((p.y-228.)*.014));
   c+=vec3(.003,.069,.124)*pool*k;
   c+=vec3(.008,.206,.301)*exp(-length((p-spot+vec2(268.,-18.))*vec2(.35,1.))*.105)*k;
  }
 }
 if(t<5.){
  vec2 g=p-spot;
  float size=mix(97.,16.,smoothstep(.95,3.2,t));
  float flare=exp(-length(g*vec2(.8,1.3))/size);
  float cone=exp(-abs(g.y-.28*g.x)/(9.+max(g.x,0.)*.19))*smoothstep(-21.,14.,g.x)*exp(-abs(g.x)/230.);
  c+=vec3(.65,.76,.95)*.36*flare+sunColor*(.33*flare+.34*cone+.13*exp(-abs(g.y)*.08-abs(g.x)*.004))*smoothstep(4.6,2.3,t)*(1.-pulse(2.865,3.38,.087));
  c+=vec3(.04,.22,.32)*exp(-distance(p,spot-vec2(223,3))*.029)*smoothstep(3.6,1.4,t);
  c+=vec3(.22,.26,.3)*smoothstep(2.7,.2,t)*exp(-abs(p.x-242.)*.007)*smoothstep(165.,240.,p.y);
 }
 if(t>6.5&&t<22.6){
  float fume=pulse(18.1,21.14,.65)*(.29+.34*fb(rd*4.+t));
  c=mix(c,vec3(.53,.639,.65),fume);
  float ice=pulse(7.4,17.9,.6)*smoothstep(259.,48.,depth);
  float m=fb(rd*4.+t*.73);
  c=mix(c,vec3(.327,.481,.567)+.51*m,ice*sat(.18+.46*m));
  if(t>15.1&&t<18.2){
   float u=pulse(15.52,17.96,.22)*exp(-sq((p.x-353.)/72.)-sq((p.y-151.)/92.));
   c=mix(c,vec3(.51,.58,.603),u*sat(.54+fb(rd*15.+vec3(0,t*.79,0))));
  }
  float cloud=pulse(7.17,7.53,.14)+pulse(10.39,10.77,.23)+pulse(16.09,17.83,.42);
  float n=fb(rd*8.+vec3(t*1.05,0.,t));
  float w=exp(-sq((p.x-345.)/144.)-sq((p.y-174.)/99.));
  c=mix(c,vec3(.62,.69,.72)+.14*n,sat(cloud*(.30+.68*n)*(.49+.79*w)+.24*dust));
  for(int i=0;i<3;i++){
   vec2 delta=p-vec2(304,85);
   float rad=length(delta);
   float r=log(24.+rad);
   vec2 sector=vec2(atan(delta.y,delta.x)*32.,(r-t*float(i+3)*.53)*10.);
   vec2 cell=floor(sector);
   if(hash(cell)>.9){
    vec2 a=fract(sector)-.5;
    c+=.31*vec3(1.)*exp(-sq(a.x*63.)-sq(a.y*5.))*smoothstep(55.,213.,rad);
   }
  }
 }
 if(t>21.){
  float n=fb(rd*3.+vec3(t*.37,t*.46,1.));
  float fade=smoothstep(21.45,23.45,t+.83*n);
  c=mix(c,vec3(.366,.481,.526)+.39*n+.088*fb(rd*11.+vec3(0,0,t*.56)),fade);
 }
 return c;
}
float plumeDensity(vec3 x){
 float a=atan(x.y,x.x);
 float r=length(x.xy);
 float y=x.z+8.*sin(a*7.)+6.*cos(a*17.);
 float ridge=120.+5.*cos(11.*a)+8.*sin(8.*a)+.14*x.z;
 vec3 v=x*.082-vec3(.35,.19,1.)*t*.53;
 float main=length(vec2((r-ridge)/34.,54./52.-y/52.));
 if(main>1.64)return 0.;
 float f=fb(v*.73+noise(v*.4)*.51);
 float h=.16*sin(a*18.+y*.024)+.09*sin(9.*a-2.);
 return sat((.82-main+1.29*f+h)*2.68);
}
vec3 engine(vec3 rd,vec3 c,float depth,vec2 p){
 vec3 col=vec3(0.);
 float transmit=1.;
 float last=depth>0.?depth/(-dot(rd,world[2].xyz)):600.;
 vec3 pt=eye-rd*((eye.z+10.)/rd.z);
 if(depth<.01){
  float ground=fb(pt*.018)+.46*fb(pt*.091);
  c=vec3(.39,.447,.42)+ground*.28+vec3(.18,.2,.21)*smoothstep(.18,.32,ground);
 }
 float dist=clamp((eye.z-137.)/max(.01,-rd.z),0.,last);
 float jitter=hash(gl_FragCoord.xy+fract(t*11.))-.5;
 dist+=jitter*1.53;
 vec3 sunDir=normalize(vec3(.34,.62,.73));
 for(int i=0;i<115&&dist<last&&transmit>.014;i++){
  vec3 x=eye+rd*dist;
  if(x.z< -13.)break;
  float r=length(x.xy);
  float stepSize=1.72;
  float rho=plumeDensity(x);
  if(rho>.001){
   float shadow=plumeDensity(x+sunDir*6.)+.68*plumeDensity(x+sunDir*14.);
   float sunlit=exp(-2.7*shadow);
   float inside=sat((146.-r)*.023);
   float top=sat((x.z-28.)/90.);
   vec3 fill=mix(vec3(.07,.132,.182),vec3(.228,.276,.317),top);
   vec3 bounced=vec3(.25,.223,.25)*sq(inside)*(.34+.66*top);
   vec3 tint=fill+vec3(.326,.343,.346)*sunlit+bounced;
   float alpha=1.-exp(-rho*.48*stepSize);
   col+=transmit*alpha*tint;
   transmit*=1.-alpha;
  }else stepSize=2.37;
  if(r<102.&&x.z>4.){
   vec3 uvw=vec3(x.xy*.21,x.z*.023-t*1.12);
   float noise1=noise(uvw)+noise(uvw*3.4)*.51;
   float intensity=exp(-sq((r-70.)/32.))*.0036+.008*exp(-sq(r*.046));
   intensity+=.029*exp(-sq((r-95.)/4.))*exp(-x.z*.023);
   vec3 heat=mix(vec3(1.,.348,.12),vec3(.52,.458,.678),smoothstep(28.,101.,x.z));
   col+=transmit*stepSize*heat*(intensity+.001)*sq(noise1)*(.6+.33*noise(uvw*.46));
  }
  dist+=stepSize;
 }
 c=c*transmit+col;
 float start=smoothstep(25.,26.85,t);
 c=mix(c,c*vec3(.848,.902,.94),start);
 float fall=fb(vec3(rd*3.+vec3(t*.37,t*.46,1.)));
 float fog=smoothstep(27.41,25.48,t+fall*1.22);
 vec3 tint=mix(vec3(.366,.481,.526),vec3(.61,.676,.68),smoothstep(23.93,25.95,t));
 tint+=fall*.39+.088*fb(rd*11.+vec3(0,0,t*.56));
 float furnace=smoothstep(24.5,25.57,t)*smoothstep(27.2,25.98,t);
 tint+=vec3(.25,.23,.24)*exp(-sq((p.x-290.)*.005)-sq(p.y*.005))*furnace;
 c=mix(c,tint,fog);
 c-=pulse(24.25,26.12,.46)*vec3(.105,.078,.056)*smoothstep(42.,190.,p.y);
 float beam=smoothstep(24.85,26.,t);
 float f=.49+fb(vec3((p.x-300.)*.138,p.y*.002+t*.5,.03*t));
 float curtain=exp(-sq((p.x-292.-18.*sin(t))*.006))*smoothstep(190.,0.,p.y);
 vec3 rays=vec3(.31,.176,.231)*exp(-sq((p.x-362.)*.012))*f*beam;
 c+=(rays+vec3(.43,.45,.49)*furnace*curtain)*smoothstep(223.,33.,p.y)*(.4+.6*transmit);
 float g=fb(vec3((p.x-320.)*.171,uv.y*.32+t*.86,.74));
 float flow=(.56+g)*smoothstep(24.98,26.32,t)*smoothstep(214.,42.,p.y);
 float threads=.6+fb(vec3(p.x*.42,p.y*.004+t*2.,t*.12));
 c+=flow*vec3(.532,.411,.422)*smoothstep(220.,95.,abs(p.x-320.))*transmit*(.45+.75*threads);
 c+=flow*vec3(.62,.385,.255)*exp(-sq((p.x-354.+.096*p.y)*.036))*smoothstep(249.,128.,p.y);
 float flare=exp(-sq((p.x-344.-.07*p.y)*.016))*smoothstep(266.,34.,p.y)*transmit;
 c=mix(c,vec3(.911,.812,.742)+.17*g,flare*beam*(.45+.51*threads));
 c=mix(c,vec3(.643,.614,.687)+fall*.3,transmit*.24*beam);
 c+=transmit*beam*threads*vec3(.214,.138,.103)*exp(-sq((p.x-356.-.055*p.y)/6.));
 c+=transmit*beam*vec3(.138,.079,.065)*exp(-sq((p.x-317.+.039*p.y)/7.));
 c+=vec3(.51,.121,.027)*smoothstep(28.98,29.51,t)*exp(-sq((p.x-332.)*.006));
 return c;
}
void main(){
 vec2 p=vec2(uv.x,1.-uv.y)*vec2(640,250.66667);
 vec3 rd=normalize(mat3(world)*vec3((uv-.5)*vec2(640,250.66667)/480.,-1));
 vec4 a=texture(surface,uv);
 vec3 c=t<24.?vec3(.6,.72,.77):t<29.53?vec3(.4,.5,.51):planet(p,rd);
 if(a.a>0.)c=a.rgb;
#if FLAT
 if(t>29.2&&t<29.79&&abs(p.x-349.)<440.*smoothstep(.31,.0,abs(t-29.53)))c=vec3(.83,.98,1);
#else
 if(t<24.||a.a>0.)c=fogged(c,rd,p,a.a);
 if(t>=24.&&t<29.53)c=engine(rd,c,a.a,p);
 if(t>29.1&&t<30.)c=mix(c,vec3(.856,.912,.88)+vec3(.12,.12,.16)*exp(-sq((p.x-341.)*.006)),exp(-sq((t-29.535)*7.)));
 if(t>39.){
  vec2 delta=p-sun;
  float l=length(delta);
  float k=smoothstep(39.7,40.2,t)*(a.a>0.?.19:1.)*(1.-.89*pulse(46.1,49.74,.8));
  vec2 glow=p-sun;
  c+=pulse(50.,56.,.65)*vec3(.09,.12,.18)*exp(-length(glow-vec2(41.,3.))*.083);
  float mist=fb(vec3(p*.016,t*.02));
  c+=pulse(37.,40.,1.7)*vec3(.109,.191,.222)*max(0.,mist+.28)*exp(-sq((p.x-232.)*.006));
  c+=k*vec3(.918,.931,.724)*(exp(-sq(l/7.))+.37*exp(-l/17.)+.16*exp(-l/57.)+.17*exp(-abs(delta.y)*.49-abs(delta.x)*.023));
  c+=pulse(46.,54.2,1.6)*vec3(.218,.236,.262)*exp(-length(p-vec2(645,2))/137.);
 }
#endif
 color=vec4(c,1)*weight;
}
// PASS
in vec2 uv;
out vec4 color;
void main(){
 vec3 c=texture(beauty,uv).rgb;
#if !FLAT
 vec3 glow=vec3(0.);
 for(int i=2;i<8;i++){
  vec3 v=textureLod(beauty,uv,float(i)).rgb;
  glow+=.049*v+.12*max(v-.74,0.);
 }
 c=.75*c+glow+.06*textureLod(beauty,uv,1.).rgb;
 float space=smoothstep(43.,49.,t);
 c+=space*vec3(.015,.027,.032)*smoothstep(.15,.66,c.g);
 if(t<22.9)c+=vec3(.017,.023,.023)*smoothstep(.23,.78,c.g);
 c*=mix(vec3(1.),vec3(1.037,1.021,.957),.81*smoothstep(24.,22.,t));
 c=mix(c,c*vec3(.947,.942,.916),pulse(24.,39.,1.1));
 if(t<22.9)c=(c-.49)*1.067+.49+vec3(.0,.003,.018)*pulse(2.,22.,1.5);
 c*=1.035-.25*dot(uv-.5,uv-.5);
 c+=vec3(.014,.015,.014);
 c=min(c,.72)+(1.-exp(-max(c-.72,0.)*3.85))*.266;
 c*=vec3(.973,1.,.988);
 c+=.012*(hash(gl_FragCoord.xy+fract(t*13.))-.5);
 if(t>=42.9){
  c=mix(c,vec3(dot(c,vec3(.24,.58,.18))),.185);
  c+=pulse(43.14,43.52,.15)*vec3(.17,.267,.47)*exp(-distance(uv,vec2(.313,.43))*15.);
 }
 if(t>=49.04){
  vec2 p=vec2(uv.x,1.-uv.y)*vec2(1920.,752.);
  float bar=step(192.,p.x)*step(p.x,205.)*step(514.,p.y)*step(p.y,599.);
  vec2 coord=(p-vec2(219.,506.))/vec2(640.,100.);
  float mask=texture(title,clamp(coord,0.,1.)).r;
  vec3 caption=mix(mix(c,vec3(.86,.007,.016),bar),vec3(.927,.954,.879),mask);
  c=mix(c,caption,smoothstep(49.04,49.25,t));
 }
#endif
 color=vec4(c,1);
}
// PASS
out vec2 local;
flat out vec4 params;
void main(){
 int id=gl_VertexID/6,v=gl_VertexID%6;
 vec2 corner=vec2(v==0||v==3||v==5?-1.:1.,v==0||v==1||v==3?0.:1.);
 vec2 h=vec2(hash(vec2(id,6)),hash(vec2(id,3)));
 vec2 xy=(h-.5)*vec2(1.05,1.12)+vec2(-.12,.255);
 vec3 pos=normalize(vec3(xy,sqrt(max(.0001,1.-dot(xy,xy)))));
 float facing=dot(pos,eye*.001-pos);
 float ht=mix(35.,13.,smoothstep(34.,38.,t))*(.7+.5*hash(h*13.));
 vec4 a=view*vec4(pos*1000.,1),b=view*vec4(pos*(1000.+ht),1);
 if(a.w<5.||b.w<2.||facing<-.018||abs(a.x)>a.w*1.4){
  gl_Position=vec4(2);gl_Position.w=1;return;
 }
 vec2 A=a.xy/a.w*vec2(320,125.333),B=b.xy/b.w*vec2(320,125.333);
 vec2 U=normalize(B-A),R=vec2(U.y,-U.x);
 B=mix(B,A+vec2(-.04,1.)*max(length(B-A),106.),smoothstep(33.,35.,t)*smoothstep(37.85,35.,t)*.78);U=normalize(B-A);R=vec2(U.y,-U.x);float l=length(B-A),r=clamp(110./a.w,.42,3.4);
 float w=FLAT==1?max(.83,r):r*22.;
 local=vec2(w*corner.x,mix(-w,l+w,corner.y));
 gl_Position=vec4((A+local.x*R+local.y*U)/vec2(320,125.333),0.,1.);
 params=vec4(l,r,smoothstep(-.02,.014,facing)*smoothstep(39.59,37.01,t),h.x);params.z*=mix(smoothstep(32.,35.,t),1.,id<600?1.:smoothstep(.0,.015,facing));
}
// PASS
in vec2 local;
flat in vec4 params;
out vec4 color;
void main(){
 float r=params.y,l=params.x,y=local.y/r,x=abs(local.x/r);
 float k=sat(1.-local.y/l);
 vec3 c=vec3(.22,.66,.85)*float(local.y>=0.&&local.y<l);
#if !FLAT
 float core=mix(.13,1.,smoothstep(31.4,34.8,t))*exp(-x*x*1.87)+.22*exp(-x*.32);
 float flash=exp(-.23*length(vec2(x,y)))*smoothstep(32.,35.,t);
 c=(vec3(.31,.683,.739)*core+vec3(.015,.229,.49)*exp(-x*.236))*smoothstep(-2.,1.,y)*sqrt(k)+vec3(.37,.91,1.)*flash;
 c*=mix(.409,.776,params.w)*(.24+.76*smoothstep(.0,.88,r))*smoothstep(30.,30.98,t);
 c*=mix(.61,1.,smoothstep(33.,35.,t));
 c*=1.-.67*exp(-sq((gl_FragCoord.x/SIZE.x-.5)*29.))*pulse(31.,36.,1.1);
 c*=1.-.39*smoothstep(.51,.94,gl_FragCoord.y/SIZE.y)*pulse(32.3,34.43,.94);
 c*=1.-.82*smoothstep(36.7,38.52,t)*smoothstep(.38,.8,gl_FragCoord.y/SIZE.y);
#endif
 color=vec4(c*weight*params.z,0.);
}

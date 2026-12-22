// FIRST LIGHT • alpine terrain in kilometres
#include <metal_stdlib>
using namespace metal;
struct Frame { int w,h,index,scene; float t,dt,quality,exposure; };
typedef float3 V; typedef float2 P; typedef texture3d<float,access::sample> Tex;
constant float PI=3.14159265f;
constant V honey=V(1.0,.53,.21),ice=V(.22,.58,.80),pale=V(1,.84,.64);
constexpr sampler ns(coord::normalized,address::repeat,filter::linear);
float noise(Tex n,V p){return n.sample(ns,(p+.5f)/128.f,level(0)).r;}
float sm(Tex n,V p){V f=fract(p);return noise(n,floor(p)+f*f*(3.-2.*f));}
float hash(P p){V p3=fract(p.xyx*V(.1031,.1030,.0973));p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
P rot(P p,float a){float c=cos(a),s=sin(a);return P(c*p.x-s*p.y,s*p.x+c*p.y);}
float sq(float x){return x*x;}
float sat(float x){return saturate(x);}
float ss(float a,float b,float x){float k=sat((x-a)/(b-a));return k*k*(3.-2.*k);}
float powp(float x,float k){return pow(max(.0000001,x),k);}
V spin(V p){return V(.00*p.x+.8*p.y+.6*p.z,-.8*p.x+.36*p.y-.48*p.z,-.6*p.x-.48*p.y+.64*p.z);}
float fractal(Tex n,V p,int oct=6,float gain=.51){
 float r=0.,a=.5;for(int i=0;i<oct;i++){r+=a*(sm(n,p)-.5);p=spin(p)*2.045+V(7.7,3.5,9.4);a*=gain;}return r;
}
typedef texture2d<float,access::sample> Field;
constexpr sampler mapSampler(coord::normalized,address::clamp_to_edge,filter::linear);
P rockUV(P p){return (p+P(9,2))/18.;}
P pineUV(P p){return (p+P(2.85,.8))/5.7;}
float rockH(Field rock,P p){return rock.sample(mapSampler,rockUV(p),level(0)).x;}
float4 plants(Field pine,P p){return pine.sample(mapSampler,pineUV(p),level(0));}
float hill(P p,P c,P span,float a, float h){
 P v=rot(p-c,a)/span;
 return h*exp(-dot(v,v));
}
float peak(P p,P c,P span,float h,float a){
 P v=rot(p-c,a)/span;
 float len=max(abs(v.x)*.76+abs(v.y*.19),max(abs(v.y)*.89,abs(v.x+v.y)*.61));
 return h*powp(1.-len,1.28);
}
float ridgeField(Tex n,P p){
 float v=0.,a=.58,weight=1.;
 for(int i=0;i<10;i++){
  float f=1.-abs(2.*sm(n,V(p,35.3+2.1*i))-1.);
  float d=f*f*weight;
  v+=a*d;
  weight=mix(.58,1.,ss(.0,.65,d));a*=.505;p=rot(p,1.07)*2.08;
 }
 return v;
}
float surface(Tex n,P p){
 P q=p+.73*P(fractal(n,V(p*.82,3.98),6,.55),fractal(n,V(p*.93,12.1),6,.53));
 float r=ridgeField(n,q*1.27);
 float f=fractal(n,V(p*1.45,46.2),8,.55);
 // Angular massif, satellite horns and a glacial saddle.
 float h=peak(q,P(-.48,9.3),P(3.47,3.31),3.37,.36);
 h=max(h,peak(q,P(-2.14,9.48),P(2.86,2.98),2.52,-.65));
 h=max(h,peak(q,P(1.91,9.15),P(2.66,3.18),2.83,-.31));
 h=max(h,peak(q,P(3.12,7.71),P(2.18,3.03),2.05,.8));
 h=max(h,peak(q,P(-3.22,7.12),P(2.13,2.87),2.04,-.28));
 float foot=.45+.32*ss(4.1,9.5,p.y);
 float far=ss(7.5,11.1,p.y)*(.63+1.66*r+.83*f);
 float alpine=max(far,h*.905+foot+.49*(r-.44)+f*.28);
 float wall=ss(.48,3.88,abs(q.x-.51*sin(q.y*1.04)))*(.42+1.12*r+.54*f);
 float farline=ss(3.86,7.42,q.y);
 float mass=max(alpine*farline,wall*ss(1.75,4.8,q.y));
 mass=max(mass,.63*hill(q,P(-1.49,4.82),P(1.55,.66),-.45,1.)*(.73+.48*r));
 mass=max(mass,.71*hill(q,P(1.64,5.37),P(1.30,.57),.34,1.)*(.73+.42*r));
 // Near banks, lateral moraines, spits.
 P b=p+P(.147,.21)*P(fractal(n,V(p*3.43,10.2),6),fractal(n,V(p*3.15,2.1),6));
 float small=fractal(n,V(p*10.,16.),7,.54);
 float bank=.68*hill(b,P(-1.25,1.86),P(.69,1.59),-.33,1.);
 bank+=hill(b,P(1.27,2.55),P(.65,1.37),.55,.54);
 bank+=hill(b,P(-1.6,4.47),P(1.56,.79),.21,.48);
 bank+=hill(b,P(1.82,5.34),P(1.29,1.19),.4,.42);
 bank+=hill(b,P(1.04,.22),P(.45,.84),-.9,.233);
 bank+=hill(b,P(-.51,1.43),P(.42,.11),.29,.064);
 bank+=hill(b,P(.71,1.07),P(.24,.15),-.24,.085);
 bank*=.83+.32*r+.24*f+.12*small;
 bank+=.019*small+.009*f+.005*fractal(n,V(p*65.,3.),4);
 float center=.091+.17*sin(b.y*2.01)-.27*ss(.97,1.76,b.y)+.032*small;
 float width=.52+.11*sin(b.y*3.4)+.33*ss(1.65,2.73,b.y)-.216*exp(-sq((b.y-1.23)/.221));
 float valley=ss(width-.15,width+.54,abs(b.x-center));
 float c=bank*valley;
 c+=hill(b,P(.52,1.41),P(.57,.175),-.47,.101);
 c+=hill(b,P(-.44,2.22),P(.39,.086),.24,.097);
 c+=hill(b,P(-.173,2.62),P(.087,.057),-.3,.099);
 c+=.02*small+.018*f;
 // Glacial horn: exposed slabs lean away from the lake. Ridge notches and tilted joint sets.
 if(p.x>.04&&p.x<2.36&&p.y>.64&&p.y<3.68){
  float rift=fractal(n,V(3.9*p.x,4.2*p.y,13.63),6,.56);
  P u=p+.126*P(rift,fractal(n,V(2.2*p,3.15),5,.59));
  float cut=fractal(n,V(u*P(31.,18.),3.),6,.61);
  float x=u.x,z=u.y;
  float face=max(.242+abs(z-1.397)*.566,.143+(1.20-z)*1.12);
  float b1=min((x-face)*2.14,.61-.94*abs(x-.53)-.71*abs(z-1.54));
  float b2=min((x-(.296+abs(z-1.879)*.394))*2.81,.875-.89*abs(x-.687)-1.19*abs(z-1.89));
  float b3=min((x-(.40+abs(z-2.35)*.366))*2.37,1.037-.92*abs(x-.837)-1.11*abs(z-2.36));
  float h=max(b1,max(b2,b3));
  float tooth1=min((x-.27-.74*abs(z-1.66))*1.87,.75-2.39*abs(z-1.72)-1.5*abs(x-.721));
  float tooth2=min((x-.34-1.06*abs(z-2.04))*2.68,.966-2.58*abs(z-2.11)-1.3*abs(x-.739));
  h=max(h,max(tooth1,tooth2));
  P ch=P(x-.31*z,z+.45*x);
  float flake=sm(n,V(ch*P(2.6,18.),3.3))+.43*sm(n,V(ch*P(11.6,46.),44.3))-.73;
  h+=.21*rift+.063*cut+.096*(ridgeField(n,p*9.3)-.4)+.146*flake;
  float hinge=ch.y-.19*x+.07*cut;
  float ledge=ss(.06,.76,fract(x*12.9-z*3.7+.52*rift+.144*cut));
  h+=.063*ss(.1,.87,fract(hinge*6.9))+.015*ss(.08,.7,fract(ch.y*24.))+.029*ledge;
  h-=.073*powp(ss(.47,.0,abs(fract(hinge*4.)-.45)),3.);
  h+=.085*cut-.072;
  h=min(h,min((z-.99)*1.98,(3.42-z)*1.86));
  h=min(h,.94-.72*abs(x-.98)-.13*abs(z-1.9)+.153*rift+.077*cut+.058*(ridgeField(n,p*4.)-.4));
  float skirt=.162*hill(u,P(.46,1.57),P(.26,.44),-.52,1.)*(.882+.32*rift+.15*cut);
  c=max(max(c,h),skirt);

 }
 return max(mass,c)-.069;
}
kernel void terrain(uint2 id[[thread_position_in_grid]],Tex n[[texture(0)]], texture2d<float,access::write> rock[[texture(1)]]){
 P p=(P(id)+.5)/rock.get_width()*18.-P(9,2);
 rock.write(float4(surface(n,p),0,0,0),id);
}
kernel void plant(uint2 id[[thread_position_in_grid]],Tex n[[texture(0)]],Field rock[[texture(1)]],texture2d<float,access::write> pine[[texture(2)]]){
 P p=(P(id)+.5)/pine.get_width()*5.7-P(2.85,.8);
 float base=rockH(rock,p);float4 result=float4(base,0,0,0);
 if(base>-.012&&base<.88){
  // Stable tree crowns in staggered plots. Some groupings turn gold near treeline.
  float d=.0048;P ip=floor(p/d);
  for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++){
   P tile=ip+P(x,z);
   float k=hash(tile+13.9);
   P c=(tile+.12+.76*P(hash(tile),hash(tile+23.25)))*d;
   float a=rockH(rock,c);
   if(a<.002||a>.83)continue;
   if(c.x>.07&&c.x<1.9&&c.y>.94&&c.y<3.43&&length(P(rockH(rock,c+P(.002,0))-a,rockH(rock,c+P(0,.002))-a))>.00176)continue;
   if(c.x>.07&&c.x<1.9&&c.y>.94&&c.y<3.43&&a>.114){
    P diag=P(.011,.011);
    if(max(abs(rockH(rock,c+diag)-rockH(rock,c-diag)),abs(rockH(rock,c+P(.011,-.011))-rockH(rock,c+P(-.011,.011))))>.024)continue;
   }
   float lush=sm(n,V(c*7.1,4.8))+.48*(noise(n,V(c*33.,22.2))-.48);
   if(lush<.10+.83*ss(.46,.84,a)+k*.13)continue;
   float size=(.007+.015*k)*(.76+lush*.47)*ss(-.004,.005,a);
   float radial=length(p-c);
   float edge=1.-radial/(size*(.167+.068*hash(tile-3.2))*(.75+.51*hash(P(id)+12.)));
   float ht=a+size*(.112+.87*edge)+.0045*(hash(P(id))-.5);
   if(ht>result.x&&edge>0.&&a<.722+.113*lush){
    float gold=ss(.559,.798,sm(n,V(c*9.,63.))+FF_GOLD_BIAS+.245*(hash(tile)-.46));
    result=float4(ht,.2+.75*edge,gold,.28+.72*hash(tile-7.4));
   }
  }
 }
 pine.write(result,id);
}
float fieldH(Field rock,Field pine,P p,bool woods){
 float y=rockH(rock,p);
 if(woods&&p.y<4.89&&p.y>-.798&&abs(p.x)<2.84)y=max(y,plants(pine,p).x);
 return y;
}
float trace(Field rock,Field pine,V eye,V d,float limit,bool woods){
 float f=.002,prev=0.;
 for(int i=0;i<390;i++){
  V p=eye+d*f;
  if(f>=limit||p.y>4.55||p.z>15.8||abs(p.x)>8.9)break;
  float base=rockH(rock,p.xz);
  float dh=p.y-base;
  bool close=woods&&p.z<4.89&&p.z>-.79&&abs(p.x)<2.84;
  if(close&&dh<.054)dh=min(dh,p.y-plants(pine,p.xz).x);
  if(dh<.00007){
   float lo=prev,hi=f;
   for(int j=0;j<7;j++){
    float m=(lo+hi)*.5;V q=eye+d*m;
    if(q.y>fieldH(rock,pine,q.xz,woods))lo=m;else hi=m;
   }
   return hi;
  }
  prev=f;
  float step=dh*.22;
  if(close)step=dh>.060?(.43*(dh-.025)):(base<-.004?.65*dh:.118*dh);
  if(p.x>.0&&p.x<1.52&&p.z>.54&&p.z<3.46)step=min(step,dh*.129);
  if(i>182)step=max(step,.006+.0041*f);
  if(i>304)step=max(.042+.009*f,step);
  f+=max(.0009+f*.00048,step);
 }
 return 100.;
}
float shadow(Field rock,Field pine,V p,V l,bool trees){
 float s=.0028,v=1.;
 for(int i=0;i<43;i++){
  V a=p+l*s;
  float h=a.y-fieldH(rock,pine,a.xz,trees&&s<.42);
  v=min(v,ss(-s*.022,.001+s*.047,h));
  if(v<.001||a.y>4.5||abs(a.x)>8.83||s>7.)break;
  s=s*1.182+.002;
 }
 return v;
}

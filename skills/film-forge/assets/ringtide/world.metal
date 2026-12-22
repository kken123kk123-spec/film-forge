// RINGTIDE • an imagined ocean moon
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
V stars(Tex n,V d,float res){
 P z=d.xy/max(.16,d.z);
 float gas=fractal(n,V(rot(z,-.86)*P(1.8,5),.87),7,.55);
 V neb=V(.003,.009,.017)+mix(V(.06,.14,.19),V(.17,.082,.046),ss(-.2,.1,fractal(n,d*6.)))*powp(ss(-.23,.52,gas),3.)*.46;
 for(int i=0;i<4;++i){
  float f=38.*pow(2.17f,float(i));P p=z*f+37.2;P id=floor(p);
  float a=hash(id);P o=P(hash(id+34.5),hash(id-17.1));float r=length(fract(p)-.15-.7*o)/f;
  float bright=pow(a,22.);
  float s=max(.00041+bright*.00029,.56/res);
  V star=mix(V(.48,.72,1),V(1,.8,.54),o.x);
  neb+=star*(exp(-sq(r/s)*2)+.045*exp(-r/s*.58))*bright*(i==0?4.7:i==1?1.35:i==2?.53:.19)*min(1.,sq(res/1150.));
 }
 return neb;
}
float lineN(Tex n,float h){return noise(n,V(h,38.2,15.));}
float rings(Tex n,float r,float spread){
 float a=lineN(n,r*7.),b=lineN(n,r*58.),c=lineN(n,r*230.),d=lineN(n,r*712.);
 float shape=.22+.68*ss(1.28,1.6,r)-.45*ss(1.71,1.745,r)+.47*ss(1.84,1.858,r)-.32*ss(2.02,2.15,r);
 float fine=mix(.5,c,ss(.014,.002,spread))+.68*(d-.5)*ss(.006,.0005,spread);
 float den=sat(shape*(.67+.50*a+.50*(b-.5)+.82*(fine-.5)));
 den*=ss(1.22,1.36,r)*ss(2.42,2.378,r);
 den*=1.-.94*ss(1.736,1.746,r)*ss(1.823,1.804,r);
 den*=1.-.95*ss(2.072,2.080,r)*ss(2.144,2.133,r);
 den*=1.-.70*ss(.009,.004,abs(r-2.289));
 return den+.17*ss(.024,.005,abs(r-2.47))+.14*ss(.018,.002,abs(r-2.52))+.20*ss(.05,.005,abs(r-1.18));
}
V bands(Tex n,V p,float t){
 P rz=rot(p.xz,t*.04);p.xz=rz;
 V u=p*V(4.,19.,4.);
 float j=fractal(n,p*8.+V(0,0,.6),5);
 u.y+=j*.61+.09*sin(21.*p.x+3.*p.y);
 u.x+=1.48*sin(38.*p.y+.5*j);
 float curl=fractal(n,u+3.,6,.58);
 u+=V(2.2,.72,1.8)*curl;
 float cloud=fractal(n,u*V(1.8,3.,1.8),7,.61);
 float y=p.y+.018*j+.011*curl+.008*cloud;
 float f=lineN(n,y*36.)*.58+lineN(n,y*11.)*.42+cloud*.45;

 V base=mix(V(.052,.145,.185),V(.135,.26,.294),ss(.15,.44,f));
 base=mix(base,V(.86,.491,.22),ss(.414,.57,f));
 base=mix(base,V(1.05,.91,.7),ss(.54,.72,f));
 float fil=fractal(n,u*V(5.,10.,5.),5,.63);
 return base*(.52+.62*lineN(n,209.*y)+.35*lineN(n,529.*y)+.58*fil)*(.95+.45*cloud);
}
// Orthonormal frame around the direction to the planet. All lengths in planetary radii.
V systemView(Tex n,V ray,V center,float dist,float theta,float beta,V sunlight,V bg,float t,float res){
 V right=normalize(cross(V(0,1,0),center)),up=cross(center,right);
 V d=V(dot(ray,right),dot(ray,up),dot(ray,center));
 V l=normalize(sunlight);
 V axis=V(-sin(theta)*cos(beta),cos(theta)*cos(beta),-sin(beta));
 V O=V(0,0,-dist);
 float b=dist*d.z,r=length(d.xy)*dist;
 if(b<0.||r>2.85)return bg;
 float body=1e5;
 V col=bg;
 if(r<1.){
  float h=sqrt(max(.0,1.-r*r));body=b-h;V p=normalize(O+body*d);
  V u=V(p.x*cos(theta)+p.y*sin(theta),dot(p,axis),0);u.z=dot(p,cross(V(cos(theta),sin(theta),0),axis));
  float terminator=dot(p,l);float nl=sat(terminator);
  float hit=-dot(p,axis)/dot(axis,l);float shadow=1.;
  if(hit>0.)shadow=exp(-2.7*rings(n,length(p+l*hit),dist/res));
  V base=bands(n,u,t);
  V tint=mix(honey,V(1.,.925,.78),ss(-.06,.65,terminator));
  V dark=V(.004,.011,.019)+V(.012,.042,.073)*powp(1.-h,2.);
  col=base*(1.02*tint*powp(nl,.68)*shadow+dark*(.6+.4*u.y))+.002*ice;
  col+=V(.085,.24,.36)*powp(1.-h,2.7)*(.28+nl);
  col+=pale*3.*powp(1.-h,5.4)*ss(-.15,.58,terminator);
 }
 float rim=max(.0,r-1.);float sunward=ss(-.18,.91,dot(normalize(V(d.xy,.0001)),l));
 if(r>=1.)col+=((.08*ice+1.5*pale*sunward)*exp(-rim*110.)+.122*mix(ice,honey,sunward)*exp(-rim*11.))*(.22+sunward);
 float den=dot(d,axis);float tr=-dot(O,axis)/(den+.0000001);
 if(tr>0.&&tr<body){
  V p=O+tr*d;float rr=length(p);
  if(rr<2.56&&rr>1.1){
   float f=rings(n,rr,tr/(res*abs(den)));
   float shade=dot(l,p)<0.?ss(.974,1.035,length(cross(p,l))):1.;
   V mat=mix(V(.34,.15,.064),V(.95,.8,.61),.16+.55*lineN(n,rr*4.12)+f*.27);
   float strength=.75+.7*lineN(n,rr*135.)+.55*lineN(n,rr*521.);
   float phase=1.-dot(normalize(p),l);
   P flow=rot(P(dot(p,V(cos(theta),sin(theta),0)),dot(p,cross(V(cos(theta),sin(theta),0),axis))),t*.10);
   float grains=noise(n,V(flow*329.,3.13));
   strength*=1.+(.58*(grains-.5)+.14*(noise(n,V(flow*183.,3.))-.5))*ss(5.,1.25,tr);
   V rc=mat*(.24+.59*f)*strength*(.35+.41*phase)*shade+ice*.036;
   col=mix(col,rc,sat(f*1.12));
  }
 }
 return col;
}
V lens(P p,float g){
 float r=length(p);
 return g*((honey*.024/(.02+2.*r*r)+pale*.0034/(.00035+5.*r*r))+V(.7,.43,.21)*exp(-abs(p.y)*490.-abs(p.x)*4.));
}
V moon(Tex n,P ray,P ctr,float rad,float tm,V sun,V bg) {
 P x=(ray-ctr)/rad;float r=length(x); if(r>1.012)return bg;
 V p=normalize(V(x,-sqrt(max(0.,1.-r*r))));
 P rx=rot(p.xz,tm*.18);V b=V(rx.x,p.y,rx.y);
 float f=fractal(n,b*4.,7,.64);float j=fractal(n,b*14.,5,.65);
 V dx=normalize(cross(V(0,1,.001),p)),dy=cross(p,dx);
 V ax=V(dx.x*cos(tm*.18)-dx.z*sin(tm*.18),dx.y,dx.x*sin(tm*.18)+dx.z*cos(tm*.18));
 V ay=cross(b,ax);
 float dh=fractal(n,b*4.+ax*.017,7,.64)-f;
 float dv=fractal(n,b*4.+ay*.017,7,.64)-f;
 V norm=normalize(p+dx*dh*6.+dy*dv*6.);
 float a=powp(sat(dot(norm,sun)),1.15)*ss(-.18,.12,dot(p,sun));
 V col=V(.765,.617,.475)*(.52+1.4*f+.8*j)*(V(1.45,1.08,.72)*a+.021*ice)+ice*.009;
 col+=powp(sat(r),16.)*V(.39,.55,.62)*(.034+sat(dot(p,sun))*.45);
 return mix(bg,col,ss(1.002,.992,r+f*.009));
}

V orbit(Tex n,P uv,float t,float height,bool tail){
 float k=sat((t-10.)/6.);
 float m=sat((t-28.)*.25);
 float s=powp(k,1.82);
 float angle=tail?-.32+m*.08:.419-.39*s;
 float dist=tail?6.3+m*1.8:6.25-4.05*s;
 P ctr=tail?P(.06-.07*m,.11+.02*m):P(.58*s,.03*s);
 V ray=normalize(V(uv,1.0));
 V c=normalize(V(ctr,1.0));
 V sun=normalize(V(-.92,.16,.36-.09*s));
 V sp=stars(n,normalize(ray+V(.065*s,.012*s,0)),height);
 V col=systemView(n,ray,c,dist,angle,tail?.25:.272-.158*s,sun,sp,t,height);
 P glare=ctr+normalize(P(-.98,.19))/sqrt(dist*dist-1.);
 col+=lens(uv-glare,tail?.038:.056+.31*ss(.82,1.,k));
 if(!tail){
  col=moon(n,uv,P(.136-.19*k,-.189+.011*k),.011+.006*k,t,sun,col);
  float a=powp(k,2.3);
  col=moon(n,uv,P(-.187+.18*k+.62*a,-.235-.015*k+.32*a),.028+.097*a,t,sun,col);
 }else col=moon(n,uv,P(-.19+.048*m,-.079+.019*m),.018,t,sun,col);
 return col;
}

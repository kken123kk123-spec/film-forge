// Sand sea. Coordinates are metres, +Y up, +Z into the shot.
#include <metal_stdlib>
using namespace metal;
struct Frame { int w,h,index,samples; float t,dt,exposure; };
using V = float3;
using P = float2;
using Tex = texture3d<float,access::sample>;
constexpr sampler ns(coord::normalized,address::repeat,filter::nearest);
float noise(Tex n,P x,float z=3.) {
    P u = fract(x);
    u = u*u*(3.-2.*u);
    V pos = V(floor(x)+.5,z+.5)/128.;
    V ex = V(1./128.,0.,0.);
    float a=n.sample(ns,pos,level(0)).r;
    float b=n.sample(ns,pos+ex,level(0)).r;
    float c=n.sample(ns,pos+ex.yxz,level(0)).r;
    float d=n.sample(ns,pos+ex+ex.yxz,level(0)).r;
    return mix(mix(a,b,u.x),mix(c,d,u.x),u.y)-.5;
}
float hash(P p) {
    V q=fract(p.xyx*V(.1031,.1030,.0973));
    q += dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float sq(float x) {return x*x;}
float blend(float a, float b, float radius) {
    float h = max(radius-abs(a-b),0.);
    return max(a,b)+h*h*.25/radius;
}
P crest(float z) {
    float x = 3.55*sin(z*.149+2.1)+2.8*sin(.073*z-2.)+.24*sin(.355*z+2.8);
    float y = 21.9 + 1.28*sin(.098*z-2.7) + .36*sin(.20*z+2.) + 1.9*sin(.059*z+1.24);
    return P(x,y);
}
float foreground(Tex n,P p) {
    P c = crest(p.y);
    float x = p.x - c.x + .18*noise(n,p*.41,2.) + .035*noise(n,p*1.9,9.);
    float h = c.y + .19*noise(n,p*.178) + .041*noise(n,p*.75);
    h -= .006*sq(max(p.y-39.,0.));
    float left = .28*x + .10*x*sin(.25*x+.07*p.y+1.);
    float right = -.612*x + .076*x*sin(.19*x-.19*p.y+2.);
    return h + min(left,right);
}
float dunes(Tex n,P p) {
    P q = p * P(.023,.026);
    float a = noise(n,q*.86,23.);
    float b = noise(n,q*1.46,40.);
    float c = noise(n,q*2.57,36.);
    float z = p.y + b*21.+c*4.;
    float x = p.x + 23.*a + 8.*b - 2.7*c + z*.68;
    float s = fract(x*.023+.19);
    float w = min(s/.35,(1.-s)/.65);
    float rise = 1.-w*(1.66-.66*w);
    float h = (7.+2.4*a + 3.*c)*rise + 8.*noise(n,q*.55,75.) + 3.2*b+1.6*c;
    h += smoothstep(84.,235.,p.y)*(14.*noise(n,q*.30,16.) + 5.*noise(n,q*.64,96.));
    h += 9.1 + 5.*smoothstep(60.,460.,p.y);
    float f = smoothstep(21.,60.,p.y);
    h -= (1.-f)*max(0., 13.-abs(p.x)*.19);
    return h;
}
float land(Tex n, P p) {
    float h=dunes(n,p);
    if(p.y<91. && abs(p.x)<75.) h=blend(h,foreground(n,p),6.);
    return h;
}
// Penumbra from the angular radius of the sun.
float shadow(Tex n,V p, V L) {
    float t=.18, v=1.;
    for(int j=0;j<54;++j) {
        V s=p+L*t;
        float d=s.y-land(n,s.xz);
        v=min(v,.5+(d+.013)/(.013*t));
        if(v<0. || s.y>44.) break;
        t+=max(.06+.053*t,d*.76);
    }
    return saturate(v);
}
V sky(V rd, V L) {
    float toward = 1./(.079+sq(length(rd-L)));
    float a=max(0.,rd.y);
    V horizon=V(1.46,.78,.37) * (.40+.41*toward);
    V upper=V(.057,.124,.217);
    return mix(upper,horizon,exp(-a*11.));
}
float ripple(Tex n,P p) {
    float phase= p.x*30.6 + 5.*p.y + noise(n,p*P(.51,.55),24.)*13.7;
    phase += 1.49*noise(n,p*P(1.63,3.3),29.)+.59*noise(n,p*P(5.6,7.),51.)+.21*noise(n,p*P(14.,27.),49.);
    float b=phase*1.23+3.12*noise(n,p*P(.42,3.11),46.);
    float shapes = smoothstep(-.21,.29,noise(n,p*P(.64,1.27),48.));
    return mix(sin(phase)+.42*sin(phase*2.+.87),sin(b)+.42*sin(b*2.+1.4),shapes);
}
// Low streamers of windblown sand. The density distribution follows the
// ridge, then widens as the grains saltate across the slip face.
float streamers(Tex n,V ro,V rd,float stop,float t,float jitter) {
    float d = .01 + max(.0,(ro.y-26.)/max(.001,-rd.y));
    float tau=0.;
    for(int i=0;i<75 && d<min(stop,55.);i++){
        V pos = ro+rd*d;
        P c=crest(pos.z);
        float x=pos.x-c.x;
        float h=pos.y-c.y;
        float step=clamp(max(abs(h)*.63, max(-x*.62,(x-4.)*.55)),.086,4.);
        step=min(step,stop-d);
        if(x>-.39 && x<5. && h<1.35 && h> -1.8) {
            pos += rd*(jitter*step);
            c=crest(pos.z);
            x=pos.x-c.x + .18*noise(n,pos.xz*.41,2.) + .035*noise(n,pos.xz*1.9,9.);
            h=pos.y-c.y - .19*noise(n,pos.xz*.178) - .041*noise(n,pos.xz*.75);
            P q=P(pos.x-t*3.13,pos.z+t*.29);
            float drift=noise(n,q*P(.38,1.43),43.);
            float wisps=noise(n,q*P(1.3,6.8),21.);
            float u=max(0.,x);
            float width=.026+.061*u;
            float y=h - .021 + u*(.047+.071*u) + width*(1.54*drift+wisps*.61);
            float density=exp(-sq(y/width)-u*1.77);
            float shape=smoothstep(-.12,.035,x)*(1.-smoothstep(2.4,5.,x));
            shape*=.10+smoothstep(-.28,.31,noise(n,q*P(.21,.68),79.)+drift*.94+wisps*.46);
            shape*=.75+noise(n,q*P(6.,37.),68.);
            tau+=step*density*shape;
        }
        d+=step;
    }
    return tau;
}
V scene(Tex n,P uv,float t,float res) {
    float pitch=-.348-.032*t;
    V ro=V(3.2-2.90*t,26.1+1.6*t,-16.2+4.88*t);
    V forward=normalize(V(-.261+.223*t,pitch,1.));
    V right=normalize(cross(V(0,1,0),forward));
    V up=cross(forward,right);
    V rd=normalize(forward + 1.02*(uv.x*right+uv.y*up));
    V L=normalize(V(-.61,.143,.82));
    V bg=sky(rd,L);
    float far=1200., t0=0., r=1.;
    bool hit=false;
    if(rd.y<.19) {
        for(int i=0;i<500;++i) {
            V p=ro+rd*r;
            float d=p.y-land(n,p.xz);
            if(d<=0.) {hit=true;break;}
            t0=r;
            r+=max(.024+.002*r,.64*d);
            if(r>far || p.y>44.) break;
        }
    }
    if(!hit)return bg;
    for(int j=0;j<7;++j) {
        float m=(t0+r)*.5;
        V p=ro+rd*m;
        if(p.y>land(n,p.xz)) t0=m;
        else r=m;
    }
    V p=ro+rd*r;
    float px = r*1.02/res;
    P e = P(.005+px*.68,0.);
    float a=land(n,p.xz+e)-land(n,p.xz-e);
    float b=land(n,p.xz+e.yx)-land(n,p.xz-e.yx);
    V N=normalize(V(-a,2.*e.x,-b));
    float micro=1.-smoothstep(.01,.043,px);
    float windward=1.-smoothstep(-.06,.28,N.x);
    float pattern=smoothstep(-.52,.32,noise(n,p.xz*.38,54.)+.09);
    float ribs=(.15+.85*windward)*micro*(.67+.33*pattern)*ripple(n,p.xz);
    float grains=noise(n,p.xz*72.,61.)*micro;
    float mottling = noise(n,p.xz*.19,11.)+.3*noise(n,p.xz*.91,14.)+.1*noise(n,p.xz*4.6,19.);
    float sh=dot(N,L)>-.14?shadow(n,p,L):0.;
    V grainN=normalize(N+V(.104*ribs,.0,.01*ribs));
    float nl=saturate(dot(grainN,L));
    float occult=smoothstep(7.,24.,p.y);
    float rim=pow(saturate(1.+dot(rd,N)),4.);
    V diffuse=V(1.7,.48,.09)*pow(nl,.84)*sh;
    V skylight=V(.015,.016,.027)*(.3+.74*occult)*pow(saturate(N.y),3.);
    V bounce=V(.091,.022,.004)*saturate(N.x)*saturate(.37+.47*N.z+1.62*rim);
    float crestLine = max(.0,p.x-crest(p.z).x);
    float lee = exp(-.31*crestLine)*(1.-smoothstep(30.,45.,p.z));
    bounce+=V(.017,.005,.004)*lee;
    V base=(diffuse+skylight+bounce)*(1.+mottling*.22+grains*.49-.096*ribs);
    base+=V(1.,.65,.34)*(.44*rim*sh*nl);
    V haze=mix(V(.56,.266,.141)*(.39+.32/(.12+sq(length(rd-L)))),bg,smoothstep(196.,850.,r));
    // Thin sand at the crest scatters light along backlit edges.
    float edge=abs(p.x-crest(p.z).x+.18*noise(n,p.xz*.41,2.) + .035*noise(n,p.xz*1.9,9.));
    base+=V(.29,.117,.025)*exp(-edge*24.)*(1.-smoothstep(32.,40.,p.z));
    float dust=streamers(n,ro,rd,r,t,hash(uv*res));
    base += V(.57,.204,.047)*dust;
    return mix(haze,base,exp(-.0027*max(0.,r-11.)));
}
kernel void draw(uint2 id[[thread_position_in_grid]],constant Frame &f[[buffer(0)]],texture2d<float,access::write> hdr[[texture(0)]],Tex n[[texture(1)]]) {
    V c=0;
    int samples=f.samples;
    for(int i=0;i<samples;i++) {
        P off = samples==1?P(0):P(fract(float(i)*.618034+.13)-.5, (float(i)+.5)/samples-.5);
        P uv=(P(id)+.5+off-.5*P(f.w,f.h))/float(f.h);
        uv.y=-uv.y;
        float t=f.t+(float(i)+.5-float(samples)*.5)*(.38*f.dt/float(samples));
        c+=scene(n,uv,t,f.h);
    }
    hdr.write(float4(c/float(samples)*f.exposure,1),id);
}
constexpr sampler smp(coord::normalized,address::clamp_to_edge,min_filter::linear,mag_filter::linear,mip_filter::linear);
V aces(V x){return saturate(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14));}
kernel void finish(uint2 id[[thread_position_in_grid]],constant Frame&f[[buffer(0)]],texture2d<float,access::sample> hdr[[texture(0)]], device uchar4 *out [[buffer(1)]]){
 P pos=(P(id)+.5)/P(f.w,f.h);P u=pos-.5;
 V c=hdr.read(id).rgb;
 V glow=0;float step=log2(f.h/1920.);
 for(int i=0;i<5;i++){
  float lod=2.+1.5*float(i)+step;
  P r=P(exp2(lod)*.63)/P(f.w,f.h);
  V a=hdr.sample(smp,pos+r,level(lod)).rgb+hdr.sample(smp,pos-r,level(lod)).rgb;
  r.x*=-1.;a+=hdr.sample(smp,pos+r,level(lod)).rgb+hdr.sample(smp,pos-r,level(lod)).rgb;
  glow+=a*.25*V(1.,.96,.98);
 }
 c=c*.93+.017*glow;
 c*=1.-.62*dot(u,u);
 c=aces(c*.86);
 c=pow(c,V(.454545));
 c=mix(V(.012,.019,.03),V(1.0),c);
 float g=hash(P(id)+fract(float(f.index)*.614)*877.)-.5;
 c+=g*.017;
 out[id.y*f.w+id.x]=uchar4(uchar3(saturate(c)*255.+.5),255);
}

#include <metal_stdlib>
using namespace metal;

// Project millions of points through a finite aperture onto floating-point
// film. Each shutter sample re-evaluates the world at a subframe time.
struct Params {
    float time, scale, density, shutter;
    uint width,height, n, samples;
};
struct Splat {
    float4 pos [[position]];
    float size [[point_size]];
    half3 color;
    half3 shape;
};
constant float TAU=6.28318530718f;
uint hash32(uint x) {
    x ^= x >> 16; x *= 0x7feb352du;
    x ^= x >> 15; x *= 0x846ca68bu;
    return x ^ (x >> 16);
}
float rand01(uint x) { return (float(hash32(x) >> 8)+.5f)*0.000000059604645f; }
float2 dir(float p) { return float2(cos(p),sin(p)); }
float2 rot(float2 pt,float k) { return pt*cos(k)+float2(-pt.y,pt.x)*sin(k); }
float sq(float a) {return a*a;}
float cube(float a) {return a*a*a;}
float4 gaussian4(uint p) {
    return float4(dir(TAU*rand01(p+10u))*sqrt(-2.f*log(rand01(p+11u))),
                  dir(TAU*rand01(p+12u))*sqrt(-2.f*log(rand01(p+13u))));
}
float valueNoise(float2 p) {
    float2 f=fract(p); f=f*f*(3.f-2.f*f);
    int2 i=int2(floor(p));
    uint k=uint(i.x)+uint(i.y)*65537u;
    return mix(mix(rand01(k),rand01(k+1u),f.x),mix(rand01(k+65537u),rand01(k+65538u),f.x),f.y);
}

vertex Splat spin(uint particle [[vertex_id]],uint sample [[instance_id]],constant Params &cfg [[buffer(0)]]) {
    uint h=particle*105943u+3021551u;
    float t=cfg.time+cfg.shutter*((float(sample)+.5f)/float(cfg.samples)-.5f);
    float norm=t/6.f, pull=smoothstep(.025f,1.055f,norm), swing=smoothstep(.19f,.85f,norm);
    float dist=1.10f+5.83f*pull+.47f*norm;
    float elev=.32f+.34f*swing+.12f*sin(5.f*norm)*(1.f-pull);
    float roll=-.89f+1.321f*pull+.087f*sin(TAU*norm);
    float focusR=2.05f*(1.f-smoothstep(.12f,.98f,norm));
    float focal=2058.f;
    float3 target=float3(-.17f*(1.f-swing),-focusR,.07f-.07f*pull);
    float2 axis=dir(elev);
    float4 g=gaussian4(h);
    float classId=rand01(h+1u);
    float arc=rand01(h+2u)*TAU;
    uint strand=uint(rand01(h+3u)*7.f);
    uint lineage=strand*13233u;
    float curl=rand01(lineage+1u)*TAU;
    float v=rand01(h+4u), u=v*2.f-1.f;
    float r,z,amount,hot,swirl;
    float area=1.f;
    if(classId<.83f) {
        // Each stream is a continuous, pleated sheet with denser ribbons.
        float drift=arc+curl+.13f*t;
        float gate=sin(2.f*drift+.7f*sin(3.f*arc+4.f*curl-.53f*t)+.65f*u);
        float zig=3.4f*u+1.15f*sin(3.f*drift+.75f*u-.19f*t);
        float fold=zig+.37f*sin(3.f*zig+cos(4.f*arc+.48f*t));
        float stream=rand01(lineage+4u);
        float spread=.26f+.18f*stream;
        float base=1.51f+.87f*rand01(lineage+2u);
        float pack=.0005f+.010f*cube(rand01(h+14u))+.05f*cube(rand01(h+5u))*cube(rand01(h+6u));
        float cork=3.f*arc+curl+.88f*sin(zig)+sin(drift+1.1f*u)+.58f*t;
        float phase=2.f*arc+2.f*curl+.43f*t;
        float ties=mix(1.f,.38f,sq(sin(phase)));
        r=base+.16f*sin(phase)+.07f*gate+spread*ties*(u*.75f+sin(cork))
            +.051f*sin(7.f*drift+fold)+pack*g.x;
        z=.17f*sin(drift)+.05f*sin(3.f*arc+2.f*curl+.37f*t)+spread*ties*(.78f*cos(cork)+.22f*u)
            +.050f*cos(8.f*drift+fold)+pack*g.y;
        swirl=.24f*gate+.11f*sin(7.f*drift+zig);
        hot=strand==1u || strand==4u ? .00f : .92f;
        amount=(.4f+1.4f*rand01(lineage+6u))*(.55f+.65f*gate+.38f*sq(sin(6.f*fold)))*
                (.20f+2.45f*pow(abs(cos(8.f*u+.5f*sin(3.f*drift+zig))),15.f));
    } else if(classId<.94f) {
        // Closely spaced particle lanes along the inner Roche edge.
        float w=rand01(h+3u);
        r=1.077f+.46f*sq(w)+.0035f*g.x+.012f*sin(3.f*arc+.15f*t);
        z=.027f*sin(arc*2.f+.22f*t)+.028f*g.y*w+.035f*sin(arc+.1f*t);
        swirl=0.f;
        hot=mix(.05f,.95f,smoothstep(.07f,.75f,w));
        amount=(.07f+.8f*sq(sin(31.f*w)))*(.16f+.66f*sq(sin(7.f*w)));
        area=.88f;
    } else if(classId<.996f) {
        r=1.1f+3.15f*sqrt(v);
        float thickness=.18f+.42f*(r-1.f)*.5f;
        z=g.y*thickness+.16f*sin(3.f*arc+.5f*t);
        swirl=.3f*g.x;
        hot=rand01(h+6u);
        amount=.26f+.43f*rand01(h+14u);
    } else {
        r=1.05f+4.65f*v; z=1.20f*g.y;
        swirl=.5f*g.x;
        hot=rand01(h+6u)>.4f ? .89f : .14f;
        amount=.44f;
        area=1.65f;
    }
    float warp=smoothstep(1.2f,1.86f,r);
    // Nested azimuthal waves break up repeated structures without jitter.
    float w=arc*4.f+5.f*r+.36f*t;
    float shear=r-.039f*warp*sin(w+swirl);
    float phase=arc+1.52f*shear+.25f*swirl + t*(.12f+.14f*pow(1.35f/max(1.f,r),1.5f));
    float2 xy=dir(phase)*r;
    float2 field=xy*4.5f+float2(-.25f*t,.35f*t)+z*1.85f;
    float2 flow=float2(valueNoise(field),valueNoise(field.yx+.5f))-.5f;
    xy+=warp*(flow*.032f);
    z+=warp*(flow.x*.045f+.02f*sin(xy.y*11.f+xy.x*5.f+flow.y*4.f+.43f*t));

    float3 p=float3(xy,z)-target;
    float depth=dist+p.y*axis.x-p.z*axis.y;
    float mag=focal/max(.05f,depth);
    float2 raster=rot(float2(p.x,p.y*axis.y+p.z*axis.x),roll)*mag;
    float2 ndc=raster/float2(540.f,960.f);
    Splat o;
    o.pos=float4(ndc,.5f,1.f);
    o.color=0; o.size=1; o.shape=0;
    if(depth<=.15f || any(abs(ndc)>1.f)) {o.pos.x=2;return o;}

    // Warm key light grazes the upper-left rim. Cold forward scatter
    // picks out ice on the dark side of the disk.
    float facing=dot(dir(phase),normalize(float2(-.45f,.90f)));
    float sun=pow(saturate(.5f+.5f*facing),7.f);
    float shade=.5f+.5f*sin(3.f*phase+4.2f*r+z*3.f+.29f*t);
    float key=.20f+.70f*shade+2.55f*sun;
    float bounce=.19f+.65f*(1.f-smoothstep(-.46f,.3f,z));
    float kinetic=.44f+.56f*sq(sin(5.f*arc+3.f*r+2.9f*z+.15f*t));
    float3 amber=float3(1.f,.39f,.09f);
    float3 frost=float3(.095f,.48f,.68f);
    float3 albedo=mix(frost,amber,smoothstep(.18f,.82f,hot+.18f*g.w+.2f*sun));
    float3 color=mix(albedo,float3(1.f,.58f,.27f),.41f*sun)
                *key*kinetic*(.8f+.6f*bounce)*max(.035f,amount);
    float glitter=rand01(h+16u);
    float bright=.32f+1.6f*sq(rand01(h+17u))+3.f*cube(glitter);
    float gem=smoothstep(.996f,1.f,glitter);
    float flash=gem*sq(sq(sin(3.45f*t+31.f*g.w)));
    bright*=1.f+15.f*gem+95.f*flash;
    // Circle of confusion in screen pixels follows a thin-lens equation.
    float rad=area*(.38f+.45f*sq(rand01(h+18u))+.73f*gem)*mag*.00214f;
    float width=sqrt(1.18f+sq(rad*cfg.scale));
    float defocus=abs(1.f/dist-1.f/depth)*mix(27.f,15.f,pull) * (1.f + .95f*smoothstep(.05f,.39f,dist-depth)*(1.f-pull));
    float blur=min(95.f,defocus)*cfg.scale;
    float fraction=1.f;
    if(blur>3.f && !gem) {
        fraction=saturate(14.f/(blur*blur));
        float d=rand01(h+19u);
        if(d>fraction) {o.pos.x=2;return o;}
        color*=(1.f-smoothstep(.75f,1.f,d/fraction))/fraction;
    }
    float radius=sqrt(width*width+blur*blur);
    float softness=blur/radius;
    float total=(rad*rad*cfg.scale*cfg.scale)/(radius*radius);
    color*=total*cfg.density/float(cfg.samples)*bright*mix(.68f,.74f,pull);
    color*=smoothstep(.25f,.65f,depth);
    float spike=flash*(1.f-smoothstep(.03f,.60f,softness))*saturate(.30f*amount);
    float k=1.f+spike*4.f;
    o.pos.xy=ndc;
    o.size=min(480.f,2.55f*radius*k);
    float2 edgePixels=(1.f-abs(ndc))*float2(540.f,960.f)*cfg.scale;
    color*=smoothstep(0.f,min(70.f,o.size*.44f),min(edgePixels.x,edgePixels.y));
    o.shape=half3(softness,spike,k);
    o.color=half3(color);
    return o;
}
fragment half4 expose(Splat f [[stage_in]],float2 q [[point_coord]]) {
    half2 xy=half2(q*2.f-1.f)*f.shape.z;
    half r2=dot(xy,xy);
    half disc=(1.h-smoothstep(.46h,.66h,r2))*(.31h+.16h*r2);
    half val=mix(half(fast::exp(-5.1h*r2)),disc,f.shape.x*f.shape.x);
    if (f.shape.y>.01h) {
        half2 axis=abs(xy);
        val+=f.shape.y*.10h*fast::exp(-.99h*sqrt(r2)-10.h*min(axis.x,axis.y));
    }
    return half4(f.color*val,1.h);
}

constexpr sampler linear(coord::normalized, address::clamp_to_edge,filter::linear);
kernel void reduceGlow(texture2d<half,access::sample> src [[texture(0)]],
                      texture2d<half,access::write> dst [[texture(2)]], uint2 pix [[thread_position_in_grid]]) {
    float2 texel=1.f/float2(dst.get_width(),dst.get_height());
    float2 p=(float2(pix)+.5f)*texel;
    float2 d=texel*.44f;
    float2 e=d*float2(-1,1);
    half4 center=src.sample(linear,p)*.25h;
    dst.write(center+.1875h*(src.sample(linear,p-d)+src.sample(linear,p+d)+src.sample(linear,p-e)+src.sample(linear,p+e)),pix);
}
kernel void scatter(texture2d<half,access::read> fine [[texture(0)]],
                    texture2d<half,access::sample> bloom [[texture(1)]],
                    texture2d<half,access::write> dst [[texture(2)]], uint2 pix [[thread_position_in_grid]]) {
    float2 texel=1.f/float2(dst.get_width(),dst.get_height());
    float2 p=(float2(pix)+.5f)*texel;
    float2 d=texel*.79f;
    float2 e=d*float2(-1,1);
    half4 blur=.25h*(bloom.sample(linear,p-d)+bloom.sample(linear,p+d)+bloom.sample(linear,p-e)+bloom.sample(linear,p+e));
    dst.write(fine.read(pix)+.97h*blur,pix);
}
float3 film(float3 x) {
    float3 y=(x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f);
    return saturate(y);
}
kernel void finish(texture2d<half,access::read> frame [[texture(0)]],
                   texture2d<half,access::sample> halo [[texture(1)]],
                   constant Params& cfg [[buffer(0)]],
                   device uchar4* result [[buffer(2)]], uint2 pix [[thread_position_in_grid]]) {
    float2 uv=(float2(pix)+.5f)/float2(cfg.width,cfg.height);
    float2 ndc=(uv-.5f)*2.f;
    float3 c=float3(frame.read(pix).rgb)+.108f*float3(halo.sample(linear,uv).rgb);
    float vignette=1.f-.52f*smoothstep(.45f,1.48f,length(ndc));
    float sun=sq(saturate(1.f-distance(uv,float2(.125f,.22f))));
    c+=mix(float3(.00065f,.0041f,.0073f),float3(.009f,.011f,.009f),sun);
    float3 rgb=pow(film(c*vignette),float3(.4545f));
    uint i=pix.y*cfg.width+pix.x;
    float grain=rand01(i+uint(cfg.time*30.f)*1738871u)-.5f;
    rgb+=grain*mix(.008f,.017f,smoothstep(0.f,.5f,rgb.y));
    result[i]=uchar4(uchar3(saturate(rgb)*255.f+.5f),255);
}

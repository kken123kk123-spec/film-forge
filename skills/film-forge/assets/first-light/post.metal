kernel void draw(uint2 id[[thread_position_in_grid]],constant Frame &f[[buffer(0)]],texture2d<float,access::write> hdr[[texture(0)]],Tex n[[texture(1)]],Field rock[[texture(2)]],Field pine[[texture(3)]]){
 V c=0;int samples=f.quality>2.5?4:f.quality>1.5?2:1;
 if(f.scene==0&&f.quality>2.5&&f.t>14.53&&f.t<17.68)samples=8;
 for(int i=0;i<samples;i++){
  P off=samples==1?P(0):P((i&1)?-.375:.375,(i&2)?-.125:.125);
  if(samples==4&&(i==1||i==2))off=off.yx;
  if(samples==2)off=i==0?P(-.25,.25):P(.25,-.25);
  if(samples==8)off=fract(P(.5625,.1875)+float(i)*P(.375,.625))-.5;
  P uv=(P(id)+.5+off-.5*P(f.w,f.h))/float(f.h);uv.y=-uv.y;
  float t=f.t+(float(i)+.5)*((samples==8?.435:.55)*f.dt/float(samples));
  V v=f.scene==9?study(rock,pine,uv):photo(n,rock,pine,uv,t,f.h,f.scene);
  c+=clamp(v,V(0),V(65));}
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
 c=c*.87+.025*glow;
 c*=1.-.62*dot(u,u);
 c=aces(c*.86);
 c=pow(c,V(.454545));
 c=mix(V(.012,.019,.03),V(1.0),c);
 float g=hash(P(id)+fract(float(f.index)*.614)*877.)-.5;
 c+=g*.011;
 out[id.y*f.w+id.x]=uchar4(uchar3(saturate(c)*255.+.5),255);
}

// At first light. Distances in metres, times in seconds.
#include <metal_stdlib>
using namespace metal;
struct Frame {
    int w, h, index, samples;
    float t, dt, exposure;
};
struct Wave {
    float2 axis;
    float k, amp, phase, omega, drag, pad;
};
typedef float3 V;
typedef float2 P;
typedef texture3d<float, access::sample> Tex;
typedef texture2d<float, access::sample> Map;
constexpr sampler ns(coord::normalized, address::repeat, filter::linear);
constexpr sampler smp(coord::normalized, address::clamp_to_edge, min_filter::linear, mag_filter::linear,
                      mip_filter::linear);
constant V sunlight = V(1.0, .465, .122);
V sun() { return normalize(V(.093, .066, 1)); }
float sm(Tex n, V p) {
    V f = fract(p);
    return n.sample(ns, (floor(p) + f * f * (3. - 2. * f) + .5f) / 128.f, level(0)).r;
}
float hash(P p) {
    V p3 = fract(p.xyx * V(.1031, .1030, .0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}
P rot(P p, float a) {
    float c = cos(a), s = sin(a);
    return P(c * p.x - s * p.y, s * p.x + c * p.y);
}
float sq(float x) { return x * x; }
float ss(float a, float b, float x) {
    float k = saturate((x - a) / (b - a));
    return k * k * (3. - 2. * k);
}
V spin(V p) {
    return V(.8 * p.y + .6 * p.z, -.8 * p.x + .36 * p.y - .48 * p.z, -.6 * p.x - .48 * p.y + .64 * p.z);
}
float fractal(Tex n, V p, int oct, float gain = .51) {
    float r = 0., a = .5;
    for (int i = 0; i < oct; i++) {
        r += a * (sm(n, p) - .5);
        p = spin(p) * 2.045 + V(7.7, 3.5, 9.4);
        a *= gain;
    }
    return r;
}

V sky(V d) {
    float u = max(0., d.y);
    float r = distance(d, sun());
    V zen = V(.009, .076, .157), blue = V(.127, .342, .55), rose = V(1.10, .397, .087);
    V c = mix(zen, blue, exp(-u * 5.35));
    c = mix(c, rose, exp(-u * 10.6));
    c += sunlight * (.77 * exp(-r * 7.) + .0026 / (.0019 + r * r));
    return c;
}
float cloudDensity(Tex n, V p, int oct) {
    float y = p.y;
    float pl = .35 * sq((y - 1.16) / .33);
    V q = p * V(2.17, 3.1, 2.81) + V(8.31, 17.7, 5.83);
    return max(.0, fractal(n, q, oct, .611) - pl - .141);
}
V clouds(Tex n, V d) {
    V col = sky(d);
    float r = distance(d, sun());
    // Veil of wind-sheared ice clouds high above the cumulus.
    P p = d.xz / (d.y + .046);
    V q = V(rot(p, .72) * P(.84, 2.), 3.28);
    q.z += .8 * fractal(n, q, 4);
    float f = fractal(n, q, 9, .56);
    float op = ss(-.05, .24, f) * .6 * ss(.04, .26, d.y);
    col = mix(col, mix(V(.89, .44, .264), sunlight * 2.4, exp(-r * 4.)), op);
    if (d.y < .001)
        return col;
    // Composite illuminated low clouds front to back. A secondary march
    // towards the sun estimates the optical depth at each lit point.
    float y = d.y + .044;
    float start = .56 / y;
    float step = 1.12 / y / 342.;
    float trans = 1.;
    V cloud = V(0);
    for (int i = 0; i < 342; i++) {
        float dst = start + (float(i) + .5) * step;
        V w = V(d.x, y, d.z) * dst;
        float rho = cloudDensity(n, w, 9);
        if (rho < .002)
            continue;
        float light = 0.;
        float s = .031;
        for (int j = 0; j < 8; ++j) {
            light += s * cloudDensity(n, w + sun() * s * 2., 6);
            s *= 1.61;
        }
        float halo = exp(-r * 6.);
        V ambient = mix(V(.057, .056, .073), V(.139, .131, .152), ss(.71, 1.51, w.y));
        V beam = V(1, .389, .105) * (.997 + 3.4 * halo);
        V tint = ambient +
                 beam * (.78 * exp(-light * 127.) + .22 * exp(-light * 7.)) * (.64 + .36 * ss(.04, .17, rho));
        float a = 1. - exp(-rho * step * 243.);
        cloud += trans * a * tint;
        trans *= 1. - a;
        if (trans < .004)
            break;
    }
    float haze = .96 * ss(.003, .062, d.y) * ss(.031, .112, r);
    return mix(col, cloud + trans * col, haze);
}
V headlands(Tex n, V d, V c) {
    float x = d.x / d.z, y = d.y / d.z;
    float halo = exp(-abs(x - sun().x) * 6.5);
    for (int i = 0; i < 4; i++) {
        float l = float(i);
        V pos = V(11.4 * x + 21. * l, 6.8, 9. + l);
        float rough = fractal(n, pos, 8, .57);
        float a = x < .09 ? -.015 - .057 * l - x : x - .27 - .07 * l;
        float h =
            ss(-.052, .25, a) * (.049 - .003 * l + .104 * rough + .041 * abs(fractal(n, pos * 1.87, 7, .62)));
        h += .022 * ss(0., .2, a);
        h *= x < .09 ? (.88 + .49 * exp(-sq((a - .19) / .085))) : .82;
        h += ss(.0, .036, a) * .009 * ss(.14, .0, a);
        float edge = ss(.0007, -.00025, y - h) * ss(.0, .0007, h);
        if (edge <= 0.)
            continue;
        float grain = fractal(n, V(x * 106., y * 29., l * .87), 6, .61);
        V land = V(.005, .014, .023) * (.82 + .96 * grain);
        float fog = pow(.432, l + 1.) * (.94 + .69 * exp(-y * 55.) + .15 * grain);
        V air = mix(V(.391, .275, .235), V(1.82, .66, .162), halo);
        c = mix(c, mix(land, air, fog), edge);
    }
    return c;
}
kernel void buildSky(uint2 id [[thread_position_in_grid]], texture2d<float, access::write> out [[texture(0)]],
                     Tex n [[texture(1)]]) {
    P uv = (P(id) + .5) / P(out.get_width(), out.get_height());
    P a = (uv - P(.5, 0)) * P(1.56, .78);
    V d = normalize(V(a, 1.));
    V col = headlands(n, d, clouds(n, d));
    out.write(float4(col, 1.), id);
}
V environment(Map map, V d, float lod) {
    P a = d.xy / max(.12, d.z);
    float off = max(abs(a.x) * 2., a.y * 2.);
    return mix(map.sample(smp, a / P(1.56, .78) + P(.5, 0), level(lod)).rgb, sky(d), ss(1.32, 1.56, off));
}

// A displaced spectrum of deep-water waves. Each band advects the
// smaller scales. A matching Jacobian recovers the local surface normal.
float heightAt(P p, float t, constant Wave *waves, int count) {
    float h = .0;
    for (int i = 0; i < count; ++i) {
        Wave w = waves[i];
        float cs;
        float sn = sincos(dot(p, w.axis) * w.k + t * w.omega + w.phase, cs);
        h += sn * w.amp;
        p -= cs * w.drag * w.axis;
    }
    return h;
}
V normalAt(P p, float t, float footprint, constant Wave *waves) {
    float2x2 J = float2x2(1.);
    P g = 0;
    for (int i = 0; i < 72; i++) {
        Wave w = waves[i];
        float cs;
        float sn = sincos(dot(p, w.axis) * w.k + t * w.omega + w.phase, cs);
        P delta = w.axis * J * w.k;
        g += cs * w.amp * delta * ss(3.1, .55, w.k * footprint);
        p -= cs * w.drag * w.axis;
        P dv = sn * w.drag * w.axis;
        J += float2x2(dv * delta.x, dv * delta.y);
    }
    return normalize(V(-g.x, 1., -g.y));
}
// Trace the longest swells first. Resolve smaller waves only near the hit.
float hitOcean(V ro, V d, float t, constant Wave *waves) {
    float lo = max(0., (ro.y - 1.28) / (-d.y)), hi = min(1400., (ro.y + 1.05) / (-d.y));
    float f = lo;
    for (int i = 0; i < 86; i++) {
        V p = ro + d * f;
        float dy = p.y - heightAt(p.xz, t, waves, 22);
        if (dy < .002 + f * .00029 || f > hi)
            break;
        f += dy / (.54 - d.y * .85) + .001;
    }
    for (int i = 0; i < 8; i++) {
        V p = ro + d * f;
        float dy = p.y - heightAt(p.xz, t, waves, i < 5 ? 37 : 52);
        f += dy / (.39 - d.y * .83);
    }
    return min(hi, max(f, lo));
}

V ocean(Map map, P uv, float t, float height, constant Wave *waves) {
    V d = normalize(V(uv * 1.19, 1));
    d.yz = rot(d.yz, .191 - .011 * t);
    d.xz = rot(d.xz, .027 - .024 * t);
    V ro = V(-.8 + t * 1.52, 2.02 - .26 * t + .077 * sin(t * 2.24), 1.4 + t * 3.38);
    V sol = sun();
    if (d.y > 0.) {
        float r = distance(d, sol);
        V col = environment(map, d, 0);
        col += V(1., .677, .235) * (ss(.0163, .0156, r) * 17. + 1.5 * exp(-r * 62.));
        return col;
    }
    float tm = t * .86;
    float f = hitOcean(ro, d, tm, waves);
    V p = ro + d * f;
    float footprint = f * 1.05 / height;
    V N = normalAt(p.xz, tm, footprint, waves);
    V R = reflect(d, N);
    float facing = saturate(dot(-d, N));
    float fres = .045 + .922 * pow(1. - facing, 4.26);
    float horizon = ss(-.085, .01, R.y);
    R = normalize(V(R.x, max(.0002, R.y), R.z));
    V env = environment(map, R, 3.62);
    float r = distance(R, sol);
    // Conserve total specular energy as distant reflections broaden.
    float width = .03 + .052 * ss(.006, .18, footprint);
    float glint = exp(-sq(r / width)) * (66. * sq(.031 / width));
    env += V(1., .646, .218) * glint + sunlight * (2.43 * exp(-sq(r / .092)) + .0026 / (.0045 + r * r));
    float crest = ss(-.37, .49, p.y);
    float through = ss(-.1, .54, R.y);
    V body = V(.00035, .006, .012) +
             V(.00055, .106, .103) * crest * (.19 + .81 * through) * (.54 + .61 * ss(.75, -.02, facing));
    V col = mix(body, env, fres * horizon);
    float air = 1. - exp(-f * .00188);
    V shade = environment(map, normalize(V(d.x, .001, d.z)), 2.);
    return mix(col, shade * .7, air);
}

kernel void draw(uint2 id [[thread_position_in_grid]], constant Frame &f [[buffer(0)]],
                 texture2d<float, access::write> hdr [[texture(0)]], Map map [[texture(1)]],
                 constant Wave *waves [[buffer(1)]]) {
    // Integrate shutter motion and camera pixel coverage together in linear HDR.
    V c = 0;
    for (int i = 0; i < f.samples; i++) {
        float shutter = (float(i) + .5) / float(f.samples) - .5;
        P off = f.samples == 1 ? P(0) : fract(P(.75487766, .56984029) * (float(i) + .5) + .22) - .5;
        P uv = (P(id) + .5 + off - .5 * P(f.w, f.h)) / float(f.h);
        uv.y = -uv.y;
        V v = ocean(map, uv, f.t + shutter * (.391 * f.dt), f.h, waves);
        c += clamp(v, V(0), V(50));
    }
    hdr.write(float4(c / float(f.samples) * f.exposure, 1), id);
}
V aces(V x) { return saturate(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14)); }
kernel void finish(uint2 id [[thread_position_in_grid]], constant Frame &f [[buffer(0)]],
                   Map hdr [[texture(0)]], device uchar4 *out [[buffer(1)]]) {
    P pos = (P(id) + .5) / P(f.w, f.h);
    P u = pos - .5;
    V c = hdr.read(id).rgb;
    V glow = 0;
    float step = log2(f.h / 1350.);
    for (int i = 0; i < 5; i++) {
        float lod = 2. + 1.5 * float(i) + step;
        P r = P(exp2(lod) * .63) / P(f.w, f.h);
        V a = hdr.sample(smp, pos + r, level(lod)).rgb + hdr.sample(smp, pos - r, level(lod)).rgb;
        r.x *= -1.;
        a += hdr.sample(smp, pos + r, level(lod)).rgb + hdr.sample(smp, pos - r, level(lod)).rgb;
        glow += a * .25 * V(1., .96, .98);
    }
    c = c * .94 + .033 * glow;
    c *= 1. - .74 * dot(u, u);
    c = aces(c * .86);
    c = pow(c, V(.454545));
    c = mix(V(.012, .019, .03), V(1.0), c);
    float g = hash(P(id) + fract(float(f.index) * .614) * 877.) - .5;
    c += g * .013;
    out[id.y * f.w + id.x] = uchar4(uchar3(saturate(c) * 255. + .5), 255);
}

// Infinity Vault — interleaved ogive ribs around an axial flight path.
const float bay = 7.8;
const vec3 amber = vec3(1.0, 0.365, 0.065);
const vec3 brass = vec3(1.0, 0.62, 0.235);
const vec3 slate = vec3(0.385, 0.585, 0.79);

float inlay(float d, float width, float pixel) {
    return 1.0 - smoothstep(width - pixel, width + pixel, abs(d));
}

float halo(float d, float size) {
    d /= size;
    return 1.0 / (1.0 + d*d);
}

// A ray from the axis stays in one radial section. Skip directly to the
// first bay whose rib still overlaps it, then intersect the face or soffit.
vec3 rib(float slope, float camera, float radius, float span, float depth) {
    float edge = radius / slope;
    float front = edge + bay - depth - mod(edge + camera - depth, bay);
    float h = front * slope - radius;
    return vec3(h < span ? max(front, edge) : 10000.0, h, edge - front);
}

vec3 gildedArch(vec3 hit, float x, float span, float px, float light) {
    float h = hit.y;
    float s = hit.z;
    float flutes = abs(fract(24.0*x + 0.5) - 0.5);
    float pulse = 0.5 + 0.5*cos(1.44*iTime - 0.42*hit.x + 7.0*x);
    pulse *= pulse;
    vec3 c;
    if (s > 0.0) {
        float rim = min(abs(s - 0.095), abs(s - 0.23));
        float groove = abs(fract(s * 5.0) - 0.5);
        c = slate * (0.13 + 0.35 * light) * (0.25 + groove);
        c += slate * (0.28 + 0.55 * light) * halo(s-0.57, 0.08) * (0.25 + flutes);
        c += brass * (0.07 + 0.25 * light) * halo(flutes, 0.13);
        c += amber * (0.11 + pulse) * halo(rim, 0.095);
        c += brass * (0.52 + 2.1*pulse) * inlay(rim, 0.023, px);
        c += slate * 0.7 * inlay(s, 0.025, px);
    } else {
        float rim = min(h, span - h);
        float groove = min(abs(rim - 0.098), abs(rim - 0.182));
        float panel = fract(x*4.0 + 0.5) - 0.5;
        float facet = abs(h/span - 0.5) + 0.54*abs(panel);
        float crest = min(rim - 0.225, (0.26 - facet) * span);
        float gleam = halo(panel - 0.08 + 0.29*h, 0.11);
        float bevel = halo(rim - 0.31 - 0.3*abs(panel), 0.06);
        c = slate * (0.095 + light * (0.18 + 0.36 * gleam));
        c *= 0.48 + 0.52 * smoothstep(0.0, 0.045, crest);
        c += slate * (0.1 + light*0.72) * bevel * (0.33 + 0.67*gleam);
        c += slate * (0.12 + 0.64 * light) * inlay(crest, 0.014, px);
        c += brass * (0.10 + 0.32*light) * inlay(facet - 0.18, 0.008, px/span);
        c += amber * (0.23 + 1.34*pulse) * halo(facet, 0.04);
        c += brass * (0.15 + light) * inlay(rim, 0.023, px);
        c += brass * (0.1 + 0.7*light) * inlay(groove, 0.011, px);
        c += amber * (0.12 + pulse*0.5) * halo(h-0.095, 0.074);
        c += brass * (0.32 + pulse) * inlay(h-0.095, 0.014, px);
        c += amber * (0.15 + pulse*1.8) * inlay(flutes, 0.085, px*6.0)
            * inlay(h-0.145, 0.022, px);
    }
    return c;
}

vec3 gallery(float x, float y, float distanceAlongAxis, float px, float light) {
    float strip = abs(fract(x*5.0 + 0.5) - 0.5);
    float flare = 0.5 + 0.5*sin(1.3*distanceAlongAxis + 2.73*iTime + floor(5.0*x+0.5)*2.5);
    float slot = abs(fract(y*1.667) - 0.5);
    vec3 c = slate * (0.072 + 0.48*light*strip);
    c += slate * (0.14 + light*0.27) * halo(strip - 0.32, 0.05) * halo(y-3.3, 1.3);
    c += brass * 0.13 * halo(strip, 0.09);
    c += slate * light * inlay(strip - 0.415, 0.012, px);
    c += amber * (0.08 + 1.9*flare*flare) * halo(strip, 0.035) * smoothstep(0.1, 0.18, slot);
    c += amber * (0.21 + 0.48*flare) * halo(x - 0.94, 0.025);
    c += brass * (0.65 + flare) * inlay(x - 0.94, 0.006, px*0.45);
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5*iResolution.xy) / iResolution.y;
    vec2 ray = uv - vec2(0.039*sin(iTime*0.13), 0.024*cos(iTime*0.175));
    ray = nwRot(0.056*sin(0.1*iTime)) * ray;
    float slope = max(length(ray) * 1.66, 0.0001);
    float camera = mod(0.87*iTime + 1.1, bay);
    float a = slope > 0.0001 ? atan(ray.y, ray.x) : 0.0;
    float x = abs(fract(1.273239545*a + 0.5) * 2.0 - 1.0);
    float arch = 4.42 - 0.73*x - 1.04*x*x - 0.22*smoothstep(0.76, 0.85, x);
    float span = 0.72 + 1.65*x*x*x;
    float y = 1.0 - x;
    float outer = 5.18 - 1.28*y*y - 0.36*y;
    vec3 first = rib(slope, camera, arch, span, 1.12);
    vec3 second = rib(slope, camera - 3.9, outer, 1.18, 0.81);
    vec3 third = rib(slope, camera - 0.42, arch + 1.44, 3.2, 0.5);
    float wall = (7.35 - 1.53*x*x - 2.33*smoothstep(0.84, 0.93, x)) / slope;
    float d = min(min(first.x, second.x), min(third.x, wall));
    float px = max(0.001, 1.22*d/iResolution.y);
    float light = 0.5 + 0.5*cos(2.0*a - 1.2 + 0.32*sin(iTime*0.6) + 4.7*x);
    light *= light;
    vec3 col;
    if (d == first.x) col = gildedArch(first, x, span, px, light);
    else if (d == second.x) col = gildedArch(second, y, 1.18, px, light) * 0.76;
    else if (d == third.x) col = gildedArch(third, x, 3.2, px, light) * 0.52;
    else col = gallery(x, mod(camera + d, bay), d, px, light);

    float fog = 1.0 - exp(-0.036*d);
    col *= 1.0 - fog*fog;
    col += vec3(0.50, 0.32, 0.19) * fog*fog;
    col += amber * (0.22 * halo(slope, 0.18) + 2.6 * halo(slope, 0.034));
    col += brass * (4.5 * halo(slope, 0.009) + 0.31 * halo(ray.y, 0.0018) * halo(ray.x, 0.14));
    col *= max(0.21, 1.0 - 0.48*dot(uv, uv));
    fragColor = vec4(nwTonemap(col), 1.0);
}

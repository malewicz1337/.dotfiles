// Tidal Eclipse
const float tideLine = 0.31;
const float radius = 0.262;
const vec2 sunward = vec2(0.60, -0.80);
const vec3 amber = vec3(1.0, 0.54, 0.295);

float stars(vec2 p, float scale, float px) {
    vec2 cell = p * scale;
    vec2 seed = nwHash22(floor(cell));
    vec2 delta = (fract(cell) - 0.13 - 0.74 * seed) / scale;
    float id = fract(47.5 * seed.x + seed.y);
    float energy = smoothstep(0.65, 1.0, id);
    float r = 0.00044 + 0.00072 * energy * energy;
    float spread = r * r + 0.28 * px * px;
    float pulse = 0.86 + 0.14 * sin(1.6 * iTime + 72.0 * seed.x);
    return energy * pulse * (r * r / spread) * exp(-dot(delta, delta) / spread);
}

vec3 sky(vec2 p, float px) {
    vec2 streak = vec2(p.x * 3.5, (p.y + 0.26 * p.x) * 6.0);
    float dust = nwFbm(streak + vec2(0.0, 0.009 * iTime), 5);
    float mist = exp(-4.2 * p.y) * (0.27 + 1.24 * dust);
    vec3 col = vec3(0.013, 0.021, 0.066) + vec3(0.08, 0.32, 0.56) * mist;
    col += vec3(0.045, 0.13, 0.25) * dust * dust;
    float flecks = stars(p, 52.0, px) + 0.48 * stars(p + 7.3, 122.0, px);
    return col + vec3(0.77, 0.87, 1.0) * flecks * smoothstep(0.04, 0.29, p.y);
}

vec3 gasGiant(vec2 q, vec2 equator, float d, float z) {
    float lat = equator.y + 0.145 * z;
    vec2 uv = vec2(equator.x * 3.0 - 0.025 * iTime, lat * 26.0);
    float currents = nwFbm(uv, 3);
    float belts = nwValueNoise(uv * vec2(1.1, 4.8) + 2.3 * currents);
    float clouds = 0.54 + 0.62 * currents + 0.24 * belts;
    vec3 night = vec3(0.006, 0.012, 0.04) + vec3(0.022, 0.06, 0.117) * clouds * d * d;
    float incidence = dot(q, sunward);
    float dawn = smoothstep(-0.04, 0.61, 0.59 * incidence - 0.81 * z);
    vec3 day = mix(vec3(0.55, 0.19, 0.12), vec3(1.4, 0.91, 0.55), dawn);
    return night + day * clouds * dawn;
}

vec3 orbit(vec3 col, vec2 q, float px) {
    // The sign of the minor axis separates the near ansa from the far one.
    vec2 axis = vec2(0.93, 0.36756);
    vec2 plane = vec2(dot(q, axis), dot(q, vec2(-axis.y, axis.x)));
    float d = length(q);
    float disk = 1.0 - smoothstep(1.0 - px, 1.0 + px, d);
    float light = max(0.0, dot(q, sunward) / max(0.001, d));
    if (disk > 0.0) {
        float z = sqrt(max(0.0, 1.0 - d * d));
        col = mix(col, gasGiant(q, plane, d, z), disk);
    }
    float edge = abs(d - 1.0);
    vec3 rim = mix(vec3(0.095, 0.38, 0.66), amber, smoothstep(0.0, 0.7, light));
    col += rim * (0.2 + 0.76 * light) * (exp(-125.0 * edge) + 0.38 * exp(-15.0 * edge));
    col += amber * (0.36 * light * light) * exp(-4.5 * edge);

    float r = length(plane * vec2(1.0, 6.9));
    if (r > 1.12 && r < 2.57 && (plane.y < 0.0 || disk < 1.0)) {
        float a = smoothstep(1.14, 1.54, r) * (1.0 - smoothstep(2.29, 2.55, r));
        a *= 1.0 - 0.92 * (1.0 - smoothstep(0.016, 0.054, abs(r - 2.04)));
        float footprint = px * length(plane * vec2(1.0, 47.61)) / r;
        float striae = nwValueNoise(vec2(32.0 * r, 2.0)) - 0.5;
        a *= 0.68 + 0.55 * striae * (1.0 - smoothstep(0.019, 0.067, footprint));
        a += 0.38 * exp(-85.0 * abs(r - 2.44)) + 0.32 * exp(-72.0 * abs(r - 1.48));
        float shade = smoothstep(-1.28, 0.79, plane.x);
        vec3 ice = mix(vec3(0.12, 0.25, 0.44), vec3(0.95, 0.66, 0.45), shade);
        ice *= 0.52 + 0.48 * smoothstep(-1.1, -0.35, plane.x + 0.5 * plane.y);
        ice += vec3(0.18, 0.31, 0.44) * smoothstep(1.58, 2.0, abs(plane.x));
        col = mix(col, ice, a * (plane.y < 0.0 ? 1.0 : 1.0 - disk));
    }
    return col;
}

vec3 atmosphere(vec3 col, vec2 p, float trail) {
    float haze = exp(-10.5 * p.y);
    float glow = exp(-4.0 * abs(trail) - 6.0 * p.y);
    col = mix(col, vec3(0.22, 0.51, 0.67), 0.63 * haze);
    col += vec3(0.89, 0.36, 0.12) * glow;
    if (p.y < 0.28) {
        vec2 wind = vec2(4.1 * p.x - iTime * 0.021, 41.0 * p.y);
        float wisps = nwFbm(wind + nwValueNoise(wind * 0.53), 4);
        float cloud = smoothstep(0.44, 0.76, wisps) * (1.0 - smoothstep(0.0, 0.28, p.y));
        col = mix(col, vec3(0.08, 0.22, 0.37) + amber * glow, cloud * 0.83);
    }
    return col + amber * exp(-10.0 * abs(trail) - 20.0 * p.y);
}

vec3 ocean(vec2 p, float trail) {
    float depth = -p.y / tideLine;
    float range = 1.0 / (depth + 0.19);
    vec2 sea = vec2(p.x * 9.0, 16.0) * range;
    // Fade short waves into the reflected horizon before they alias.
    float footprint = 16.0 * range * range / (iResolution.y * tideLine);
    float fine = 1.0 - smoothstep(0.21, 0.64, footprint);
    float broad = 1.0 - smoothstep(0.48, 1.62, footprint);
    float t = iTime;
    float swell = nwValueNoise(sea + vec2(0.09, 0.52) * t) - 0.5;
    sea.y += 0.68 * swell;
    float chop = nwValueNoise(sea * vec2(2.9, 2.4) + vec2(-0.21, 0.76) * t) - 0.5;
    float ripple = nwValueNoise(sea * vec2(7.1, 5.8) + vec2(0.37, 1.1) * t) - 0.5;
    float wave = 0.42 * sin(4.9 * sea.y + 1.3 * sea.x + 2.4 * t + 1.7 * chop);
    wave += 0.30 * fine * sin(8.2 * sea.y - 2.3 * sea.x + 3.6 * t + 2.1 * ripple);
    wave = broad * (wave + chop + 0.8 * fine * ripple) + 0.47 * swell;
    float crest = smoothstep(-0.42, 0.93, wave);
    float distanceFog = exp(-4.6 * depth);
    vec3 col = vec3(0.006, 0.02, 0.06) + vec3(0.03, 0.15, 0.24) * distanceFog;
    col += vec3(0.04, 0.36, 0.53) * crest * crest * (1.05 - 0.64 * depth);
    float x = (trail + 0.135 * depth * (swell + chop)) / (0.056 + 0.18 * depth);
    float path = exp(-x * x);
    float flash = smoothstep(0.39, 0.76, wave - 0.22 * x * x);
    col += amber * (0.81 * path * crest + flash) * (1.0 - 0.61 * depth);
    col += vec3(0.78, 0.35, 0.19) * distanceFog * exp(-5.0 * abs(trail));
    vec3 horizon = vec3(0.16, 0.38, 0.53) + amber * exp(-5.0 * abs(trail));
    return mix(horizon, col, smoothstep(0.0, 0.074, depth));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float px = 1.0 / iResolution.y;
    vec2 p = fragCoord * px - vec2(0.5 * iResolution.x * px, tideLine);
    vec2 center = vec2(0.055, 0.322) + 0.009 * vec2(sin(0.044 * iTime), cos(0.06 * iTime));
    float trail = p.x - center.x - sunward.x * radius;
    vec3 col;
    if (p.y >= 0.0) {
        col = sky(p, px);
        col = orbit(col, (p - center) / radius, px / radius);
        col = atmosphere(col, p, trail);
    } else {
        col = ocean(p, trail);
    }
    vec2 uv = fragCoord / iResolution.xy - 0.5;
    col *= 1.0 - 0.96 * dot(uv, uv);
    col += (nwHash21(fragCoord) - 0.5) / 165.0;
    fragColor = vec4(col, 1.0);
}

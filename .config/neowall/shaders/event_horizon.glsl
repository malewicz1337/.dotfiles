const float shadow = 0.146;

float stars(vec2 p, float density) {
    vec2 cell = p * density;
    vec2 seed = nwHash22(floor(cell));
    vec2 d = fract(cell) - 0.15 - 0.7 * seed;
    float size = density * max(0.00065, 0.72 / iResolution.y);
    return smoothstep(0.79, 1.0, seed.x) * exp(-dot(d, d) / (size * size));
}

vec3 sky(vec2 p) {
    vec2 q = nwRot(0.7) * p;
    float cloud = nwFbm(q * vec2(3.0, 5.0) + vec2(23.0, 4.0), 4);
    float dust = nwFbm(q * vec2(6.0, 20.0) + cloud * 4.0, 5);
    float lane = exp(-6.0 * abs(q.y + 0.6 * cloud - 0.48));
    vec3 haze = mix(vec3(0.08, 0.19, 0.39), vec3(0.51, 0.21, 0.20), cloud);
    float flecks = stars(p, 42.0) + 0.52 * stars(p, 114.0);
    return vec3(0.009, 0.016, 0.036) + 1.36 * haze * lane * dust * dust
           + vec3(0.75, 0.84, 1.0) * flecks * (0.55 + lane);
}

// Two interleaved spirals turn at different rates without accumulating
// unbounded shear (and subpixel streaks) as the desktop stays open.
float streams(float r, vec2 orbit, float t) {
    float twist = log(r);
    vec2 flow = nwRot(0.24 * t + 3.0 * twist) * orbit;
    vec2 eddies = nwRot(0.51 * t + 5.0 * twist) * orbit;
    float warp = nwValueNoise(flow * 4.0 + r * 17.0) - 0.5;
    float band = r + 0.007 * warp;
    float clouds = nwValueNoise(vec2(flow.x * 2.5, band * 38.0));
    float fine = nwValueNoise(vec2(eddies.y * 4.0, band * 210.0));
    float knots = nwValueNoise(vec2(eddies.x * 8.0, band * 480.0));
    return 0.16 + clouds * (0.4 + 2.3 * fine * fine) + 0.42 * knots;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 p = nwRot(0.195 + 0.046 * sin(0.12 * iTime)) * (uv - vec2(0.0, 0.035));
    float b = max(length(p), 0.0001);
    vec2 dir = p / b;
    float px = 1.0 / iResolution.y;
    float escape = smoothstep(shadow - px, shadow + 2.0 * px, b);
    vec2 source = dir * (b - 0.027 / max(b, shadow));
    vec3 col = sky(source + vec2(0.002 * iTime, 0.0)) * escape;

    // Intersect the inclined disk in the ray's orbital plane. A first-order
    // deflection lifts its far side into an arch above the captured rays.
    float tilt = 0.123 + 0.027 * sin(0.19 * iTime);
    vec2 phase = normalize(vec2(-dir.y, tilt));
    float bend = 1.0 - phase.x;
    float r = b * b / (b * phase.y + 0.028 * bend * bend);
    vec2 orbit = vec2(dir.x * phase.y, phase.x * sqrt(1.0 + tilt * tilt));
    float front = smoothstep(-0.1, 0.1, phase.x);
    float disk = smoothstep(0.145, 0.182, r) * (1.0 - smoothstep(0.57, 1.05, r));
    disk *= mix(escape, 1.0, front);
    float beam = 0.94 - 0.57 * dir.x;
    float heat = 0.24 / max(r, 0.14);
    vec3 hot = mix(vec3(1.0, 0.24, 0.044), vec3(1.0, 0.69, 0.38), 0.58 * heat);
    if (disk > 0.0) {
        float filaments = streams(r, orbit, iTime);
        float energy = 2.7 * disk * heat * heat * beam * filaments;
        col = mix(col, vec3(0.028, 0.009, 0.006), min(disk * 1.9, 0.9));
        col += 1.0 - exp(-hot * energy);
    }

    // A compressed secondary image just outside the photon ring.
    float edge = b - shadow;
    float arc = 0.017 + 0.018 * max(0.0, -dir.y);
    float echo = exp(-abs(edge - arc) * 105.0) * (1.0 - front * 0.42);
    echo *= 0.35 + 0.65 * nwValueNoise(vec2(edge * 310.0, dir.x * 4.0 + iTime * 0.32));
    float ring = exp(-abs(edge) / (0.0012 + px)) + 0.24 * exp(-abs(edge) * 65.0);
    col += vec3(1.0, 0.71, 0.46) * (0.8 * ring + 0.87 * echo) * beam;
    float flare = exp(-abs(p.y) * 13.0 - abs(p.x) * 2.8);
    float haze = flare * (1.0 - smoothstep(-0.018, 0.014, p.y)) + 0.33 * exp(-7.5 * abs(edge));
    col += vec3(0.53, 0.18, 0.062) * haze * beam * smoothstep(0.066, shadow, b);
    col *= 1.0 - 0.58 * dot(uv, uv);
    fragColor = vec4(col, 1.0);
}

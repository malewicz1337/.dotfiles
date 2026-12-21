// The angle repeats after exactly one turn, including across the polar seam.
float infall(float angle, float radius, float lanes, float t) {
    float lane = (angle / NW_TAU + 0.5) * lanes;
    float column = floor(lane);
    float seed = nwHash11(column + lanes);
    float speed = 0.15 + seed * 0.19;
    float depth = 3.5 * sqrt(max(0.0, radius - 0.14)) + t * speed;
    vec2 id = vec2(column, floor(depth));
    vec2 h = nwHash22(id);
    float dx = (fract(lane) - (0.2 + 0.6 * h.x)) * radius * NW_TAU / lanes;
    float dy = fract(depth) - 0.52;
    float width = 0.00037 + 0.50 / iResolution.y;
    float tail = smoothstep(-0.021, 0.0, dy) * exp(-max(dy, 0.0) * 18.0);
    float pulse = 0.46 + 0.54 * smoothstep(0.14, 0.42, radius);
    return exp(-abs(dx) / width) * tail * smoothstep(0.57, 0.98, h.y) * pulse;
}

vec3 innerSky(vec2 p, float t) {
    // The stars inside the rift turn more slowly than the outer current.
    vec2 grid = nwRot(t * 0.026) * p * 64.0;
    vec2 id = floor(grid);
    vec2 seed = nwHash22(id);
    vec2 d = fract(grid) - 0.5 - 0.65 * (seed - 0.5);
    float sparkle = 0.5 + 0.45 * sin(t * 0.78 + 83.0 * seed.y);
    float dotLight = exp(-dot(d, d) * 570.0) * smoothstep(0.66, 1.0, seed.x);
    vec3 rim = vec3(0.025, 0.075, 0.22) * pow(min(length(p) / 0.158, 1.0), 5.0);
    return rim + dotLight * sparkle * vec3(0.59, 0.87, 1.0);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 center = vec2(0.499, 0.489);
    vec2 p = (0.5 - center) * vec2(1.5, 1.0) + s * vec2(1.0, -1.0) * (0.946 / max(1.0, iResolution.x / (1.5 * iResolution.y)));
    float r = max(0.00001, length(p));
    vec2 n = p / r;
    float angle = atan(n.y, abs(n.x) < 0.00001 ? 0.00001 : n.x);
    float edge = r - 0.156;
    float veil = smoothstep(-0.03, 0.0, edge);
    float wave = sin(57.0 * edge + 1.35 * t + 2.0 * sin(5.0 * angle + t * 0.4));
    float current = nwFbm(3.0 * n + vec2(r * 8.0 + t * 0.22, t * 0.13), 3);
    float deflection = exp(-7.0 * abs(edge));
    float shift = 0.008 * wave + 0.020 * (current - 0.5);
    float spin = 0.059 * sin(t * 0.24) + shift * 1.4;
    vec2 ray = nwRot(spin * deflection) * p;
    ray *= 1.0 + deflection * (0.021 * sin(t * 0.7) + 0.011 * wave);
    vec2 uv = center + ray * vec2(1.0 / 1.5, 1.0);
    vec3 col = textureGrad(iChannel0, uv, dFdx(uv), dFdy(uv)).rgb;
    float flux = sin(27.0 * r + t * 1.8 - angle * 3.0 + 6.0 * current);
    col *= (0.81 + 0.28 * current + 0.13 * flux) * (1.0 - 0.51 * dot(p, p));
    if (r < 0.161) col += innerSky(p, t) * (1.0 - smoothstep(0.136, 0.161, r));
    if (r > 0.147) {
        float streaks = infall(angle, r, 144.0, t) + 0.52 * infall(angle, r, 282.0, t * 1.36);
        col += vec3(0.50, 0.87, 1.0) * streaks * veil;
        float flare = max(0.0, 2.0 * current - 0.45) * exp(-22.0 * abs(edge));
        col += vec3(0.07, 0.41, 0.93) * flare * veil;
    }
    fragColor = vec4(col, 1.0);
}

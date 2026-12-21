float drizzle(vec2 p) {
    p.x -= p.y * 0.095;
    p *= vec2(88.0, 13.0);
    float lane = nwHash11(floor(p.x));
    p.y += iTime * (2.8 + 1.6 * lane) + 80.0 * lane;
    vec2 seed = nwHash22(floor(p));
    vec2 d = fract(p) - vec2(0.16 + 0.68 * seed.x, 0.5);
    float width = clamp(82.0 / iResolution.y, 0.045, 0.16);
    float drop = 1.0 - smoothstep(0.0, width, abs(d.x));
    float trail = smoothstep(-0.10, -0.04, d.y) * (1.0 - smoothstep(-0.04, 0.23, d.y));
    return drop * trail * smoothstep(0.62, 0.95, seed.y);
}

float ripples(vec2 p) {
    p.y += nwHash11(floor(p.x));
    vec2 cell = floor(p);
    float phase = 0.59 * iTime + nwHash21(cell + 7.2);
    vec2 center = 0.26 + 0.48 * nwHash22(cell + floor(phase) * vec2(1.3, 3.7));
    float age = fract(phase);
    vec2 d = fract(p) - center;
    float ring = 1.0 - smoothstep(0.0, 0.042, abs(length(d) - 0.21 * sqrt(age)));
    return ring * smoothstep(0.015, 0.075, abs(d.y)) * smoothstep(0.0, 0.16, age) * (1.0 - age);
}

float glow(vec2 d) {
    d.x *= 1.778;
    return 1.0 / (1.0 + 460.0 * dot(d, d));
}

float beam(vec2 d) {
    float spread = 0.024 + 0.32 * max(0.0, d.y);
    return (1.0 - smoothstep(0.0, spread, abs(d.x)))
         * smoothstep(-0.015, 0.035, d.y) * (1.0 - smoothstep(0.045, 0.26, d.y));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 screen = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float t = iTime;
    float scale = max(1.0, iResolution.x * 0.5625 / iResolution.y);
    vec2 p = 0.5 + screen * vec2(0.5625, -1.0) * (0.964 / scale);

    // Keep the car, pedestrians and railings out of the moving reflections.
    float left = max(0.235, 0.435 - 1.8 * max(p.y - 0.795, 0.0));
    float right = min(0.705, 0.54 + 3.0 * max(p.y - 0.75, 0.0));
    float road = smoothstep(0.728, 0.77, p.y) * smoothstep(0.0, 0.026, min(p.x - left, right - p.x));
    vec2 wet = p;
    float glints = 0.0;
    if (road > 0.0) {
        vec2 pavement = vec2(p.x - 0.50, 1.0) / (p.y - 0.48);
        float swell = nwValueNoise(pavement * vec2(8.0, 16.0) - vec2(0.18, 0.54) * t);
        float crest = nwValueNoise(pavement * vec2(21.0, 39.0) + vec2(0.24, 0.85) * t + swell);
        float ring = ripples(pavement * vec2(6.0, 5.0));
        wet.y += (swell + 0.55 * crest + ring - 0.775) * 0.0022 * road;
        glints = road * (0.31 * smoothstep(0.67, 0.99, crest) * swell + 0.39 * ring);
    }
    vec3 color = textureGrad(iChannel0, wet, 0.82 * dFdx(p), 0.82 * dFdy(p)).rgb;
    vec3 neon = textureLod(iChannel0, p, 5.6).rgb;
    color = pow(color, vec3(1.10, 1.04, 0.98)) * vec3(0.98, 1.0, 1.10);
    color *= mix(vec3(0.82, 0.90, 1.04), vec3(1.0), smoothstep(0.0, 0.56, p.y));
    color += 0.40 * neon * neon + glints * (color + neon);

    vec2 amber = p - vec2(0.423, 0.519);
    vec2 blue = p - vec2(0.722, 0.192);
    vec3 warm = vec3(1.0, 0.40, 0.11);
    vec3 cool = vec3(0.35, 0.62, 1.0);
    vec3 lamps = warm * glow(amber) + cool * glow(blue)
               + vec3(0.94, 0.09, 0.036) * glow(p - vec2(0.674, 0.67))
               + vec3(0.34, 0.20, 1.0) * glow(p - vec2(0.315, 0.631));
    vec3 cones = warm * beam(amber) + cool * beam(blue);
    color += 0.32 * lamps;
    color += drizzle(screen) * (0.34 * cones + 0.27 * lamps + 0.095 * neon);

    // Low steam catches the shop lights; a thinner veil rises under the lamps.
    vec2 street = (p - vec2(0.495, 0.716)) * vec2(5.8, 20.0);
    float vapor = exp(-dot(street, street));
    if (vapor > 0.001 || cones.b > 0.0) {
        vec2 flow = p * vec2(13.0, 21.0) + t * vec2(-0.13, 0.12);
        float billow = nwFbm(flow, 3);
        float wisp = nwFbm(flow * vec2(1.35, 2.3) + 1.75 * billow - vec2(0.11 * t, 0.0), 3);
        float density = smoothstep(0.31, 0.75, 0.45 * billow + 0.55 * wisp);
        vec3 haze = vapor * (vec3(0.16, 0.21, 0.32) + 0.39 * neon) + 0.17 * cones;
        color += density * haze * (1.0 - min(color, 1.0));
    }
    color *= 1.0 - 0.23 * dot(screen, screen) / (scale * scale);
    vec3 highlights = max(color - 0.80, 0.0);
    fragColor = vec4(min(color, 0.80) + 0.20 * highlights / (0.20 + highlights), 1.0);
}

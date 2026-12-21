// Seed each petal in a drifting lattice. Flutter and gust shift both the
// moving frame and its silhouette, so a petal never snaps at a cell edge.
vec4 petals(vec2 p, float count, float speed, float size, float blur) {
    float t = iTime;
    float gust = sin(t * 0.57) + 0.43 * sin(1.15 * t);
    p.x += speed * (t + 0.7 * gust) + 0.026 * sin(p.y * 6.0 - t * 0.8);
    p.y += speed * (0.44 * t + 0.32 * sin(t + p.x * 4.0));
    vec2 cell = p * count;
    vec2 seed = nwHash22(floor(cell));
    float spin = 6.28 * seed.x + t * (0.75 + 1.6 * seed.y);
    vec2 offset = 0.18 * vec2(sin(spin), cos(spin * 0.79));
    vec2 q = fract(cell) - 0.5 - 0.31 * (seed - 0.5) - offset;
    q = nwRot(spin + 0.55 * gust) * q / (size * (0.56 + 0.65 * seed.y));
    float roll = sin(1.7 * spin);
    q.y = (q.y + 0.2 * q.x * q.x * roll) / (0.15 + 0.43 * abs(roll));
    float rim = length(q) + 0.18 * q.x + 0.22 * max(0.0, q.x - 2.5 * abs(q.y));
    float aa = blur + count / (size * iResolution.y);
    float alpha = (1.0 - smoothstep(1.0 - aa, 1.0 + aa, rim)) * smoothstep(0.45, 0.72, seed.x);
    vec3 tint = mix(vec3(0.56, 0.018, 0.074), vec3(1.0, 0.34, 0.42), 0.5 + 0.5 * roll);
    tint += vec3(0.36, 0.40, 0.44) * smoothstep(0.3, 1.0, q.y) * max(roll, 0.0);
    return vec4(tint, alpha);
}

float snow(vec2 p, float count, float speed) {
    p += speed * iTime * vec2(0.68, 0.45);
    vec2 cell = p * count;
    vec2 seed = nwHash22(floor(cell));
    vec2 d = fract(cell) - 0.5 - 0.6 * (seed - 0.5);
    d.x += 0.13 * sin(iTime * 1.7 + 17.0 * seed.y);
    return exp(-620.0 * dot(d, d)) * smoothstep(0.48, 1.0, seed.x);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 screen = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float t = iTime;
    float fit = max(1.0, iResolution.x / (iResolution.y * 1.778));
    vec2 p = screen * vec2(0.5625, -1.0) / fit;
    p *= 0.96 - 0.017 * sin(t * 0.16);
    p += 0.5 + vec2(0.01 * sin(0.22 * t), 0.007 * cos(0.16 * t));
    float wind = nwValueNoise(vec2(p.x * 9.0 + t * 0.48, p.y * 5.0));
    vec3 base = textureLod(iChannel0, p, 0.4).rgb;
    float leaves = smoothstep(0.04, 0.25, base.r - base.g) * (1.0 - smoothstep(0.56, 0.92, p.y));
    vec2 drift = vec2(0.003, 0.004) * (wind - 0.5);
    vec3 color = mix(base, textureLod(iChannel0, p + drift, 0.4).rgb, leaves);

    // Broken shafts of light through the canopy and low fog at the gate.
    float angle = (p.x - 0.09) / (p.y + 0.19);
    float rays = nwFbm(vec2(angle * 9.0, t * 0.13), 4);
    float clearing = exp(-3.8 * length((p - vec2(0.31, 0.22)) * vec2(1.5, 1.0)));
    float mist = nwFbm(p * vec2(5.0, 14.0) + vec2(t * 0.16, 0.0), 4);
    float fog = exp(-13.0 * abs(p.y - 0.75 + 0.12 * mist));
    color += vec3(0.64, 0.89, 1.0) * (0.56 * rays * clearing + 0.28 * fog * mist);
    color += vec3(0.89, 0.95, 1.0) * (0.4 * snow(screen, 23.0, 0.06) + 0.6 * snow(screen, 9.0, 0.12));
    vec4 far = petals(screen, 12.0, 0.074, 0.055, 0.12);
    vec4 mid = petals(screen, 6.8, 0.134, 0.058, 0.06);
    vec4 near = petals(screen, 2.9, 0.232, 0.080, 0.43);
    color = mix(color, far.rgb, far.a * 0.75);
    color = mix(color, mid.rgb, mid.a);
    color = mix(color, near.rgb, near.a * 0.82);
    color *= 1.0 - 0.46 * dot(screen, screen);
    fragColor = vec4(color, 1.0);
}

// A travelling gust passes through the wildflowers and then the tree canopy.
float breeze(vec2 p, float t) {
    float wave = 15.0 * p.x + 6.0 * p.y - t * 1.65;
    float gust = nwValueNoise(vec2(p.x * 3.7 - 0.32 * t, 7.0 * p.y));
    return (0.23 + gust) * (sin(wave) + 0.36 * sin(2.3 * wave - p.y * 39.0));
}

vec3 spell(vec2 p, float t) {
    vec2 field = vec2(1.5, 1.0) * p * 9.0;
    field += t * vec2(-0.16, 0.24);
    vec2 id = floor(field);
    vec2 seed = nwHash22(id);
    vec2 d = fract(field) - 0.5 - 0.48 * (seed - 0.5);
    float phase = 6.283 * seed.x + t * (0.83 + 0.54 * seed.y);
    d += vec2(0.13 * sin(phase), 0.09 * cos(phase * 1.2));
    float light = smoothstep(-0.45, 1.0, cos(phase)) * smoothstep(0.22, 0.90, seed.y);
    float r = dot(d, d);
    float halo = 0.38 * exp(-180.0 * r) + 1.65 * exp(-3800.0 * r);
    float glint = exp(-88.0 * min(abs(d.x), abs(d.y)) - 21.0 * length(d));
    vec3 hue = mix(vec3(0.32, 0.89, 1.0), vec3(1.0, 0.87, 0.36), seed.x);
    return hue * light * (halo + 0.84 * glint) * smoothstep(0.32, 0.67, p.y);
}

// Curl and turn a few loose petals in the same wind as the flower heads.
vec4 petals(vec2 p, float t) {
    vec2 q = vec2(7.5, 5.0) * p;
    q += vec2(-0.40, 0.12) * t + vec2(0.24 * sin(t * 0.6), 0.24 * sin(4.0 * p.x + t));
    vec2 seed = nwHash22(floor(q) + 18.0);
    float phase = seed.x * NW_TAU + t * (1.4 + seed.y);
    vec2 d = fract(q) - 0.5 + (seed - 0.5) * 0.45;
    d += 0.11 * vec2(sin(phase), cos(phase * 0.8));
    d = nwRot(phase) * d;
    float turn = sin(phase * 1.63);
    d.y = (d.y - 3.0 * d.x * d.x) / (0.21 + 0.39 * abs(turn));
    float alpha = 1.0 - smoothstep(0.016, 0.029, length(d));
    vec3 hue = mix(vec3(0.18, 0.34, 0.82), vec3(0.79, 0.94, 1.0), 0.5 + 0.5 * turn);
    return vec4(hue, alpha * smoothstep(0.48, 0.83, seed.y) * smoothstep(0.22, 0.66, p.y));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * (0.986 / max(1.0, iResolution.x / (1.5 * iResolution.y)));
    vec3 soft = textureLod(iChannel0, uv, 3.6).rgb;
    float grass = smoothstep(0.625, 0.84, uv.y);
    float foliage = smoothstep(0.015, 0.12, max(soft.g, soft.b) - soft.r);
    float depth = grass * (0.08 + 0.92 * foliage);
    float canopy = (1.0 - smoothstep(0.07, 0.35, uv.y)) * (1.0 - smoothstep(0.28, 0.46, uv.x));
    float cloud = (1.0 - smoothstep(0.24, 0.39, uv.y)) * (1.0 - canopy);
    cloud *= smoothstep(0.58, 0.90, soft.b) * (1.0 - smoothstep(0.55, 0.63, uv.x));
    float wind = breeze(uv, t);
    vec2 swing = vec2(wind, 0.16 * sin(6.0 * uv.x + t * 2.0) + 0.11 * wind);
    vec2 st = uv + swing * (0.0048 * depth + 0.00175 * canopy);
    st.x -= 0.004 * cloud * sin(t * 0.18);
    vec3 col = texture(iChannel0, st).rgb;
    float shadow = smoothstep(0.33, 0.76, nwValueNoise(uv * vec2(3.5, 6.0) - vec2(t * 0.10, 0.0)));
    col *= 1.0 - vec3(0.12, 0.089, 0.044) * shadow * smoothstep(0.45, 0.84, uv.y);
    float rays = nwValueNoise(vec2(30.0 * (uv.x - 0.53 * uv.y), t * 0.12));
    col += vec3(0.12, 0.086, 0.032) * rays * exp(-4.0 * length(uv - vec2(0.30, 0.42)));
    col += spell(uv, t);
    vec4 petal = petals(uv, t);
    fragColor = vec4(mix(col, petal.rgb, petal.a), 1.0);
}

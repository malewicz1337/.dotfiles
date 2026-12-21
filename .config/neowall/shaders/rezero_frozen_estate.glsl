float snowfall(vec2 p, float cells, float speed, float radius) {
    p *= cells;
    p.x -= speed * cells * iTime * 0.18;
    float lane = nwHash11(floor(p.x));
    p.y += speed * cells * iTime * (0.78 + 0.44 * lane) + lane;
    vec2 seed = nwHash22(floor(p));
    vec2 d = fract(p) - 0.5 - (seed - 0.5) * vec2(0.64, 0.88);
    d.x += 0.11 * sin(0.83 * iTime + 6.28 * seed.y);
    float r = radius * (0.65 + 0.65 * lane);
    float edge = 0.55 / iResolution.y;
    return (0.55 + 0.45 * seed.x) * (1.0 - smoothstep(0.0, r + edge, length(d) / cells));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float cover = 0.992 / max(1.0, iResolution.x / (1.5 * iResolution.y));
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * cover;
    vec3 color = texture(iChannel0, uv).rgb;
    float t = iTime;

    // The window bays and their reflections share the same horizontal phase.
    float amber = smoothstep(0.03, 0.43, color.r - color.b);
    if (amber > 0.0) {
        float flame = 0.078 * sin(1.27 * t + 41.0 * uv.x) + 0.042 * sin(2.31 * t - 28.0 * uv.x);
        color += amber * flame * vec3(0.76, 1.0, 0.54);
    }

    float pulse = 0.68 * sin(t * 0.84) + 0.32 * sin(t * 1.37);
    vec2 crown = (uv - vec2(0.655, 0.429)) * vec2(24.0, 15.0);
    vec3 violet = vec3(0.70, 0.31, 1.0);
    color += violet * (0.065 + 0.11 * pulse) * exp(-dot(crown, crown));

    // Wind pulls low mist past the basin, behind the silver tracery.
    vec2 basin = (uv - vec2(0.655, 0.694)) * vec2(5.0, 28.0);
    if (abs(basin.y) < 1.6 && abs(basin.x) < 1.5) {
        vec2 flow = vec2(4.2 * basin.x - 0.27 * t, 1.4 * basin.y);
        float curl = nwValueNoise(flow + vec2(0.09, 0.16) * t);
        float veil = nwValueNoise(2.0 * flow + 1.8 * curl);
        float bank = smoothstep(0.44, 0.59, abs(basin.x)) * (1.0 - smoothstep(0.76, 1.5, abs(basin.x)));
        bank *= 1.0 - smoothstep(0.03, 1.1, abs(basin.y + 0.56 * curl - 0.28));
        color += bank * smoothstep(0.24, 0.84, 0.5 * (curl + veil)) * vec3(0.17, 0.11, 0.23);
    }

    // Light moves across the ice; the cracks and paving stay rigid.
    if (uv.y > 0.72 && abs(basin.x) < 0.63) {
        float ice = smoothstep(0.72, 0.75, uv.y) * (1.0 - smoothstep(0.12, 0.63, abs(basin.x)));
        float glint = nwValueNoise(uv * vec2(26.0, 146.0) - vec2(0.29, 0.49) * t);
        color += ice * violet * color.b * (0.10 * pulse + 0.19 * (glint - 0.5));
    }

    float snow = 0.68 * snowfall(s, 8.0, 0.034, 0.00145) * (1.0 - smoothstep(0.66, 0.84, uv.y));
    snow += 0.73 * snowfall(s + 3.7, 4.5, 0.061, 0.0026);
    color = mix(color, vec3(0.92, 0.95, 1.0), min(1.0, snow));
    fragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}

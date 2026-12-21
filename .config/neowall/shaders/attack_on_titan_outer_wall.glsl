// Source pixels, with the chimney mouth at the origin and height positive up.
float chimney(vec2 p, vec2 mouth, float size) {
    vec2 d = (p - mouth) / size;
    float h = -d.y;
    if (h < 0.0 || h > 220.0 || d.x < -60.0 || d.x > 240.0) return 0.0;

    float age = h * 0.037 - 1.15 * iTime + mouth.x;
    float width = 12.0 + h * 0.25;
    float drift = h * (0.10 + 0.0026 * h + 0.09 * sin(age));
    float x = (d.x - drift) / width;
    if (abs(x) > 1.6) return 0.0;
    float swirl = nwFbm(vec2(x * 1.8 + mouth.x, age), 3);
    float body = 1.0 - smoothstep(0.0, 1.15, abs(x + 0.8 * (swirl - 0.5)));
    float fade = smoothstep(0.0, 7.0, h) * (1.0 - smoothstep(18.0, 220.0, h));
    return body * fade * (0.12 + 0.46 * smoothstep(0.24, 0.76, swirl));
}

float swift(vec2 d, float span, float phase, float aa) {
    if (max(abs(d.x), abs(d.y)) > span + aa) return 0.0;
    float wing = abs(d.x) / span;
    float beat = sin(iTime * 11.0 + phase) * smoothstep(-0.3, 0.6, sin(2.1 * iTime + phase));
    float arch = wing * (0.95 - 0.74 * wing + 0.55 * beat);
    float edge = abs(d.y + span * arch + 0.12 * d.x) - span * (0.17 - 0.15 * wing);
    return 1.0 - smoothstep(-aa, aa, max(edge, abs(d.x) - span));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float crop = 0.992 / max(1.0, iResolution.x / (1.5 * iResolution.y));
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * crop;
    vec2 p = uv * vec2(1536.0, 1024.0);
    vec3 color = texture(iChannel0, uv).rgb;

    // Project drifting breaks in the clouds down the sunlit masonry and rooftops.
    float parapet = 40.0 + 0.315 * p.x;
    float ground = smoothstep(-12.0, 12.0, p.y - parapet);
    if (ground > 0.0) {
        vec2 shadow = vec2(p.x + 0.72 * p.y - 33.0 * iTime, p.y * 1.6) / 385.0;
        float opening = smoothstep(0.32, 0.69, nwValueNoise(shadow) + 0.14 * nwValueNoise(shadow * 3.1));
        float warm = smoothstep(-0.025, 0.22, color.r - color.b);
        color *= 1.0 + ground * (0.23 + 0.77 * warm) * (opening - 0.72) * vec3(0.33, 0.26, 0.15);
    }

    float smoke = chimney(p, vec2(101.0, 501.0), 1.15)
                + chimney(p, vec2(186.0, 524.0), 0.84)
                + chimney(p, vec2(560.0, 591.0), 0.42)
                + chimney(p, vec2(1368.0, 737.0), 1.07);
    color = mix(color, vec3(0.94, 0.87, 0.77), smoke);

    float x = 1720.0 - mod(iTime * 69.0 + 310.0, 2450.0);
    vec2 flock = p - vec2(x, 121.0 + 0.135 * x + 13.0 * sin(iTime * 0.67));
    if (abs(flock.x) < 140.0 && abs(flock.y) < 70.0) {
        float aa = 630.0 * crop / iResolution.y;
        float birds = swift(flock, 9.0, 0.0, aa)
                    + swift(flock - vec2(43.0, -24.0 + 7.0 * sin(iTime)), 7.0, 1.4, aa)
                    + swift(flock - vec2(79.0, 18.0 + 9.0 * cos(0.77 * iTime)), 8.0, 4.5, aa)
                    + swift(flock - vec2(117.0, -5.0 + 6.0 * cos(iTime)), 6.0, 2.8, aa);
        color = mix(color, vec3(0.12, 0.14, 0.20), 0.86 * birds);
    }
    fragColor = vec4(min(color, vec3(1.0)), 1.0);
}

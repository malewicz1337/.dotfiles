float falloff(vec2 p, vec2 center, vec2 radius) {
    vec2 d = (p - center) / radius;
    return exp2(-dot(d, d));
}

// The gap in the rafters follows the inverted finial, then the dark strip above the roof.
float ceilingGallery(vec2 p) {
    float finial = 289.0 - max(0.505 * (1170.0 - p.x), 0.623 * (p.x - 1170.0));
    float roof = min(250.0, 200.0 + 0.30 * (p.x - 1320.0));
    float gap = max(finial, roof) - p.y;
    return smoothstep(843.0, 887.0, p.x) * smoothstep(-7.0, 7.0, gap);
}

float floorLamp(vec2 p, vec2 base, float phase) {
    float light = 0.38 * sin(phase) + 0.11 * sin(2.83 * phase);
    float paper = falloff(p, base - vec2(0.0, 32.0), vec2(28.0, 42.0));
    float spill = falloff(p, base, vec2(97.0, 31.0));
    return light * (paper + spill);
}

float embers(vec2 p, float spacing, float speed, float radius) {
    vec2 cell = p / spacing;
    float lane = nwHash11(floor(cell.x));
    cell.y += lane + iTime * (speed / spacing) * (0.7 + lane);
    vec2 seed = nwHash22(floor(cell));
    float phase = 6.28 * seed.y + iTime * (0.48 + 0.38 * seed.x);
    vec2 center = 0.23 + 0.54 * seed + vec2(0.13 * sin(phase), 0.05 * cos(phase));
    vec2 d = (fract(cell) - center) * vec2(1.0, 0.72) * (spacing / radius);
    float r2 = dot(d, d);
    float heat = 0.48 + 0.38 * sin(phase * 1.51 + 4.0 * seed.x);
    return heat * (exp2(-r2) + 0.14 * exp2(-0.095 * r2));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * (0.992 / max(1.0, iResolution.x / (1.5 * iResolution.y)));
    vec2 size = vec2(1536.0, 1024.0);
    vec2 p = uv * size;
    float gallery = ceilingGallery(p);
    p.y -= gallery * (2.75 * sin(0.34 * t) + 0.48 * sin(0.65 * t));
    vec3 color = textureGrad(iChannel0, p / size, dFdx(uv), dFdy(uv)).rgb;

    float warmth = smoothstep(0.025, 0.32, color.r - color.b);
    float lantern = 0.31 * sin(1.07 * t + 0.8) + 0.085 * sin(2.76 * t);
    vec2 flame = vec2(222.0 + 16.0 * sin(1.59 * t), 419.0 + 12.0 * cos(1.31 * t));
    float paper = falloff(p, flame, vec2(130.0, 153.0));
    float rail = falloff(p, vec2(252.0, 769.0), vec2(244.0, 123.0));
    float light = (0.18 + lantern) * paper + 0.75 * lantern * rail;
    light += 0.36 * gallery * sin(0.73 * t + p.x * 0.011);

    if (p.x > 740.0 && p.y > 280.0 && p.y < 790.0) {
        light += floorLamp(p, vec2(989.0, 563.0), t * 1.13 + 2.0);
        light += floorLamp(p, vec2(1168.0, 534.0), t * 0.92 + 5.3);
        light += floorLamp(p, vec2(1420.0, 644.0), t * 1.29 + 0.5);
        light += 0.31 * falloff(p, vec2(1160.0, 484.0), vec2(330.0, 84.0)) * sin(0.67 * t - p.x * 0.009);
    }

    // The staircase windows come up in succession as the light descends the shaft.
    float shaft = falloff(p, vec2(627.0, 493.0), vec2(354.0, 432.0));
    light += shaft * (0.42 * sin(0.82 * t - p.y * 0.022) + 0.18 * sin(t + p.x * 0.027));
    color += warmth * light * color * (1.07 - color) * vec3(0.78, 1.0, 0.70);
    color += (0.06 + 0.12 * lantern) * paper * vec3(1.0, 0.47, 0.08);

    float sparks = shaft * embers(p, 115.0, 8.0, 1.32);
    sparks += (0.55 * shaft + paper + 0.38 * rail) * embers(p, 197.0, 17.0, 2.26);
    color += sparks * (1.0 - warmth) * vec3(1.0, 0.51, 0.12);
    fragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}

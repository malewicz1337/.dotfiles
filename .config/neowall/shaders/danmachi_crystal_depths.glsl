// Shore, hanging facets and foreground ferns are anchored to the painted plate.
float lakeMask(vec2 p) {
    float shore = 706.0 + 13.0 * smoothstep(935.0, 1500.0, p.x);
    float left = 72.0 + 87.0 * smoothstep(725.0, 762.0, p.y)
               + 35.0 * smoothstep(804.0, 842.0, p.y)
               + 74.0 * smoothstep(854.0, 901.0, p.y)
               + 126.0 * smoothstep(939.0, 1024.0, p.y);
    float right = min(1540.0, 1540.0 - 1.02 * (p.y - 752.0))
                - 128.0 * smoothstep(932.0, 1001.0, p.y);
    return smoothstep(0.0, 15.0, p.y - shore)
         * smoothstep(0.0, 26.0, min(p.x - left, right - p.x));
}

float crystalLight(vec2 p, vec3 c, float t) {
    float edge = 155.0 + 245.0 * (1.0 - smoothstep(495.0, 665.0, p.x))
               + 237.0 * (1.0 - smoothstep(0.0, 133.0, abs(p.x - 304.0)));
    float quartz = (1.0 - smoothstep(edge, edge + 48.0, p.y))
                 * smoothstep(0.38, 0.82, c.g) * smoothstep(0.02, 0.35, c.b - c.r);
    if (quartz <= 0.0) return 0.0;

    // Refract the two crossing light fronts differently on adjacent facets.
    vec2 q = p * 0.036 + vec2(1.7 * c.r, 2.1 * (c.g - c.r));
    float a = sin(q.y + 0.62 * q.x + 1.28 * t + 1.6 * sin(q.x - 0.43 * t));
    float b = sin(1.24 * q.x - 0.72 * q.y + 0.81 * t + 1.1 * sin(q.y + 0.5 * t));
    float caustic = 1.0 - smoothstep(0.0, 0.36, abs(a + 0.72 * b));
    return quartz * (0.22 * caustic + 0.063 * a + 0.08 * sin(0.72 * t + 0.009 * p.x));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * (0.992 / max(1.0, iResolution.x / (1.5 * iResolution.y)));
    vec2 size = vec2(1536.0, 1024.0);
    vec2 p = uv * size;
    float t = iTime;
    float water = lakeMask(p);
    vec2 sampleUV = uv;
    float light = 0.0;
    if (water > 0.0) {
        float depth = p.y - 706.0;
        vec2 q = vec2((p.x - 768.0) / 55.0, depth / 7.0) / (1.0 + 0.0025 * depth);
        float swell = nwValueNoise(q - vec2(0.17, 0.57) * t) - 0.5;
        float ripple = nwValueNoise(q * vec2(2.1, 2.8) + vec2(0.28, 0.78) * t + swell) - 0.5;
        float amplitude = water * (0.42 + 0.0032 * depth);
        sampleUV += amplitude * vec2(8.0 * swell + 5.0 * ripple, 2.8 * ripple - 1.9 * swell) / size;
        light = water * (0.18 * swell + 0.26 * smoothstep(0.26, 0.5, ripple));
    }

    vec3 c = textureGrad(iChannel0, sampleUV, dFdx(uv), dFdy(uv)).rgb;
    if (p.y < 690.0) {
        float glow = crystalLight(p, c, t);
        c += glow * vec3(0.83, 0.95, 0.67) * (1.0 - 0.6 * c);
    }
    float gold = smoothstep(0.05, 0.48, c.r - c.b);
    float flame = 0.065 * sin(1.92 * t + 0.037 * p.x) + 0.04 * sin(3.26 * t - 0.016 * p.x);
    c *= 1.0 + light + gold * flame;
    c *= mix(vec3(0.88, 0.80, 0.93), vec3(1.0), smoothstep(0.24, 0.92, c.g));
    fragColor = vec4(min(c, 1.0), 1.0);
}

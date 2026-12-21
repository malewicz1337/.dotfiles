float beacon(vec2 d, float phase) {
    float pulse = smoothstep(0.35, 0.99, sin(iTime * 1.92 + phase));
    return pulse * (exp2(-dot(d, d) / 10.0) + 0.24 * exp2(-dot(d, d) / 92.0));
}

// Each route ends at the silhouette of a tower in the 1536 x 1024 painting.
void flyby(inout vec3 color, vec2 p, vec2 start, vec2 end, float age, float size, float aa) {
    float progress = fract(age);
    vec2 d = (p - mix(start, end, progress)) / size;
    d.x *= sign(end.x - start.x);
    if (abs(d.y) > 18.0 || abs(d.x + 12.0) > 45.0) return;

    float edge = aa / size;
    float roof = min(4.5, 6.0 - abs(d.x - 1.0) * 0.54);
    float hull = max(abs(d.x) - 15.0, max(d.y - 2.8, -d.y - max(1.6, roof)));
    vec3 vehicle = mix(color, vec3(0.041, 0.046, 0.14), 1.0 - smoothstep(-edge, edge, hull));
    float cabin = max(abs(d.x - 3.5) - 4.3, abs(d.y + 1.8) - 0.75);
    vehicle += vec3(0.18, 0.62, 0.87) * (1.0 - smoothstep(-edge, edge, cabin));

    vec2 nose = d - vec2(14.0, 0.0);
    vec2 tail = d + vec2(14.0, 0.0);
    float blink = smoothstep(0.52, 0.99, sin(iTime * 3.4 + size * 15.0));
    float wake = exp2(-abs(tail.y) * 0.76 - abs(tail.x) * 0.105);
    vehicle += vec3(0.52, 0.95, 1.0) * (exp2(-dot(nose, nose) / 4.4) + 0.23 * exp2(-dot(nose, nose) / 36.0));
    vehicle += vec3(1.0, 0.08, 0.27) * (0.8 + 0.7 * blink) * (exp2(-dot(tail, tail) / 7.0) + 0.68 * wake);
    color = mix(color, vehicle, smoothstep(0.0, 0.048, min(progress, 1.0 - progress)));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 s = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 uv = 0.5 + s * vec2(1.0 / 1.5, -1.0) * (0.992 / max(1.0, iResolution.x / (1.5 * iResolution.y)));
    vec2 p = uv * vec2(1536.0, 1024.0);
    float aa = 0.65 * fwidth(p.x);
    vec3 color = texture(iChannel0, uv).rgb;

    float horizon = smoothstep(0.0, 106.0, 106.0 - abs(p.y - 590.0))
                  * smoothstep(0.0, 110.0, min(p.x - 270.0, 1220.0 - p.x));
    if (horizon > 0.0) {
        vec2 wind = p * vec2(0.005, 0.024) - vec2(0.062, 0.013) * iTime;
        float mist = nwValueNoise(wind) + 0.5 * nwValueNoise(2.1 * wind - 0.036 * iTime);
        color += horizon * (mist - 0.65) * vec3(0.115, 0.057, 0.106);
    }

    if (p.x < 290.0 || p.x > 1210.0) {
        // Only the saturated illuminated panels change; their frames remain still.
        if (p.y > 225.0 && p.y < 580.0) {
            float pink = smoothstep(0.41, 0.73, color.r - color.g);
            float cyan = smoothstep(0.42, 0.75, color.g - color.r);
            float wave = 0.5 + 0.5 * sin(p.y * 0.033 + p.x * 0.016 + iTime * 0.72);
            color += wave * (pink * vec3(-0.21, 0.05, 0.29) + cyan * vec3(0.16, -0.25, 0.03));
        }
        float lights = beacon(p - vec2(209.0, 215.0), 0.0) + beacon(p - vec2(65.0, 365.0), 1.4)
                     + beacon(p - vec2(1369.0, 94.0), 2.3) + beacon(p - vec2(1481.0, 101.0), 3.7)
                     + beacon(p - vec2(1340.0, 226.0), 2.3) + beacon(p - vec2(1281.0, 367.0), 5.0);
        color += vec3(1.0, 0.33, 0.16) * lights;
    }

    if (p.y > 265.0 && p.y < 530.0) {
        flyby(color, p, vec2(224, 286), vec2(1337, 365), iTime / 32.0 + 0.18, 1.0, aa);
        flyby(color, p, vec2(1234, 439), vec2(270, 412), iTime / 41.0 + 0.12, 0.72, aa);
        flyby(color, p, vec2(299, 490), vec2(1207, 510), iTime / 53.0 + 0.54, 0.46, aa);
    }
    fragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}

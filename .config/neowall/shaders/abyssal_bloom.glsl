// Abyssal Bloom — a single ribbon making two circuits and three half-turns.
vec2 axis;
float spread;

float ribbon(vec3 p) {
    float r = max(length(p.xy), 0.0001);
    vec2 d = p.xy / r;
    vec2 twice = vec2(d.x * d.x - d.y * d.y, 2.0 * d.x * d.y);
    // Either sign of the half-angle works: opposite sections swap places.
    vec2 h = normalize(d.x > 0.0 ? vec2(1.0 + d.x, d.y) : vec2(d.y, 1.0 - d.x));
    vec2 roll = mat2(d, vec2(-d.y, d.x)) * h;
    vec2 q = vec2(r - 0.98, p.z - 0.135 * dot(twice, axis));
    q = q * mat2(roll, vec2(-roll.y, roll.x));
    float tilt = 0.62 * dot(d, axis) - 0.21;
    q.x = abs(q.x + tilt * q.y) - spread + 0.66 * q.y * q.y / (1.0 + 3.0 * q.y * q.y);
    q.y *= 0.49;
    float skin = length(q) - 0.173 - 0.025 * dot(twice, axis.yx);
    // Shorten steps inside the knot, where the section turns fastest.
    float bound = length(vec2(r - 0.98, p.z)) - 0.95;
    return max(bound, skin * min(0.61, 0.09 + 0.49 * r));
}

vec3 normalAt(vec3 p) {
    vec2 e = vec2(0.001, 0.0);
    return normalize(vec3(ribbon(p + e.xyy) - ribbon(p - e.xyy),
                          ribbon(p + e.yxy) - ribbon(p - e.yxy),
                          ribbon(p + e.yyx) - ribbon(p - e.yyx)));
}

float strip(float x, float width) {
    float t = x / width;
    return exp2(-t * t);
}

vec3 studio(vec3 v) {
    float sky = v.y + 0.19 * v.x + 0.26 * v.z;
    float key = sky - 0.55;
    float left = v.x + 0.67 - 0.27 * v.z;
    float right = v.x - 0.63 + 0.22 * v.y;
    vec3 glow = vec3(0.014, 0.013, 0.029);
    glow += vec3(0.82, 0.94, 1.40) * strip(key, 0.27) * smoothstep(-0.17, -0.07, key);
    glow += vec3(3.2, 3.2, 3.4) * (strip(key + 0.09, 0.034) + 0.32 * strip(key + 0.20, 0.02));
    glow += vec3(1.22, 0.34, 0.57) * strip(left, 0.13);
    glow += vec3(2.6, 1.15, 1.06) * (strip(left - 0.08, 0.03) + 0.46 * strip(left + 0.19, 0.027));
    glow += vec3(0.17, 0.092, 1.08) * (strip(right, 0.14) + 0.31 * strip(right, 0.37));
    glow += vec3(0.84, 1.43, 2.54) * strip(right + 0.04, 0.031);
    glow += vec3(0.21, 0.44, 1.25) * strip(sky + 0.72, 0.068);
    glow += vec3(0.79, 0.86, 1.26) * strip(sky + 0.61, 0.025);
    return glow;
}

vec3 chrome(vec3 p, vec3 view, mat3 model) {
    vec3 n = normalAt(p);
    vec3 ray = reflect(-view, n);
    float edge = 1.0 - clamp(dot(n, view), 0.0, 1.0);
    float phase = 14.0 * edge + 3.2 * p.z + 2.4 * p.x + 1.2 * p.y;
    vec3 film = vec3(0.72, 0.67, 0.88) + vec3(0.28, 0.30, 0.12) * cos(phase + vec3(0.0, 2.1, 4.2));
    float open = smoothstep(0.0, 0.20, ribbon(p + n * 0.56));
    float bounce = smoothstep(0.0, 0.14, ribbon(p + ray * 0.72));
    vec3 light = studio((ray + 0.23 * p) * model);
    light *= (0.19 + 0.81 * open) * (0.12 + 0.88 * bounce);
    light += vec3(0.42, 0.44, 0.99) * edge * edge * edge;
    light *= smoothstep(-1.92, 0.72, dot(p, view));
    return sqrt(nwTonemap(light * film));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float size = min(iResolution.x, iResolution.y);
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) * (3.95 / size);
    float rr = dot(uv, uv);
    vec3 bg = vec3(0.013, 0.012, 0.026) + vec3(0.055, 0.041, 0.11) * exp2(-0.57 * rr);
    fragColor = vec4(bg, 1.0);
    if (rr >= 1.94 * 1.94) return;

    float t = iTime * 0.12;
    axis = vec2(cos(t), sin(t));
    spread = 0.46 + 0.045 * cos(1.4 * t);
    mat3 model = mat3(1.0);
    model[1].yz = nwRot(0.65 + 0.24 * sin(0.8 * t))[0];
    model[2].yz = vec2(-model[1].z, model[1].y);
    mat2 spin = nwRot(t * 0.67 - 0.36);
    model[0].xy = spin[0];
    model[1].xy = spin * model[1].xy;
    model[2].xy = spin * model[2].xy;
    vec3 origin = model * vec3(uv, 0.0);
    vec3 view = model[2];
    float front = sqrt(1.94 * 1.94 - rr);
    float z = front;
    float previous = 0.0;
    float stride = 0.0;
    for (int i = 0; i < 68; ++i) {
        vec3 p = origin + z * view;
        float stepSize = ribbon(p);
        if (stepSize < 0.65 / size) {
            // Refine crossings in the tightly curved inner folds.
            for (int j = 0; j < 3 && stepSize < -0.05 / size; ++j) {
                float back = stride * stepSize / (stepSize - previous);
                p += view * back;
                stride -= back;
                stepSize = ribbon(p);
            }
            fragColor.rgb = chrome(p, view, model);
            break;
        }
        // Extrapolate along grazing rays, limited to the immediate neighborhood.
        float slope = previous - stepSize;
        float speed = stride / max(slope, 0.0001);
        float nearby = 1.0 - smoothstep(0.0, 0.085, stepSize);
        float clearance = smoothstep(0.01, 0.24, dot(p.xy, p.xy));
        stride = stepSize * clamp(speed, 1.0, 1.0 + 2.0 * nearby * clearance);
        previous = stepSize;
        z -= stride;
        if (z < -front) break;
    }
}


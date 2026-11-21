#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    float luma = dot(pixel.rgb, vec3(0.2126, 0.7152, 0.0722));
    float shadows = 1.0 - smoothstep(0.08, 0.48, luma);
    float highlights = smoothstep(0.52, 0.94, luma);
    vec3 graded = mix(pixel.rgb, vec3(0.015, 0.165, 0.165), 0.28 * shadows);
    graded = mix(graded, vec3(1.0, 0.91, 0.74), 0.34 * highlights);
    fragColor = vec4(graded, pixel.a);
}

#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    float luma = dot(pixel.rgb, vec3(0.2126, 0.7152, 0.0722));
    vec3 ramp = vec3(luma, luma * (0.72 + 0.28 * luma), luma * luma);
    fragColor = vec4(mix(vec3(0.035, 0.020, 0.009), vec3(1.0, 0.85, 0.57), ramp), pixel.a);
}

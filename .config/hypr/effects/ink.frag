#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    float luma = dot(pixel.rgb, vec3(0.2126, 0.7152, 0.0722));
    vec3 ink = vec3(0.055, 0.053, 0.050);
    vec3 paper = vec3(0.94, 0.92, 0.87);
    fragColor = vec4(mix(ink, paper, luma), pixel.a);
}

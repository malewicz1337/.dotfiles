#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    vec3 dustyRose = vec3(0.102, 0.049, 0.078);
    vec3 cream = vec3(1.0, 0.962, 0.91);
    fragColor = vec4(mix(dustyRose, cream, pixel.rgb), pixel.a);
}

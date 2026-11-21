#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    float luma = dot(pixel.rgb, vec3(0.2126, 0.7152, 0.0722));
    vec3 muted = mix(vec3(luma), pixel.rgb, 0.78);
    fragColor = vec4(mix(vec3(0.085, 0.080, 0.078), vec3(0.94, 0.93, 0.91), muted), pixel.a);
}

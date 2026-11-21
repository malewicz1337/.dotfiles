#version 300 es
precision highp float;
uniform sampler2D tex;
in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec4 pixel = texture(tex, v_texcoord);
    float luma = dot(pixel.rgb, vec3(0.2126, 0.7152, 0.0722));
    vec3 silver = mix(vec3(0.025, 0.045, 0.080), vec3(0.86, 0.91, 0.97), luma);
    fragColor = vec4(mix(silver, pixel.rgb, 0.32), pixel.a);
}

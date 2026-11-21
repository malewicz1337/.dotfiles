void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec4 cell = texture(iChannel0, fragCoord / iResolution.xy);
    // Keep saturated ANSI and truecolor text legible in monochrome.
    float peak = max(cell.r, max(cell.g, cell.b));
    float luma = dot(cell.rgb, vec3(0.2126, 0.7152, 0.0722));
    float intensity = mix(luma, peak, 0.65);
    float scanline = 1.0 - 0.05 * mod(floor(fragCoord.y), 2.0);
    fragColor = vec4(vec3(0.51, 1.0, 0.60) * intensity * scanline, cell.a);
}

shader_type canvas_item;
render_mode unshaded;
uniform sampler2D background_image : filter_nearest;
uniform ivec2 origin = ivec2(0);
uniform ivec2 logical_size = ivec2(1);
uniform int alpha8 = 0;
void fragment() {
    if (textureSize(TEXTURE, 0) != logical_size || textureSize(background_image, 0) != ivec2(800, 600)) {
        // Graficos HD: las cuentas en pixeles de 800x600 de abajo tomaban otra parte del fondo.
        // La misma mezcla, hecha por la tarjeta sobre el fondo ya dibujado.
        COLOR = vec4(texture(TEXTURE, UV).rgb, float(alpha8) / 255.0);
    } else {
        ivec2 at = ivec2(floor(UV * vec2(logical_size)));
        ivec3 source = ivec3(floor(texture(TEXTURE, (vec2(at) + 0.5) / vec2(logical_size)).rgb * 255.0 + 0.01));
        ivec3 dest = ivec3(floor(texture(background_image, (vec2(at + origin) + 0.5) / vec2(800, 600)).rgb * 255.0 + 0.01));
        // Yugi 0x4a2280 / 0x4a2860: signed difference table, truncation toward zero.
        ivec3 value = dest + (source - dest) * alpha8 / 255;
        COLOR = vec4(vec3(value) / 255.0, 1.0);
    }
}

// 台口外头的裁衣台：平时跟着场灯，灯灭以后只剩桌上那盏油灯照着的样子。
shader_type canvas_item;

uniform sampler2D lamp_tex : filter_linear;
uniform float house = 1.0;
uniform float lamp = 0.0;

vec3 to_lin(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

vec3 to_srgb(vec3 c) {
	return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThan(c, vec3(0.0031308)));
}

void fragment() {
	vec4 a = texture(TEXTURE, UV);
	vec4 b = texture(lamp_tex, UV);
	vec3 y = to_lin(a.rgb);
	y *= max(house - 0.07 * lamp, 0.55 * (1.0 - smoothstep(0.002, 0.024, dot(y, vec3(0.2126, 0.7152, 0.0722)))));      // 同 stage_light.gdshaderinc 的 dim_to
	y += to_lin(b.rgb) * lamp;
	COLOR = vec4(to_srgb(clamp(y, 0.0, 1.0)), a.a);
}

// 真布的幕落在台面上的影子：一格一小张，跟着幕放到的那一格走。只会压暗，倒影里不出现。
shader_type spatial;
render_mode unshaded, blend_mul, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
uniform sampler2D shade : filter_linear, repeat_disable, hint_default_white;
uniform ivec4 keys = ivec4(0);
uniform float part = 0.0;
uniform vec2 cells = vec2(70.0, 74.0); // 一小张几列几行
uniform vec2 sheets = vec2(10.0, 12.0); // 一排几张、一共几排

float _at(vec2 uv, int key) {
	vec2 p = clamp(uv, vec2(0.75) / cells, 1.0 - vec2(0.75) / cells);
	return texture(shade, (vec2(float(key % int(sheets.x)), float(key / int(sheets.x))) + p) / sheets).r;
}

void fragment() {
	float rim = smoothstep(0.0, 0.08, 1.0 - UV.x) * smoothstep(0.0, 0.10, UV.y) * smoothstep(0.0, 0.10, 1.0 - UV.y); // 三面淡出去；台中央那边和左边那幅接着
	float k = mix(1.0, mix(_at(UV, keys.y), _at(UV, keys.z), part), rim);
	ALBEDO = vec3(OUTPUT_IS_SRGB ? pow(k, 1.0 / 2.2) : k);
}

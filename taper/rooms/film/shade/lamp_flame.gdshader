shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled, shadows_disabled;
// 火苗：一片朝着镜头的小面。油灯的火，小，稳，只有尖上轻轻晃。隔着角片看不见它，从破口里露出来。

uniform vec3 core : source_color = vec3(1.0, 0.86, 0.55);
uniform vec3 rim : source_color = vec3(1.0, 0.42, 0.10);
uniform float power = 7.0;
uniform float on : hint_range(0.0, 1.0) = 1.0;

float hash(float p) {
	return fract(sin(p * 127.1) * 43758.5453);
}

float wob(float t) {
	float i = floor(t);
	float f = fract(t);
	return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f)) - 0.5;
}

void vertex() {
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), (INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz));      // 只绕竖轴转，永远朝着镜头
	vec3 wp = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz + vec3(0.0, VERTEX.y, 0.0) + right * VERTEX.x;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wp, 1.0);
}

void fragment() {
	float up = 1.0 - UV.y;
	float x = UV.x * 2.0 - 1.0 - (wob(TIME * 2.6) * 0.9 + wob(TIME * 6.1 + 40.0) * 0.4) * up * up;
	float wide = 0.62 * pow(clamp(up * 5.0, 0.0, 1.0), 0.6) * pow(max(1.0 - up, 0.0), 0.62);
	float d = abs(x) / max(wide, 0.001);
	float body = smoothstep(1.0, 0.35, d);
	float dark = 1.0 - 0.75 * smoothstep(0.22, 0.02, up) * smoothstep(0.7, 0.0, d);                                 // 贴着灯芯那一点是暗的
	ALBEDO = mix(rim, core, smoothstep(0.9, 0.15, d) * smoothstep(1.0, 0.35, up)) * body * dark * power * on;
	ALPHA = body;
}

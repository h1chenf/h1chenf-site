shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled;
// 火苗：一片朝着镜头的小面，形状自己晃。亮度超过 1，光晕靠它起来。

uniform vec3 core : source_color = vec3(1.0, 0.86, 0.55);
uniform vec3 rim : source_color = vec3(1.0, 0.42, 0.10);
uniform float power = 7.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	// 永远朝着镜头，只绕竖轴转
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), (INV_VIEW_MATRIX * vec4(0.0, 0.0, 1.0, 0.0)).xyz));
	vec3 wp = (MODEL_MATRIX * vec4(0.0, VERTEX.y, 0.0, 1.0)).xyz + right * VERTEX.x;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wp, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float up = 1.0 - UV.y;                                      // 0 = 根，1 = 尖
	float sway = (vnoise(vec2(TIME * 3.1, up * 2.0)) - 0.5) * 0.55 * up;
	float wide = mix(0.62, 0.0, pow(up, 1.35)) * (0.9 + 0.2 * vnoise(vec2(TIME * 7.0, 3.0)));
	float d = abs(p.x - sway) / max(wide, 0.001);
	float body = smoothstep(1.0, 0.25, d) * smoothstep(0.0, 0.12, up);
	vec3 c = mix(rim, core, smoothstep(0.75, 0.1, d) * smoothstep(0.95, 0.2, up));
	ALBEDO = c * body * power;
	ALPHA = body;
}

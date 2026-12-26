shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 吊在半空的铁东西（八音盒、弦轮、线）：黑的，只有朝天的棱上有一线冷光。光是现照的。
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec3 lit = vec3(0.60, 0.76, 0.69);
uniform vec3 dark = vec3(0.040, 0.054, 0.060);
uniform vec3 bounce = vec3(0.098, 0.150, 0.165);
uniform vec3 from = vec3(0.10, 0.62, -0.78);     // 光从哪边来：头顶、背后
uniform vec3 pivot = vec3(0.0, 7.0, 0.0);
uniform float turn = 0.0;                       // 一秒转多少弧度（绕自己前后那根轴）

varying vec3 rest;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	rest = VERTEX;
	float a = TIME * turn;
	vec2 d = VERTEX.xy - pivot.xy;
	mat2 r = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	VERTEX.xy = pivot.xy + r * d;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(r * NORMAL.xy, NORMAL.z, 0.0)).xyz;
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	float g = texture(grain, rest.xy * 0.55 + rest.z * 0.4).r - 0.5;
	float rim = pow(1.0 - abs(dot(n, v)), 2.2);
	float l = clamp(dot(n, normalize(from)), 0.0, 1.0);
	float t = smoothstep(0.30, 0.95, l * 0.85 + rim * 0.45 + g * 0.5);
	float under = smoothstep(0.15, 0.95, dot(n, normalize(vec3(-0.55, -0.10, 0.82)))) + g * 0.9;      // 外头云海漫进来的一点，不让正面黑死
	vec3 c = mix(dark * (1.0 + g * 0.8), bounce, clamp(under, 0.0, 1.0) * 0.55);
	ALBEDO = mix(c, lit, t * 0.55);
}

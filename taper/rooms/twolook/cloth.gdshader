shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 吊着的裙子：天在它后头，光从布里透过来；裙摆一层布最透，越往上越厚越黑。那道光扫到的地方接着亮。
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec3 air = vec3(0.30);                 // 隔着的气（线性）
uniform float gone = 0.0;
uniform float thin = 1.0;
uniform float wind = 0.022;
uniform float foot = 0.0;
uniform float head = 5.0;
uniform vec3 dark = vec3(0.010);               // 布自己、透过来的、擦着边的，各是什么亮（线性）
uniform vec3 through = vec3(0.20);
uniform vec3 skim = vec3(0.05);
uniform float catch_ = 0.0;                    // 接着那道光几成

varying vec3 rest;
varying vec3 wp;
varying vec3 wn;
varying float cord;

void vertex() {
	rest = VERTEX;
	cord = COLOR.r;
	vec3 d = VERTEX - CUSTOM0.xyz;
	float ph = COLOR.g * 40.0;
	float a = CUSTOM0.w * wind * (0.66 * sin(TIME * 0.61 + ph) + 0.34 * sin(TIME * 1.07 + ph * 1.7 + d.y * 0.5));
	float b = CUSTOM0.w * wind * 5.0 * sin(TIME * 0.23 + ph * 2.3);
	d = vec3(cos(b) * d.x + sin(b) * d.z, d.y, cos(b) * d.z - sin(b) * d.x);
	vec3 n = vec3(cos(b) * NORMAL.x + sin(b) * NORMAL.z, NORMAL.y, cos(b) * NORMAL.z - sin(b) * NORMAL.x);
	VERTEX = CUSTOM0.xyz + vec3(cos(a) * d.x - sin(a) * d.y, sin(a) * d.x + cos(a) * d.y, d.z);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(n, 0.0)).xyz;
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	if (dot(n, v) < 0.0) {
		n = -n;
	}
	float face = dot(n, v);
	float g = texture(grain, vec2(rest.x * 0.95 + rest.z * 0.6, rest.y * 0.27)).r - 0.5;
	float h = clamp((rest.y - foot) / max(head - foot, 0.1), 0.0, 1.0);
	float thru = thin * smoothstep(0.62, 0.02, h + 0.22 * g) * smoothstep(0.08, 0.85, face);
	float rim = pow(1.0 - face, 2.0) * smoothstep(-0.35, 0.55, n.y);
	float side = clamp(dot(n, normalize(vec3(shaft_dir.x, shaft_dir.y, 0.25))) * 0.72 + 0.28, 0.0, 1.0);
	vec3 c = dark * (1.0 + 0.9 * g) + through * thru * (0.75 + 0.7 * g) + skim * rim;
	c += shaft_col * shaft(wp.xy, 0.30) * catch_ * side * side * (0.75 + 0.6 * g);
	c = mix(c, dark * 0.5, step(0.5, cord));
	ALBEDO = scr(mix(c, air, gone));
}

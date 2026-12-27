shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 地里头的倒影：把人照着地面翻过来，再顺着眼睛看过去的方向落到地面上，地跟前有东西就照样挡得住。
// 积水里照得清楚，湿石板上只是一团暗；离脚越远越淡，水里还轻轻地扯。
uniform sampler2D wet : filter_linear, repeat_disable;          // 地上多湿，和近处那张长卷对得上
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float ground = 0.0;
uniform float strong = 1.0;
uniform float deep = 2.2;                    // 照得见多高
uniform vec3 dark = vec3(0.05);
uniform vec3 shine = vec3(0.92, 0.70, 0.42);  // 自己会亮的那一块（灯笼）在水里是这个颜色
uniform vec2 lit = vec2(-1.0);                // 前头、后头那盏灯笼各多亮；不是灯笼就是负的
const float D0 = 29.729207;
const float CZ = 3.736757;
const float CT = 0.998488;
const float ST = 0.054972;
const vec4 BOX = vec4(-20.5, 20.5, -0.215, 0.275);
varying vec3 g;
varying float down;
varying float glow;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 eye = CAMERA_POSITION_WORLD;
	down = ground - p.y;
	p.x += sin(p.y * 9.0 + TIME * 1.7) * 0.012 * clamp(down * 2.0, 0.0, 1.0);
	g = eye + (p - eye) * ((eye.y - ground - 0.035) / max(eye.y - min(p.y, ground), 0.01));
	glow = lit.x < 0.0 ? 0.0 : mix(lit.x, lit.y, COLOR.b);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(g, 1.0);
}

void fragment() {
	float into = -g.z;
	float s = (ground - CZ) / (into + D0);
	float q = (ST + s * CT) / (CT - s * ST);
	float w = texture(wet, vec2((g.x - BOX.x) / (BOX.y - BOX.x), (BOX.w - q) / (BOX.w - BOX.z))).r;
	float n = texture(noise, vec2(g.x * 0.21, g.z * 0.9 + TIME * 0.004)).g;
	ALBEDO = mix(dark, shine, glow);
	ALPHA = clamp(step(0.0, down) * strong * w * smoothstep(deep, 0.0, down) * (0.65 + 0.7 * n), 0.0, 0.92);
}

shader_type canvas_item;
render_mode unshaded;
// 他站的这一格：近处那一层印在纸上，四边化开，地往下几步就化没；只有这一格在下雨。屋里那一格边是齐的，不下雨。
#include "res://ui/map/sheet.gdshaderinc"
#include "res://ui/map/near.gdshaderinc"

uniform vec4 cell;                   // 这一格在大纸上：左、上、宽、高
uniform vec2 him;                    // 他脚下，大纸上
uniform float per = 6.02;            // 一米是大纸上多少
uniform float indoor = 0.0;
uniform float wet = 1.0;             // 雨下多大
uniform float coarse = 1.0;          // 这会儿比地区画小几倍。雨不跟着缩，不然碎成一点一点的
uniform float shown = 1.0;
uniform sampler2D ground : repeat_disable, filter_linear;        // 地面高低：他左右各 12 米，比他脚下高几米
varying vec2 at;

void vertex() {
	at = cell.xy + UV * cell.zw;
}

// 雨，米为单位；px 是一个像素几米。粗细、斜度、疏密照游戏里那场雨
float rain(vec2 m, float px, float t) {
	float a = 0.0;
	for (int i = 0; i < 3; i++) {
		float fi = float(i);
		float sc = i == 0 ? 1.25 : (i == 1 ? 0.85 : 0.55);
		vec2 q = m / sc;
		q.x += q.y * 0.235;
		float cw = 0.42;
		float c = floor(q.x / cw);
		float r0 = hash3(vec3(c, fi * 7.0 + 1.0, 3.0));
		float ry = q.y / 3.4 - t * (10.5 + 2.5 * r0) / (3.4 * sc) * 0.62 + r0 * 19.0;
		float j = floor(ry);
		float f = 1.0 - fract(ry);
		float h = hash3(vec3(c, j, fi + 11.0));
		float h2 = hash3(vec3(j, c, fi + 5.0));
		float len = 0.11 + 0.13 * h2;
		float x0 = (0.12 + 0.76 * h2) * cw;
		float w = max((0.011 + 0.011 * h) * sc, 0.62 * px);
		float line = 1.0 - smoothstep(w * 0.25, w * 1.15, abs(mod(q.x, cw) - x0) * sc);
		a += line * smoothstep(0.0, 0.3, f / len) * (1.0 - smoothstep(0.65, 1.0, f / len)) * step(i < 2 ? 0.60 : 0.52, h) * (i == 0 ? 0.66 : (i == 1 ? 0.50 : 0.34)) * mix(1.0, min(1.0, 0.016 * sc / w), 0.45);
	}
	return a;
}

void fragment() {
	vec2 m = (at - him) / per;                    // 离他脚下几米，y 往下
	vec2 l = at - cell.xy;
	vec2 r = cell.xy + cell.zw - at;
	float mid = smoothstep(0.0, 42.0, min(l.x, r.x)) * smoothstep(0.0, 34.0, l.y);          // 雨雾当中浓，到边上就是纸，看不出一个方框
	vec2 pr = print_of(near_at(at), mix(mix(1.0, 0.84, mid), 0.0, indoor));
	float y = sheet(SCREEN_UV) * pr.x;
	float n = texture(noise, at * 0.021).r - 0.5;
	float n2 = texture(noise, at * 0.055 + 0.3).g - 0.5;
	float w = clamp(0.5 + n * 0.9 + n2 * 0.7, 0.0, 1.0);          // 边上哪儿先化开；只在边上，不往当中咬
	float a = smoothstep(0.0, 13.0, l.x - w * 9.0) * smoothstep(0.0, 13.0, r.x - w * 9.0) * smoothstep(0.0, 15.0, l.y - w * 7.0);
	float deep = m.y + texture(ground, vec2(m.x / 24.0 + 0.5, 0.5)).r;
	a *= 1.0 - smoothstep(0.42, 0.98, deep + n * 0.9 + n2 * 0.5);
	float in_ = smoothstep(-0.2, 0.2, min(min(l.x, r.x), min(l.y, r.y)));
	a = mix(a, in_, indoor);
	float drops = rain(m / coarse, win.z / screen.x / per / coarse, clock + 20.0) * wet * (1.0 - indoor) * (1.0 - smoothstep(0.1, 0.9, deep));
	y = mix(y, mix(0.60, 0.46, smoothstep(0.35, 0.60, y)), clamp(drops * 1.15, 0.0, 1.0));
	vec3 col = vec3(y) + pr.y * vec3(0.42, 0.02, -0.42) * 0.62;
	COLOR = vec4(col + grain(SCREEN_UV, y, 0.015), a * shown);
}

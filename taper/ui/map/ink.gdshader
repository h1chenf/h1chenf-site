shader_type canvas_item;
render_mode unshaded;
// 洇影：没走过的地方。每间房的墨要多久洇到哪儿，都先算好存在图里（tools/taper/map/draw/ink.py）；这里取还没走过的那几间里最早洇到的，跟整块一起算的一样。
// 一张画三张图，七格墨：0 一直在的那一大块，1–5 各间房，6 两间都没去过时拐角补的那一块。有的格子左右两间合用，从 split 那儿分。再加一格淡墨的浓淡、一格离多远。
#include "res://ui/map/sheet.gdshaderinc"

uniform sampler2D a0 : repeat_disable, filter_linear;
uniform sampler2D a1 : repeat_disable, filter_linear;
uniform sampler2D a2 : repeat_disable, filter_linear;
uniform sampler2D b0 : repeat_disable, filter_linear;
uniform sampler2D b1 : repeat_disable, filter_linear;
uniform sampler2D b2 : repeat_disable, filter_linear;
uniform vec4 a_at = vec4(0.0, 0.0, 1.0, 1.0);                    // 地区那张在大纸上：左、上、一格几个单位（页面自己的坐标 = (大纸 - xy) / z）
uniform float a_split[7];
uniform float b_split[7];
uniform vec2 a_on[7];                // 左边那间、右边那间还没去过：1 有墨，0 让开了
uniform vec2 b_on[7];
uniform vec4 a_box[9];               // 去过的房间占哪儿：左、上、右、下
uniform vec4 b_box[9];
uniform int a_n = 0;
uniform int b_n = 0;
uniform float a_grow = 1.0;          // 墨洇到哪了
uniform float b_grow = 1.0;
uniform float a_much = 1.0;          // 这张画的墨显多少
uniform float b_much = 0.0;
uniform vec2 loose = vec2(0.0);      // 窗口比画宽、比画高的时候是 1：画边上的墨自己淡下去，不齐齐切一刀

float amount(sampler2D t0, sampler2D t1, sampler2D t2, vec2 p, float split[7], vec2 on[7], vec4 boxes[9], int n, vec2 black, vec2 gray, float fine, float grow, float soft) {
	vec2 uv = (p + vec2(111.11, 0.0)) / vec2(2222.22, 1250.0);
	vec2 in2 = step(vec2(0.0), uv) * step(uv, vec2(1.0));
	float in_ = in2.x * in2.y;
	vec2 cu = clamp(uv, vec2(0.0), vec2(1.0));
	vec3 x0 = texture(t0, cu).rgb;
	vec3 x1 = texture(t1, cu).rgb;
	vec3 x2 = texture(t2, cu).rgb;
	float ch[7] = {x0.r, x0.g, x0.b, x1.r, x1.g, x1.b, x2.r};
	float n1 = texture(noise, p * fine * 0.0016).r;
	vec2 turn = vec2(p.x * 0.86 - p.y * 0.51, p.x * 0.51 + p.y * 0.86);
	float n3 = clamp(0.5 + (texture(noise, p * fine * 0.0090 + 0.4).b + texture(noise, turn * fine * 0.0057).b - 1.0) * 0.72, 0.0, 1.0);          // 两层错开，看不出一段一段重复
	float n4 = texture(noise, turn * fine * 0.0031 + 0.2).g;
	float t = 1.0;
	for (int i = 0; i < 7; i++) {
		float here = p.x < split[i] || split[i] <= 0.0 ? on[i].x : on[i].y;
		t = min(t, ch[i] + (1.0 - here) * (0.35 + 1.1 * n3) + step(here, 0.0) * 2.0);
	}
	float d = 9000.0;
	for (int i = 0; i < n; i++) {
		vec2 q = max(boxes[i].xy - p, p - boxes[i].zw) * vec2(1.0, 1.15);
		d = min(d, length(max(q, 0.0)) + min(max(q.x, q.y), 0.0));
	}
	float out_ = max(d, 0.0) + x2.b * 1226.0 - 233.0;
	float thick = 1.0 - smoothstep(black.x, black.y, out_);
	float body = clamp(thick + (1.0 - thick) * (1.0 - smoothstep(gray.x, gray.y, out_)) * (0.40 + 0.42 * x2.g), 0.0, 1.0);
	float tau = t * t * 4.0 * (1.0 + 0.045 * sin(clock * 0.42 + n1 * 11.0));
	float core = 1.0 - smoothstep(0.35, 0.95, tau);
	float halo = 1.0 - smoothstep(1.1, 3.4, tau);
	float rim = exp(-pow((tau - 2.5) / 0.22, 2.0)) * halo;
	// 先从远处来，漫到走过的地方停住；门口伸进来的那几条最后到
	float q = d + ((n4 - 0.5) * 130.0 + (n3 - 0.5) * 60.0) / fine;          // 房间占的是方块，停的那条线别跟着方
	float order = q > 0.0 ? 0.72 * (1.0 - pow(clamp(q * fine / 900.0, 0.0, 1.0), 0.8)) : 0.72 + 0.28 * smoothstep(0.0, 90.0 / fine, -q);
	order += (n3 - 0.5) * 0.05 + ((n1 - 0.5) * 0.26 + (n4 - 0.5) * 0.16) * smoothstep(0.75, 0.55, order);          // 有的地方先到，有的地方慢，不齐头并进
	float here = 0.74 * (1.0 - smoothstep(grow - 0.075, grow + 0.01, order)) + 0.26 * (1.0 - smoothstep(grow - 0.01, grow + 0.11, order));
	vec2 e = min(uv, 1.0 - uv);
	vec2 fade = mix(vec2(1.0), smoothstep(vec2(0.0), vec2(0.10), e), max(vec2(soft), loose));
	float edge = fade.x * fade.y;
	return clamp(core * body + (1.0 - core) * (pow(halo, 1.6) * 0.34 + rim * 0.10) * clamp(body * 1.2, 0.0, 1.0), 0.0, 1.0) * here * edge * in_;
}

void fragment() {
	vec2 k = on_sheet(UV);
	float a = 0.0;
	if (a_much > 0.0 && a_grow > 0.0) {
		a = amount(a0, a1, a2, (k - a_at.xy) / a_at.z, a_split, a_on, a_box, a_n, vec2(260.0, 800.0), vec2(650.0, 1190.0), 1.0, a_grow, a_at.w) * a_much;
	}
	if (b_much > 0.0 && b_grow > 0.0) {
		a = max(a, amount(b0, b1, b2, k, b_split, b_on, b_box, b_n, vec2(210.0, 660.0), vec2(600.0, 1310.0), 1.0 / 0.8, b_grow, 0.0) * b_much);
	}
	float y = clamp(0.031 + (sheet(UV) / LIT - 1.0) * 0.17, 0.012, 0.12) * 0.988 + 0.012;
	COLOR = vec4(vec3(y + grain(UV, y, 0.015)), a);
}

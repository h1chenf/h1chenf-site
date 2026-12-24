// 台口后头那幅大白幕：一头挂死在边上，另一头能拉着跑。褶子拉得越开越浅，攒在边上的时候又密又深。
// 网格是一张横竖的格子：UV = (离拉着的那头几成, 离地几成)，UV2 = (褶子走到第几弧度, 每一成走多少弧度)，颜色 r = 这一褶多深。
// 油灯把她的影子打在幕上：影子是从灯那儿看过去的剪影（shade_tex），按灯→幕这条线投过来，所以她离灯近，影子就大。
shader_type spatial;
render_mode unshaded, cull_disabled, skip_vertex_transform, depth_draw_always;
#include "stage_light.gdshaderinc"

uniform float edge = 9.3;                 // 拉着的那头在哪（x）
uniform float root = 9.3;                 // 挂死的那头
uniform float tall = 11.8;
uniform float deep = 1.5;                 // 挂在台口往里几米
uniform float hand = 1.9;                 // 手攥在多高
uniform float pull = 0.0;                 // 正拽着跑：上下两头落在手后面几成
uniform float puff = 0.0;                 // 停下来以后还在晃（米，会正负）
uniform float wave = 0.0;
uniform float folds = 1.0;                // 褶子留几成
uniform float wide = 18.6;                // 全拉开有多宽
uniform float front = 0.0;                // 幕正面的白光
uniform vec3 white = vec3(0.555, 0.510, 0.500);
uniform sampler2D shade_tex : filter_linear, repeat_disable;
uniform float shade = 0.0;                // 有没有影子
uniform vec4 shade_box = vec4(-1.0, -1.0, 1.0, 1.0);      // 剪影那张图从灯看过去是哪一块（左、下、右、上，离灯 1 米处的米数）
uniform float shade_soft = 0.004;
uniform sampler2D her_tex : filter_linear, repeat_disable;       // 白光从台口底下打上来，两个人的影子也落在幕上：她这一格的样子（整屏一张）
uniform sampler2D man_tex : filter_linear, repeat_disable;       // 主角现在这张图
uniform vec4 her_at = vec4(0.1, 0.1, 0.0, 0.8);                   // 画面上一米占几成宽、几成高，镜头对着哪，地面在第几成高
uniform float her_face = 1.0;
uniform vec4 man_at = vec4(0.0);                                  // 主角在哪、离地多高，图上一米几像素（左右带正负）、（上下）
uniform vec4 man_box = vec4(0.0);                                 // 现在这一格是图上哪一块（像素）
uniform vec2 man_foot = vec2(0.0);                                // 他的脚在这一块里的哪
uniform float cast = 0.0;                                         // 影子多深，0 就是不投
const vec3 FOOT = vec3(0.0, 0.15, 2.3);                          // 脚灯在哪：离人越近影子越大，这里是 1.65 倍

varying vec3 wpos;
varying vec3 wnor;
varying float fold;
varying float along;

vec3 cloth(float u, float v, float ph, float am) {
	float w = abs(root - edge);
	float side = sign(root - edge + 1e-5);
	float tight = 1.0 - smoothstep(0.10, 0.80, w / wide);
	float depth = mix(0.12, 0.36, tight);
	float slack = 1.0 - v;                                   // 越往下越松
	ph += slack * (1.15 * sin(ph * 0.231 + 1.7 + v * 1.9) + 0.75 * sin(ph * 0.137 - v * 3.1)) + 0.5 * sin(v * 2.6 + ph * 0.083);
	float big = 0.5 + 0.5 * sin(ph * 0.317 + 0.9);          // 有的褶深，有的几乎摊平，几条并成一条大的
	float k = (0.45 + 0.75 * slack) * mix(0.45, 1.25, big);
	float x = mix(edge, root, u) + side * 0.16 * depth * am * k * sin(2.0 * ph);
	float y = deep + depth * am * k * (sin(ph) + 0.22 * sin(2.0 * ph + v * 2.2)) + (0.05 + 0.16 * slack) * sin(ph * 0.317 + v * 1.4);
	float z = -0.01 + v * tall + 0.035 * pow(max(1.0 - v, 0.0), 6.0) * abs(sin(ph * 0.5 + 1.0));
	float q = pow(max(1.0 - u, 0.0), 3.0);
	float up = clamp((z - hand) / (tall - hand), 0.0, 1.0);
	float down = clamp((hand - z) / hand, 0.0, 1.0);
	x += side * pull * q * (2.6 * up + 1.9 * down * down);
	float g = (z - hand) / 1.3;
	y -= pull * q * 0.7 * exp(-g * g);
	x += puff * (1.0 - v) * (1.0 - v) * (0.35 + 0.65 * (1.0 - u));
	y += (0.05 + 0.25 * abs(puff)) * (1.0 - v) * sin(u * 9.0 + wave);
	return vec3(x, z, -y);
}

// 幕上这一点连到脚灯，穿过人站的那个面（z = 0）的哪儿，就看那儿有没有人。
float cast_at(vec3 p) {
	vec2 foot = vec2(her_at.z * 0.6, FOOT.y);                     // 脚灯跟着镜头挪一点，不然人到了边上影子就甩出幕外
	vec2 q = foot + (p.xy - foot) * FOOT.z / max(FOOT.z - p.z, 0.1);
	vec2 size = vec2(textureSize(man_tex, 0));
	float a = 0.0;
	for (int i = 0; i < 9; i++) {
		float g = float(i) * 0.7854;
		vec2 k = q + vec2(cos(g), sin(g)) * (i == 8 ? 0.0 : (i % 2 == 0 ? 0.07 : 0.035));
		vec2 u = vec2(0.5 + (k.x - her_at.z) * her_at.x * her_face, her_at.w - k.y * her_at.y);
		float b = u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0 ? texture(her_tex, u).a : 0.0;
		vec2 m = man_foot + (k - man_at.xy) * vec2(man_at.z, -man_at.w);
		if (m.x > 0.0 && m.y > 0.0 && m.x < man_box.z && m.y < man_box.w) {
			b = max(b, min(texture(man_tex, (man_box.xy + m) / size).r * 4.0, 1.0));        // 他的图是灰度，前四分之一是边上盖住了多少
		}
		a += b;
	}
	return smoothstep(0.08, 0.92, a / 9.0);
}

void vertex() {
	float u = UV.x;
	float v = UV.y;
	float am = COLOR.r * 1.2;
	float ph = UV2.x * folds;
	vec3 p = cloth(u, v, ph, am);
	vec3 pu = cloth(u + 0.0005, v, ph + UV2.y * folds * 0.0005, am);
	vec3 pv = cloth(u, v + 0.004, ph, am);
	vec3 n = normalize(cross(pv - p, pu - p));
	if (n.z < 0.0) {
		n = -n;
	}
	wnor = n;
	wpos = p;
	fold = clamp(0.5 + (deep - (-p.z)) * 1.9, 0.0, 1.0);        // 鼓出来的褶顶 1，凹进去的褶底 0
	along = ph;
	VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// 最靠前的那件裙子就吊在幕后头半米，褶子凹进去会和裙摆互相戳穿：比前后的时候幕算站在前头 0.45 米，画在哪儿不变
	vec4 at = PROJECTION_MATRIX * vec4(VERTEX, 1.0);
	vec4 near = PROJECTION_MATRIX * vec4(VERTEX + vec3(0.0, 0.0, 0.45), 1.0);
	POSITION = vec4(at.xy, near.z / near.w * at.w, at.w);
}

void fragment() {
	vec3 n = normalize(wnor);
	float ao = mix(0.58, 1.0, smoothstep(0.05, 0.62, fold));
	float key = clamp((dot(n, normalize(vec3(-0.62, 0.42, 0.66))) + 0.28) / 1.28, 0.0, 1.0);
	key = mix(key, key * key, 0.55);
	float silk = 1.0 + 0.045 * sin(along * 23.0 + sin(wpos.y * 0.9) * 1.4) + 0.035 * sin(along * 61.0 + wpos.y * 0.7);
	float lift = 0.74 + 0.26 * smoothstep(0.0, 7.0, wpos.y);
	vec3 light = (vec3(1.0, 0.985, 0.965) * key * 1.02 * lift + vec3(0.72, 0.84, 1.05) * 0.15) * silk;
	vec2 on = vec2(wpos.x, wpos.y);
	float s = 0.0;
	if (spot.w > 0.0) {
		float e = length((on - vec2(spot.x + 0.35, 1.75)) * vec2(1.0, 0.80)) / max(spot.z * 1.25, 0.01);
		s = spot.w * (1.0 - smoothstep(0.70, 1.10, e));
	}
	float beam = front;
	if (cast > 0.0) {
		beam *= 1.0 - cast * cast_at(wpos);
	}
	vec3 y = shoulder(white * ao * (light * (house + beam) + vec3(0.95, 0.97, 1.0) * key * s * 0.55));
	if (lamp > 0.0) {
		vec3 to = LAMP_AT - wpos;
		float dl = length(to);
		float a = 0.0;
		if (shade > 0.0) {
			// 灯到幕上这一点的方向，换成离灯 1 米处的偏多少，去剪影里找
			vec2 q = vec2(-to.x, -to.y) / max(to.z, 0.01);
			vec2 uv = (q - shade_box.xy) / (shade_box.zw - shade_box.xy);
			uv.y = 1.0 - uv.y;
			if (uv.x > 0.0 && uv.x < 1.0 && uv.y > 0.0 && uv.y < 1.0) {
				for (int i = 0; i < 9; i++) {
					float g = float(i) * 0.7;
					float r = i == 0 ? 0.0 : (i < 5 ? 0.5 : 1.0);
					a += texture(shade_tex, uv + vec2(cos(g * 2.24), sin(g * 2.24)) * r * shade_soft).a;
				}
				a = smoothstep(0.12, 0.88, a / 9.0) * shade;
			}
		}
		float ndl = clamp(dot(n, to / dl), 0.0, 1.0);
		y += white * ao * LAMP_COL * lamp * (0.30 + 0.70 * ndl) * 58.0 / (dl * dl + 42.0) * (1.0 - 0.955 * a);
	}
	float f = fog_at(CAM_Z - wpos.z);
	ALBEDO = show(mix(y, FOG_COL * house, f));
	ALPHA = 1.0;                                             // 不走“先画一遍深浅再上色”：两遍算出来差一丝，侧着的褶子上会漏出一串灰白点
}

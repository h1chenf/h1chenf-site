shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled, depth_draw_never;
// 一片片是一笔笔的粉笔、炭笔，写法和离线画图用的 chalk.py 一样：压得重的地方盖满，轻的地方只蹭到纸的尖上。
// 纸钉在背景那张画上，不跟着笔走，所以粉是蹭在纸上的，不是一张贴图飞过去。

uniform sampler2D order : filter_linear_mipmap, repeat_disable;          // 蓝：纸的毛面
uniform sampler2D fibre : filter_linear, repeat_enable;
uniform vec4 map = vec4(1.0, 1.0, 0.0, 0.0);
uniform bool over_floor = true;      // 雾里的笔触不盖到地上去
uniform float smudge = 0.0;          // 1：用手抹开的，不管纸的毛面
uniform float cell = 2.2;            // 一笔里的丝多粗，4K 像素
uniform float head = 0.25;
uniform float tail = 0.6;
varying flat vec4 q;                 // 压多重、种子、多长、半宽（4K 像素）
varying vec4 tone;

void vertex() {
	q = INSTANCE_CUSTOM;
	tone = COLOR;
}

void fragment() {
	vec2 uv = SCREEN_UV * map.xy + map.zw;
	if ((!over_floor && uv.y * 2160.0 > 1345.0) || q.x <= 0.0) {
		discard;
	}
	float u = UV.x;
	float v = UV.y * 2.0 - 1.0;
	float t = min(1.0, u / head) * min(1.0, (1.0 - u) / tail);
	float w = abs(v) / (0.25 + 0.75 * sqrt(max(t, 0.0)));
	if (w >= 1.0) {
		discard;
	}
	float n = (texture(fibre, vec2((u * q.z / (cell * 26.0) + q.y * 91.3) / 1025.0, (v * q.w / cell + q.y * 37.7) / 257.0)).r - 0.5) * 6.0;
	float p = q.x * (1.0 - w * w * w) * pow(max(t, 0.0001), 0.6) + 0.28 * n * (1.0 - 0.5 * q.x);
	float paper = mix(texture(order, uv).b, 0.5, smudge);
	float soft = mix(0.20, 0.5, smudge);
	ALBEDO = tone.rgb;
	ALPHA = smoothstep(0.0, 1.0, (p - paper + soft) / (2.0 * soft)) * tone.a;
}

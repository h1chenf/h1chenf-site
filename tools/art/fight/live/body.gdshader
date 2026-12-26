shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled;
//#include common
// 人和鹤的身子。平时就是一整块墨；火星亮的时候，朝着它的那几面沾上一点暖。
// 笔触按没摆姿势时的位置取（UV：横过来多少米、顺着骨头多少米），所以跟着身子走，不会滑。

uniform vec3 ink = vec3(0.106, 0.102, 0.106);
uniform vec3 dry = vec3(0.10, 0.10, 0.10);
uniform float streaks = 0.0;         // 里头漏几道飞白，0 不漏
uniform float torn = 0.0;            // 挨刀那几格，整块散成一丝一丝
uniform float grow = 0.0;            // 往外胖多少米
uniform float rough = 0.0;           // 边上高低不平多少米
uniform float take = 1.0;            // 沾得上多少火光
uniform float near = 0.42;           // 火光离开多少米就弱下去
uniform vec4 lamp[3];                // 火在世界里哪儿、多亮
uniform sampler2D fibre : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	if (grow > 0.0 || rough > 0.0) {
		float r = textureLod(fibre, vec2(UV.y * 0.9, UV.x * 4.0), 0.0).r - 0.5;
		VERTEX += NORMAL * (grow + rough * r * 2.0);
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	vec3 n = normalize(wn);
	float f = (texture(fibre, vec2(UV.y * 0.016, UV.x * 0.62)).r - 0.5) * 6.0;          // 一丝一丝的，大约 -3 到 3：一丝半厘米宽，十来厘米长
	float t = 0.0;
	for (int i = 0; i < 3; i++) {
		vec3 d = lamp[i].xyz - wp;
		float r = length(d);
		t += lamp[i].w * max(dot(n, d / max(r, 0.001)), 0.0) / (1.0 + (r / near) * (r / near));
	}
	t = min(t * take, 0.62) * (1.0 + 0.20 * f);          // 再近也只到金色，不烧白
	vec3 c = lin(ink);
	c = mix(c, lin(vec3(0.467, 0.439, 0.416)), streaks * 0.30 * smoothstep(1.15, 1.9, f));
	float g = (texture(fibre, vec2(UV.y * 0.011 + 0.37, UV.x * 1.15)).r - 0.5) * 6.0;          // 散开的时候丝更细
	c = mix(c, lin(vec3(0.62, 0.60, 0.56)), torn * smoothstep(0.15, 0.75, g));
	c = mix(c, heat(1.04 - 1.4 * t) * 0.85, smoothstep(0.12, 0.26, t) * 0.92);
	ALBEDO = scr(c);
}

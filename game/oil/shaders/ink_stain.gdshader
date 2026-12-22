// 地上的墨渍（濡墨鹤：滴墨落点、急啄扎地、落墨炸开、死后化开的一摊）：
// crane_view.gd 每块墨渍画一个贴地的四边形（四个角按地面投影，自然压扁），UV −1..1 是墨渍自己的坐标；
// 顶点颜色借来传参数：R = 随机种子，G = 化开了几成（0..1，墨潭慢慢洇开用），A = 浓淡。
// 边是按角度取的笔触噪声，不是正圆；边上一圈稍浓（墨干的边），外面零星几点溅出去的墨点。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 ink = vec3(0.035, 0.036, 0.042);

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float seed = COLOR.r * 17.0;
	float grow = max(COLOR.g, 0.02);
	float r = length(q);
	vec2 dir = q / max(r, 1e-4);
	// 轮廓：两种尺度的噪声按方向取（用方向向量取，不用角度，免得在 ±180° 处接缝）
	float n1 = texture(noise_tex, dir * 0.23 + vec2(seed, seed * 0.61)).r;
	float n2 = texture(noise_tex, dir * 0.9 + vec2(seed * 1.9, 0.3)).r;
	float edge = grow * (0.70 + (n1 - 0.5) * 0.55 + (n2 - 0.5) * 0.18);
	float body = 1.0 - smoothstep(edge - 0.035, edge + 0.01, r);
	// 里面不匀：浓处、淡处，边上一圈稍浓
	float n3 = texture(noise_tex, q * vec2(0.55, 0.22) + vec2(seed * 0.7, seed)).r;
	float rim = smoothstep(edge - 0.22, edge - 0.03, r) * 0.22;
	float a = body * (0.70 + rim + (n3 - 0.5) * 0.35);
	// 溅在外面的墨点：离边不远、噪声高的地方
	float n4 = texture(noise_tex, q * vec2(2.6, 1.1) + vec2(seed * 3.1, seed * 2.3)).r;
	float spot = smoothstep(0.80, 0.86, n4) * (1.0 - smoothstep(edge, edge * 1.45 + 0.05, r)) * step(edge, r);
	a = max(a, spot * 0.85);
	COLOR = vec4(ink, clamp(a, 0.0, 1.0) * COLOR.a);
}

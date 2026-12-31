// 从游戏里当场拍下来的近处那一层，怎么印到纸上：近的黑、远一点的灰，只有灯留着颜色。

uniform sampler2D shot : repeat_disable, filter_linear;          // 近处那一层，底是透明的，颜色乘过透明度
uniform vec4 shot_at;                // 它在大纸上占哪儿：左、上、宽、高

// 缩小着看，多取几下，不闪不断
vec4 near_at(vec2 k) {
	vec2 uv = (k - shot_at.xy) / shot_at.zw;
	vec2 one = vec2(win.z / screen.x) / shot_at.zw;
	vec4 s = vec4(0.0);
	for (int j = 0; j < 3; j++) {
		for (int i = 0; i < 3; i++) {
			s += texture(shot, uv + one * (vec2(float(i), float(j)) - 1.0) / 3.0);
		}
	}
	vec2 in_ = step(vec2(0.0), uv) * step(uv, vec2(1.0));
	return s / 9.0 * in_.x * in_.y;
}

// 印出来有多亮（占纸的几成）；y 放灯留下的颜色
vec2 print_of(vec4 c, float sky) {
	vec3 col = c.rgb / max(c.a, 0.001);
	float y = dot(col, vec3(0.2126, 0.7152, 0.0722));
	float t = clamp(pow(max(y - 0.02, 0.0) / 0.60, 1.10), 0.035, 0.95);
	return vec2(mix(sky, t, c.a), clamp((col.r - col.b) * 1.2, 0.0, 1.0) * c.a);
}

shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;
// 灯上那一点火。灯是静的，不闪。顶点色：a 多亮；r 跟前那圈光多重，贴在亮着的墙上要轻，飘在黑里要重。
varying vec4 how;

void vertex() {
	how = COLOR;
}

void fragment() {
	vec2 f = texture(TEXTURE, UV).rg;
	vec2 q = (UV - vec2(0.5, 0.735)) * vec2(72.0, 144.0);          // 离火苗正中多远，画布上的点
	float d = length(q * vec2(1.0, 0.82));
	float halo = (0.62 * exp(-pow(d / 9.0, 1.2)) + 0.30 * exp(-pow(d / 19.0, 1.5))) * (1.0 - smoothstep(24.0, 36.0, d));
	vec3 body = mix(vec3(0.93, 0.60, 0.22), vec3(0.97, 0.88, 0.62), f.g);
	COLOR = vec4(body * f.r + vec3(0.56, 0.34, 0.13) * halo * how.r * (1.0 - f.r), f.r) * how.a;
}

shader_type canvas_item;
render_mode unshaded, blend_add;
// 一盏灯照在纸上的晕：全图只有灯有颜色。顶点色的 a 是多亮，r 是晕多大（占这一方块半边的几成）。

void fragment() {
	float d = length(UV - 0.5) * 2.0 / COLOR.r;
	float edge = 1.0 - smoothstep(0.72, 1.0, length(UV - 0.5) * 2.0);
	float k = (0.50 * exp(-pow(d, 1.1)) + 0.34 * exp(-pow(d / 0.30, 2.0))) * edge * COLOR.a;
	COLOR = vec4(vec3(0.42, 0.225, 0.05) * k, 1.0);
}

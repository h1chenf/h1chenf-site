// 3D 小人只输出“遮罩”，不输出最终颜色：
//   R = 卡通受光（0/1，两阶）  G = 镂空标记（心口缺口）  B = 刀
// 最终颜色、边缘光、描边全部在像素空间（pixel_silhouette.gdshader）里按色板上色，
// 避免 3D 线性/sRGB 转换、抗锯齿把颜色弄脏。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, depth_draw_opaque;

uniform int kind = 0; // 0 身体  1 刀  2 镂空标记  3 隐藏（缺失的右小臂：网格保留，只是不画）
uniform vec3 light_world = vec3(0.70, 0.60, -0.40); // 逆光：从画面右上、人的身后斜过来（和场景里湿石板的反光同一道光）
uniform float toon_split = 0.30;

void fragment() {
	if (kind == 3) {
		discard;
	}
	vec3 n_world = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float lit = step(toon_split, dot(n_world, normalize(light_world)));
	ALBEDO = vec3(lit, kind == 2 ? 1.0 : 0.0, kind == 1 ? 1.0 : 0.0);
}

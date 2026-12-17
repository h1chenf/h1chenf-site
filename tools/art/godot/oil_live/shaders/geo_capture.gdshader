// 给画层“石面接光”用：把 3D 结构的朝向和纵深写成图（游戏镜头取景）。只在 `-- --geo 目录` 时用。
// mode 0：RGB = 镜头空间法线 * 0.5 + 0.5（x 右、y 上、z 朝镜头）
// mode 1：R、G = 纵深（离镜头平面的米数，在 d0–d1 之间）的高 8 位和低 8 位
// mode 2：校准，整片写 (0.25, 0.5, 0.75)，用来看写出去的数到图上有没有被换算
shader_type spatial;
render_mode unshaded, cull_disabled;

uniform int mode = 0;
uniform float d0 = 40.0;
uniform float d1 = 120.0;

void fragment() {
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) {
		n = -n;
	}
	if (mode == 0) {
		ALBEDO = n * 0.5 + 0.5;
	} else if (mode == 1) {
		float t = clamp((-VERTEX.z - d0) / (d1 - d0), 0.0, 1.0) * 255.0;
		float hi = floor(t);
		ALBEDO = vec3(hi / 255.0, t - hi, 0.0);
	} else {
		ALBEDO = vec3(0.25, 0.5, 0.75);
	}
}

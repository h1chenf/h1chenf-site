// 画出来的雨：地图上他站的那一格、选档那一页的窗外都用它。要先带上 sheet.gdshaderinc（hash3 在那里头）。

// 雨，米为单位；px 是一个像素几米。lean 是斜多少。粗细、疏密照游戏里那场雨
float rain(vec2 m, float px, float t, float lean) {
	float a = 0.0;
	for (int i = 0; i < 3; i++) {
		float fi = float(i);
		float sc = i == 0 ? 1.25 : (i == 1 ? 0.85 : 0.55);
		vec2 q = m / sc;
		q.x += q.y * lean;
		float cw = 0.42;
		float c = floor(q.x / cw);
		float r0 = hash3(vec3(c, fi * 7.0 + 1.0, 3.0));
		float ry = q.y / 3.4 - t * (10.5 + 2.5 * r0) / (3.4 * sc) * 0.62 + r0 * 19.0;
		float j = floor(ry);
		float f = 1.0 - fract(ry);
		float h = hash3(vec3(c, j, fi + 11.0));
		float h2 = hash3(vec3(j, c, fi + 5.0));
		float len = 0.11 + 0.13 * h2;
		float x0 = (0.12 + 0.76 * h2) * cw;
		float w = max((0.011 + 0.011 * h) * sc, 0.62 * px);
		float line = 1.0 - smoothstep(w * 0.25, w * 1.15, abs(mod(q.x, cw) - x0) * sc);
		a += line * smoothstep(0.0, 0.3, f / len) * (1.0 - smoothstep(0.65, 1.0, f / len)) * step(i < 2 ? 0.60 : 0.52, h) * (i == 0 ? 0.66 : (i == 1 ? 0.50 : 0.34)) * mix(1.0, min(1.0, 0.016 * sc / w), 0.45);
	}
	return a;
}

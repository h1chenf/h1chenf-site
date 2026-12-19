// 像素空间上色：读低分辨率 SubViewport 的遮罩，按轮廓逐像素生成边缘光 / 描边。
// 所有判断都是“邻居像素有没有身体”，所以边缘光永远正好 1px，不会糊、不会半透明。
shader_type canvas_item;
render_mode unshaded;

uniform vec4 ink_shadow : source_color = vec4(0.030, 0.032, 0.040, 1.0); // 背光面 V≈0.3
uniform vec4 ink_lit : source_color = vec4(0.060, 0.064, 0.080, 1.0);    // 受光面 V≈0.7
uniform vec4 sword_color : source_color = vec4(0.14, 0.145, 0.16, 1.0);  // 占位，V≈1.4
uniform vec4 rim_color : source_color = vec4(0.80, 0.79, 0.76, 1.0);     // V≈8
uniform vec4 rim_soft : source_color = vec4(0.36, 0.38, 0.42, 1.0);      // 边缘光的第二级：只擦到光的边
uniform bool rim_needs_lit = true;      // 只在朝着光的面上出边缘光（按 3D 法线），不再沿整条轮廓描一圈
uniform bool rim_enabled = true;
uniform bool rim_on_sword = false;      // 刀身也吃边缘光（细刀身会整条变亮，和引线抢眼）
uniform ivec2 rim_dir = ivec2(1, -1);   // 光从哪边来（像素方向，x 右正，y 下正）
uniform bool rim_diagonal = false;      // 斜向邻居也算（边缘光更连贯，但更厚）
uniform vec4 outline_color : source_color = vec4(0.0, 0.0, 0.0, 1.0);
uniform bool outline_enabled = false;   // 外描边（裸影本身就是黑的，默认关）

bool solid(sampler2D tex, vec2 uv) {
	if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
		return false;
	}
	vec4 c = texture(tex, uv);
	return c.a > 0.5 && c.g < 0.5;
}

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	vec4 m = texture(TEXTURE, UV);
	if (solid(TEXTURE, UV)) {
		vec4 col = m.b > 0.5 ? sword_color : (m.r > 0.5 ? ink_lit : ink_shadow);
		if (rim_enabled && (rim_on_sword || m.b < 0.5)) {
			int open = 0;
			if (rim_dir.x != 0 && !solid(TEXTURE, UV + vec2(float(rim_dir.x), 0.0) * px)) open += 1;
			if (rim_dir.y != 0 && !solid(TEXTURE, UV + vec2(0.0, float(rim_dir.y)) * px)) open += 1;
			if (rim_diagonal && open == 0 && !solid(TEXTURE, UV + vec2(rim_dir) * px)) open += 1;
			if (open > 0) {
				if (!rim_needs_lit) {
					col = rim_color;
				} else if (m.r > 0.5) {
					// 朝光的面：迎光的凸角（两个方向都空）最亮，只有一边空的用第二级。都是硬像素，不做半透明
					col = open >= 2 ? rim_color : rim_soft;
				}
			}
		}
		COLOR = col;
	} else {
		bool near = false;
		if (outline_enabled) {
			near = solid(TEXTURE, UV + vec2(px.x, 0.0)) || solid(TEXTURE, UV - vec2(px.x, 0.0))
				|| solid(TEXTURE, UV + vec2(0.0, px.y)) || solid(TEXTURE, UV - vec2(0.0, px.y));
		}
		COLOR = near ? outline_color : vec4(0.0);
	}
}

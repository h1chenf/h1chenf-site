// 刀光（油画房间，12-17）：和像素版 hero_fx 同一个月牙、同一拍出现（按 360px 烘，边缘抗锯齿）。
// 像素版是三档硬边的素白；这里改成一笔干刷扫过去（pack_hero_game.py 打的图：R = 从刀尾到刀身的亮度，
// G = 离外缘多深）：两边揉虚、刀尾变细变淡、透出后面的雾，贴着刀身最亮但不到纯白，不发光；
// 笔触噪声顺着刀光走向（按 G 取样），所以是顺着弧的一丝丝深浅，不是一块平涂的白。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 edge : source_color = vec4(0.88, 0.87, 0.82, 1.0);   // 平时 = 色板 vfx_blade_edge，暴击那一刀 = vfx_parry_gold
uniform vec3 mist = vec3(0.60, 0.61, 0.62);
uniform float strength = 0.72;

float ss(float a, float b, float x) { return smoothstep(a, b, x); }

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float lv = clamp(c.r, 0.0, 1.0);
	float g = clamp(c.g, 0.0, 1.0);
	vec2 px = UV / TEXTURE_PIXEL_SIZE;
	float ns = texture(noise_tex, vec2(g * 1.6 + lv * 0.12, lv * 0.5 + 0.21)).r;   // 顺弧的长丝
	float nf = texture(noise_tex, vec2(g * 4.0 + 0.37, lv * 1.3 + 0.6)).r;         // 细丝
	float nb = texture(noise_tex, px * 0.01).r;                                    // 整体一点深浅
	vec3 col = mix(mist, edge.rgb, ss(0.4, 1.0, lv) * 0.85 * (0.6 + 0.4 * g));
	float k = ns * 0.6 + nf * 0.4;
	float a = c.a * strength * ss(0.0, 0.6, g) * ss(0.05, 0.9, lv);
	a *= ss(0.28, 0.6, k * 0.85 + g * 0.25 + lv * 0.15);
	a *= 0.8 + 0.2 * nb;
	COLOR = vec4(col, a);
}

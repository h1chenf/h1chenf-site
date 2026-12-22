// 前景层（檐顶 + 近景框 + 前景剪影）：单独渲染成一张带透明的图，叠在角色前面。只做揉边，让黑框的边也是笔边。
// eat > 0 时再把边“吃”掉一些：边缘一圈按笔触噪声挖成干笔的破边（透明），整块不再是一圈齐边的几何体。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float warp_px = 2.6;
uniform vec2 pan_px = vec2(0.0);
uniform float zoom = 1.0;
uniform float eat = 0.0;          // 破边多宽（屏幕像素，1080 屏）
uniform float eat_amount = 0.0;   // 边上挖掉多少（0 不挖，1 边缘一圈几乎全挖成干笔丝）

void fragment() {
	vec2 fp = (FRAGCOORD.xy - vec2(960.0, 540.0)) / zoom + pan_px * 1.15;
	vec2 wv = vec2(texture(noise_tex, fp / 170.0 + 0.2).r, texture(noise_tex, fp.yx / 210.0 + 0.7).r) - 0.5;
	vec2 uv = UV + wv * warp_px * zoom * TEXTURE_PIXEL_SIZE * 2.0;
	vec4 c = texture(TEXTURE, uv);
	if (eat > 0.0 && c.a > 0.0) {
		// 离边多近：往八个方向探 eat 像素，有几个方向出了形
		vec2 px = TEXTURE_PIXEL_SIZE * eat * zoom;
		float out_n = 0.0;
		for (int i = 0; i < 8; i++) {
			float a = float(i) * 0.785398;
			out_n += 1.0 - texture(TEXTURE, uv + vec2(cos(a), sin(a)) * px).a;
		}
		float edge = clamp(out_n / 3.0, 0.0, 1.0);
		// 竖向拉长的笔触噪声：干笔是一丝一丝的
		float n = texture(noise_tex, vec2(fp.x / 9.0, fp.y / 55.0) + 0.31).r * 0.6 + texture(noise_tex, fp / 23.0 + 0.53).r * 0.4;
		float keep = smoothstep(0.30, 0.62, n + (1.0 - edge) * 0.9 - eat_amount * 0.35);
		c *= keep;     // 预乘过的颜色，一起乘
	}
	COLOR = c;
}

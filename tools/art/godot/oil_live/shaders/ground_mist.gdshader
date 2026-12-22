// 贴地薄雾带：一条竖着立在活动线前面一点的半透明板，盖住墙脚、石堆脚和地面的交界，慢慢横着飘。
// 三屏共用一条，所以不同屏画出来的墙脚“落地”方式一样，接缝处也被同一层雾带过去（Gemini 第 2 条：防剪纸拼贴感）。
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D brush_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 mist_color : source_color = vec3(0.53, 0.54, 0.56);
uniform float density = 0.3;
uniform float len_m = 60.0;        // 板有多长（米），噪声按米铺，不跟着板拉长
uniform float x0_m = 0.0;          // 板左端在世界里的位置（米，相对固定锚点）：噪声按世界坐标铺，往外接屏加长雾带时已有那段不变
uniform float peak = 0.62;         // 最浓的那一行（0 上沿，1 下沿）
uniform float drift = 0.05;        // 米 / 秒
uniform float t_override = -1.0;

void fragment() {
	float t = t_override >= 0.0 ? t_override : TIME;
	float xm = x0_m + UV.x * len_m;
	float n = texture(noise_tex, vec2(xm / 9.0 + t * drift / 9.0, UV.y * 0.6 + 0.13)).r;
	float n2 = texture(brush_tex, vec2(xm / 3.1 - t * drift / 6.0, UV.y * 1.7 + 0.41)).r;
	float patch = texture(noise_tex, vec2(xm / 23.0 + 0.71, 0.37)).r;      // 有的地方浓、有的地方几乎没有
	// 上下都化开：上沿被噪声啃成一缕一缕，下沿化进地面的反光
	float y = UV.y + (n - 0.5) * 0.35;
	float prof = smoothstep(0.0, peak, y) * (1.0 - smoothstep(peak, 1.0, y) * 0.75);
	float a = prof * density * (0.55 + 0.9 * patch) * (0.8 + 0.4 * (n2 - 0.5));
	a *= smoothstep(0.0, 1.5 / len_m, UV.x) * smoothstep(1.0, 1.0 - 1.5 / len_m, UV.x);
	ALBEDO = mist_color * (1.0 + 0.05 * (n2 - 0.5));
	ALPHA = clamp(a, 0.0, 1.0);
}

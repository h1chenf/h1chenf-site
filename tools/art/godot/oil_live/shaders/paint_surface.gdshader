// 笔触材质：场景里所有模型共用这一个 shader，不贴图、不要 UV。
// 明暗不用引擎灯光，自己按“画家的几档”算：
//   天光   —— 导出时给每个顶点烘好的“能照到多少天”（檐下、石缝自然就暗）；
//   主光   —— 左前上方来的一点方向光：柱子左半边亮、石头劈出来的各个面明暗不同；
//   窗光   —— 画面中间那片亮雾当一盏灯：朝着它的面亮一档；
//   再乘上按世界坐标三面投影的笔触贴图（R 色块、G 竖向干笔丝，按材质配比），可以把明暗收成几档（刮刀的块面感）。
// 朝天的面可以长苔、带湿反光。笔触钉在模型上，镜头怎么移都不会在屏幕上滑。
// 空气透视：比活动层远的按距离往雾色融（远山几乎全靠这一步），峰脚沉进谷雾；比活动层近的往黑里压。
shader_type spatial;
render_mode unshaded;

uniform vec3 base_color = vec3(0.3);   // 屏幕明度（不是线性）
uniform sampler2D brush_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 mist_color : source_color = vec3(0.53, 0.54, 0.56);
uniform float brush_scale = 0.30;      // 活动层上每米铺几张笔触贴图
uniform float brush_amount = 0.55;     // 笔触对明暗的影响
uniform float streak = 0.3;            // 干笔丝占多少（木头高、石头低）
uniform float ambient = 0.05;          // 照不到天的地方剩多少光
uniform float sky_gain = 1.3;
uniform float win_gain = 0.0;          // 窗光
uniform float win_x = 0.3;             // 亮雾窗中心的世界 x
uniform float key_gain = 0.0;          // 主光：左前上方来的天光（参考图里两根柱都是左半边亮）
uniform vec3 key_dir = vec3(-0.62, 0.38, 0.69);
uniform float crack = 0.0;             // 石面的裂纹和麻点（笔触贴图的 B 通道）
uniform float sink_k = 1.0;            // 沉进谷雾的程度（近处的山沉得少）
uniform float shoulder = 0.8;          // 亮部压一压
uniform float tone_steps = 0.0;        // >0：明暗收成这么多档
uniform float tint_amount = 1.0;       // 顶点上带的深浅（水渍、木纹）用多少
uniform float wet = 0.2;               // 顶面的湿反光（映着后面的亮雾）
uniform float sheen = 0.62;
uniform float moss = 0.0;              // 朝天的面长多少苔
uniform vec3 moss_color = vec3(0.36, 0.34, 0.19);
uniform float value_gain = 1.0;
uniform float fog_d0 = 2750.0;
uniform float fog_pow = 0.9;
uniform float fog_scale = 1.0;
uniform float fog_max = 1.0;
uniform float near_fog = 0.0;          // 活动层后面几米内就开始起的一点薄雾
uniform float play_dist = 60.3;        // 镜头到活动层的距离
uniform float near_dark = 0.5;         // 比活动层近的往黑里压多少
uniform float near_range = 6.0;
uniform vec3 emit = vec3(0.0);
uniform vec4 id_color = vec4(0.0);     // a>0：不画了，整个面输出这个纯色（出分层遮罩用）
// 谷雾顶面：世界高度 = a + b * 纵深（按游戏镜头的屏幕行反推，跟当前镜头无关）
uniform vec2 mist_top = vec2(0.0, -0.06);
uniform vec2 mist_bot = vec2(0.0, -0.08);
uniform float cam_y0 = -60.0;

varying vec3 wpos;
varying vec3 wnrm;
varying float vdepth;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vdepth = -(VIEW_MATRIX * vec4(wpos, 1.0)).z;
}

vec3 brush_at(vec3 p, vec3 w, float sc) {
	vec3 bx = texture(brush_tex, p.zy * sc).rgb;
	vec3 bz = texture(brush_tex, p.xy * sc).rgb;
	vec3 by = texture(brush_tex, p.zx * sc * vec2(1.6, 0.8) + 0.37).rgb;   // 顶面：横笔
	return bx * w.x + by * w.y + bz * w.z;
}

void fragment() {
	vec3 n = normalize(wnrm);
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	// 笔触大小跟着距离放大（远山上也看得见笔触）；相邻两个倍频之间插值，不留缝
	float lod = max(log2(max(vdepth, 1.0) / play_dist), 0.0);
	float l0 = floor(lod);
	vec3 b2 = mix(brush_at(wpos, w, brush_scale * exp2(-l0)), brush_at(wpos, w, brush_scale * exp2(-l0 - 1.0)), lod - l0);
	float dab = b2.r;
	float b = mix(dab, b2.g, streak);

	float up = n.y;
	float sky = UV.x;
	float lit = ambient + sky_gain * sky;
	vec3 lw = normalize(vec3((win_x - wpos.x) * 0.55, 1.1, -2.0));
	lit += win_gain * max(dot(n, lw), 0.0) * smoothstep(0.03, 0.45, sky);
	lit += key_gain * max(dot(n, normalize(key_dir)), 0.0) * (0.35 + 0.65 * smoothstep(0.0, 0.35, sky));
	lit = lit / (1.0 + lit * shoulder);
	float val = lit * (1.0 + (b - 0.5) * 2.0 * brush_amount);
	if (tone_steps > 0.5) {
		float q = val * tone_steps + (dab - 0.5) * 0.5;
		float fq = floor(q);
		val = mix(val, (fq + smoothstep(0.3, 0.7, q - fq)) / tone_steps, 0.65);
	}
	vec3 col = base_color * mix(vec3(1.0), COLOR.rgb, tint_amount) * max(val, 0.0) * value_gain;
	col *= 1.0 - crack * b2.b;
	// 苔：只长在朝天的面上，边缘跟着色块走（一片一片的，不是均匀一层）
	float mm = moss * smoothstep(0.50, 0.82, up + (dab - 0.5) * 0.6) * smoothstep(0.35, 0.6, b2.g + (dab - 0.5));
	col = mix(col, moss_color * (0.22 + 0.95 * lit) * (0.8 + 0.4 * dab), mm);
	col = mix(col, mist_color * sheen, wet * (1.0 - mm) * smoothstep(0.5, 1.0, up) * (0.25 + 0.75 * b));

	float nd = clamp((play_dist - vdepth - 1.2) / near_range, 0.0, 1.0);
	col *= 1.0 - near_dark * nd;

	float d = max(vdepth - play_dist, 0.0);
	float f = (1.0 - exp(-pow(d / fog_d0, fog_pow))) * fog_scale;
	f += near_fog * clamp(d / 4.0, 0.0, 1.0) * (0.6 + 0.8 * dab);
	f += (b - 0.5) * 0.9 * f * (1.0 - f);                       // 雾也带笔触：远山的边是擦出来的
	float depth_in = -wpos.z - cam_y0;                           // 离镜头的纵深（米）
	float zt = mist_top.x + mist_top.y * depth_in;
	float zb = mist_bot.x + mist_bot.y * depth_in;
	float sink = (1.0 - smoothstep(zb, zt, wpos.y + (b - 0.5) * (zt - zb) * 1.2)) * step(200.0, d) * sink_k * mix(0.6, 1.0, smoothstep(600.0, 2600.0, d));
	f = clamp(max(f, sink), 0.0, fog_max);
	col = mix(col, mist_color, f);
	ALBEDO = id_color.a > 0.5 ? id_color.rgb : col + emit;
}

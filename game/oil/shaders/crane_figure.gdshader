// 濡墨鹤（会动的版本，12-17）：同 ink_figure.gdshader 画鹤的那一套（墨剪影 + 渲染明暗留三成 + 干笔吃边 + 雾边），
// 只是图集换了格式：灰度+透明的 PNG（pack_game.py），art_cache 原样当 RG 图传上来：
//   R = 渲染亮度；G = 编码，同时装覆盖率和往里离轮廓几像素：
//   G ≤ 100/255：轮廓上的半透明像素，覆盖率 = G·255/100；
//   G > 100/255：实心，离轮廓 d = 1 + (G·255 − 100)/155·(edge_range − 1) 像素。
// 编码随覆盖率、距离单调变大，所以线性过滤（缩小、半像素位置）取到的中间值也还对。
// 另外三件事：
//   檐口线（cut_y，屏幕 y）以上不画：悬针倒挂时身子藏进檐影，只垂下颈和喙；
//   挨刀那一下往雾色提一点（flash）；
//   死后（dissolve 0→1）先压成纯墨，再从上往下被笔触噪声吃掉。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 ink = vec3(0.030, 0.031, 0.036);
uniform vec3 mist = vec3(0.50, 0.51, 0.53);
uniform vec3 tint = vec3(1.0);             // 渲染亮度 → 颜色（和原来那张静止的鹤一样的冷暖）
uniform float keep_shading = 0.30;
uniform float edge_eat = 1.0;
uniform float noise_scale = 0.005;
uniform float rim_px = 6.0;
uniform float rim_amount = 0.14;
uniform float edge_range = 24.0;
uniform float body_shade = 0.035;
uniform float boil = 0.0;
uniform vec2 frame_org = vec2(0.0);        // 这一帧鹤脚下在图集里的像素位置：笔触噪声跟着鹤走，不跟着图集里的格子跳
uniform float flash = 0.0;
uniform float cut_y = -100000.0;
uniform float dissolve = 0.0;
uniform float top_y = 0.0;
uniform float bot_y = 1.0;
// 12-17 洇影批量：亮部（封条、核光、晕边最亮那一圈）按渲染亮度留下来，不被压成墨（鹤是 0 = 原样）
uniform float bright_keep = 0.0;
uniform float bright_lo = 0.12;
uniform float bright_hi = 0.22;
uniform float luma_k = 0.82;

varying float wy;
varying vec4 mod_color;

void vertex() {
	wy = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
	mod_color = COLOR;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	float code = t.g * 255.0;
	float cov = code <= 100.0 ? code / 100.0 : 1.0;
	float d = code <= 100.0 ? clamp((cov - 0.25) / 0.5, 0.0, 1.0) : 1.0 + (code - 100.0) / 155.0 * (edge_range - 1.0);
	vec2 px = UV / TEXTURE_PIXEL_SIZE - frame_org;
	vec2 nuv = vec2(px.x * noise_scale * 2.2, px.y * noise_scale) + vec2(boil * 0.37, boil * 0.61);
	float n = texture(noise_tex, nuv).r;
	float n2 = texture(noise_tex, nuv * 3.1 + 0.5).r;
	float eat = edge_eat * (n * 0.75 + n2 * 0.25);
	float a = cov * clamp((d + 1.0 - eat) / 1.6, 0.0, 1.0);
	a *= mix(1.0, 0.55, smoothstep(0.78, 0.95, n2) * step(d, 3.0));

	vec3 col = mix(ink, t.r * tint, keep_shading);
	col = mix(col, t.r / luma_k * tint, smoothstep(bright_lo, bright_hi, t.r) * bright_keep);
	float rim = (1.0 - smoothstep(0.0, rim_px, d)) * rim_amount * 0.7;
	col += body_shade * (0.1 + (n - 0.5) * 0.8);
	col = max(col, vec3(0.0));
	col = mix(col, mist, rim);
	col = mix(col, mist, 0.30 * flash);

	// 檐口线以上藏进檐影（羽化 3 像素）
	a *= smoothstep(cut_y - 3.0, cut_y, wy);

	// 化墨：先压成纯墨，再从头往脚被吃掉（噪声让边是毛的，不是一条直线）
	if (dissolve > 0.0) {
		col = mix(col, ink, clamp(dissolve * 2.5, 0.0, 1.0));
		float h = clamp((wy - top_y) / max(bot_y - top_y, 1.0), 0.0, 1.0);    // 0 头顶 … 1 脚下
		float line = dissolve * 1.25 - 0.1 + (n - 0.5) * 0.22;
		a *= smoothstep(line - 0.04, line + 0.04, h);
	}
	COLOR = vec4(col, a) * mod_color;
}

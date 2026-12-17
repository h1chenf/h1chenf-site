// 墨剪影：主角和濡墨鹤共用。
// 主角：TEXTURE.rgb = 画面空间法线，A = 覆盖率；mask_tex：R 引线 G 刀 B 往里离轮廓距离(0..12px) A 覆盖率。
// 鹤：TEXTURE.rgb = 渲染的颜色；mask_tex 只有 B 和 A。
// 干笔边：离轮廓 edge_eat 像素以内，按固定在格子里的竖向笔触噪声吃掉一部分（刀和引线不吃）。
// 雾边：离轮廓 rim_px 以内往雾色提一点，朝亮雾那侧多一点（逆光），这是参考图里人物边缘发软的来源。
// 边缘光（12-17，只有主角开）：规范 §2.1 裸影要“极细浅灰边缘光，明度 7.5–8.8”。贴着被干笔吃过的那条边描 rim_light_px 宽，
// 满强度那段从边一直到不透明处里面一点（半透明的那 1.6 像素会掺背景，只描它会显暗）；
// 朝上（天光、背后那团光）那侧满、竖边约七成、朝下（脚底、下巴底）不描，脚踩地那条边不发亮；
// 刀不描（整把刀会发亮）。剪影里面不受光，还是墨黑。
shader_type canvas_item;

uniform sampler2D mask_tex : filter_linear;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform bool rgb_is_normal = true;
uniform vec3 ink = vec3(0.030, 0.031, 0.036);
uniform vec3 mist = vec3(0.50, 0.51, 0.53);
uniform float keep_shading = 0.0;     // 鹤：保留多少渲染明暗
uniform float edge_eat = 2.4;          // 干笔边最多吃进去几像素
uniform float noise_scale = 0.010;     // 噪声每像素走多少 UV（越小笔触越长）
uniform float rim_px = 3.0;
uniform float rim_amount = 0.22;
uniform vec2 light_dir = vec2(0.35, 0.6); // 亮雾方向（画面空间，y 向上）
uniform float blade_lift = 0.05;
uniform float edge_range = 12.0;         // mask.b 的量程（像素）：180px 主角 12，360px 主角 24
uniform float boil = 0.0;              // 每隔几帧换一次噪声偏移（0 = 不抖）
uniform float body_shade = 0.035;      // 剪影内部很弱的明暗和笔触起伏（不影响剪影可读）
uniform float flash = 0.0;             // 12-17 正式游戏：架住时引线绷亮（只亮引线缠的右小臂和刀，同像素版 hero_sprite）
uniform vec4 flash_color : source_color = vec4(1.0, 0.86, 0.44, 1.0);
uniform float rim_light = 0.0;           // 边缘光强度，0 = 不描（鹤）
uniform float rim_light_px = 2.6;        // 宽几像素（图上的像素，接在半透明那 1.6 像素后面；游戏镜头里主角缩一半，屏幕上约 2 像素）
uniform vec4 rim_light_color : source_color = vec4(0.80, 0.80, 0.81, 1.0);   // V≈8.2（规范 7.5–8.8）
uniform vec2 rim_light_dir = vec2(0.0, 1.0);   // 光从哪边来最亮（画面空间，y 向上）

varying vec4 mod_color;

void vertex() {
	mod_color = COLOR;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec4 m = texture(mask_tex, UV);
	vec2 px = UV / TEXTURE_PIXEL_SIZE;
	float d = m.b * edge_range;                       // 离轮廓多少像素
	float keep = max(m.r, m.g);                   // 刀和引线：不吃边
	vec2 nuv = vec2(px.x * noise_scale * 2.2, px.y * noise_scale) + vec2(boil * 0.37, boil * 0.61);
	float n = texture(noise_tex, nuv).r;
	float n2 = texture(noise_tex, nuv * 3.1 + 0.5).r;
	float eat = edge_eat * mix(n * 0.75 + n2 * 0.25, 0.0, keep);
	float a = t.a * clamp((d + 1.0 - eat) / 1.6, 0.0, 1.0);
	// 边缘外侧偶尔留一丝飞白：轮廓附近噪声特别高的地方再淡一点
	a *= mix(1.0, 0.55, smoothstep(0.78, 0.95, n2) * step(d, 3.0) * (1.0 - keep));

	vec3 col = ink;
	if (!rgb_is_normal) {
		col = mix(ink, t.rgb, keep_shading);
	}
	vec2 nrm = rgb_is_normal ? (t.rg * 2.0 - 1.0) : vec2(0.0, 1.0);
	float facing = rgb_is_normal ? clamp(0.45 + 0.55 * dot(normalize(nrm + 1e-4), normalize(light_dir)), 0.0, 1.0) : 0.7;
	float rim = (1.0 - smoothstep(0.0, rim_px, d)) * rim_amount * facing;
	col += body_shade * ((facing - 0.6) + (n - 0.5) * 0.8) * (1.0 - keep);
	col = max(col, vec3(0.0));
	col = mix(col, mist, rim);
	if (rim_light > 0.0) {
		float de = d + 1.0 - eat;                                   // 离“吃过以后”的边多远
		float band = 1.0 - smoothstep(1.6 + rim_light_px * 0.5, 1.6 + rim_light_px, de);
		// 轮廓朝哪边：用 mask.b（离轮廓距离）的梯度，不用法线图（法线图有四分之一的边是空的 0,0，会被当成斜上方）
		vec2 o = TEXTURE_PIXEL_SIZE * 2.0;
		vec2 gin = vec2(texture(mask_tex, UV + vec2(o.x, 0.0)).b - texture(mask_tex, UV - vec2(o.x, 0.0)).b,
				texture(mask_tex, UV + vec2(0.0, o.y)).b - texture(mask_tex, UV - vec2(0.0, o.y)).b);
		vec2 out_n = vec2(-gin.x, gin.y);                           // 往外、y 向上（图上 y 向下）
		float side = smoothstep(-0.9, 0.5, dot(normalize(out_n + vec2(0.0, 1e-5)), normalize(rim_light_dir)));
		col = mix(col, rim_light_color.rgb, clamp(band * side * rim_light * (1.0 - m.g), 0.0, 1.0));
	}
	col += blade_lift * m.g * vec3(0.9, 0.95, 1.05);
	if (flash > 0.5) {
		col = mix(col, flash_color.rgb, smoothstep(0.35, 0.75, keep));
	}
	COLOR = vec4(col, a) * mod_color;
}

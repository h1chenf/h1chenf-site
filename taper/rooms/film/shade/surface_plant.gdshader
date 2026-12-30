shader_type spatial;
render_mode cull_disabled;
// 草木：芦苇、茅草、残荷、蕨、苔。跟着风动，雨点砸上去往下一沉，水顺着叶脉淌，逆光里薄的地方透亮。
// 贴图怎么取、怎么变灰、火照着才有颜色，规矩和 surface.gdshaderinc 一样，uniform 的名字也一样。
// 模型的点色：红 = 跟着风走多少（根 0，梢 1），绿 = 随机数（高四位是哪一根杆子，低四位是哪一片叶子），蓝 = 叶子自己抖多少，透明那一路 = 1 敞着、0 在里头或者根上。
//
// 贵在哪儿：点上多算十来个 sin；像素上三张贴图加两三个乱数。远处、水对岸的把 near 关成 0，就只剩三张贴图。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;      // 红 = 缝里的暗，绿 = 多糙，蓝 = 湿
uniform vec3 base : source_color = vec3(1.0);
uniform float lift = 1.0;
uniform float grey : hint_range(0.0, 1.0) = 1.0;
uniform float fire_color : hint_range(0.0, 1.0) = 0.0;
uniform float bump : hint_range(0.0, 3.0) = 1.0;
uniform float rough_mul : hint_range(0.0, 2.0) = 1.0;
uniform float wet : hint_range(0.0, 1.0) = 0.5;
uniform float wind : hint_range(0.0, 2.0) = 1.0;     // 1 = 残石古亭现在这么大，0 = 停，2 = 最大。房间里一处改，草、雾、雨一起动
uniform float rain : hint_range(0.0, 2.0) = 1.0;     // 同上
uniform float sway = 1.0;                            // 这一种草多爱动：芦苇 1，茅草 0.6，残荷 0.3，苔 0
uniform float through : hint_range(0.0, 2.0) = 0.9;  // 逆光透过来几成。干了的、浅的地方透得多，暗的几乎不透
uniform float upward : hint_range(0.0, 1.0) = 0.22;  // 叶面的朝向往上掰一点，接得住天光
uniform float near : hint_range(0.0, 1.0) = 1.0;     // 近处的才画水淌
uniform float water_top = -1000.0;                   // 水面多高：站在水里的，水底下那一截不进倒影

varying vec3 v_t;
varying vec3 v_b;
varying vec3 v_n;
varying flat float leaf_id;
varying vec3 chroma;
varying float leak;
varying float f0;

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void vertex() {
	vec3 root = MODEL_MATRIX[3].xyz;
	float q = floor(COLOR.g * 255.0 + 0.5);
	float id = floor(q / 16.0) / 16.0;               // 哪一根杆子
	leaf_id = mod(q, 16.0) / 16.0;                   // 哪一片叶子
	float h = COLOR.r;
	float f = COLOR.b;
	// 阵风从右往左一波一波推过去，算法照残石古亭那间的草，两边摆在一起步子一样
	float gust = 0.5 + 0.5 * sin(TIME * 0.42 + root.x * 0.11) * sin(TIME * 0.23 + root.x * 0.05 + 1.3);
	float flick = sin(TIME * (1.9 + id * 0.9) + root.x * 0.7 + id * 6.3) * (0.35 + 0.65 * gust);
	float dx = -(0.16 * gust + 0.05 * flick) * h * h;
	vec3 go = vec3(dx, -abs(dx) * 0.25 * h, 0.012 * sin(TIME * 1.3 + id * 9.0) * h * h);
	// 叶子自己抖：越到梢上越碎，风大才抖得凶
	float beat = sin(TIME * (6.0 + 5.0 * leaf_id) + leaf_id * 40.0 - f * 2.6) + 0.5 * sin(TIME * (10.7 + 3.0 * id) + leaf_id * 23.0 - f * 4.1);
	go += vec3(0.25, 1.0, 0.8) * beat * 0.0075 * f * f * (0.25 + 0.75 * gust);
	go *= wind * sway;
	// 雨点砸中：这一片往下一沉，抖两下停住。雨越大砸得越勤
	if (rain > 0.0 && f > 0.0) {
		float pace = 0.9 + 0.8 * leaf_id;
		float t = TIME * pace + leaf_id * 13.0 + id * 31.0 + root.x * 3.7;
		float k = floor(t);
		float since = (t - k) / pace;
		float hit = step(1.0 - 0.55 * min(rain, 1.6), hash(vec2(k, leaf_id * 16.0 + id * 256.0)));
		go.y -= hit * 0.022 * exp(-since * 5.5) * sin(since * 24.0) * f * f * min(sway * 1.5, 1.0);
	}
	// 倒影是从水底下往上拍的：那一遍里把水底下的一截提到水面上，不然会倒着冒出来（跟 surface.gdshaderinc 一个办法）
	if (CAMERA_POSITION_WORLD.y < water_top) {
		go.y += max(water_top - (MODEL_MATRIX * vec4(VERTEX, 1.0)).y - go.y, 0.0);
	}
	vec3 ax = MODEL_MATRIX[0].xyz;
	VERTEX += (go * mat3(MODEL_MATRIX)) / dot(ax, ax);
	v_n = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * NORMAL, 0.0)).xyz);
	v_t = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * TANGENT, 0.0)).xyz);
	v_b = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * BINORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb * base * lift;
	vec3 arm = texture(arm_tex, UV).rgb;
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);      // 进了游戏，凹凸图按引擎的格式只留红、绿两路，朝外那一路得自己算回来，不然是一片乱纹
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));
	float open = COLOR.a;
	// 朝向：先把凹凸算全，再整个翻到朝镜头这一面。薄片两面都看得见，凹凸也得跟着翻
	vec3 n = normalize(v_t * tn.x * bump + v_b * tn.y * bump + v_n * max(tn.z, 0.05));
	vec3 g = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	g = dot(g, VIEW) < 0.0 ? -g : g;
	n = dot(n, g) < 0.0 ? -n : n;
	n = normalize(n + (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz * upward);
	NORMAL = n;
	float matte = smoothstep(0.55, 0.86, arm.g);     // 1 = 整片压暗、不反光的那一半
	float damp = wet * arm.b;
	// 水顺着叶脉往低处淌：一小股一小股的亮
	if (near * rain > 0.0 && matte < 0.9) {
		float lane = floor(UV.x * 160.0);
		float r = hash(vec2(lane, leaf_id * 16.0));
		float run = fract(UV.y * (2.2 + r) + TIME * (0.10 + 0.10 * r) + r * 7.0);
		damp = min(damp + near * min(rain, 1.0) * wet * 0.8 * step(0.62, r) * smoothstep(0.80, 0.97, run) * (1.0 - matte), 1.0);
	}
	float y = luma(col);
	chroma = col / max(y, 0.0001);
	vec3 shown = mix(col, vec3(y), grey);
	shown *= (0.82 + 0.36 * leaf_id) * mix(1.0, 0.62, damp) * mix(0.18, 1.0, open);
	ALBEDO = shown;
	float r0 = clamp(arm.g * rough_mul, 0.05, 1.0);
	ROUGHNESS = max(mix(r0, r0 * 0.45, damp), 0.25);  // 再滑，低画质里就一闪一闪了
	AO = arm.r * open;
	AO_LIGHT_AFFECT = 0.55;
	SPECULAR = 0.5 * (1.0 - 0.94 * matte) * open;
	METALLIC = 0.0;
	f0 = 0.16 * SPECULAR * SPECULAR;
	leak = through * smoothstep(0.015, 0.16, y) * (1.0 - 0.75 * matte) * mix(0.3, 1.0, open);
}

float d_ggx(float ndh, float a) {
	float q = ndh * a;
	float k = a / (1.0 - ndh * ndh + q * q);
	return k * k * 0.3183099;
}

float v_ggx(float ndl, float ndv, float a) {
	return 0.5 / mix(2.0 * ndl * ndv, ndl + ndv, a);
}

void light() {
	float side = dot(NORMAL, LIGHT);
	float ndl = clamp(side, 0.0, 1.0);
	float warm = clamp((LIGHT_COLOR.r - LIGHT_COLOR.b) / max(LIGHT_COLOR.r, 0.00001) * 2.2, 0.0, 1.0);
	vec3 hue = mix(vec3(1.0), mix(chroma, vec3(1.0), 1.0 - grey), warm * fire_color);
	DIFFUSE_LIGHT += (ndl + clamp(-side, 0.0, 1.0) * leak) * ATTENUATION * LIGHT_COLOR * hue * 0.3183099;
	if (ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float ndv = max(dot(NORMAL, VIEW), 0.0001);
		float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS;
		float m = 1.0 - ldh;
		float m2 = m * m;
		float f5 = m2 * m2 * m;
		float f = f0 + (clamp(f0 * 50.0, 0.0, 1.0) - f0) * f5;
		vec3 shine = ndl * d_ggx(ndh, a) * v_ggx(ndl, ndv, a) * f * LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT;
		// 湿的反光别白成一片：0.3 以下照原样，再往上收着走，最多到 0.6
		float over = max(max(shine.r, max(shine.g, shine.b)) - 0.3, 0.0);
		SPECULAR_LIGHT += shine * (0.3 + over / (1.0 + over * 3.3)) / (0.3 + over);
	}
}

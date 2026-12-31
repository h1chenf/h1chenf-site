// 试验房里石头、木头、地面、草叶共用的表面。几种取贴图的办法各有一个薄薄的 .gdshader，都把这份包进去：
//   surface_uv      照模型自己的展开（扫描来的石头、枯木，主美的亭子）
//   surface_leaf    同上，再照颜色图的第四路镂空（草、叶子），光能从背后透过来一点
//   surface_tri     照世界里的位置从三个方向贴（自己搭的柱子、梁、墙，不用展开）
//   surface_far     同上，自己再带一层雾，往天里退（左后那片石崖）
//   surface_ground  从正上方贴（地面），外加积水和雨点打出来的水纹
//   surface_wade    照展开，外加水底下那一截不进倒影（资产库的件插在水里的，kit.settle() 自己换上）
//   surface_rope    照展开，外加绳头、断绳、垂着的链子跟着风飘（吊桥、栈道、梯子、栏杆那一路），缝里的暗写在点色里，水底下也剪
// 草木和青苔另有自己的一份：surface_plant、surface_moss。
// 资产库的件（zc_…）要的那几样（湿痕、细粒、自己带的雾）跟看样台那份 surface.gdshaderinc 名字、算法都一样，主美点头时看的就是那一份；平时都是关着的。
// 两条规矩写在这里：
//   1. 贴图进来先变成灰的（grey = 1）。颜色只从火来。
//   2. fire_color = 1 时，只有暖色的灯（火）照到的地方，贴图本来的颜色才露出来；别的光只照出灰。不用后期遮罩。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;      // 红 = 缝里暗多少，绿 = 多糙，蓝 = 是不是金属
uniform vec3 base : source_color = vec3(0.5);        // 整体乘上去的颜色
uniform float lift = 1.0;                            // 明暗整体乘几
uniform float grey : hint_range(0.0, 1.0) = 1.0;
uniform float fire_color : hint_range(0.0, 1.0) = 0.0;
uniform float bump : hint_range(0.0, 3.0) = 1.0;
uniform float rough_mul : hint_range(0.0, 2.0) = 1.0;
uniform float wet : hint_range(0.0, 1.0) = 0.0;      // 淋湿了几成：颜色压深、变滑
uniform float damp_map : hint_range(0.0, 1.0) = 0.0; // 1 = arm 的蓝当湿痕用（1 最湿，0 是干的），资产库的贴图都这样；0 = 照旧当金属
uniform float no_fire : hint_range(0.0, 1.0) = 0.0;  // 1 = 火照不到（屋面上头：灯在檐下，影子贴图细不到瓦缝，会漏出几个橙点）
uniform vec3 tile = vec3(1.0);                       // 一张贴图铺几米（左右、上下、前后）

// 远处的大石头自己带一层雾：前头那几块体积雾照旧，这一层只管把它往天里化。水里映的那一遍没有体积雾，靠它才对得上。
uniform float key_gain : hint_range(0.0, 1.0) = 1.0;        // 逆光照上来几成（火不算）
uniform float sheen : hint_range(0.0, 1.0) = 1.0;           // 面上反出来的天光有几成
uniform float haze : hint_range(0.0, 1.0) = 0.0;            // 整块化掉几成
uniform float haze_foot : hint_range(0.0, 1.0) = 0.0;       // 脚下再多化几成，往上每 haze_high 米淡掉六成
uniform float haze_high = 4.0;
uniform float haze_side : hint_range(0.0, 1.0) = 0.0;       // 往一边再多化几成
uniform float haze_light = 0.15;                            // 那层雾多亮：和崖后头的天一样
#ifdef HAZE
uniform vec2 haze_from = vec2(-32.0, -10.0);                // 往一边化：从 x 几米开始化，到几米化满。只有 surface_far 是这个意思
uniform float grain = 1.0;                                  // 石头自己的花纹加重几倍
#else
uniform float haze_from = 0.0;                              // 脚在多高。看样台叫这个名字，照抄；往一边化从哪儿到哪儿，看 haze_span
uniform vec2 haze_span = vec2(-32.0, -10.0);                // 往一边化：从 x 几米开始化，到几米化满
// 崖壁自己要的几样（栈道后头的石层、竖褶崖）。凹进去的、沉下去的雾厚，一道一道才分得开
uniform float haze_deep = 0.0;                              // 从 haze_front 往后每米再多化几成
uniform float haze_front = 0.0;                             // 最靠前的面在哪儿（世界里的 z）
uniform float haze_rise = 0.0;                              // 从 haze_from 往上，每高一米再多化几成：近处的崖柱脚下实，越往上越淡
uniform float haze_sink = 0.0;                              // 从 haze_sink_from 往下，每低一米再多化几成，凹进去的沟里加倍
uniform float haze_sink_from = -2.3;
uniform float haze_gap : hint_range(0.0, 1.0) = 0.0;        // 从 haze_gap_from 往下这一段少化几成：栈道底下得看得见山，不能是空的
uniform float haze_gap_from = 0.0;                          // 从多高往下开始少，haze_gap_soft 米之内少够
uniform float haze_gap_soft = 1.2;                          // 后头没有东西挡着这道边的时候放宽，不然是一条平线
uniform float haze_gap_to = -3.5;                           // 到多低又往雾里化
uniform float haze_gap_fade = 4.0;                          // 再往下几米全化回去
uniform float haze_tilt = 0.0;                              // 往右每一米，上面那个高度抬多少：石阶一路往上爬，雾跟着坡走，不是一条平线
uniform float haze_flat : hint_range(0.0, 1.0) = 0.0;       // 1：上面那个高度照眼睛看过去、落在 haze_front 那一面的地方算。不写的话凹进去的沟比外头亮，像里头点了灯
uniform float haze_low = 0.0;                               // 贴着 haze_gap_from（桥板）那一带的雾再亮几成，往上每 2.2 米淡掉六成：人正好衬在上头
#endif
#ifndef GROUND
// 贴近看的细粒：一张小图反复铺，补上贴图里没有的两厘米以下的高低、深浅。崖壁都靠它，不然近看是糊的
uniform sampler2D grain_tex : hint_default_white, filter_linear_mipmap, repeat_enable;      // 红绿 = 往哪边歪，蓝 = 深浅，透明 = 糙不糙，一半是不动
uniform float grain_tile = 2.0;                             // 一张铺几米
uniform float grain_bump : hint_range(0.0, 2.0) = 0.0;
uniform float grain_tone : hint_range(0.0, 1.0) = 0.0;
#endif
#ifdef WADE
uniform float water_top = -1000.0;                          // 水面多高
#endif
#ifdef SWAY
uniform float wind : hint_range(0.0, 2.0) = 1.0;             // 绳头、断绳吃多大的风，跟草木、雾同一个数：1 = 残石古亭现在这么大，0 = 停
#include "res://rooms/film/shade/rope_ends.gdshaderinc"
#endif

varying vec3 w_pos;
varying vec3 w_nor;
varying vec3 chroma;                 // 贴图本色除以它的明暗，给 light() 用
varying vec3 f0v;

#ifdef GROUND
uniform float puddle : hint_range(0.0, 1.0) = 0.45;  // 积水占多少
uniform float puddle_size = 3.2;                     // 一洼大概几米
uniform float ripple : hint_range(0.0, 1.0) = 0.6;   // 雨点打出的水纹多强
uniform sampler2D height_tex : hint_default_black, filter_linear_mipmap, repeat_enable;
uniform float height_pull = 0.35;                    // 贴图里低的地方（砖缝）先积水
#endif

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

vec3 hash3(vec2 p) {
	vec3 q = vec3(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)), dot(p, vec2(419.2, 371.9)));
	return fract(sin(q) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash3(i).x;
	float b = hash3(i + vec2(1.0, 0.0)).x;
	float c = hash3(i + vec2(0.0, 1.0)).x;
	float d = hash3(i + vec2(1.0, 1.0)).x;
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

#ifdef GROUND
// 雨点落进积水：一格一个圈，圈往外走、越走越淡。返回水面往哪边歪。
vec2 rings(vec2 p, float t) {
	vec2 acc = vec2(0.0);
	for (int layer = 0; layer < 2; layer++) {
		float cell = layer == 0 ? 0.47 : 0.71;
		vec2 q = p / cell + float(layer) * 17.3;
		vec2 id = floor(q);
		vec3 h = hash3(id + float(layer) * 31.0);
		float life = fract(t * (0.85 + 0.5 * h.z) + h.x * 7.0);
		vec2 d = fract(q) - 0.5 - (h.xy - 0.5) * 0.45;
		float r = length(d);
		float w = (r - life * 0.42) * 46.0;
		float env = exp(-w * w * 0.07) * (1.0 - life) * (1.0 - life);
		acc += d / max(r, 0.0001) * cos(w) * env;
	}
	return acc;
}
#endif

void vertex() {
#ifdef SWAY
	vec3 go = rope_ends((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, COLOR, TIME, wind);
	VERTEX += inverse(mat3(MODEL_MATRIX)) * go;
#endif
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nor = normalize(MODEL_NORMAL_MATRIX * NORMAL);
#ifdef WADE
	// 倒影是从水底下往上拍的：贴着水面剪一刀，水底下的岸、桩子一概不画，不然会黑压压地挡在倒影前头。
	// 剪法是把近平面斜过来贴在水面上（深浅改成离水面多高），显卡自己就剪了，像素上不多花。
	// 单做一份着色器：自己写 POSITION 的材质，引擎投影子那几遍就不能拿省过点的网格、几样东西合着画了，不插在水里的别用
	vec4 at = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w_pos, 1.0));
	if (CAMERA_POSITION_WORLD.y < water_top) {
		at.z = at.w - 0.05 * (w_pos.y - water_top);          // 乘 0.05：贴着水面剪的位置不变，高崖顶上也不会超出远平面
	}
	POSITION = at;
#endif
}

void fragment() {
	vec3 col;
	vec3 arm;
	float water = 0.0;               // 这一点上是不是积着水
#ifdef TRIPLANAR
	// 从三个方向各贴一遍，按面朝哪边掺起来。贴图的上边朝世界的上边。
	vec3 n = normalize(w_nor);
	vec3 k = pow(abs(n), vec3(6.0));
	k /= k.x + k.y + k.z;
	vec2 ux = vec2(w_pos.z, -w_pos.y) / tile.zy;
	vec2 uy = w_pos.xz / tile.xz;
	vec2 uz = vec2(w_pos.x, -w_pos.y) / tile.xy;
	col = texture(albedo_tex, ux).rgb * k.x + texture(albedo_tex, uy).rgb * k.y + texture(albedo_tex, uz).rgb * k.z;
	arm = texture(arm_tex, ux).rgb * k.x + texture(arm_tex, uy).rgb * k.y + texture(arm_tex, uz).rgb * k.z;
	vec3 tx = texture(normal_tex, ux).rgb * 2.0 - 1.0;
	vec3 ty = texture(normal_tex, uy).rgb * 2.0 - 1.0;
	vec3 tz = texture(normal_tex, uz).rgb * 2.0 - 1.0;
	// 贴图里的凹凸转回世界方向，叠在面本来的朝向上
	vec3 wn = n + (vec3(0.0, tx.y, tx.x) * k.x + vec3(ty.x, 0.0, -ty.y) * k.y + vec3(tz.x, tz.y, 0.0) * k.z) * bump;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn), 0.0)).xyz);
#else
#ifdef GROUND
	vec2 uv = w_pos.xz / tile.xz;
#else
	vec2 uv = UV / tile.xy;
#endif
#ifdef LEAF
	vec4 whole = texture(albedo_tex, uv);
	col = whole.rgb;
	ALPHA = whole.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
#else
	col = texture(albedo_tex, uv).rgb;
#endif
	arm = texture(arm_tex, uv).rgb;
	vec3 tn = texture(normal_tex, uv).rgb;
#ifdef GROUND
	// 积水：大块的高低起伏定哪儿成洼，贴图里的缝先满
	float lay = vnoise(w_pos.xz / puddle_size) * 0.65 + vnoise(w_pos.xz / puddle_size * 2.7 + 11.0) * 0.35;
	float deep = texture(height_tex, uv).r;
	float level = lay + (deep - 0.5) * height_pull;
	water = smoothstep(puddle + 0.035, puddle - 0.035, level) * step(0.001, puddle);
	vec2 slope = (tn.xy * 2.0 - 1.0) * bump * (1.0 - water);
	if (water > 0.01 && ripple > 0.0) {
		slope += rings(w_pos.xz, TIME) * ripple * 0.22 * water;
	}
	// 地面不靠模型的切线：贴图的右是世界的右，贴图的上是往里
	vec3 wn = normalize(w_nor) + vec3(slope.x, 0.0, -slope.y);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn), 0.0)).xyz);
#else
	NORMAL_MAP = tn;
	NORMAL_MAP_DEPTH = bump;
#endif
#endif
#ifdef HAZE
	col = max(mix(vec3(0.12), col, grain), vec3(0.01));
#endif
#ifndef GROUND
	if (grain_bump + grain_tone > 0.0) {
		vec3 gn = normalize(w_nor);
		vec3 gk = pow(abs(gn), vec3(6.0));
		gk /= gk.x + gk.y + gk.z;
		vec4 gx = texture(grain_tex, vec2(w_pos.z, -w_pos.y) / grain_tile);
		vec4 gy = texture(grain_tex, w_pos.xz / grain_tile);
		vec4 gz = texture(grain_tex, vec2(w_pos.x, -w_pos.y) / grain_tile);
		vec3 lean = vec3(0.0, gx.g - 0.5, gx.r - 0.5) * gk.x + vec3(gy.r - 0.5, 0.0, 0.5 - gy.g) * gk.y + vec3(gz.r - 0.5, gz.g - 0.5, 0.0) * gk.z;
		NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(lean * 2.0 * grain_bump, 0.0)).xyz);
		col *= mix(1.0, dot(vec3(gx.b, gy.b, gz.b), gk) * 2.0, grain_tone);
		arm.g = clamp(arm.g + (dot(vec3(gx.a, gy.a, gz.a), gk) - 0.5) * grain_tone, 0.03, 1.0);
	}
#endif
	// 颜色：先乘底色，再按规矩变灰；本色和灰的比留给 light()
	col *= base * lift;
	float y = luma(col);
	chroma = col / max(y, 0.0001);
	vec3 shown = mix(col, vec3(y), grey);
#ifdef GRIME
	shown *= COLOR.r;                // 墙脚溅的泥、檐水淌下来的道子、木头边上的暗，搭模型时写在顶点色里
#endif
	// 淋湿：石头吃了水颜色变深，面上多一层滑的；积水更深更滑
	float damp = wet * mix(1.0, arm.b, damp_map);
	float soak = max(damp, water);
	shown *= mix(1.0, 0.52, soak);
	float r0 = clamp(arm.g * rough_mul, 0.03, 1.0);
	float rough = mix(r0, r0 * 0.42, damp);
	rough = mix(rough, 0.03, water);
	ALBEDO = shown;
	ROUGHNESS = rough;
	METALLIC = arm.b * (1.0 - water) * (1.0 - damp_map);
	AO = mix(arm.r, 1.0, water * 0.6);
	AO_LIGHT_AFFECT = 0.35;
	SPECULAR = mix(0.5, 0.36, water);                 // 水比石头反光弱一点点，贴着看才亮
#ifdef GRIME_GLOSS
	SPECULAR *= sqrt(COLOR.r);       // 长了苔的瓦不反光：亮的是一片片的，不是一道道白杠
	ROUGHNESS = mix(0.9, ROUGHNESS, COLOR.r);
#endif
#ifdef HAZE
	float k_ = clamp(haze + haze_foot * exp(-max(w_pos.y, 0.0) / haze_high) + haze_side * smoothstep(haze_from.x, haze_from.y, w_pos.x), 0.0, 1.0);
	ALBEDO *= 1.0 - k_;
	SPECULAR *= sheen * sqrt(1.0 - k_);
	EMISSION = vec3(haze_light * k_);
#else
	if (haze + haze_foot + haze_side + haze_deep + haze_rise + haze_sink > 0.0) {
		float veil = clamp(haze + haze_foot * exp(-max(w_pos.y - haze_from, 0.0) / haze_high) + haze_deep * max(haze_front - w_pos.z, 0.0) + haze_rise * max(w_pos.y - haze_from, 0.0)
			+ haze_side * smoothstep(haze_span.x, haze_span.y, w_pos.x), 0.0, 1.0);
		vec3 h_pos = w_pos;
		if (haze_flat > 0.0) {
			vec3 ray = w_pos - CAMERA_POSITION_WORLD;
			h_pos = mix(w_pos, CAMERA_POSITION_WORLD + ray * (haze_front - CAMERA_POSITION_WORLD.z) / ray.z, haze_flat);
		}
		veil *= 1.0 - haze_gap * (1.0 - smoothstep(haze_gap_from - haze_gap_soft, haze_gap_from, w_pos.y)) * smoothstep(haze_gap_to - haze_gap_fade, haze_gap_to, h_pos.y - haze_tilt * h_pos.x);
		veil = min(veil + haze_sink * max(haze_sink_from - w_pos.y, 0.0) * (1.0 + 2.0 * max(haze_front - w_pos.z, 0.0)), 1.0);
		ALBEDO *= 1.0 - veil;
		SPECULAR *= sqrt(1.0 - veil);
		EMISSION = vec3(haze_light * veil * (1.0 + haze_low * exp(-max(w_pos.y - haze_gap_from, 0.0) / 2.2)));
	}
	SPECULAR *= sheen;
#endif
	f0v = mix(vec3(0.16 * SPECULAR * SPECULAR), shown, METALLIC);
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
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	// 是不是火：暖色的光（红比蓝多）才算
	float warm = clamp((LIGHT_COLOR.r - LIGHT_COLOR.b) / max(LIGHT_COLOR.r, 0.00001) * 2.2, 0.0, 1.0);
	if (warm * no_fire > 0.5) {
		ndl = 0.0;
	}
	if (key_gain < 1.0) {
		ndl *= mix(key_gain, 1.0, warm);
	}
	float fire = warm * fire_color;
	vec3 hue = mix(vec3(1.0), mix(chroma, vec3(1.0), 1.0 - grey), fire);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * hue * 0.3183099;
#ifdef LEAF
	// 叶子薄：光从背后来，朝镜头这面也透亮一点
	DIFFUSE_LIGHT += clamp(-dot(NORMAL, LIGHT), 0.0, 1.0) * 0.45 * ATTENUATION * LIGHT_COLOR * hue * 0.3183099;
#endif
	if (ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float ndv = max(dot(NORMAL, VIEW), 0.0001);
		float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.0008);
		float m = 1.0 - ldh;
		float m2 = m * m;
		float f5 = m2 * m2 * m;
		float f90 = clamp(dot(f0v, vec3(16.5)), METALLIC, 1.0);
		vec3 f = f0v + (f90 - f0v) * f5;
		SPECULAR_LIGHT += ndl * d_ggx(ndh, a) * v_ggx(ndl, ndv, a) * f * LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT;
	}
}

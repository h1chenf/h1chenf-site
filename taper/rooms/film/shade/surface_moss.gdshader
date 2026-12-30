shader_type spatial;
render_mode cull_back;
// 青苔：贴在石头、木头上的一层。边上不是一刀切：照贴图里一棵一棵苔的高低去露，越往外剩得越少；逆光里绒毛的边发亮。不随风动。
// 贴图怎么取、怎么变灰、火照着才有颜色，规矩和 surface.gdshaderinc 一样，uniform 的名字也一样。
// 模型的点色：红 = 长满几成（1 长满，0 没有），绿 = 随机数，透明那一路 = 1 敞着、0 在沟里。
// 贴图的红一路（缝里的暗）兼当高低：苔尖和一团一团的当中高，两团中间的沟低。
//
// 贵在哪儿：像素上三张贴图，没有别的。边上有 discard，那一小片省不掉早测深度；不透明，不排序，不投影子。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;      // 红 = 高低和缝里的暗，绿 = 多糙，蓝 = 湿
uniform vec3 base : source_color = vec3(1.0);
uniform float lift = 1.0;
uniform float grey : hint_range(0.0, 1.0) = 1.0;
uniform float fire_color : hint_range(0.0, 1.0) = 0.0;
uniform float bump : hint_range(0.0, 3.0) = 1.0;
uniform float rough_mul : hint_range(0.0, 2.0) = 1.0;
uniform float wet : hint_range(0.0, 1.0) = 0.5;
uniform float fuzz : hint_range(0.0, 2.0) = 0.6;     // 逆光里绒毛的亮边多亮
uniform float grown : hint_range(-1.0, 1.0) = 0.0;   // 往外多长一点（正）、往里缩一点（负）：同一块石头不同地方可以调

uniform float water_top = -1000.0;                   // 水面多高

varying vec3 v_t;
varying vec3 v_b;
varying vec3 v_n;
varying vec3 chroma;
varying float f0;
varying float tuft;

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void vertex() {
	// 倒影是从水底下往上拍的：贴着水面剪一刀，跟底下那块石头一个算法（surface.gdshaderinc），不然苔跟石头会错开
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 at = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(w, 1.0));
	if (CAMERA_POSITION_WORLD.y < water_top) {
		at.z = at.w - 0.05 * (w.y - water_top);          // 乘 0.05：贴着水面剪的位置不变，高崖顶上也不会超出远平面
	}
	POSITION = at;
	v_n = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * NORMAL, 0.0)).xyz);
	v_t = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * TANGENT, 0.0)).xyz);
	v_b = normalize((VIEW_MATRIX * vec4(MODEL_NORMAL_MATRIX * BINORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 arm = texture(arm_tex, UV).rgb;
	float full = clamp(COLOR.r + grown * 0.5, 0.0, 1.0);
	float rise = arm.r - (0.80 - 0.86 * full);        // 高出来多少才露
	if (rise < 0.0) {
		discard;
	}
	vec3 col = texture(albedo_tex, UV).rgb * base * lift;
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);      // 进了游戏，凹凸图按引擎的格式只留红、绿两路，朝外那一路得自己算回来，不然是一片乱纹
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));
	float open = COLOR.a;
	NORMAL = normalize(v_t * tn.x * bump + v_b * tn.y * bump + v_n * max(tn.z, 0.05));
	float damp = wet * arm.b;
	float y = luma(col);
	chroma = col / max(y, 0.0001);
	vec3 shown = mix(col, vec3(y), grey);
	tuft = mix(0.40, 1.0, smoothstep(0.0, 0.20, rise));      // 边上刚露头的一圈暗一点，像是陷在石头里
	shown *= mix(1.0, 0.62, damp) * mix(0.30, 1.0, open) * tuft;
	ALBEDO = shown;
	float r0 = clamp(arm.g * rough_mul, 0.05, 1.0);
	ROUGHNESS = max(mix(r0, r0 * 0.45, damp), 0.25);
	AO = arm.r * open;
	AO_LIGHT_AFFECT = 0.55;
	SPECULAR = 0.35 * open;
	METALLIC = 0.0;
	f0 = 0.16 * SPECULAR * SPECULAR;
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
	float ndv = clamp(dot(NORMAL, VIEW), 0.0001, 1.0);
	float warm = clamp((LIGHT_COLOR.r - LIGHT_COLOR.b) / max(LIGHT_COLOR.r, 0.00001) * 2.2, 0.0, 1.0);
	vec3 hue = mix(vec3(1.0), mix(chroma, vec3(1.0), 1.0 - grey), warm * fire_color);
	float edge = pow(1.0 - ndv, 4.0) * clamp(side * 0.8 + 0.35, 0.0, 1.0) * fuzz * tuft;      // 毛边：斜着看过去、灯在后头，毛尖把光兜过来
	DIFFUSE_LIGHT += (clamp((side + 0.25) / 1.25, 0.0, 1.0) + edge * 1.6) * ATTENUATION * LIGHT_COLOR * hue * 0.3183099;
	if (ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS;
		float m = 1.0 - ldh;
		float m2 = m * m;
		float f5 = m2 * m2 * m;
		float f = f0 + (clamp(f0 * 50.0, 0.0, 1.0) - f0) * f5;
		SPECULAR_LIGHT += ndl * d_ggx(ndh, a) * v_ggx(ndl, ndv, a) * f * LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT;
	}
}

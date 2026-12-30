shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;
// 晒坪上的旧布：跟着算好的风动；逆光里天光从布里透过来，接缝、补丁、两层叠着的地方透得少，褶子侧过去的地方暗；下沿浸透了，黑，反一点光。
// 主美 12-30 给的数：透着天光的地方 2.8 到 3.5 格，褶子里 1.2 到 2，哪儿都别过 4，不许发白。
#include "dry_move.gdshaderinc"

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;      // 红 = 透光（除以 1.4 存的），绿 = 多糙，蓝 = 多湿
uniform sampler2D weave_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;     // 经纬线：红绿 = 凹凸，蓝 = 透光，平均 0.4
uniform vec2 size = vec2(4.3, 2.36);     // 这块布多宽多长（米）
uniform float thread = 0.0016;           // 一根线多粗（米）：粗麻 1.6 毫米，薄的 0.9
uniform float weave_bump = 0.55;
uniform float through = 1.0;             // 太阳那边透过来几成
uniform float sky = 1.0;                 // 身后的天透过来几成
uniform float bump : hint_range(0.0, 3.0) = 1.0;
uniform float wet : hint_range(0.0, 1.0) = 1.0;
uniform float lift = 1.0;
uniform float grey : hint_range(0.0, 1.0) = 1.0;
uniform float fire_color : hint_range(0.0, 1.0) = 0.0;
uniform vec3 toward = vec3(0.451, 0.551, -0.702);          // 身后最亮的那片天在哪个方向

varying vec3 chroma;
varying float leak;
varying float f0;

float luma(vec3 c) {
	return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

void vertex() {
	ivec2 at = where_(UV2);
	vec3 b = beat(TIME);
	vec3 na, ta, nb, tb;
	face(at, b.x, na, ta);
	face(at, b.y, nb, tb);
	VERTEX = mix(spot(at, b.x), spot(at, b.y), b.z);
	NORMAL = normalize(mix(na, nb, b.z));
	TANGENT = normalize(mix(ta, tb, b.z));
	BINORMAL = cross(NORMAL, TANGENT);
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	ALPHA = tex.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.30;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(albedo_tex, 0));
	vec3 arm = texture(arm_tex, UV).rgb;
	vec3 w = texture(weave_tex, UV * size / (thread * 64.0)).rgb;
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));                          // 引擎导入凹凸图只留红绿两路，第三路自己算回来
	float damp = wet * arm.b;
	tn.xy = tn.xy * bump + (w.rg * 2.0 - 1.0) * weave_bump * (1.0 - 0.45 * damp);
	float side = FRONT_FACING ? 1.0 : -1.0;
	vec3 n = normalize((TANGENT * tn.x + BINORMAL * tn.y) * side + NORMAL * max(tn.z, 0.05));
	n = normalize(n - VIEW * min(dot(n, VIEW) - 0.03, 0.0));
	NORMAL = n;
	vec3 col = tex.rgb * lift * mix(1.0, 0.55, damp);
	float y = max(luma(col), 0.0001);
	chroma = col / y;
	ALBEDO = mix(col, vec3(y), grey);
	ROUGHNESS = clamp(arm.g + 0.10 * (1.0 - w.b), 0.16, 1.0);
	SPECULAR = mix(0.22, 0.5, damp);
	METALLIC = 0.0;
	AO = 1.0;
	f0 = 0.16 * SPECULAR * SPECULAR;
	// 透过来的光：布越湿越密越少；线和线之间的眼最亮
	float thr = arm.r * 1.4 * (w.b * 2.5);
	leak = thr * through / y;                      // 引擎最后会乘上颜色，这里先除掉：透过来多少跟面上多白没关系
	vec3 wn = (INV_VIEW_MATRIX * vec4(-n, 0.0)).xyz;
	float open = 0.78 + 0.21 * dot(wn, toward) + 0.06 * wn.y;                // 背后那一面朝着亮的天，透得多
	EMISSION = vec3(sky * 0.114 * thr * clamp(open, 0.05, 1.2));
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
	float s = dot(NORMAL, LIGHT);
	float ndl = clamp(s, 0.0, 1.0);
	float warm = clamp((LIGHT_COLOR.r - LIGHT_COLOR.b) / max(LIGHT_COLOR.r, 0.00001) * 2.2, 0.0, 1.0);
	vec3 hue = mix(vec3(1.0), mix(chroma, vec3(1.0), 1.0 - grey), warm * fire_color);
	// 光从背后散着透过来，侧过去的地方也还透一点，所以不是一转过去就全黑
	// 太阳不认影子：布自己的影子会把整块压黑，薄布在影子图里分不出前后
	float att = LIGHT_IS_DIRECTIONAL ? mix(1.0, ATTENUATION, 0.15) : ATTENUATION;
	DIFFUSE_LIGHT += (ndl * ATTENUATION + clamp((0.18 - s) / 1.18, 0.0, 1.0) * leak * att) * LIGHT_COLOR * hue * 0.3183099;
	if (ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float ndv = max(dot(NORMAL, VIEW), 0.0001);
		float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = ROUGHNESS * ROUGHNESS;
		float m = 1.0 - ldh;
		float m2 = m * m;
		float f = f0 + (clamp(f0 * 50.0, 0.0, 1.0) - f0) * m2 * m2 * m;
		vec3 shine = ndl * d_ggx(ndh, a) * v_ggx(ndl, ndv, a) * f * LIGHT_COLOR * att * SPECULAR_AMOUNT;
		float over = max(max(shine.r, max(shine.g, shine.b)) - 0.12, 0.0);         // 湿的反光别白成一片
		SPECULAR_LIGHT += shine * (0.12 + over / (1.0 + over * 7.0)) / (0.12 + over);
	}
}

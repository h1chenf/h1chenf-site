shader_type spatial;
render_mode cull_back, fog_disabled;
// 牛角灯罩。没点着的时候是一片灰的、半透的角；点着了，火从里头透出来：正对着火苗的地方最亮，往边上暗下去。
// 火苗在哪儿是现算的，灯晃、镜头挪，那团亮跟着走，不用另外烘。颜色只从火来。
// arm 的蓝 = 透光几成（horn.hpp 写的）：边上厚、搭两层的地方、熏黑的顶、针脚，透得少。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform vec3 fire = vec3(0.0, -1.448, 0.0);          // 火苗当中在这件东西自己坐标里的哪儿
uniform float on : hint_range(0.0, 1.0) = 0.0;       // 0 灭着，1 点着；晃一下、窜一下也是改它
uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.30);
uniform float power = 1.6;                           // 罩子整个多亮
uniform float hot = 2.4;                             // 正对火苗那一团再亮多少
uniform float inside = 4.2;                          // 从破口看见的里壁多亮
uniform vec2 blur = vec2(0.030, 0.044);              // 那一团多宽、多高（米）
uniform vec4 bowl = vec4(-0.036, -1.545, 0.0, 0.05);   // 油盏在哪儿、多大：它挡住往下的光
uniform float grey : hint_range(0.0, 1.0) = 1.0;
uniform float lift = 1.0;
uniform float bump : hint_range(0.0, 3.0) = 1.0;
uniform float far_up = 2.8;                          // 镜头拉到一屏 14 米的时候整个再亮几倍：小小一块，黑条又压着，不加亮就跳不出来。一屏 10.5 米只加三成，再近不加
uniform float sky = 0.045;                           // 灭着的时候，后头的天透过来多少

varying vec3 at;
varying vec3 eye;
varying vec3 nrm;

void vertex() {
	at = VERTEX;
	nrm = NORMAL;
	eye = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
}

void fragment() {
	vec3 a = texture(albedo_tex, UV).rgb;
	vec3 arm = texture(arm_tex, UV).rgb;
	float thru = arm.b;
	ALBEDO = mix(a, vec3(dot(a, vec3(0.2126, 0.7152, 0.0722))), grey) * lift;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = bump;
	ROUGHNESS = clamp(arm.g, 0.18, 1.0);
	SPECULAR = 0.45;
	AO = arm.r;

	vec3 ray = normalize(at - eye);
	vec3 f = fire - at;
	float d = max(length(f), 0.02);
	vec3 go = -f / d;                                    // 光从火苗往外走的方向
	vec3 miss = f - ray * dot(f, ray);                   // 看过去的这条线离火苗多远
	float core = exp(-dot(miss.xz, miss.xz) / (2.0 * blur.x * blur.x) - miss.y * miss.y / (2.0 * blur.y * blur.y));
	float ahead = max(dot(go, -ray), 0.0);
	float wide = pow(0.095 / d, 2.0) * (0.34 + 0.66 * ahead * ahead);
	vec3 b = bowl.xyz - fire;
	float block = smoothstep(cos(0.95), cos(0.45), dot(go, normalize(b)));      // 油盏和灯芯挡住的那一片，边是虚的
	float inner = step(0.0, dot(normalize(nrm), f));       // 里头那一面：火直接照着
	float wall = pow(0.095 / d, 2.0) * (0.35 + 0.65 * max(dot(normalize(nrm), f / d), 0.0)) * inside;      // 从破口看进去：火直接照着的里壁，比透过一层角片出来的亮
	float away = smoothstep(9.5, 14.0, length(dFdy(at)) * VIEWPORT_SIZE.y);      // 一屏装下几米高
	float lum = mix(thru * (wide * power + core * hot), wall, inner) * (1.0 - 0.72 * block * (1.0 - 0.6 * away)) * mix(1.0, far_up, away);
	vec3 tint = mix(pow(warm, vec3(1.0 + 0.55 * (1.0 - thru) * (1.0 - 0.7 * away))), vec3(1.0, 0.80, 0.50), clamp(mix(core * thru * 1.15, 0.7, inner), 0.0, 1.0));      // 厚的地方偏红，薄的、正对火的地方偏白
	EMISSION = tint * lum * on + vec3(sky * mix(thru, 0.3, inner) * (1.0 - on));
}

// 只认冷的光（天、逆光）。火透出来多亮上头算过了，房间里那盏灯就在罩子里头，再照一遍会冒白。
void light() {
	float cold = 1.0 - clamp((LIGHT_COLOR.r - LIGHT_COLOR.b) / max(LIGHT_COLOR.r, 0.00001) * 2.2, 0.0, 1.0);
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0) * cold;
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.3183099;
	float k = mix(180.0, 14.0, ROUGHNESS);
	SPECULAR_LIGHT += ndl * pow(clamp(dot(NORMAL, normalize(LIGHT + VIEW)), 0.0, 1.0), k) * k * 0.006 * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
}

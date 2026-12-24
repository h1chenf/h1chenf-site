// 戏台上所有东西共用的光。台上的画层、裙子、白幕都读这几个数，灯一起暗、一起亮（tailor_stage.gd 每帧统一填）。
// 底图是 Blender 里打好光渲的，“暗”就是整个往下乘；油灯那一套是另外渲的一份，加上去。

uniform float house = 1.0;                // 场灯几成
uniform float lamp = 0.0;                 // 裁衣台那盏小油灯几成：场灯灭了才看得出来
uniform vec4 spot = vec4(0.0);            // 追光：打在哪（x, 离台口多深）、半径（米）、多亮
uniform vec4 spot_b = vec4(0.0);

const vec3 LAMP_AT = vec3(-6.28, 0.30, 4.06);
const vec3 LAMP_COL = vec3(1.0, 0.64, 0.34);
const vec3 FOG_COL = vec3(0.035, 0.040, 0.050);
const float CAM_Z = 16.0;                 // 镜头离台口多远；台上往里是 -z

vec3 to_lin(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

// 算好的线性颜色 → 交给引擎的数，画面上出来正好是它（为什么要绕这一下见 oil/shaders/paint_card.gdshader）。
vec3 show(vec3 y) {
	y = clamp(y, 0.0, 1.0);
	vec3 x = pow(y, vec3(0.4167)) + 0.02;
	for (int i = 0; i < 4; i++) {
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

// 冷白的东西（幕布、台面的反光）再亮也压在最亮那一档以下，那一档留给火和预警（docs/08）。
vec3 shoulder(vec3 y) {
	float l = dot(y, vec3(0.2126, 0.7152, 0.0722));
	float k = min(l, 0.50) + 0.23 * (1.0 - exp(-max(l - 0.50, 0.0) / 0.23));
	return y * (k / max(l, 0.0001));
}

// 灯暗到 k 成时，这一点留几成。本来就暗的地方少暗一些，别黑成一片看不出东西（用户：暗部不要死黑）。
float dim_to(vec3 y, float k) {
	return max(k, 0.55 * (1.0 - smoothstep(0.002, 0.024, dot(y, vec3(0.2126, 0.7152, 0.0722)))));
}

float fog_at(float dist) {
	return 1.0 - pow(0.5, max(dist - 18.0, 0.0) / 30.0);
}

// 追光在 (x, 往里多深) 这一点有多亮。圆边是软的，纵深方向压扁一半。
float spot_at(vec4 s, vec2 at) {
	if (s.w <= 0.0) {
		return 0.0;
	}
	float e = length(vec2(at.x - s.x, (at.y - s.y) * 1.5)) / max(s.z, 0.01);
	return s.w * (1.0 - smoothstep(0.62, 1.12, e));
}

shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 吊着的裙子：天在它后头，光从布里透过来。没有画，光是现照的，布晃的时候光留在原地，不跟着布跑。
// 裙摆只有一层布，天从后头透过来，是亮的；越往上叠得越厚，里头还有架子，就黑下去。头顶的光丝只擦亮朝上、朝左的那几道褶子。
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec3 air = vec3(0.62, 0.70, 0.58);     // 隔着的气是什么颜色
uniform float gone = 0.0;                      // 远处的化进气里多少
uniform float thin = 1.0;                      // 布有多透
uniform float wind = 0.022;
uniform float foot = 0.0;                      // 裙脚、肩各多高：越往下越接得着云海的光
uniform float head = 5.0;

varying vec3 rest;
varying vec3 wp;
varying vec3 wn;
varying float cord;                            // 1 = 吊它的线

void vertex() {
	rest = VERTEX;
	cord = COLOR.r;
	vec3 d = VERTEX - CUSTOM0.xyz;
	float ph = COLOR.g * 40.0;
	float a = CUSTOM0.w * wind * (0.66 * sin(TIME * 0.61 + ph) + 0.34 * sin(TIME * 1.07 + ph * 1.7 + d.y * 0.5));
	float b = CUSTOM0.w * wind * 5.0 * sin(TIME * 0.23 + ph * 2.3);                 // 慢慢转一点
	d = vec3(cos(b) * d.x + sin(b) * d.z, d.y, cos(b) * d.z - sin(b) * d.x);
	vec3 n = vec3(cos(b) * NORMAL.x + sin(b) * NORMAL.z, NORMAL.y, cos(b) * NORMAL.z - sin(b) * NORMAL.x);
	VERTEX = CUSTOM0.xyz + vec3(cos(a) * d.x - sin(a) * d.y, sin(a) * d.x + cos(a) * d.y, d.z);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = (MODEL_MATRIX * vec4(n, 0.0)).xyz;
}

vec3 cloth(float t) {
	vec3 c = mix(vec3(0.042, 0.078, 0.094), vec3(0.112, 0.224, 0.258), smoothstep(0.02, 0.22, t));
	c = mix(c, vec3(0.255, 0.455, 0.463), smoothstep(0.26, 0.44, t));
	c = mix(c, vec3(0.570, 0.735, 0.650), smoothstep(0.50, 0.70, t));
	return mix(c, vec3(0.957, 0.925, 0.755), smoothstep(0.76, 0.98, t));
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 v = normalize(CAMERA_POSITION_WORLD - wp);
	if (dot(n, v) < 0.0) {
		n = -n;
	}
	float face = dot(n, v);
	float g = texture(grain, vec2(rest.x * 0.95 + rest.z * 0.6, rest.y * 0.27)).r - 0.5;      // 笔触顺着褶子往下走
	float g2 = texture(grain, rest.xy * 1.10 + rest.z * 0.4).r - 0.5;
	float h = clamp((rest.y - foot) / max(head - foot, 0.1), 0.0, 1.0);
	float thru = thin * smoothstep(0.60, 0.04, h + 0.30 * g) * smoothstep(0.10, 0.80, face);
	float key = smoothstep(0.05, 1.0, dot(n, normalize(vec3(-0.62, 0.60, 0.42))));
	float rim = (1.0 - face) * (1.0 - face) * smoothstep(-0.25, 0.45, n.y);
	float t = 0.08 + 0.50 * thru + 0.27 * key + 0.24 * rim + 0.52 * g + 0.16 * g2;
	vec3 c = cloth(clamp(t, 0.0, 1.05));
	c = mix(c, c * vec3(1.16, 0.97, 0.78), clamp(smoothstep(-2.0, 7.0, wp.x) * 0.5 + (1.0 - h) * 0.35, 0.0, 1.0));
	c = mix(c, vec3(0.045, 0.055, 0.062), step(0.5, cord));
	ALBEDO = mix(c, air, gone);
}

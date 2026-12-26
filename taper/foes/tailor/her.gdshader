shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 裁缝：天在她背后，所以整个人是黑的，只有朝着头顶光丝的边接得住一点冷光。光是现照的，留在原地，人转、裙子甩的时候它不跟着走。
// 身上没有画，只分三种料子：墨青的、深青的、浅的（银发、白衬、脸）；明暗只有两三档，档和档之间蹭毛，不是滑溜的立体。
uniform sampler2D cloth : filter_linear_mipmap;              // 红 = 浅的，绿 = 深青的，蓝 = 皮肤
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec3 cold = vec3(0.69, 0.85, 0.79);                  // 接着的光是什么颜色
uniform vec3 warm = vec3(0.93, 0.80, 0.56);                  // 右边那几绺橙光照过来的
uniform vec3 up = vec3(-0.18, 0.74, -0.65);                  // 光从哪来：头顶、背后
uniform float glint = 0.0;                                   // 刃上亮：金 = 架得住，红 = 架不住
uniform vec3 glint_col = vec3(1.0, 0.86, 0.44);
uniform float steel = 0.0;                                   // 1 = 这是剪刃
uniform float flash = 0.0;                                   // 挨了刀，浅的地方亮一下
uniform float melt = 0.0;                                    // 倒下以后化掉几成

varying vec3 wp;
varying vec3 wn;
varying vec3 rest;

void vertex() {
	rest = VERTEX;
}

void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	if (dot(n, v) < 0.0) {
		n = -n;
	}
	vec3 at = rest;
	vec3 m = mix(texture(cloth, UV).rgb, vec3(0.75, 0.0, 0.0), steel);
	float pale = smoothstep(0.30, 0.60, m.r);
	float g = texture(grain, at.xy * 0.62 + at.z * 0.37).r - 0.5;
	float s = texture(grain, vec2(at.x * 1.5 + at.z * 1.1, at.y * 0.24)).r - 0.5;      // 顺着头发、衬里、刃往下拖的长笔
	float face = clamp(dot(n, v), 0.0, 1.0);
	float l = dot(n, normalize(up));
	float edge = pow(1.0 - face, 1.6);
	float t = l * 0.62 + edge * 0.72 + g * 0.62;
	float a = smoothstep(0.36, 0.50, t);                     // 第一档：边上
	float b = smoothstep(0.74, 0.86, t);                     // 第二档：正朝着光的棱
	// 银发、白衬、刃是一片片薄的，一片一个朝向，照上面那样算会碎成雪花点：只看它在身上多高、长笔怎么拖
	float hem = 0.30 * smoothstep(1.25, 0.15, at.y);         // 衬里的下摆只有一层，天从后头透过来，又亮回去
	float down = mix(max(smoothstep(0.55, 2.55, at.y), 0.26 + hem), 0.55 + 0.45 * clamp(n.y, 0.0, 1.0), steel);
	a = mix(a, smoothstep(0.30, 0.52, down * 0.62 + s * 0.85 + 0.10 * l), pale);
	b = mix(b, smoothstep(0.62, 0.80, down * 0.72 + s * 1.05 + 0.16 * l), pale);
	// 最黑的是主角。她的黑往青里提一格多，两个人叠在一起也分得开
	vec3 dark = mix(vec3(0.098, 0.141, 0.155), vec3(0.112, 0.192, 0.222), m.g);
	dark = mix(dark, vec3(0.185, 0.258, 0.268), pale);
	dark = mix(dark, vec3(0.330, 0.330, 0.300), m.b);
	dark *= 1.0 + g * 0.55 * (1.0 - pale);
	vec3 lit = mix(cold, warm, smoothstep(-0.2, 0.9, n.x) * 0.55);
	vec3 c = mix(dark, mix(dark, lit, mix(0.17, 0.42, max(m.r, m.b))), a);
	c = mix(c, lit, b * mix(0.34, 0.72, max(m.r, m.b)));
	c = mix(c, lit * 1.1, flash * 0.6 * (0.35 + 0.65 * max(a, m.r)));
	c = mix(c, glint_col, glint * (0.45 + 0.55 * b));
	ALBEDO = c;
	float h = texture(grain, at.xy * 0.9 + 0.17).r * 0.7 + 0.3 * clamp(at.y / 2.6, 0.0, 1.0);
	if (h < melt * 1.15 - 0.02) {
		discard;
	}
}

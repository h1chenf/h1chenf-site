shader_type spatial;
// 裁缝的皮：贴图压掉大半颜色、压暗；窗光从背后上方来，正面只留一点天光；布的里层和头发底下靠烘好的遮挡变暗。
render_mode cull_disabled, ambient_light_disabled, specular_disabled;
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nrm : filter_linear_mipmap_anisotropic, repeat_disable;
uniform float sat = 0.42;
uniform float bump = 0.7;             // 布纹、衣褶的凹凸
uniform float soft = -0.7;            // 贴图取得比该用的那级细一点；要试平涂（flat_look）就 bump 0.12、soft 1，压平以后才不碎
uniform vec3 fill_col = vec3(0.60, 0.68, 0.82);
uniform vec3 rim_col = vec3(0.86, 0.92, 1.0);
uniform float amb = 0.34;
uniform float under = -9.0;            // 比这低的地方在裁衣台底下，灯照不到（她坐在台子后头时才用）
uniform float gain = 1.0;             // 场灯暗下去，天光也跟着暗
uniform float glare = 0.0;            // 追光打在她身上几成：浅的地方跟着压下来，头发和手别白成一片（最亮的一档留给火和预警）
varying vec3 wn;
varying float ao;
varying float tall;
void vertex() { wn = (MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz; ao = COLOR.r; tall = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y; }
void fragment() {
	vec3 c = texture(tex, UV, soft).rgb;
	float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = mix(vec3(l), c, sat);
	// 深衣服更深成墨，浅的（头发、皮肤、衬里）留着但压一档
	float k = smoothstep(0.10, 0.55, l);
	c *= mix(0.62, 0.60, k) * mix(0.05, 1.0, smoothstep(under - 0.10, under + 0.04, tall));
	c *= 1.0 - 0.30 * glare * k;
	vec3 n = normalize(NORMAL);
	if (!FRONT_FACING) n = -n;
	vec3 dp1 = dFdx(VERTEX), dp2 = dFdy(VERTEX);
	vec2 du1 = dFdx(UV), du2 = dFdy(UV);
	vec3 dp2p = cross(dp2, n), dp1p = cross(n, dp1);
	vec3 T = dp2p * du1.x + dp1p * du2.x, B = dp2p * du1.y + dp1p * du2.y;
	float im = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
	vec3 m = texture(nrm, UV).xyz * 2.0 - 1.0; m.xy *= bump;
	n = normalize(mat3(T * im, B * im, n) * m);
	NORMAL = n;
	ALBEDO = c;
	float a = mix(0.18, 1.0, ao);
	vec3 up = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
	float hemi = 0.5 + 0.5 * dot(n, up);
	float f = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
	EMISSION = (c * fill_col * amb * mix(0.35, 1.0, hemi) * a + rim_col * f * (0.05 + 0.16 * hemi) * a * mix(0.55, 1.0, k)) * gain;
}
void light() {
	float d = dot(NORMAL, LIGHT);
	float r = smoothstep(-0.05, 0.75, d);
	float lum = dot(ALBEDO, vec3(0.3, 0.6, 0.1));
	r *= mix(1.0, mix(0.74, 1.0, smoothstep(0.35, 0.95, d)), smoothstep(0.15, 0.45, lum));      // 头发和脸是浅的：中间留一档灰，别整片白掉
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * r * mix(0.45, 1.0, ao);
}

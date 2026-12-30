shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// 试看主角新衣服用的料子：三面贴的真布（或皮），颜色只有深浅。雨里站着，朝上的面湿一点。
uniform sampler2D nor : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rou : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D lum : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 3.7;
uniform float base = 0.02;
uniform float vary = 0.5;
uniform float rough = 0.8;
uniform float bump = 1.0;
uniform float spec = 0.3;
uniform float metal = 0.0;
uniform float wet = 0.5;
varying vec3 op;
varying vec3 on;
void vertex() { op = VERTEX; on = NORMAL; }
void fragment() {
	vec3 n = normalize(on);
	vec3 w = pow(abs(n), vec3(4.0)); w /= w.x + w.y + w.z;
	vec2 ux = op.zy * tile, uy = op.xz * tile, uz = op.xy * tile;
	vec3 tx = texture(nor, ux).xyz * 2.0 - 1.0, ty = texture(nor, uy).xyz * 2.0 - 1.0, tz = texture(nor, uz).xyz * 2.0 - 1.0;
	tx.xy *= bump; ty.xy *= bump; tz.xy *= bump;
	vec3 r = normalize(vec3(0.0, tx.y, tx.x) * w.x + vec3(ty.x, 0.0, ty.y) * w.y + vec3(tz.x, tz.y, 0.0) * w.z + n);
	float l = dot(texture(lum, ux).rgb, vec3(0.333)) * w.x + dot(texture(lum, uy).rgb, vec3(0.333)) * w.y + dot(texture(lum, uz).rgb, vec3(0.333)) * w.z;
	// 大块的旧痕：同一张图放大四倍、转个方向再叠一遍，洗得深一块浅一块
	float big = dot(texture(lum, op.xy * tile * 0.13 + op.zy * 0.21).rgb, vec3(0.333));
	float q = texture(rou, ux).r * w.x + texture(rou, uy).r * w.y + texture(rou, uz).r * w.z;
	vec3 N = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(r, 0.0)).xyz);
	if (dot(normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz), VIEW) < 0.0) { N = -N; }
	NORMAL = N;
	float damp = wet * smoothstep(0.15, 0.9, n.y);
	ALBEDO = vec3(base * mix(1.0, clamp(l * 2.0, 0.3, 1.8), vary) * mix(0.75, 1.25, clamp(big * 1.4, 0.0, 1.0)) * (1.0 - 0.45 * damp));
	ROUGHNESS = clamp(mix(rough, rough * q * 1.3, 0.5) * (1.0 - 0.45 * damp), 0.12, 1.0);
	SPECULAR = spec;
	METALLIC = metal;
}

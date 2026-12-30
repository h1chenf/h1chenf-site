shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_back, fog_disabled;
// 没有罩子的灯：灯照在它自己那件东西上的光（next_pass）。哪儿照得到、哪儿让自己挡住、哪儿是弹回来的，都烘在 glow_tex 里（glow.py），这里只管上颜色、跟着火苗亮暗。
// 底下那层写 no_fire = 1，不吃房间里那盏灯：那盏是一个点，离这么近会白成一片。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D glow_tex : hint_default_black, filter_linear_mipmap;
uniform float peak = 36.0;                           // glow_tex 满格是多亮，跟 glow.py 的 PEAK 一致
uniform vec3 fire = vec3(0.0);                       // 火苗当中在这件东西自己坐标里的哪儿，只拿来算湿面上那一点反光
uniform float on : hint_range(0.0, 1.0) = 0.0;
uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.30);
uniform float power = 1.0;
uniform float gleam = 0.10;                          // 湿的、铜的反光多强

void fragment() {
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));      // 引擎导入凹凸图只留红绿两路，第三路自己算回来
	vec3 n = normalize(TANGENT * tn.x + BINORMAL * tn.y + NORMAL * tn.z);
	vec3 arm = texture(arm_tex, UV).rgb;
	float a = dot(texture(albedo_tex, UV).rgb, vec3(0.2126, 0.7152, 0.0722)), g = texture(glow_tex, UV).r;
	vec3 l = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(fire, 1.0)).xyz - VERTEX);
	float gloss = clamp(1.0 - arm.g + 0.35 * arm.b, 0.0, 1.0);
	float shine = pow(clamp(dot(n, normalize(l + VIEW)), 0.0, 1.0), mix(12.0, 70.0, gloss)) * gloss * gleam * step(0.0, dot(n, l));
	ALBEDO = warm * (a + shine) * g * g * peak * power * on;
}

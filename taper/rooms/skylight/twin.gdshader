shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 地里头的倒影：人照着地面翻过来的那一份。眼睛看过去先碰到地上哪一点，那一点多湿、磨得多亮，就照得多清楚；离脚越远越淡。
uniform sampler2D plan : filter_linear_mipmap_anisotropic, repeat_disable;     // 地的俯视图，透明度那一格是多湿
uniform vec4 plan_box = vec4(-14.0, 68.0, -9.2, 6.2);
uniform float plane = -1.0;                    // 人走的那条线，在那张图里是多少
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform float ground = 0.0;                    // 他脚下的地有多高
uniform float strong = 1.0;
uniform float deep = 0.95;                     // 照得见多高
uniform vec3 dark = vec3(0.030, 0.042, 0.048);

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float h = ground - at.y;
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 g = eye + (at - eye) * ((eye.y - ground) / max(eye.y - at.y, 0.01));
	float into = -g.z + plane;
	float wet = textureLod(plan, vec2((g.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z)), 1.5).a;
	float rub = texture(grain, vec2(g.x * 0.5, g.z * 1.6)).r;
	ALBEDO = dark;
	ALPHA = step(0.0, h) * clamp(strong * (0.10 + 0.90 * wet) * smoothstep(deep, 0.0, h) * (0.55 + 0.9 * rub), 0.0, 0.92);
}

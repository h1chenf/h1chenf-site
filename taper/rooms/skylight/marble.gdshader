shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
// 磨亮的大理石：石头和筋是画好的一张俯视图，亮光现照现算——顺着看过去的方向弹起来，先碰幕和柱子，再碰最里头的拱廊，都碰不到就是天。
uniform sampler2D plan : filter_linear_mipmap_anisotropic, repeat_disable;     // 颜色 + 多亮
uniform vec4 plan_box = vec4(-16.0, 16.0, -2.5, 15.5);                         // 左右、前后（往里为正）
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;   // 台上不动的东西那张长卷
uniform vec4 box = vec4(-15.0, 15.0, -2.6, 14.4);
uniform vec2 far_range = vec2(-6.0, 20.0);                                     // 长卷透明度那一格：离镜头多远，从多少到多少
uniform sampler2D lo : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D hi : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 sky_box = vec4(-92.0, 92.0, -26.0, 44.0);
uniform float tilt = 0.055;
uniform float near_wall = -4.0;      // 幕大约挂在哪
uniform float far_wall = -15.0;      // 拱廊在哪

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec4 wall(vec2 p, float z, float lod) {
	float v = p.y * cos(tilt) - z * sin(tilt);
	vec4 c = textureLod(scroll, vec2((p.x - box.x) / (box.y - box.x), (box.w - v) / (box.w - box.z)), lod);
	float deep = mix(far_range.x, far_range.y, c.a);
	bool here = z > -10.0 ? deep < 9.0 : deep >= 9.0;
	return vec4(c.rgb, here ? 1.0 - smoothstep(0.90, 0.99, c.a) : 0.0);
}

void fragment() {
	float into = -at.z;
	vec2 on = vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z));
	vec4 g = texture(plan, on, 1.5);              // 几乎贴着地看过去，细笔道会变成一条条扫描线，所以取软一点
	vec3 eye = normalize(at - CAMERA_POSITION_WORLD);
	float rough = dot(textureLod(plan, on, 3.0).rgb, vec3(0.333)) - 0.35;
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 5; i++) {
		float k = float(i);
		vec3 q = normalize(vec3(eye.x + rough * 0.03, -eye.y * (0.75 + 0.35 * k), eye.z));
		vec4 a = wall(at.xy + q.xy * max((near_wall - at.z) / q.z, 0.0), near_wall, 2.0 + k * 0.5);
		vec4 b = wall(at.xy + q.xy * max((far_wall - at.z) / q.z, 0.0), far_wall, 2.0 + k * 0.5);
		vec2 s = at.xy + q.xy * ((-230.0 - at.z) / q.z);
		vec2 uv = vec2((s.x - sky_box.x) / (sky_box.y - sky_box.x), (sky_box.w - s.y) / (sky_box.w - sky_box.z));
		vec3 got = mix(textureLod(lo, uv, 3.0 + k * 0.4).rgb, textureLod(hi, uv, 3.0 + k * 0.4).rgb, 0.55);
		got = mix(got, b.rgb, b.a);
		got = mix(got, a.rgb, a.a);
		sum += got;
	}
	float shine = clamp(g.a, 0.0, 1.0);
	float rub = 0.62 + 0.8 * clamp(rough * 1.6 + 0.5, 0.0, 1.0);
	ALBEDO = mix(g.rgb, sum / 5.0 * rub, shine);
}

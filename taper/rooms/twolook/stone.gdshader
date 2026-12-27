shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
#include "res://rooms/twolook/shaft.gdshaderinc"
// 戏台的石头地：石头自己是一张俯视图，亮光现算——弹起来先碰幕，再碰最里头的拱廊，都碰不到就是天；那道光照出台上一摊亮，也在石头里照见自己。
uniform sampler2D plan : filter_linear_mipmap_anisotropic, repeat_disable;     // 颜色（自己的明暗）+ 多亮
uniform vec4 plan_box = vec4(-16.0, 16.0, -2.5, 15.5);
uniform sampler2D scroll : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 box = vec4(-15.0, 15.0, -2.6, 14.4);
uniform vec2 far_range = vec2(-6.0, 20.0);
uniform sampler2D sky : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 sky_box = vec4(-92.0, 92.0, -26.0, 44.0);
uniform float tilt = 0.055;
uniform float near_wall = -4.0;
uniform float far_wall = -15.0;
uniform float shine = 1.0;
uniform vec3 amb = vec3(0.05);       // 石头平时接着的光
uniform float pool = 0.0;            // 光落在台上那一摊多亮
uniform float mirror = 0.0;          // 那道光在石头里照见自己几成

varying vec3 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

vec4 wall(vec2 p, float z, float lod) {
	float v = p.y * cos(tilt) - z * sin(tilt);
	vec4 c = textureLod(scroll, vec2((p.x - box.x) / (box.y - box.x), (box.w - v) / (box.w - box.z)), lod);
	float deep = mix(far_range.x, far_range.y, c.a);
	bool here = z > -10.0 ? deep < 9.0 : deep >= 9.0;
	return vec4(lin(c.rgb), here ? 1.0 - smoothstep(0.86, 0.99, c.a) : 0.0);
}

void fragment() {
	float into = -at.z;
	vec2 on = vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z));
	vec4 g = texture(plan, on, 1.5);
	float rho = dot(lin(g.rgb), vec3(0.333)) / 0.12;
	vec3 eye = normalize(at - CAMERA_POSITION_WORLD);
	float rough = dot(textureLod(plan, on, 3.0).rgb, vec3(0.333)) - 0.40;
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 5; i++) {
		float k = float(i);
		vec3 q = normalize(vec3(eye.x + rough * 0.03, -eye.y * (0.75 + 0.35 * k), eye.z));
		vec4 a = wall(at.xy + q.xy * max((near_wall - at.z) / q.z, 0.0), near_wall, 3.1 + k * 0.6);
		vec4 b = wall(at.xy + q.xy * max((far_wall - at.z) / q.z, 0.0), far_wall, 3.1 + k * 0.6);
		vec2 s = at.xy + q.xy * ((-230.0 - at.z) / q.z);
		vec3 got = lin(textureLod(sky, vec2((s.x - sky_box.x) / (sky_box.y - sky_box.x), (sky_box.w - s.y) / (sky_box.w - sky_box.z)), 3.4 + k * 0.5).rgb);
		got = mix(got, b.rgb, b.a);
		got = mix(got, a.rgb, a.a);
		vec2 h = at.xy + q.xy * ((-0.6 - at.z) / q.z);
		got += shaft_col * shaft(h, 0.6) * mirror * step(-0.6, at.z) * exp(-max(h.y, 0.0) / 3.5);
		sum += got;
	}
	float rub = 0.70 + 0.9 * clamp(rough * 1.6 + 0.4, 0.0, 1.0);
	vec3 c = amb * rho + shaft_col * shaft_pool(vec2(at.x, into)) * pool * (0.45 + 0.55 * rho) + sum / 5.0 * rub * shine * clamp(g.a * 1.35, 0.0, 1.0);
	ALBEDO = scr(c / (1.0 + max(c.r - 0.75, 0.0)));
}

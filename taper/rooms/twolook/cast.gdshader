shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
stencil_mode read, write, compare_not_equal, 1;
// 灯底下的影子：把身上每一点从灯那儿投到脚下那块地上。胳膊腿叠在一起的地方靠模板只黑一次。
// 有多黑，看那块地有几成亮是灯给的；灯照不到的地方本来就没有影子。
uniform sampler2D plan : filter_linear_mipmap, repeat_disable;
uniform vec4 plan_box = vec4(-14.0, 68.0, -9.2, 6.2);
uniform float plane = -1.0;
uniform vec3 lamp = vec3(0.0, 4.0, -2.0);
uniform vec4 lamp_at[8];                          // 街上所有的灯：影子落到别的灯底下，就该被那一盏照淡
uniform int lamps = 0;
uniform float ground = 0.0;
uniform float strong = 1.0;
uniform float lamp_w = 1.0;                      // 这一盏比别的强几倍
uniform vec3 cool = vec3(0.66, 0.84, 1.12);      // 天光和灯光各是什么颜色，拿来分清那块地的亮是谁给的
uniform vec3 warm = vec3(1.00, 0.74, 0.42);
uniform vec3 ink = vec3(0.030, 0.034, 0.042);

varying vec3 at;
varying float high;

float gives(vec3 l, vec3 p) {
	vec3 d = l - p;
	float r = dot(d, d) + 0.3;
	return d.y / (r * sqrt(r)) * exp(-sqrt(r) / 5.0);
}

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	high = max(p.y - ground, 0.0);
	float y = min(p.y, lamp.y - 0.22);
	vec3 q = lamp + (vec3(p.x, y, p.z) - lamp) * ((lamp.y - ground) / (lamp.y - y));
	q.y = ground + 0.004;
	at = q;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(q, 1.0);
}

void fragment() {
	float into = -at.z + plane;
	vec4 g = textureLod(plan, vec2((at.x - plan_box.x) / (plan_box.y - plan_box.x), (plan_box.w - into) / (plan_box.w - plan_box.z)), 2.0);
	vec3 c = pow(g.rgb, vec3(2.2));
	float lit = max((c.r * cool.b - c.b * cool.r) / (warm.r * cool.b - warm.b * cool.r), 0.0);
	float amb = max((c.b - lit * warm.b) / cool.b, 0.0);
	float all = 1e-6;
	for (int i = 0; i < lamps; i++) {
		all += gives(lamp_at[i].xyz, at) * lamp_at[i].w;
	}
	float mine = clamp(gives(lamp, at) * lamp_w / all, 0.0, 1.0);
	ALBEDO = ink;
	ALPHA = strong * mine * clamp(lit / (lit + amb + 0.016), 0.0, 1.0) * smoothstep(0.02, 0.10, g.a) * mix(1.0, 0.55, smoothstep(0.2, 1.9, high));
}

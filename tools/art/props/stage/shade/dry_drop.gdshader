shader_type spatial;
render_mode cull_back, unshaded, shadows_disabled;
// 布下沿挂着的水珠：慢慢攒大，到时候掉下去；大风那一阵甩掉得多。UV：x = 一圈里什么时候掉，y = 多大。
#include "dry_move.gdshaderinc"

uniform float ground = 0.0;              // 地在多高：掉到这儿就没了
uniform float fat = 0.0042;              // 水珠半径（米）
uniform float light_ = 0.20;             // 天映在水珠里多亮

varying float show;

void vertex() {
	ivec2 at = where_(UV2);
	float loop = frames / fps;
	float t = still >= 0.0 ? still / fps : mod(TIME + late, loop);
	float since = mod(t - UV.x * loop, loop);                       // 掉下去多久了
	float r = fat * UV.y;
	float go = UV.x * loop * fps;                                    // 松手的那一格
	float a = floor(go);
	vec3 p0 = mix(spot(at, mod(a, frames)), spot(at, mod(a + 1.0, frames)), go - a);
	vec3 v0 = (spot(at, mod(a + 1.0, frames)) - spot(at, mod(a, frames))) * fps;
	vec3 p1 = p0 + v0 * since * 0.8 - vec3(0.0, 4.9 * since * since, 0.0);
	float left = loop - since;                                        // 还有多久掉
	vec3 b = beat(TIME);
	vec3 hang = mix(spot(at, b.x), spot(at, b.y), b.z);
	bool fall = p1.y > ground && since < 1.5;
	vec3 q = VERTEX;
	if (fall) {
		float speed = length(v0 * 0.8 - vec3(0.0, 9.8 * since, 0.0));
		vec3 way = normalize(v0 * 0.8 - vec3(0.0, 9.8 * since + 0.4, 0.0));
		q = q * r * vec3(0.72, 0.9, 0.72) - way * (q.y * speed * 0.011);     // 掉得越快拉得越长
		VERTEX = p1 + q;
		show = 1.0;
	} else {
		float big = smoothstep(3.4, 0.25, left);                      // 掉以前三秒多开始攒
		q.y = q.y > 0.0 ? q.y * 1.7 : q.y;
		VERTEX = hang + (q * r - vec3(0.0, r * 0.7, 0.0)) * big;
		show = big;
	}
	if (show < 0.02) {
		VERTEX = hang;
	}
}

void fragment() {
	if (show < 0.02) {
		discard;
	}
	// 水珠里的天是倒着的：底下亮，上头暗，边上收黑
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	float rim = pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.7);
	ALBEDO = vec3(light_ * mix(0.22, 1.0, smoothstep(0.35, -0.75, up)) * mix(0.35, 1.0, rim));
}

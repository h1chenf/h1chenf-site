shader_type spatial;
render_mode cull_back, unshaded, shadows_disabled;
// 布下沿挂着的水珠：慢慢攒大，到时候掉下去；大风那一阵甩掉得多。UV：x = 一圈里什么时候掉，y = 多大。
#include "dry_move.gdshaderinc"

uniform float ground = 0.0;              // 地在多高：掉到这儿就没了
uniform float fat = 0.0052;              // 水珠半径（米）
uniform float light_ = 0.34;             // 天映在水珠里多亮
uniform float skyline = 1.0;             // 从镜头看过去，多高往上身后是亮天：衬着天的水是暗的，衬着地的水是亮的

varying float show;
varying float fly;                       // 1 = 正往下掉
varying float tall;

void vertex() {
	ivec2 at = where_(UV2);
	float loop = frames / fps;
	float t = still >= 0.0 ? still / fps : mod(TIME + late, loop);
	float since = mod(t - UV.x * loop, loop);                       // 掉下去多久了
	float r = fat * UV.y;
	vec3 far = (VIEW_MATRIX * MODEL_MATRIX * vec4(spot(at, 0.0), 1.0)).xyz;
	float dot_ = 2.0 * abs(far.z / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y));           // 画面上一个点在那儿有多大：水珠再小也占一点多，不然平时镜头里等于没有
	r = max(r, dot_ * 0.85);
	float go = UV.x * loop * fps;                                    // 松手的那一格
	float a = floor(go);
	vec3 p0 = mix(spot(at, mod(a, frames)), spot(at, mod(a + 1.0, frames)), go - a);
	vec3 v0 = (spot(at, mod(a + 1.0, frames)) - spot(at, mod(a, frames))) * fps;
	vec3 pull = vec3(-2.6, -9.8, 1.2);                                // 往下坠，也让风带着走
	vec3 p1 = p0 + v0 * since * 0.8 + pull * since * since * 0.5;
	float left = loop - since;                                        // 还有多久掉
	vec3 b = beat(TIME);
	vec3 hang = mix(spot(at, b.x), spot(at, b.y), b.z);
	bool fall = p1.y > ground && since < 1.5;
	vec3 q = VERTEX;
	fly = fall ? 1.0 : 0.0;
	tall = p1.y;
	if (fall) {
		vec3 vel = v0 * 0.8 + pull * since;
		float speed = length(vel);
		vec3 way = normalize(vel - vec3(0.0, 0.4, 0.0));
		q = q * max(r * 0.80, dot_ * 0.95) - way * (q.y * speed * 0.019);     // 掉得越快拉得越长
		VERTEX = p1 + q;
		show = 1.0;
	} else {
		float big = smoothstep(6.0, 0.4, left);                       // 掉以前五六秒开始攒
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
	float hang = light_ * mix(0.16, 1.0, smoothstep(0.25, -0.60, up)) * mix(0.30, 1.0, rim);
	ALBEDO = vec3(mix(hang, light_ * mix(0.95, 0.20, smoothstep(-0.12, 0.10, tall - skyline)), fly));
}

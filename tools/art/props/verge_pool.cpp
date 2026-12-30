// 路前头的地，第三件：路边塌成一片浅水。水面让一条一条的泥埂割碎，旧石板东一块西一块沉在里头，有的刚刚没过，有的翘着一角；右下角一道黑泥岸压住。
// 谁做的：没人做，路肩底下的土让水泡走了，坍出这么一片洼地；石板是原先铺在路边上的，跟着滑下去。
// 怎么坏的：一场雨塌一点，越塌越大。石板越往外滑得越远、沉得越深。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 23;
#define VERGE_TOP -0.36f
#include "verge.hpp"
static const float FLAT = -0.885f;                                        // 水面
static inline float inside(float x, float z) {                            // 洼地：小于 1 在里头
	const float a = std::hypot((x - 3.70f) / 3.05f, (z - 6.45f) / 3.15f), b = std::hypot((x - 5.9f) / 1.35f, (z - 4.4f) / 1.25f), c = std::hypot((x - 1.75f) / 1.35f, (z - 8.9f) / 1.10f);
	return smin(smin(a, b, 0.35f), c, 0.35f) + 0.16f * gn(V(x * 0.9f, 0.5f, z * 0.9f), 2601) + 0.08f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 2602) + 0.03f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 2603);
}
static inline float tufts(float x, float z) {
	const float u = x + 0.25f * gn(V(x * 1.3f, 3.5f, z * 1.3f), 2608), v = z + 0.25f * gn(V(x * 1.3f, 6.5f, z * 1.3f), 2608);
	const float n = gn(V(u * 1.15f, 0.5f, v * 0.90f), 2609) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.5f), 2618) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 2619);
	return step01(0.00f, 0.20f, n) * (0.50f + 0.9f * sat(n));
}
// 水里的泥埂：路肩底下冲出来的泥顺着水往外淌，散成一把扇子，一条一条朝镜头这边岔开，尖头朝着路
static inline float bars(float x, float z) {
	const float dx = x - 4.30f, dz = z + 0.60f, r = std::hypot(dx, dz), a = std::atan2(dx, dz) + 0.050f * gn(V(x * 0.9f, 1.5f, z * 0.7f), 2604) + 0.016f * gn(V(x * 2.7f, 1.5f, z * 2.2f), 2604);
	return gn(V(a * 9.6f + 0.35f, 0.5f, r * 0.42f), 2605) + 0.45f * gn(V(a * 21.0f, 0.5f, r * 0.95f), 2606) + 0.16f * gn(V(a * 44.0f, 0.5f, r * 2.8f), 2607) + 0.03f;
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.5f, 3.0f, z), q = inside(x, z), in = step01(1.06f, 0.88f, q);
	y += far * (0.050f * gn(V(x * 0.55f, 0.5f, z * 0.42f), 2610) + 0.028f * gn(V(x * 1.5f, 0.5f, z * 1.2f), 2611) + 0.012f * gn(V(x * 4.0f, 0.5f, z * 3.4f), 2612) + 0.120f * tufts(x, z) * step01(1.05f, 1.35f, q));
	// 泥埂的断面：水底下一道浅台子，贴着水面一溜缓滩，再上去让水啃出一道小坎，顶上微微鼓着
	const float b = bars(x, z) - 0.04f, nib = b + 0.085f * gn(V(x * 4.1f, 0.5f, z * 3.3f), 2631) + 0.045f * gn(V(x * 11.0f, 0.5f, z * 9.0f), 2631);
	const float bed = FLAT - 0.090f + 0.048f * step01(-0.15f, 0.08f, b) + 0.068f * step01(0.04f, 0.24f, b) + 0.060f * step01(0.24f, 0.34f, nib) + 0.030f * step01(0.30f, 0.90f, b) + 0.014f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 2613) + 0.010f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 2614);
	y = mix(std::fmax(y, FLAT + 0.026f), bed, in);
	// 路边坍下来的那道坎：一瓣一瓣的弯口
	const float scarp = 2.32f + 0.30f * gn(V(x * 0.85f, 0.5f, 0.5f), 2615) + 0.12f * gn(V(x * 2.6f, 0.5f, 0.5f), 2616) + 0.45f * std::fabs(x - 3.9f) / 3.0f;
	y -= 0.105f * step01(scarp - 0.10f, scarp + 0.06f, z) * step01(scarp + 1.9f, scarp + 0.3f, z) * (1.0f - in);
	// 近处压着角的黑泥岸，左下角再垫一坨矮的
	auto mound = [&](float cx, float cz, float rx, float rz, float high, int k) {                                // 不圆的一坨：边上一瓣一瓣，顶上坑坑洼洼
		const float u = x + 0.34f * gn(V(x * 0.9f, k * 3.1f, z * 0.9f), 2617) + 0.10f * gn(V(x * 3.1f, k * 3.1f, z * 3.1f), 2617), v = z + 0.30f * gn(V(x * 0.9f, k * 5.7f, z * 0.9f), 2628) + 0.10f * gn(V(x * 3.1f, k * 5.7f, z * 3.1f), 2628);
		const float r = std::hypot((u - cx) / rx, (v - cz) / rz);
		return FLAT - 0.03f + high * step01(1.05f, 0.35f, r) * (0.80f + 0.55f * gn(V(x * 1.5f, k * 1.7f, z * 1.9f), 2629) + 0.22f * gn(V(x * 4.6f, k * 1.7f, z * 5.0f), 2630)) + 0.05f * step01(1.10f, 0.92f, r);
	};
	y = smax(y, mound(6.65f, 9.45f, 1.95f, 1.05f, 0.350f, 1), 0.04f);
	y = smax(y, mound(0.70f, 7.05f, 1.10f, 0.75f, 0.200f, 2), 0.04f);
	return y;
}
static float WATER(float x, float z) { return inside(x, z) < 1.35f && z < 10.25f ? FLAT + 0.0262f : -9.0f; }                    // 雨水自己灌到这么高，跟它写成一样，不然石头底下和敞着的地方是两个水面
static const float STONE_LIT = 0.64f;
static float BRIGHT(float x, float z) { return step01(1.06f, 0.96f, inside(x, z)); }
static float SPARED(float x, float z) { return mix(1.0f, 0.3f, tufts(x, z)) * step01(0.95f, 1.10f, inside(x, z)) * (z > 8.0f && x > 4.4f ? 0.30f : 1.0f); }
static mixes TILT(float x, float z) {
	const float q = inside(x, z); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.22f * step01(1.05f, 1.3f, q) - 0.6f * step01(1.05f, 0.95f, q) - 0.30f * step01(2.2f, 1.6f, z);
	m.grit = 0.14f * bell(q - 1.05f, 0.12f) - 0.14f;
	m.bar = 0.80f * step01(1.02f, 0.94f, q);
	m.litter = 0.55f * bell(q - 1.02f, 0.07f) + 0.35f * bell(set_on(x, z) - FLAT - 0.012f, 0.018f) - 0.08f;                    // 水边上一溜枯叶
	return m;
}
static void STONES(std::vector<block>& q) {
	// 滑下去的旧石板，从路边往外一块比一块沉得深
	struct flag { float x, z, up; v3 half; float yaw, pitch, roll; int broken; float split; };
	static const flag F[] = {
		{2.55f, 2.62f, 0.075f, {0.560f, 0.066f, 0.330f},  0.22f,  0.20f, -0.16f, 2,  0.00f},                     // 刚出溜下坎，一头还搭在坎上
		{3.55f, 3.70f, 0.030f, {0.500f, 0.060f, 0.300f}, -0.35f,  0.05f, -0.24f, 2,  0.30f},
		{4.75f, 4.55f, 0.004f, {0.620f, 0.064f, 0.360f},  0.12f,  0.015f, 0.020f, 3,  0.00f},                    // 刚刚没过水面，照得见天
		{5.95f, 4.20f, 0.120f, {0.460f, 0.060f, 0.290f},  0.55f, -0.10f,  0.36f, 2,  0.00f},                     // 翘着一头，朝左上
		{2.35f, 5.55f, 0.020f, {0.520f, 0.062f, 0.310f}, -0.15f,  0.10f,  0.10f, 3, -0.25f},
		{5.35f, 6.55f, 0.060f, {0.480f, 0.060f, 0.280f},  0.85f,  0.06f, -0.30f, 2,  0.00f},
		{3.75f, 7.20f, 0.000f, {0.560f, 0.064f, 0.330f}, -0.50f, -0.04f,  0.05f, 3,  0.35f},
		{1.65f, 8.30f, 0.070f, {0.430f, 0.058f, 0.260f},  0.30f,  0.12f, -0.34f, 2,  0.00f},
		{4.85f, 8.75f, 0.015f, {0.500f, 0.062f, 0.290f}, -0.10f,  0.08f, -0.12f, 3,  0.00f}};
	for (int i = 0; i < 9; i++) q.push_back({V(F[i].x, (i ? FLAT : set_on(F[i].x, F[i].z)) - 0.050f + F[i].up, F[i].z), F[i].half, F[i].yaw, F[i].pitch, F[i].roll, 2701 + i, 0.55f, F[i].broken, 0, 0.88f + 0.14f * rnd1(i, 2620), 0.010f, 0, 0.010f, F[i].split});
	// 坎底下垮下来的毛石
	for (int i = 0; i < 13; i++) { const float x = 1.15f + 5.4f * rnd1(i, 2621), z = 2.35f + 1.0f * rnd1(i, 2622) + 0.12f * std::fabs(x - 3.9f), r = 0.060f + 0.095f * std::pow(rnd1(i, 2623), 1.6f); drop_stone(q, x, z, V(r * 1.35f, r * 0.80f, r), 6.28f * rnd1(i, 2624), 0.4f * (rnd1(i, 2625) - 0.5f), 0.5f * (rnd1(i, 2626) - 0.5f), 2720 + i, 0.34f, 0.75f + 0.25f * rnd1(i, 2627), 1.0f, 2, 0.012f); }
	drop_stone(q, 6.55f, 5.65f, V(0.30f, 0.19f, 0.23f), 0.6f, 0.10f, 0.12f, 2741, 0.45f, 0.9f, 1.0f, 3, 0.02f); drop_stone(q, 0.95f, 5.1f, V(0.23f, 0.15f, 0.18f), -0.4f, 0.08f, -0.14f, 2742, 0.42f, 0.85f, 1.0f, 3, 0.018f);
	for (int i = 0; i < 40; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 2650), z = 1.80f + 8.0f * rnd1(i, 2651); if (inside(x, z) < 0.80f && rnd1(i, 2660) < 0.6f) continue;
		const float r = 0.030f + 0.075f * std::pow(rnd1(i, 2652), 2.2f); drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 2653)), r * (0.55f + 0.3f * rnd1(i, 2654)), r), 6.28f * rnd1(i, 2655), 0.4f * (rnd1(i, 2656) - 0.5f), 0.4f * (rnd1(i, 2657) - 0.5f), 2750 + i, 0.25f + 0.25f * rnd1(i, 2658), 0.65f + 0.3f * rnd1(i, 2659), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 9)
#include "verge_skin.hpp"

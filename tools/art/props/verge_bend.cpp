// 路前头的地，第十五件：小河拐了个大弯。水从右后头过来，朝路这边一顶，拐回去往左前头走；弯外头那道坎让水掏空了，草皮探出来一尺，掉下去几坨，泡在水里；弯里头一层一层淤着石子。
// 谁做的：水，年年往路这边啃。从前有人怕它啃到路根上，抛了几块大石头挡着，有两块已经让它绕到背后去了。
// 影子：画面底下弯弯的一道亮，像一把弓；弓背那边一条黑的矮坎，弓弦里头一片灰的石子滩。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 113;
#define VERGE_TOP -0.24f
#include "verge.hpp"
static const trail R = {{8.60f, 0, 5.30f}, {7.70f, 0, 4.45f}, {6.75f, 0, 3.70f}, {5.55f, 0, 3.15f}, {4.25f, 0, 3.10f}, {3.10f, 0, 3.65f}, {2.45f, 0, 4.75f}, {2.55f, 0, 6.05f}, {2.95f, 0, 7.35f}, {2.70f, 0, 8.80f}, {2.05f, 0, 10.80f}};
static inline float level(float s) { return -0.800f - 0.0058f * s; }                       // 水面顺着走慢慢低下去
struct flow { float t, s, w, side; };                                                      // side：弯外头是正的（挨着路那边），离当中几倍河宽
static flow flow_at(float x, float z) {
	float s; const float a = R.at(x, z, &s) + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 11601) + 0.045f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 11602);
	const float w = 0.50f + 0.16f * bell(s - 5.6f, 2.0f) + 0.10f * gn(V(s * 0.8f, a > 0 ? 0.5f : 3.5f, 0.5f), 11603) + 0.10f * step01(8.6f, 10.6f, s);
	return {std::fabs(a) / w, s, w, -a / w};                                               // 负的那边是路那边，翻过来：正的 = 弯外头
}
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 11608), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 11608);
	const float n = gn(V(u * 1.15f, 0.5f, v * 1.00f), 11609) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 11618) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 11619);
	return step01(0.02f, 0.22f, n) * (0.50f + 0.9f * sat(n));
}
static inline float inside(const flow& q) { return step01(-0.90f, -1.30f, q.side) * step01(0.8f, 1.8f, q.s) * step01(12.6f, 11.2f, q.s); }          // 弯里头那片滩
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const flow q = flow_at(x, z); const float L = level(q.s), a = q.side * q.w;
	y += far * (0.034f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 11604) + 0.016f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 11605)) + far * 0.105f * tufts(x, z) * step01(1.15f, 1.6f, q.t) * (1.0f - inside(q));
	// 弯外头：沿子上一溜草皮厚，高出来一点；坎不是一刀切的，先塌下来一溜蹲在半当腰，再往上才是草皮沿子。一刀切的话，一口一口啃的豁子顺着坎拉下来，像淌蜡
	const float outer = q.side > 0 ? a - q.w - 0.13f * gn(V(q.s * 1.2f, 0.5f, 0.5f), 11606) * step01(0.8f, 1.6f, q.s) : 9.0f;
	const float low_ = outer + 0.075f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 11615) + 0.030f * facets(V(x, 0.5f, z), 0.12f, 11607), high_ = outer + 0.120f * gn(V(x * 1.5f, 3.5f, z * 1.5f), 11616) + 0.040f * facets(V(x, 0.5f, z), 0.23f, 11617);
	y += far * (0.050f * bell(outer - 0.40f, 0.18f) + 0.040f * facets(V(x, 0.5f, z), 0.22f, 11614) * bell(outer - 0.30f, 0.24f));
	// 弯里头：石子滩一层一层，慢慢斜进水里；三四道滩沿
	const float in = q.side < 0 ? -a - q.w : 9.0f; if (in < 5.0f) { const float bar = L + 0.010f + 0.040f * std::pow(std::fmax(in, 0.0f), 0.85f) + 0.005f * std::sin(in * 7.5f + 1.4f * gn(V(q.s * 0.7f, 0.5f, 0.5f), 11610)) * step01(0.1f, 0.4f, in) + 0.006f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 11611); y = mix(y, bar, inside(q) * step01(4.2f, 2.8f, in)); }
	// 河床：贴着弯外头最深
	const float bed = L - 0.050f - 0.075f * step01(-0.6f, 0.7f, q.side) + 0.022f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 11612);
	if (q.side > 0) y = mix(bed, y, 0.40f * step01(-0.10f, 0.08f, low_) + 0.60f * step01(0.12f, 0.40f, high_)) + (0.034f * facets(V(x, 0.5f, z), 0.17f, 11612) + 0.024f * gn(V(x * 4.0f, 0.5f, z * 4.0f), 11619)) * bell(outer - 0.14f, 0.13f);
	else y = mix(bed, y, step01(-0.10f, 0.30f, in));
	// 右前头那片高地，长着草；左后角挨着路矮一点
	y += 0.130f * bell(std::hypot((x - 6.70f) / 1.35f, (z - 9.55f) / 0.80f) + 0.22f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 11613), 0.85f);
	y += 0.080f * bell(std::hypot((x - 0.85f) / 0.95f, (z - 6.60f) / 1.50f) + 0.22f * gn(V(x * 1.2f, 4.5f, z * 1.2f), 11613), 0.80f);
	return y;
}
static float WATER(float x, float z) { const flow q = flow_at(x, z); return q.t < 1.35f && z > 1.6f ? level(q.s) : -9.0f; }
static const float STONE_LIT = 0.80f;
static float BRIGHT(float x, float z) { const flow q = flow_at(x, z); return std::fmax(step01(1.16f, 0.98f, q.t), 0.30f * inside(q) * step01(2.6f, 1.5f, -q.side)); }
static float SPARED(float x, float z) { const flow q = flow_at(x, z); return mix(0.6f, 0.2f, tufts(x, z)) * step01(1.0f, 1.3f, q.t) * (1.0f - 0.9f * inside(q)) * (q.side > 0 ? mix(0.05f, 1.0f, step01(0.25f, 0.55f, (q.side - 1.0f) * q.w)) : 1.0f); }          // 坎边上雨少冲，冲多了一道道竖沟像淌蜡
static mixes TILT(float x, float z) {
	const flow q = flow_at(x, z); const float in = inside(q); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.36f * step01(1.1f, 1.4f, q.t) - 1.1f * in - 0.9f * step01(1.05f, 0.9f, q.t) - 0.20f * step01(2.0f, 1.5f, z); m.grit = 0.85f * in + 0.30f * step01(1.0f, 0.8f, q.t) - 0.14f; m.litter = 0.20f * in * bell(-q.side * q.w - q.w - 0.95f, 0.10f) - 0.02f;
	return m;
}
// 弯外头掉下来的草皮坨子：哪儿掉的，泡在哪儿
struct lump { float s, off, r; int seed; };
static const lump LUMP[] = {{3.25f, 0.62f, 0.27f, 11620}, {3.75f, 0.78f, 0.20f, 11621}, {5.05f, 0.70f, 0.30f, 11622}, {5.60f, 0.52f, 0.17f, 11623}, {6.35f, 0.74f, 0.24f, 11624}};
static v3 on_flow(float s, float side) { const v3 c = R.pos(s); const float w = R.yaw(s); return V(c.x - side * std::sin(w), 0, c.z + side * std::cos(w)); }          // side 正的 = 弯外头，路那边
static float extra(v3 p, int* k) {
	*k = 2; float d = 9.0f; if (p.y > -0.62f || p.y < -1.15f) return d;
	for (const lump& m : LUMP) {
		static v3 at[5]; static const bool set = ([] { for (int i = 0; i < 5; i++) at[i] = on_flow(LUMP[i].s, LUMP[i].off); return true; })(); (void)set;
		const int i = (int)(&m - LUMP); const v3 e = p - V(at[i].x, level(m.s) + 0.010f, at[i].z); if (std::fabs(e.x) > 0.5f || std::fabs(e.z) > 0.5f) continue;
		const v3 r = into(e, rnd1(i, 11630) * 6.28f, 0.34f * (rnd1(i, 11631) - 0.2f), 0.40f * (rnd1(i, 11632) - 0.5f)); const float n = 0.16f * gn(V(r.x * 4.5f, 0.5f, r.z * 4.5f), m.seed);
		const float flat = std::hypot(r.x / 1.15f, r.z / 0.85f) - m.r * (1.0f + n) - 0.02f * facets(p, 0.07f, 11633); d = std::fmin(d, smax(flat, std::fabs(r.y - 0.02f) - 0.075f - 0.016f * gn(p * 9.0f, 11634), 0.030f));
	}
	return d;
}
static void STONES(std::vector<block>& q) {
	// 抛下去挡水的大石头：两块还贴着坎脚，两块让水绕到背后去了，还有一块滚到了滩上
	auto put = [&](float s, float side, v3 half, float yaw, float pitch, float roll, int seed, float up, float tone) { const v3 c = on_flow(s, side); q.push_back({V(c.x, level(s) + up, c.z), half, yaw, pitch, roll, seed, 0.80f, 3, 0, tone, 0, 0, 0.018f, 0}); };
	put(4.25f, 0.62f, V(0.340f, 0.190f, 0.240f), 0.30f, 0.12f, -0.16f, 11641, 0.055f, 0.86f); put(4.62f, 0.30f, V(0.250f, 0.150f, 0.200f), -0.50f, 0.05f, 0.20f, 11642, 0.030f, 0.92f); put(5.32f, -0.10f, V(0.215f, 0.120f, 0.160f), 0.80f, 0.10f, 0.12f, 11643, 0.020f, 0.90f);
	put(3.45f, -0.30f, V(0.170f, 0.100f, 0.130f), 1.40f, -0.08f, -0.10f, 11644, 0.015f, 0.88f); put(6.90f, -0.95f, V(0.200f, 0.115f, 0.150f), 0.20f, 0.10f, 0.10f, 11645, 0.060f, 0.86f);
	for (int i = 0; i < 46; i++) {                                                        // 弯外头坎脚上让水淘出来的石头：大的小的挤成一溜，有一段没一段
		const float s = 1.9f + 7.4f * (i + 0.8f * rnd1(i, 11680)) / 46.0f, some = gn(V(s * 1.1f, 0.5f, 0.5f), 11681); if (some < -0.16f) continue; const v3 c0 = on_flow(s, 0); const float w = flow_at(c0.x, c0.z).w; const v3 c = on_flow(s, w + 0.10f * (rnd1(i, 11682) - 0.35f)); if (c.x < 0.4f || c.x > 7.6f || c.z < 2.0f) continue;
		const float r = 0.045f + 0.105f * std::pow(rnd1(i, 11683), 1.7f); q.push_back({V(c.x, level(s) + 0.012f + 0.10f * r, c.z), V(r * (1.05f + 0.5f * rnd1(i, 11684)), r * (0.55f + 0.3f * rnd1(i, 11685)), r), 6.28f * rnd1(i, 11686), 0.4f * (rnd1(i, 11687) - 0.5f), 0.4f * (rnd1(i, 11688) - 0.5f), 11690 + i, 0.85f, 3, 0, 0.72f + 0.24f * rnd1(i, 11689), 0, 0, 0.008f, 0});
	}
	for (int i = 0; i < 90; i++) {                                                        // 滩上的石子：越靠水越细
		const float s = 2.4f + 7.6f * rnd1(i, 11650), o = 0.62f + 1.9f * std::pow(rnd1(i, 11651), 0.9f); const v3 c = on_flow(s, -o); if (c.x < 0.4f || c.x > 7.6f || c.z < 2.0f || c.z > 10.1f || flow_at(c.x, c.z).t < 1.02f) continue;
		const float r = (0.026f + 0.075f * std::pow(rnd1(i, 11652), 2.2f)) * (0.75f + 0.25f * o); drop_stone(q, c.x, c.z, V(r * (1.05f + 0.5f * rnd1(i, 11653)), r * (0.58f + 0.3f * rnd1(i, 11654)), r), 6.28f * rnd1(i, 11655), 0.3f * (rnd1(i, 11656) - 0.5f), 0.3f * (rnd1(i, 11657) - 0.5f), 11660 + i, 0.30f, 0.62f + 0.3f * rnd1(i, 11658), 1.0f, 4, 0.0f);
	}
	for (int i = 0; i < 22; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 11760), z = 1.75f + 8.1f * rnd1(i, 11761); if (flow_at(x, z).t < 1.35f) continue; const float r = 0.026f + 0.070f * std::pow(rnd1(i, 11762), 2.4f);
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 11763)), r * (0.55f + 0.3f * rnd1(i, 11764)), r), 6.28f * rnd1(i, 11765), 0.4f * (rnd1(i, 11766) - 0.5f), 0.4f * (rnd1(i, 11767) - 0.5f), 11770 + i, 0.30f + 0.25f * rnd1(i, 11768), 0.65f + 0.3f * rnd1(i, 11769), 1.0f, 1, 0.0f);
	}
}
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"

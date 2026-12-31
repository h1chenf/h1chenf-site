// 路前头的地，第十四件：荒了的梯田。绕着右后头那个山嘴一层一层低下去，四道坎，弯弯的，从左后头绕到右前头；当中那一层还存着水，窄窄一牙，是这一片里唯一亮的。
// 谁做的：种地的人，一锄头一锄头顺着山势修的平；最吃劲的那道坎拿石头垒过。
// 怎么坏的：没人补埂了。垒石头的那道豁了一口，水从口子里漏到下一层，冲出一条细沟；上头一道土坎塌下来一坨，堵在水边上。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 112;
#define VERGE_TOP -0.28f
#include "verge.hpp"
static const float CX = 8.70f, CZ = -1.30f, AX = 1.40f, AZ = 1.22f;                      // 山嘴在哪儿，左右、前后各拉多长
static const float E[] = {2.85f, 4.50f, 6.20f, 8.00f, 99.0f}, L[] = {-0.470f, -0.585f, -0.705f, -0.820f, -0.920f};          // 一道一道坎在哪儿，一层一层田多高
static inline float ring(float x, float z) { return std::hypot((CX - x) / AX, (z - CZ) / AZ) + 0.24f * gn(V(x * 0.42f, 0.5f, z * 0.36f), 11401) + 0.060f * gn(V(x * 1.5f, 0.5f, z * 1.3f), 11402) + 0.020f * gn(V(x * 5.0f, 0.5f, z * 4.2f), 11403); }
static inline int layer(float r) { int i = 0; while (i < 4 && r > E[i]) i++; return i; }
static v3 on_ring(float e, float deg) {                                                   // 哪道坎、朝哪个方向（度，0 往左，90 往镜头）：地上的那个点
	const float a = deg * 0.0174533f; float lo = e - 0.7f, hi = e + 0.7f; v3 p = V(0, 0, 0);
	for (int i = 0; i < 24; i++) { const float m = 0.5f * (lo + hi); p = V(CX - AX * m * std::cos(a), 0, CZ + AZ * m * std::sin(a)); (ring(p.x, p.z) < e ? lo : hi) = m; }
	return p;
}
static inline float ring_yaw(float e, float deg) { const v3 a = on_ring(e, deg - 1.0f), b = on_ring(e, deg + 1.0f); return std::atan2(b.z - a.z, b.x - a.x); }
static const v3 GAP = on_ring(E[2], 48.0f), SLUMP = on_ring(E[1], 60.0f);                 // 豁口、塌下来的那一坨
static const trail LEAK = {{GAP.x - 0.15f, 0, GAP.z - 0.30f}, {GAP.x + 0.05f, 0, GAP.z + 0.10f}, {GAP.x + 0.02f, 0, GAP.z + 0.70f}, {GAP.x - 0.45f, 0, GAP.z + 1.35f}, {GAP.x - 0.60f, 0, GAP.z + 2.00f}, {GAP.x - 0.35f, 0, GAP.z + 2.90f}, {GAP.x - 0.75f, 0, GAP.z + 4.10f}, {GAP.x - 0.70f, 0, GAP.z + 5.60f}};
static inline float tufts(float x, float z) {
	const float u = x + 0.22f * gn(V(x * 1.5f, 3.5f, z * 1.5f), 11408), v = z + 0.22f * gn(V(x * 1.5f, 6.5f, z * 1.5f), 11408);
	const float n = gn(V(u * 1.25f, 0.5f, v * 1.05f), 11409) + 0.45f * gn(V(u * 3.1f, 0.5f, v * 2.7f), 11418) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 11419);
	return step01(0.04f, 0.24f, n) * (0.45f + 0.9f * sat(n));
}
static inline float shoal(float x, float z) { return 0.050f * step01(0.02f, 0.42f, gn(V(x * 0.95f, 0.5f, z * 0.80f), 11407) + 0.35f * gn(V(x * 3.0f, 0.5f, z * 2.6f), 11410)); }          // 田里淤起来的泥
// 存水那层靠右头收住的一道横埂：水到它跟前为止。没有这道埂，水面会在两件接头的地方一刀切断，像搁着一块玻璃板
static inline float cross_(float x, float z) { return x - 6.62f - 0.14f * (z - 5.2f) - 0.13f * gn(V(0.5f, 2.5f, z * 0.85f), 11424) - 0.045f * gn(V(x * 2.0f, 2.5f, z * 2.6f), 11425); }          // 大于 0 是埂的右边
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.55f, z), r = ring(x, z); const int i = layer(r); const float in = i ? r - E[i - 1] : 9.0f, out = E[i] - r;
	const float flat = i == 2 ? 0.35f : 1.0f;
	float g = L[i] + flat * (0.007f * gn(V(x * 1.1f, 0.5f, z * 0.9f), 11404) + 0.003f * gn(V(x * 3.6f, 0.5f, z * 3.0f), 11405)) + (i == 2 ? shoal(x, z) : i == 4 ? -0.030f * in : -0.036f * in);          // 没水的几层往外斜一点，存不住水
	if (i == 2) { const float c = cross_(x, z), k = 0.090f * (0.86f + 0.7f * gn(V(z * 1.3f, 4.5f, 0.5f), 11426)); g += k * bell(c, 0.105f) + 0.018f * bell(c + 0.26f, 0.16f); g -= 0.085f * step01(0.08f, 0.62f, c); }          // 横埂：右边那块早干了，低一拃
	g += 0.034f * step01(0.42f, 0.10f, in);                                              // 坎脚下掉的土
	g += (i == 2 ? 0.080f : i == 1 ? 0.055f : 0.022f) * (0.80f + 0.8f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 11406)) * bell(out - 0.125f, 0.080f) * step01(0.0f, 0.03f, out);          // 田埂：存水的那层还高，别的都踏平了
	if (i) { const float lip = L[i - 1] + (i == 3 ? 0.040f : i == 2 ? 0.010f : -0.020f) + 0.022f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 11411); g = mix(g, lip, step01(0.135f, 0.010f, in)); }
	// 豁口：埂没了，底下冲出一条细沟
	float s; const float k = LEAK.at(x, z, &s), cut_ = bell(k, 0.10f + 0.03f * gn(V(s * 2.0f, 0.5f, 0.5f), 11412)) * step01(0.0f, 0.2f, s);
	g -= cut_ * mix(0.090f, 0.030f, step01(0.55f, 1.10f, s));
	g += 0.010f * bell(std::fabs(k) - 0.24f, 0.09f) * step01(0.9f, 1.4f, s);
	// 塌下来的那一坨
	const float m = std::hypot((x - SLUMP.x + 0.10f) / 0.78f, (z - SLUMP.z - 0.42f) / 0.52f) + 0.26f * gn(V(x * 2.0f, 0.5f, z * 2.0f), 11413); g += 0.110f * step01(1.0f, 0.45f, m) * (0.75f + 0.5f * facets(V(x, 0.5f, z), 0.16f, 11414));
	g -= 0.060f * step01(0.85f, 0.35f, std::hypot((x - SLUMP.x) / 0.62f, (z - SLUMP.z + 0.06f) / 0.26f));
	// 前头左边起一个长草的土包，右边低
	g += 0.110f * bell(std::hypot((x - 1.45f) / 1.45f, (z - 9.35f) / 0.90f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 11415), 0.80f);
	g += tufts(x, z) * (0.030f * (i == 2 ? step01(-0.12f, 0.0f, cross_(x, z)) : 1.0f) + 0.075f * bell(out - 0.06f, 0.10f));          // 草都长在坎沿上
	return mix(y, g, far);
}
static float WATER(float x, float z) { const float r = ring(x, z); return layer(r) == 2 && r - E[1] > 0.10f && E[2] - r > 0.04f && z > 1.9f && cross_(x, z) < 0.0f ? L[2] + 0.022f : -9.0f; }
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) {
	const float r = ring(x, z) + 0.03f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 11430); float s; const float k = LEAK.at(x, z, &s);
	return std::fmax(step01(E[1] + 0.06f, E[1] + 0.20f, r) * step01(E[2] - 0.02f, E[2] - 0.12f, r) * step01(2.0f, 2.8f, z) * step01(0.0f, -0.14f, cross_(x, z)), 0.7f * step01(0.17f, 0.08f, std::fabs(k)) * step01(3.4f, 2.4f, s));
}
static float SPARED(float x, float z) { const float r = ring(x, z); return 0.45f * mix(1.0f, 0.3f, tufts(x, z)) * (layer(r) == 2 ? 0.3f : 1.0f); }
static mixes TILT(float x, float z) {
	const float r = ring(x, z); const int i = layer(r); const float out = E[i] - r, in = i ? r - E[i - 1] : 9.0f; mixes m{0.0f, 0.0f, 0.0f};
	m.sod = i == 2 ? -0.7f + 0.9f * std::fmax(step01(0.26f, 0.14f, out), step01(-0.16f, -0.04f, cross_(x, z))) : 0.20f + 0.18f * step01(0.30f, 0.10f, out); m.sod += 0.10f * step01(0.16f, 0.05f, in);
	m.grit = -0.18f; m.litter = i == 2 ? 0.16f * bell(in - 0.18f, 0.08f) : 0.02f;
	return m;
}
static void STONES(std::vector<block>& q) {
	// 垒过石头的那道坎：两层，大的在底下；豁口跟前没了几块
	int id = 0;
	for (int c = 0; c < 2; c++) for (float a = 27.0f + 0.7f * c; a < 76.0f; id++) {
		const float w = (c ? 0.105f : 0.145f) * (0.75f + 0.65f * rnd1(id, 11440)), h = (c ? 0.050f : 0.066f) * (0.85f + 0.4f * rnd1(id, 11441)); const float step = 57.3f * w / (E[2] * 1.31f); a += step;
		const v3 p = on_ring(E[2] + (c ? 0.035f : 0.085f) + 0.02f * (rnd1(id, 11442) - 0.5f), a); const bool lost = std::hypot(p.x - GAP.x, p.z - GAP.z) < 0.34f || rnd1(id, 11443) < (c ? 0.34f : 0.12f);
		if (!lost) q.push_back({V(p.x, (c ? L[2] - 0.010f : L[3] + 0.050f) + 0.012f * (rnd1(id, 11444) - 0.5f), p.z), V(w * 0.98f, h, 0.095f + 0.04f * rnd1(id, 11445)), ring_yaw(E[2], a) + 0.16f * (rnd1(id, 11446) - 0.5f), 0.10f * (rnd1(id, 11447) - 0.5f), 0.12f * (rnd1(id, 11448) - 0.5f), 11450 + id, 0.80f, 2, 0, 0.74f + 0.2f * rnd1(id, 11449), 0, 0, 0.012f, 0});
		a += step + 0.05f;
	}
	// 从豁口滚下去的
	drop_stone(q, GAP.x + 0.42f, GAP.z + 0.62f, V(0.165f, 0.080f, 0.110f), 0.6f, 0.20f, 0.30f, 11520, 0.30f, 0.86f, 0.9f, 2, 0.014f); drop_stone(q, GAP.x - 0.10f, GAP.z + 1.00f, V(0.120f, 0.062f, 0.090f), -0.5f, 0.10f, -0.20f, 11521, 0.34f, 0.82f, 0.9f, 2, 0.0f);
	drop_stone(q, GAP.x - 0.78f, GAP.z + 1.75f, V(0.090f, 0.055f, 0.070f), 1.2f, 0.10f, 0.10f, 11522, 0.34f, 0.80f, 1.0f, 2, 0.0f); drop_stone(q, GAP.x + 0.10f, GAP.z + 0.08f, V(0.120f, 0.048f, 0.080f), 0.2f, 0.16f, 0.12f, 11523, 0.30f, 0.90f, 0.9f, 2, 0.0f);
	for (int i = 0; i < 34; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 11530), z = 1.75f + 8.1f * rnd1(i, 11531), r = 0.024f + 0.070f * std::pow(rnd1(i, 11532), 2.6f); if (layer(ring(x, z)) == 2) continue;
		drop_stone(q, x, z, V(r * (1.0f + 0.5f * rnd1(i, 11533)), r * (0.55f + 0.3f * rnd1(i, 11534)), r), 6.28f * rnd1(i, 11535), 0.4f * (rnd1(i, 11536) - 0.5f), 0.4f * (rnd1(i, 11537) - 0.5f), 11540 + i, 0.30f + 0.25f * rnd1(i, 11538), 0.65f + 0.3f * rnd1(i, 11539), 1.0f, 1, 0.0f);
	}
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"

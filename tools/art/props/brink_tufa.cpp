// 路沿底下水边上，贰拾伍：石头缝里渗出来的硬水，流到哪儿就在哪儿长石头，一年一张纸厚。长成七八个浅池子，一个比一个低，边沿都平平的跟水面一样高，水从这个的边上漫进那个，最后漫进大水里。
// 谁做的：水自己。怎么坏的：右边头一个大的边沿让人踩塌了一口，水全从那儿走，底下那两个干了一半，池底裂开、长了毛。
// 影子：贴着水面几道细细的弯边，大大小小不成排；一汪一汪水比外头的水高出一点，亮得早。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 5.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.75f}}
#define OWN_WATER
static const int VAR = 145;
#include "core.hpp"
#include "block.hpp"
static float WATER(float x, float z);
#include "brink.hpp"
#include "brink_bits.hpp"
// 池子：正中、多大（数大的往外鼓得多）、水面多高、干没干。挨着的两个共用一道边，边是高的那个长出来的；最外头一圈全在大水底下，只为了把边兜住
struct basin { float x, z, w, top, dry; };
static std::vector<basin> PAN;
static bool lay_pans() {
	static const basin P[] = {
		{0.820f, 1.210f, 0.86f, -0.142f, 0}, {1.800f, 1.230f, 1.30f, -0.086f, 0}, {2.900f, 1.200f, 0.92f, -0.118f, 0}, {3.660f, 1.260f, 0.74f, -0.170f, 1},
		{0.420f, 1.740f, 0.80f, -0.210f, 0}, {1.120f, 1.800f, 0.84f, -0.176f, 0}, {2.240f, 1.790f, 1.16f, -0.146f, 0}, {3.160f, 1.720f, 0.80f, -0.186f, 1}, {4.060f, 1.760f, 0.86f, -0.232f, 0},
		{0.900f, 2.260f, 0.74f, -0.246f, 0}, {1.620f, 2.270f, 0.90f, -0.216f, 0}, {2.760f, 2.300f, 1.20f, -0.204f, 0}, {3.660f, 2.280f, 0.80f, -0.252f, 0}, {2.020f, 2.740f, 0.92f, -0.266f, 0}, {3.180f, 2.800f, 0.78f, -0.276f, 0}, {4.480f, 2.300f, 0.56f, -0.284f, 0},
	};
	for (const basin& b : P) PAN.push_back(b);
	for (int k = 0; k < 15; k++) { const float u = sat((k + 0.9f * (rnd1(k, 14516) - 0.5f)) / 14.0f), a = 3.1416f * u, r = 0.34f * (rnd1(k, 14515) - 0.5f); PAN.push_back({2.40f - (2.66f + r) * std::cos(a), 0.98f + (2.38f + r) * std::pow(std::fmax(std::sin(a), 0.0f), 0.80f), 0.70f + 0.45f * rnd1(k, 14517), -0.70f, 0}); }
	return true;
}
static float bitten(float x, float z) { return step01(0.22f, 0.07f, std::hypot(x - 2.560f, (z - 1.500f) / 0.8f)); }          // 踩塌的那一口
struct stood { float land, water; };
static stood pans(float x, float z) {
	static const bool LAID = lay_pans(); (void)LAID; const int n = (int)PAN.size();
	const float u = x + 0.105f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 14512) + 0.042f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 14513), v = z + 0.090f * gn(V(x * 1.7f, 4.5f, z * 1.7f), 14512) + 0.036f * gn(V(x * 5.0f, 4.5f, z * 5.0f), 14513);
	float D[64]; int me = 0; for (int k = 0; k < n; k++) { D[k] = std::hypot(u - PAN[k].x, v - PAN[k].z) / PAN[k].w; if (D[k] < D[me]) me = k; }
	const basin& a = PAN[me]; if (a.top < -0.5f && D[me] > 9.0f) return {-9, -9};
	const float full = a.dry > 0.5f ? a.top - 0.050f : a.top - 0.002f; float h = a.top < -0.5f ? -9.0f : full - 0.022f - 0.050f * step01(0.0f, 0.22f, 0.30f - D[me]) + 0.012f * gn(V(x * 5.0f, me * 2.3f, z * 5.0f), 14506);
	for (int k = 0; k < n; k++) {
		if (k == me) continue; const basin& b = PAN[k]; const float e = (D[k] - D[me]) * 0.5f * (a.w + b.w) * 0.5f + 0.016f * gn(V(x * 5.5f, 0.5f, z * 5.5f), 14503) + 0.003f * gn(V(x * 17.0f, 0.5f, z * 17.0f), 14504); if (e > (a.top < -0.5f ? 0.85f : 0.40f)) continue;          // 离这道边多远
		if (b.top < a.top) h = std::fmax(h, a.top + 0.010f - 0.05f * sqr(std::fmax(e - 0.010f, 0.0f) / 0.05f) + 0.004f * gn(V(x * 21.0f, me * 1.7f, z * 21.0f), 14505));          // 自己长出来的边：顶上圆圆的，里头慢慢下去
		else { float drop = b.top + 0.006f - 0.55f * e - 0.9f * std::fmax(e - 0.020f, 0.0f) - 0.020f * step01(0.030f, 0.060f, e + 0.02f * gn(V(x * 6.0f, k * 2.9f, z * 6.0f), 14514)) + 0.014f * gn(V(x * 5.0f, k * 1.3f, z * 5.0f), 14507) * step01(0.0f, 0.05f, e); 
			if (a.top < -0.5f && drop < -0.300f) { const float s = (-0.300f - drop) / 1.45f, m = step01(0.0f, 0.07f, s); drop = -0.300f - 0.62f * s + (0.034f * gn(V(x * 3.6f, 0.5f, z * 3.6f), 14518) + 0.014f * gn(V(x * 10.0f, 0.5f, z * 10.0f), 14519)) * m; }          // 最外头那道边：水再低一拃，底下露出来的是掉下去的碎壳堆成的坡，不是一堵直墙
			h = std::fmax(h, drop); }          // 上头那个池子的外墙：往外坐着，不是直的
	}
	if (a.top > -0.5f) h -= 0.040f * bitten(x, z) * step01(-0.20f, -0.14f, h);
	return {h, a.top > -0.5f ? full : -9.0f};
}
static float LAND(float x, float z, float y) {
	const float bed = mix(-0.360f, -0.64f, step01(0.30f, 1.10f, std::hypot((x - 2.30f) / 2.50f, (z - 0.92f) / 2.05f) + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 14508)));
	return std::fmax(std::fmax(y, bed + 0.020f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 14509)), pans(x, z).land) + 0.0030f * gn(V(x * 30.0f, 0.5f, z * 30.0f), 14510);
}
static float WATER(float x, float z) { return pans(x, z).water; }          // 站在哪个池子里，水就到哪个的边
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.50f, 0.18f, std::fabs((z - 1.80f) - 0.30f * (x - 2.2f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const stood q = pans(x, z); const float rim = q.water > -5.0f ? step01(-0.012f, 0.004f, q.land - q.water) : 0.6f; m.sod = -0.5f + 0.35f * step01(0.35f, 0.65f, gn(V(x * 1.7f, 0.5f, z * 1.7f), 14511)); m.grit = -0.3f; m.bar = 0.75f * rim; m.litter = 0.05f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(2.700f, -0.150f, 1.620f), V(0.110f, 0.050f, 0.070f), 0.40f, 0.12f, 0.20f, 14520, 0.84f, 2, 0, 0.92f, 0, 0, 0.0f, 0.0f});          // 踩塌下来的两块边
	q.push_back({V(2.900f, -0.190f, 1.780f), V(0.080f, 0.040f, 0.060f), -0.70f, 0.10f, -0.14f, 14521, 0.84f, 2, 0, 0.90f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 26, 14530, 0.3f, 4.6f, 1.02f, 3.0f, 0.010f, 0.026f, [](float x, float z) { return set_on(x, z) > -0.36f ? 1.0f : 0.0f; });
}
#include "verge_skin.hpp"

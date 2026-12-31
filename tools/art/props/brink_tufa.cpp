// 路沿底下水边上，贰拾伍：石头缝里渗出来的硬水，流到哪儿就在哪儿长石头，一年一张纸厚。长成十来个浅池子，大的外沿上挂着小的，一个比一个低，每道边都朝外鼓，平平的跟水面一样高，水从这个的边上漫进那个，最后漫进大水里。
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
// 池子：一个池子一个圆，正中、多大、水面多高、干没干。两个叠着的地方归高的那个，所以每道边都朝外鼓，高的压着低的；大的挂着小的，一溜弯边，不是一格一格的蜂窝
struct basin { float x, z, w, top, dry; };
static const basin PAN[] = {
	// 三级：一级里头几个差不多高，挨着的只隔一道矮边；一级和一级差一拃不到，是一道鼓出来的墙。十几个各高各的，近看就是一池子王莲叶子
	{2.150f, 0.720f, 1.18f, -0.074f, 0}, {3.620f, 0.860f, 0.62f, -0.088f, 0}, {1.020f, 0.980f, 0.48f, -0.094f, 0},
	{0.620f, 1.280f, 0.56f, -0.170f, 0}, {1.620f, 1.860f, 0.62f, -0.178f, 0}, {2.640f, 1.840f, 0.52f, -0.166f, 0}, {3.440f, 1.500f, 0.58f, -0.174f, 1}, {4.240f, 1.120f, 0.46f, -0.184f, 0},
	{0.980f, 2.120f, 0.50f, -0.264f, 0}, {2.120f, 2.420f, 0.68f, -0.272f, 0}, {3.120f, 2.280f, 0.56f, -0.266f, 0}, {4.040f, 1.840f, 0.50f, -0.276f, 1}, {0.360f, 1.800f, 0.34f, -0.280f, 0},
};
static const int PANS = sizeof(PAN) / sizeof(PAN[0]);
static float bitten(float x, float z) { return step01(0.22f, 0.07f, std::hypot(x - 2.910f, (z - 1.630f) / 0.8f)); }          // 踩塌的那一口
struct stood { float land, water; };
static stood pans(float x, float z) {
	const float u = x + 0.105f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 14512) + 0.042f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 14513), v = z + 0.090f * gn(V(x * 1.7f, 4.5f, z * 1.7f), 14512) + 0.036f * gn(V(x * 5.0f, 4.5f, z * 5.0f), 14513);
	const float curl = 0.016f * gn(V(x * 5.5f, 0.5f, z * 5.5f), 14503) + 0.004f * gn(V(x * 17.0f, 0.5f, z * 17.0f), 14504);
	float S[PANS]; int me = -1; for (int k = 0; k < PANS; k++) { S[k] = PAN[k].w - std::hypot(u - PAN[k].x, v - PAN[k].z) + curl; if (S[k] > 0 && (me < 0 || PAN[k].top > PAN[me].top)) me = k; }          // S：离自己那道边多远，里头是正的
	float h = -9.0f, full = -9.0f;
	if (me >= 0) {
		const basin& a = PAN[me]; full = a.dry > 0.5f ? a.top - 0.050f : a.top - 0.002f;
		h = full - 0.022f - 0.050f * step01(0.05f, 0.26f, S[me]) + 0.012f * gn(V(x * 5.0f, me * 2.3f, z * 5.0f), 14506);
		h = std::fmax(h, a.top + 0.010f - 0.05f * sqr(std::fmax(S[me] - 0.020f, 0.0f) / 0.06f) + 0.022f * std::fmax(gn(V(x * 6.5f, me * 1.7f, z * 6.5f), 14505), 0.0f) + 0.006f * gn(V(x * 21.0f, me * 1.7f, z * 21.0f), 14521));          // 自己长出来的边：疙疙瘩瘩，里头慢慢下去
	}
	for (int k = 0; k < PANS; k++) {                                          // 比我高的那几个，外墙坐到我这儿来
		if (k == me || (me >= 0 && PAN[k].top <= PAN[me].top)) continue; const basin& b = PAN[k]; const float e = -S[k]; if (e < 0 || e > (me < 0 ? 0.85f : 0.40f)) continue;
		float drop = b.top + 0.006f - 0.42f * e - 1.15f * std::fmax(e - 0.030f, 0.0f) - 0.020f * step01(0.030f, 0.060f, e + 0.02f * gn(V(x * 6.0f, k * 2.9f, z * 6.0f), 14514)) + (0.024f * gn(V(x * 4.4f, k * 1.3f, z * 4.4f), 14507) + 0.016f * facets(V(x, k * 0.7f, z), 0.11f, 14522)) * step01(0.0f, 0.05f, e);
		if (me < 0 && drop < -0.300f) { const float s = (-0.300f - drop) / 1.57f, m = step01(0.0f, 0.07f, s); drop = -0.300f - 0.62f * s + (0.034f * gn(V(x * 3.6f, 0.5f, z * 3.6f), 14518) + 0.014f * gn(V(x * 10.0f, 0.5f, z * 10.0f), 14519)) * m; }          // 最外头那道边：水再低一拃，底下露出来的是掉下去的碎壳堆成的坡，不是一圈直上直下的墙
		h = std::fmax(h, drop);          // 上头那个池子的外墙：往外坐着，不是直的
	}
	if (me >= 0) h -= 0.040f * bitten(x, z) * step01(-0.20f, -0.14f, h);
	return {h, full};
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
	q.push_back({V(2.990f, -0.232f, 1.770f), V(0.130f, 0.055f, 0.080f), 0.40f, 0.12f, 0.20f, 14520, 0.84f, 2, 0, 0.92f, 0, 0, 0.0f, 0.0f});          // 踩塌下来的两块边
	q.push_back({V(3.250f, -0.246f, 1.860f), V(0.085f, 0.042f, 0.062f), -0.70f, 0.10f, -0.14f, 14521, 0.84f, 2, 0, 0.90f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 26, 14530, 0.3f, 4.6f, 1.02f, 3.0f, 0.010f, 0.026f, [](float x, float z) { return set_on(x, z) > -0.36f ? 1.0f : 0.0f; });
}
#include "verge_skin.hpp"

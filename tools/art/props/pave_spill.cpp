// 平路甲六：山上常年往下掉碎石头，路要天天清。清下来的谁也懒得往远处挑，全推到路沿外头，堆成一道斜坡，把路基埋了个严实；大的滚到坡脚，石板边上还搁着几块没推干净的。
// 谁做的：看路的人，一锹一锹推的。怎么坏的：没坏，就是越堆越高，早晚跟路一样平。
// 影子：路沿底下不是墙，是一坡大大小小带棱的碎石头，左边高、右边低，坡脚一溜大的。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#include "shard.hpp"
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0062f;
static const box BOX = {{-0.44f, -0.88f, -1.16f}, {4.04f, 0.17f, 2.04f}};
static const int VAR = 90;
static const slab S[] = {
	{0.02f, 0.62f, -0.11f, 0.99f, 0.150f,  0.003f, -0.006f,  0.005f,  0.00f,  0.04f},
	{0.67f, 1.45f, -0.11f, 0.99f, 0.136f, -0.006f, -0.010f,  0.009f,  0.04f, -0.03f},
	{1.50f, 2.61f, -0.13f, 0.97f, 0.135f, -0.005f,  0.010f,  0.004f, -0.03f,  0.00f},
	{2.66f, 3.32f, -0.11f, 0.95f, 0.144f, -0.002f,  0.012f, -0.005f,  0.00f, -0.01f},
	{3.37f, 3.99f, -0.14f, 1.00f, 0.150f,  0.002f, -0.001f,  0.004f, -0.01f,  0.00f},
	{0.36f, 1.53f, -1.01f, -0.16f, 0.142f,  0.002f, -0.007f,  0.002f,  0.00f,  0.00f},
	{1.58f, 2.46f, -0.99f, -0.20f, 0.145f, -0.003f, -0.013f,  0.002f,  0.00f, -0.02f},
	{2.51f, 3.49f, -1.03f, -0.18f, 0.149f, -0.009f,  0.003f, -0.004f, -0.02f,  0.01f},
	{3.54f, 4.32f, -1.01f, -0.18f, 0.122f, -0.006f,  0.004f,  0.004f,  0.01f,  0.00f},
};
static const int N = 9, FRONT = 5;
static const block BLOCK[] = {
	{V(3.560f, -0.300f, 0.830f), V(0.140f, 0.066f, 0.160f), -0.080f, 0.030f,  0.040f, 9601, 0.86f, 2, 0, 0.56f, 0, 0, 0.012f, 0},              // 右头没埋住的老路基
	{V(3.420f, -0.440f, 0.880f), V(0.160f, 0.066f, 0.160f),  0.100f, 0.050f, -0.040f, 9602, 0.86f, 1, 0, 0.54f, 0, 0, 0.012f, 0},
};
static const int NB = 2, PAVE = 0;
// 堆的那一坡：左头 0.8 起，到当中最高，快贴着石板底；往右慢慢矮下去，到 3.5 没了。坡面往镜头这头淌
static float heap(float x, float z) {
	const float w = 0.13f * gn(V(x * 1.4f, 0.5f, 0.5f), 9611), crest = mix(-0.74f, -0.115f, step01(0.42f, 1.10f, x + w)) - 0.40f * sqr(step01(1.50f, 3.65f, x + w)) - 0.30f * step01(3.20f, 3.75f, x);
	return crest - 0.60f * std::fmax(z - 0.90f, 0.0f) * (1.0f + 0.22f * gn(V(x * 1.1f, 2.5f, 0.5f), 9612)) + 0.030f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 9613);
}
static bool sow() {
	pile P(-0.10f, 4.10f, 0.40f, 2.02f, [](float x, float z) { return std::fmax(heap(x, z) - 0.050f, -0.80f); });
	const std::vector<float> bare = P.y;
	const auto lid = [](float x, float z) { return heap(x, z) + 0.26f; };
	const auto low = [](float x, float z) { return std::fmin(heap(x, z) + 0.10f, z < 1.02f ? -0.150f : 0.2f); };
	int s = 1;
	static const float B[][6] = {{1.02f, 1.66f, 0.205f, 0.7f, 0.18f, -0.25f}, {1.72f, 1.78f, 0.250f, -0.5f, -0.10f, 0.28f}, {2.44f, 1.68f, 0.165f, 1.9f, 0.22f, -0.20f}, {2.98f, 1.56f, 0.215f, 0.3f, 0.10f, 0.32f}, {0.70f, 1.42f, 0.130f, 2.4f, -0.15f, 0.20f}, {3.40f, 1.44f, 0.125f, -1.1f, 0.12f, -0.25f}, {1.36f, 1.30f, 0.155f, 1.3f, 0.30f, 0.10f}, {2.12f, 1.22f, 0.135f, -0.9f, -0.20f, -0.30f}};
	for (const auto& b : B) P.drop(b[0], b[1], b[2], s++, b[3], b[4], b[5], 1.0f, 0.45f, lid);
	for (int i = 0; i < 5200; i++) {
		const bool mid = i < 900; const float x = 0.55f + 3.10f * rnd1(i, 9621), z = 0.62f + 1.30f * std::pow(rnd1(i, 9622), 0.9f), out = step01(0.95f, 1.7f, z); if (heap(x, z) < -0.76f) continue;
		const float r = mid ? 0.060f + (0.045f + 0.075f * out) * std::pow(rnd1(i, 9623), 1.6f) : 0.026f + 0.036f * std::pow(rnd1(i, 9624), 1.7f);
		P.drop(x, z, r, s++, 6.28f * rnd1(i, 9625), 0.8f * (rnd1(i, 9626) - 0.5f) + 0.25f, 0.8f * (rnd1(i, 9627) - 0.5f), 1.0f, mid ? 0.36f : 0.24f, low);
	}
	for (int j = 0, i = 0; j < 30; j++) for (int c = 0; c < 70; c++, i++) {                                  // 还露着渣的地方，再撒一层小的
		const float x = 0.50f + 0.046f * (c + rnd1(i, 9631)), z = 0.60f + 0.046f * (j + rnd1(i, 9632)); if (heap(x, z) < -0.76f || x > 3.70f) continue;
		const int a = std::min((int)std::lround((x - P.x0) / P.h), P.nx - 1), b = std::min((int)std::lround((z - P.z0) / P.h), P.nz - 1); if (P.at(x, z) > bare[(size_t)b * P.nx + a] + 0.012f) continue;
		P.drop(x, z, 0.020f + 0.030f * std::pow(rnd1(i, 9633), 1.5f), s++, 6.28f * rnd1(i, 9634), 1.0f * (rnd1(i, 9635) - 0.5f) + 0.2f, 1.0f * (rnd1(i, 9636) - 0.5f), 1.0f, 0.22f, low);
	}
	// 石板边上没推干净的几块，都靠着外沿，不挡脚
	static const float T[][4] = {{1.02f, 0.80f, 0.062f, 0.4f}, {1.16f, 0.90f, 0.040f, 1.9f}, {1.90f, 0.86f, 0.072f, -0.7f}, {2.02f, 0.74f, 0.034f, 2.6f}, {2.34f, 0.90f, 0.046f, 0.9f}, {1.52f, 0.92f, 0.030f, 1.2f}, {2.90f, 0.86f, 0.036f, 2.2f}};
	for (int i = 0; i < 7; i++) { const auto& t = T[i]; SHARDS.push_back(shard_of(V(t[0], 0.36f * t[2], t[1]), t[2], 9720 + 3 * i, t[3], 0.06f, -0.05f, 0.80f)); }
	shard_sort(); std::fprintf(stderr, "    碎石 %d 块\n", (int)SHARDS.size()); return true;
}
static const bool SOWN = sow();
static float dig(v3 p) { return 0.14f * step01(0.46f, 0.74f, p.x) * step01(3.54f, 3.30f, p.x) * step01(-0.80f, -0.70f, p.y); }
static float cut(v3) { return 9.0f; }
static float fines(v3 p) { return std::fmax((p.y - heap(p.x, p.z) + 0.045f + 0.014f * gn(p * 7.0f, 9641)) * 0.80f, std::fmax(0.42f - p.z, p.y + 0.150f)); }          // 石头缝里的碎渣和泥
static float extra(v3 p, int* k) { int w; const float a = shards(p, &w), b = fines(p); *k = a < b ? 31 : 32; return std::fmin(a, b); }
#define BOTTOM(p) (-0.30f - 0.190f * ((p).z + 1.1f))
#define PLUG 0.05f
#define GULLY 0.2f
#define NICKS 40
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int k) { return k == 31 ? shard_skin(p, d) : d + 0.0045f * (step01(0.55f, 0.10f, worley(p * 74.0f, 9651).f1) + 0.8f * step01(0.55f, 0.10f, worley(p * 30.0f, 9652).f1)) - 0.004f; }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k == 31) { Paint c = shard_paint(p, n, flow, cave, edge); c.alb = c.alb * mix(0.80f, 0.62f, step01(-0.05f, -0.45f, p.y)); return c; }
	const float t = 0.070f * (1.0f + 0.4f * gn(p * 22.0f, 9653)) * mix(1.0f, 0.5f, cave); return {V(1.0f, 0.96f, 0.88f) * t, 0.92f, 0.45f};
}
static const inkline INK[] = {{1, 2.64f, 0.022f, 0.00f, -0.15f, 1}, {1, 1.47f, 0.022f, 0.00f, -0.15f, 2}};
#include "pave.hpp"

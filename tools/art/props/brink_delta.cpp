// 路沿底下水边上，贰拾柒：路上的沟水带着沙，从两块路基石当中淌出来，在水里堆成一小片浅滩。水自己在滩上冲出三四条弯沟，把滩分成一瓣一瓣；瓣头上平平的，一到边就陡下去。滩上搁着退水留下的一溜碎草棍。
// 谁做的：雨水和沙。怎么坏的：每下一场大雨改一回道，旧沟淤平了，新沟冲开。
// 影子：贴着水面几瓣矮矮的平滩，一瓣搭着一瓣，当中弯弯几道水；外头那道边忽进忽出。
#define NO_EXTRA
#define VERGE_TOP 0.05f
#define VERGE_LEN 6.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.85f}}
static const int VAR = 148;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
// 沟：从沙口往外散开的几条，越走越宽越浅；点是手摆的
static const float RUN[][5][2] = {
	{{2.55f, 0.95f}, {2.48f, 1.50f}, {2.80f, 2.05f}, {2.66f, 2.62f}, {3.05f, 3.35f}}, {{2.50f, 1.40f}, {2.05f, 1.78f}, {1.52f, 1.86f}, {1.02f, 2.22f}, {0.42f, 2.40f}}, {{2.70f, 1.86f}, {3.34f, 1.98f}, {3.72f, 2.34f}, {4.44f, 2.40f}, {5.20f, 2.86f}}, {{1.70f, 1.84f}, {1.72f, 2.26f}, {1.44f, 2.62f}, {1.56f, 3.05f}, {1.30f, 3.45f}},
};
static float gully(float x, float z, float* along) {          // 离最近那条沟的中线多远，沟有多宽在里头已经减掉了
	float d = 9.0f; *along = 0; const float u = x + 0.09f * gn(V(x * 1.9f, 0.5f, z * 1.9f), 14801) + 0.03f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 14802), v = z + 0.09f * gn(V(x * 1.9f, 4.5f, z * 1.9f), 14801);
	for (int k = 0; k < 4; k++) for (int i = 0; i < 4; i++) {
		const float ax = RUN[k][i][0], az = RUN[k][i][1], bx = RUN[k][i + 1][0] - ax, bz = RUN[k][i + 1][1] - az, t = sat(((u - ax) * bx + (v - az) * bz) / (bx * bx + bz * bz)), s = (i + t) / 4.0f, w = mix(k ? 0.050f : 0.085f, k ? 0.120f : 0.170f, s), e = std::hypot(u - ax - bx * t, v - az - bz * t) - w; if (e < d) { d = e; *along = s; }
	}
	return d;
}
static float lobe(float x, float z) {          // 滩：几瓣拼起来的，负的在滩上
	const auto pad = [&](float cx, float cz, float a, float b, float s) { return (std::hypot((x - cx) / a, (z - cz) / b) - 1.0f) * std::sqrt(a * b) + 0.16f * gn(V(x * 1.3f + s, 0.5f, z * 1.3f), 14803) + 0.045f * gn(V(x * 4.5f + s, 0.5f, z * 4.5f), 14804); };
	return smin(smin(smin(pad(2.50f, 1.15f, 1.35f, 0.90f, 1.0f), pad(1.25f, 2.00f, 0.92f, 0.58f, 4.0f), 0.12f), pad(3.80f, 2.05f, 1.15f, 0.56f, 7.0f), 0.12f), pad(2.45f, 2.60f, 0.72f, 0.62f, 11.0f), 0.12f);
}
static float LAND(float x, float z, float y) {
	float s; const float e = lobe(x, z), g = gully(x, z, &s), crown = mix(-0.205f, -0.268f, step01(1.0f, 2.9f, z)) + 0.018f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 14805);
	const float soft = e + 0.05f * gn(V(x * 2.1f, 1.5f, z * 2.1f), 14808), h0 = crown - 0.030f * step01(-0.30f, -0.02f, e) - 0.30f * step01(-0.02f, 0.62f, soft);
	float h = h0; if (h < -0.325f) h = -0.325f + 0.34f * (h + 0.325f) - 0.17f * std::fmax(e - 0.10f, 0.0f);          // 水线以下的坡放缓到三成：水低一拃的地方，露出来的是滩，不是一条条面包
	 h -= mix(0.085f, 0.060f, s) * step01(0.055f, -0.045f, g) - 0.012f * bell(g - 0.075f, 0.05f);
	h += 0.0045f * std::sin((x * 0.35f + z + 0.12f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 14806)) * 74.0f) * step01(-0.16f, -0.08f, e) * step01(0.01f, -0.03f, e) * step01(0.0f, 0.1f, g);          // 水边上一道一道浪花纹
	return std::fmax(std::fmax(y, h), apron(x, z, std::hypot((x - 2.6f) / 3.10f, (z - 0.92f) / 3.00f), 14850)) + 0.006f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 14807);
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.40f, 0.14f, std::fabs((z - 1.90f) - 0.26f * (x - 2.8f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes q{0, 0, 0}; const float e = lobe(x, z); q.sod = -0.5f + 0.42f * step01(1.35f, 1.10f, z); q.grit = -0.20f + 0.35f * step01(1.5f, 1.1f, z); q.bar = 0.85f * step01(1.15f, 1.45f, z); q.litter = 0.34f * bell(e + 0.20f, 0.045f) - 0.05f; return q; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(1.980f, -0.215f, 1.080f), V(0.230f, 0.130f, 0.130f),  0.16f, 0.06f, -0.05f, 14820, 0.74f, 3, 0, 0.90f, 0.008f, 0, 0.012f, 0.0f});          // 沟口两边的路基石，一块让水冲歪了
	q.push_back({V(3.180f, -0.240f, 1.120f), V(0.260f, 0.115f, 0.140f), -0.30f, 0.09f,  0.10f, 14821, 0.72f, 3, 0, 0.84f, 0.008f, 0, 0.012f, 0.28f});
	q.push_back({V(3.600f, -0.300f, 1.420f), V(0.120f, 0.075f, 0.090f),  0.70f, 0.12f, -0.14f, 14822, 0.80f, 2, 0, 0.80f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 44, 14830, 0.6f, 4.8f, 1.05f, 2.4f, 0.012f, 0.034f, [](float x, float z) { return lobe(x, z) < -0.05f ? mix(1.0f, 0.55f, step01(1.2f, 2.0f, z)) : 0.0f; });
}
#include "verge_skin.hpp"

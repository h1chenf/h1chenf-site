// 路沿底下水边上，叁：一条泥滩从路根底下伸进水里，拐个弯，尖儿又朝路勾回来，里头圈着一小汪水。顶上比水面高一拃不到，退水留下一溜枯叶；外边让水舔出一道小坎。尖儿外头还有一片刚露头的。
// 谁做的：水。路基里漏出来的细泥，让水推着一点一点往外铺。怎么坏的：涨一回水矮一截，退一回水长一截。
// 影子：贴着水的一条弯，头粗尾细，几乎没有高低，跟另两件的石头堆正好相反。
#define VERGE_TOP 0.06f
#define VERGE_LEN 4.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.25f}}
static const int VAR = 33;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
static const trail RIDGE({V(0.30f, -0.150f, 0.70f), V(0.66f, -0.180f, 1.26f), V(1.42f, -0.222f, 1.86f), V(2.36f, -0.236f, 2.10f), V(3.16f, -0.258f, 1.82f), V(3.52f, -0.286f, 1.42f)});
static float LAND(float x, float z, float y) {
	const float u = x + 0.07f * gn(V(x * 2.0f, 0.5f, z * 2.0f), 3301) + 0.025f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 3302), v = z + 0.07f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 3303) + 0.025f * gn(V(x * 7.0f, 4.5f, z * 7.0f), 3304);
	float s, top; const float t = RIDGE.at(u, v, &s, &top), k = s / RIDGE.end(), w = mix(0.50f, 0.20f, k) * (1.0f + 0.22f * gn(V(s * 1.7f, 0.5f, 0.5f), 3305)), e = std::fabs(t) / w;
	float h = top + 0.016f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 3306) - 0.022f * e * e;                                      // 顶上微微鼓着
	h -= 0.040f * step01(0.86f, 0.96f, e) + 0.030f * step01(0.95f, 1.35f, e) + 0.40f * sqr(sat((e - 1.25f) / 1.0f));                // 一道小坎，坎下一溜浅滩，再往外沉下去
	const float r = std::hypot((u - 3.05f) / 0.46f, (v - 2.58f) / 0.24f), isle = -0.284f - 0.012f * r * r - 0.45f * sqr(sat((r - 0.95f) / 1.1f));      // 刚露头的那一片
	const float q = std::hypot((u - 1.55f) / 0.40f, (v - 2.52f) / 0.15f), shoal = -0.296f - 0.014f * q * q - 0.45f * sqr(sat((q - 0.95f) / 1.1f));
	return std::fmax(y, std::fmax(h, std::fmax(isle, shoal))) + 0.005f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 3307);
}
static const float STONE_LIT = 0.72f;
static float BRIGHT(float x, float z) { float s; const float t = RIDGE.at(x, z, &s); return std::fmax(step01(0.60f, 0.36f, std::fabs(t)) * step01(0.2f, 0.8f, s), 0.35f); }
static float SPARED(float, float) { return 0.35f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.bar = 0.85f; m.sod = -0.5f; m.grit = -0.4f; m.litter = 0.75f * bell(y - 0.055f, 0.016f) - 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(0.98f, -0.200f, 1.20f), V(0.360f, 0.058f, 0.230f), 0.42f, 0.14f, -0.17f, 3301, 0.45f, 2, 0, 0.92f, 0.012f, 0, 0.008f, 0.0f});               // 路上掉下来的一块旧石板，半截埋在泥里
	struct bit { float x, z, a, b, c, yaw, deep; }; static const bit B[] = {{0.34f, 1.18f, 0.13f, 0.09f, 0.10f, 0.4f, 0.35f}, {1.62f, 1.70f, 0.085f, 0.060f, 0.070f, 1.1f, 0.38f}, {2.64f, 1.98f, 0.110f, 0.070f, 0.085f, -0.5f, 0.40f}, {3.42f, 1.60f, 0.070f, 0.050f, 0.060f, 0.8f, 0.35f}, {2.98f, 2.52f, 0.060f, 0.045f, 0.050f, -0.9f, 0.40f}, {1.02f, 1.74f, 0.060f, 0.045f, 0.050f, 0.2f, 0.35f}};
	for (int i = 0; i < 6; i++) drop_stone(q, B[i].x, B[i].z, V(B[i].a, B[i].b, B[i].c), B[i].yaw, 0.12f, -0.14f, 3310 + i, B[i].deep, 0.72f + 0.2f * rnd1(i, 3311), 1.0f, 2, 0.010f);
	for (int i = 0; i < 16; i++) { const v3 c = RIDGE.pos((0.12f + 0.80f * rnd1(i, 3312)) * RIDGE.end()); const float r = 0.010f + 0.018f * rnd1(i, 3313), a = 6.28f * rnd1(i, 3314), l = 0.26f * rnd1(i, 3315); drop_stone(q, c.x + l * std::cos(a), std::fmax(c.z + l * std::sin(a), 1.0f), V(r * 1.4f, r * 0.8f, r), a * 3.0f, 0.1f, 0.1f, 3330 + i, 0.35f, 0.65f + 0.3f * rnd1(i, 3316), 1.0f, 1, 0); }
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#define STONE_WALK(id) ((id) < 1)
#include "verge_skin.hpp"

// 一丛死灌木：从一个老疙瘩上往四面抽出十来根细干，当中那几根早烂没了，剩的都朝外倒，有两根趴到地上又翘起来；
// 梢子又密又细，透得过光。比草高、比树矮，填在树和草当中。
#include "quick.hpp"
static const box BOX = {{-1.85f, -0.16f, -1.05f}, {1.75f, 2.45f, 1.10f}};
#include "grow.hpp"
static int plant(int sd) {
	bend o{0.022f, 0.35f, false, 0.024f, 0.9f}; std::vector<int> K;
	thread({{-0.16f, -0.12f, 0.02f, 0.120f}, {-0.06f, 0.06f, 0.02f, 0.135f}, {0.10f, 0.07f, 0.00f, 0.125f}, {0.22f, -0.10f, 0.02f, 0.105f}}, 301, {0.030f, 0.2f, false, 0.0f, 0.5f, 0, 1.4f});      // 老疙瘩
	auto s = [&](std::vector<pin> c, int seed, bool torn = false) { bend b = o; b.torn = torn; K.push_back(thread(c, seed, b)); };
	s({{-0.10f, 0.08f, 0.04f, 0.052f}, {-0.30f, 0.42f, 0.10f, 0.046f}, {-0.44f, 0.86f, 0.14f, 0.038f}, {-0.72f, 1.24f, 0.18f, 0.029f}, {-0.84f, 1.62f, 0.20f, 0.020f}}, 302);
	s({{-0.02f, 0.10f, -0.04f, 0.056f}, {-0.10f, 0.52f, -0.12f, 0.050f}, {-0.06f, 0.98f, -0.20f, 0.041f}, {-0.24f, 1.42f, -0.24f, 0.031f}, {-0.22f, 1.86f, -0.24f, 0.021f}}, 303);
	s({{0.12f, 0.08f, 0.02f, 0.050f}, {0.30f, 0.44f, 0.06f, 0.044f}, {0.62f, 0.76f, 0.10f, 0.036f}, {0.78f, 1.14f, 0.12f, 0.028f}, {1.08f, 1.40f, 0.12f, 0.019f}}, 304);
	s({{0.18f, 0.06f, -0.06f, 0.044f}, {0.46f, 0.30f, -0.20f, 0.038f}, {0.86f, 0.42f, -0.30f, 0.031f}, {1.16f, 0.66f, -0.36f, 0.023f}, {1.42f, 0.74f, -0.38f, 0.016f}}, 305);
	s({{-0.16f, 0.05f, 0.08f, 0.046f}, {-0.50f, 0.20f, 0.26f, 0.040f}, {-0.92f, 0.12f, 0.40f, 0.032f}, {-1.24f, 0.26f, 0.46f, 0.024f}, {-1.46f, 0.52f, 0.46f, 0.017f}}, 306);
	s({{0.08f, 0.10f, 0.08f, 0.042f}, {0.14f, 0.40f, 0.30f, 0.036f}, {0.04f, 0.78f, 0.44f, 0.029f}, {0.16f, 1.10f, 0.54f, 0.020f}}, 307);
	s({{0.05f, 0.12f, -0.02f, 0.054f}, {0.12f, 0.46f, -0.06f, 0.048f}, {0.24f, 0.72f, -0.10f, 0.041f}}, 308, true);
	s({{-0.12f, 0.10f, -0.06f, 0.048f}, {-0.36f, 0.34f, -0.22f, 0.042f}, {-0.46f, 0.58f, -0.30f, 0.036f}}, 309, true);
	s({{0.20f, 0.06f, 0.06f, 0.040f}, {0.52f, 0.14f, 0.22f, 0.033f}, {0.88f, 0.06f, 0.34f, 0.026f}, {1.16f, 0.20f, 0.42f, 0.018f}}, 310);
	fray(K[6], 3, 1.8f, 311); fray(K[7], 3, 1.8f, 312);
	habit h; h.seed = sd; h.pull = V(-0.35f, 0.30f, 0); h.drag = 0.26f; h.longy = 1.05f; h.ang0 = 20; h.ang1 = 48; h.side = 0.62f; h.snap = 0.34f; h.lost = 0.12f; h.stub = 0.20f; h.room = 0.070f; h.kink = 0.40f; h.gap = 0.115f; h.thin = 0.024f; h.tip = 0.0062f;
	h.in = [](v3 p) { float x = p.x + 0.10f; return p.y > 0.12f && p.y < 0.92f + 1.30f * std::sqrt(sat(1.0f - sqr(x / 1.55f))) && std::fabs(x) < 1.58f && std::fabs(p.z) < 0.85f ? 1.0f : 0.0f; };
	grower g(h); for (int k : K) if (!T[k].torn) { g.dress(k, 0.30f, 0.98f, 0.24f, 0.36f, 0.62f, 0.55f); g.lead(k); } g.run();
	return (int)T.size();
}
static const int PLANTED = plant(1);
#define MOSS(p, up) (0.50f * (up) + 0.95f * step01(0.35f, 0.0f, (p).y) - 0.90f)
#include "deadwood.hpp"
const hide HIDE = {0.040f, 0.30f, 0.010f, 0.007f, 0.6f, 0.6f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	return 0.12f + 0.75f * gn(q * V(4.5f, 2.5f, 4.5f), 721) + 0.25f * gn(q * 13.0f, 722) - 0.45f * step01(0.5f, 1.4f, q.y);
}
static const bool HASHED = (SOIL = {{0.02f, 0.05f, 0.46f, 0.40f, 0.10f}}, hash_all(BOX), true);

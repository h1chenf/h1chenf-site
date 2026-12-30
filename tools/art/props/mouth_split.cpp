// 洞口·斜裂口：两大片岩层错开，左边一整块又厚又平，右边滑下去大半米，中间张开一道往右歪的口子，下宽上尖，顶上收成一条缝。
// 八米宽八米高，两头照崖那条串的办法往里折成竖缝。
#include "core.hpp"
static const box BOX = {{-4.16f, -0.34f, -3.05f}, {4.16f, 8.30f, 1.15f}};
#include "erode.hpp"
#include "cave.hpp"

static const float DIP = 0.158f;                                                  // 岩层右低左高，斜九度
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.060f * gn(p * 0.45f, 71) + 0.016f * gn(p * 1.9f, 72); }
// 裂口：左壁从底下往右歪上去，右壁近乎直；到五米多合成一条缝
static inline float wall_l(float y) { return -1.18f + 0.272f * y; }
static inline float wall_r(float y) { return std::fmax(1.52f - 0.10f * y, wall_l(y) + 0.10f); }
static const float SLIP = 0.72f;                                                   // 右边滑下去多少

static const stratum LEFT[] = {                                                    // 从下往上；左边：底下两层碎的，中间一整块厚的，顶上几层
	{-3.0f, 0.55f, 0.30f, 1.30f, 0.05f, 11}, {0.55f, 0.86f, -0.02f, 0.80f, 0.10f, 12}, {0.86f, 4.55f, 0.06f, 3.70f, 0.0f, 13},
	{4.55f, 4.80f, -0.16f, 0.90f, 0.1f, 14}, {4.80f, 6.05f, 0.02f, 1.75f, 0.12f, 15}, {6.05f, 6.22f, -0.20f, 0.70f, 0.0f, 16}, {6.22f, 7.55f, -0.10f, 1.40f, 0.18f, 17}, {7.55f, 12.0f, -0.34f, 1.10f, 0.15f, 18}};
static const stratum RIGHT[] = {
	{-3.0f, 0.90f, 0.34f, 1.10f, 0.05f, 21}, {0.90f, 1.12f, 0.02f, 0.70f, 0.0f, 22}, {1.12f, 2.35f, 0.16f, 1.25f, 0.10f, 23}, {2.35f, 2.52f, -0.10f, 0.60f, 0.0f, 24},
	{2.52f, 4.55f, 0.04f, 1.90f, 0.08f, 25}, {4.55f, 4.80f, -0.18f, 0.80f, 0.1f, 26}, {4.80f, 6.05f, -0.02f, 1.35f, 0.15f, 27}, {6.05f, 6.22f, -0.22f, 0.70f, 0.0f, 28}, {6.22f, 7.55f, -0.16f, 1.20f, 0.2f, 29}, {7.55f, 12.0f, -0.36f, 1.0f, 0.2f, 30}};

template <int N> static float strata(v3 p, float b, float face, const stratum (&S)[N]) {
	float d = 9.0f;
	for (int i = 0; i < N; i++) {
		if (b < S[i].lo - 0.6f || b > S[i].hi + 0.6f) continue;
		float f = face - front_of(p.x, S[i], 0.16f);
		float y = std::fmax(S[i].lo - b, b - S[i].hi);
		d = std::fmin(d, smax(f, y, 0.05f));
	}
	return d;
}
static float base(v3 p) {
	v3 w = p + V(gn(p * 0.8f, 1), 0.35f * gn(p * 0.8f + V(31, 0, 0), 2), gn(p * 0.8f + V(0, 47, 0), 3)) * 0.10f;
	// 左边：一整块朝镜头又往裂口这边转过来一点；右边也往裂口转
	float mid = 0.5f * (wall_l(w.y) + wall_r(w.y));
	bool left = w.x < mid;
	float lean = 0.055f * w.y;                                                     // 越高越往后仰
	float L = w.z + lean + 0.10f * (w.x + 2.2f) * 1.0f, R = w.z + lean - 0.17f * (w.x - 2.6f);
	// 两头折进去，折成竖缝
	float end = 1.35f * sqr(step01(3.05f, 4.10f, std::fabs(p.x) + 0.10f * gn(V(p.y * 0.9f, 3.0f, p.x > 0 ? 1.0f : 2.0f), 5)));
	float d = left ? strata(w, lay_of(w), L + end, LEFT) : strata(w, lay_of(w) + SLIP, R + end, RIGHT);
	// 顶：左高右低，沿着岩层断的
	float top = left ? lay_of(w) - 7.72f + 0.35f * step01(-1.0f, -3.4f, w.x) : lay_of(w) + SLIP - 7.60f + 0.55f * step01(1.8f, 3.4f, w.x);
	d = smax(d, top + 0.10f * facets(p, 0.9f, 7), 0.06f);
	d += 0.055f * facets(p + V(0, 3, 0), 1.10f, 8) + 0.026f * facets(p, 0.36f, 9);
	// 裂口往里走，越走越往左拐、越窄
	float in = std::fmax(-w.z, 0.0f), xl = wall_l(w.y) - 0.26f * in, xr = wall_r(w.y) - 0.50f * in;
	float hole = std::fmax(xl - w.x, w.x - xr) * 0.95f;
	hole += 0.035f * facets(p + V(5, 0, 0), 0.55f, 10);
	float floor_y = -0.02f + 0.20f * in + 0.05f * gn(p * 1.7f, 31);
	hole = smax(hole, floor_y - p.y, 0.12f);
	d = smax(d, -hole, 0.05f);
	return d;
}
static const fallen F[] = {
	{{ 0.72f, 0.30f, -0.20f}, {0.62f, 0.17f, 0.46f},  0.35f, -0.25f,  0.78f, 1, 0.03f},          // 靠在右壁上的一块大板
	{{-0.62f, 0.10f,  0.42f}, {0.40f, 0.22f, 0.30f}, -0.30f,  0.15f, -0.12f, 2, 0.03f},
	{{ 1.62f, 0.08f,  0.72f}, {0.46f, 0.26f, 0.28f},  0.20f,  0.10f,  0.14f, 3, 0.03f},
	{{ 0.44f, 4.42f, -0.30f}, {0.30f, 0.24f, 0.30f},  0.30f,  0.30f,  0.60f, 4, 0.03f},          // 卡在上头的一块
	{{-2.55f, 0.02f,  0.78f}, {0.34f, 0.18f, 0.22f},  0.55f,  0.12f,  0.20f, 5, 0.03f},
};
static float shape(v3 p) {
	float d = base(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.03f); }
	// 脚下垫着的土石
	float foot = p.y - 0.10f + 0.30f * step01(0.15f, 1.05f, p.z) - 0.08f * gn(p * 1.3f, 61) - 0.05f * gn(p * 3.1f, 62);
	return smin(d, std::fmax(foot, std::fabs(p.x) - 3.6f), 0.08f);
}
static float bed(v3 p) { return lay_of(p) + (p.x > 0.5f * (wall_l(p.y) + wall_r(p.y)) ? SLIP : 0.0f); }
static float inside(v3 p) { return step01(-0.35f, -1.3f, p.z); }                      // 进到洞里几成
static float fresh(v3 p) { return step01(0.18f, 0.32f, gn(p * 0.8f + V(0, 9, 4), 91)) * step01(0.4f, 1.0f, p.y); }

extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * (1.0f - 0.7f * fresh(p)); };
	fill(G, BOX.lo, BOX.hi, 0.032f, [](v3 p) { return shape(p) + 0.012f * gn(p * 5.0f, 81); }, 2.0f);
	erode(G, 60000, 420, 0.0010f, 0.095f, 1.30f, 0.55f, 1, rainy);
	redistance(G, 6);
	field big = G;
	fill(G, BOX.lo, BOX.hi, 0.016f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.12f) return d;
		return d + 0.0050f * gn(p * 15.0f, 83) + 0.010f * facets(p * V(1.3f, 1, 1.3f), 0.20f, 97) * step01(-0.1f, 0.25f, gn(p * 1.4f, 98));
	});
	erode(G, 130000, 420, 0.00060f, 0.045f, 0.55f, 0.45f, 2, rainy);
	soften(G, 1, 0.45f, [](v3) { return 1.0f; });
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = {
	{norm(V(0.86f, -0.22f,  0.30f)), -2.30f, 0.060f, 1.0f, 141},
	{norm(V(0.92f,  0.26f, -0.20f)),  3.10f, 0.050f, 0.8f, 151},
};
static const seam SEAM[] = {{2.05f, 0.030f, 0.028f, 171}, {5.45f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
static const inkline INK[] = {{1, -2.60f, 0.10f, 6.8f, 2.2f, 1}, {1, 2.55f, 0.07f, 5.6f, 2.0f, 2}};
static float crown(v3 p) { return step01(1.2f, 0.1f, 7.7f - bed(p)); }
static float sore(v3 p) { return 0.4f; }
static const float FILM = 1.0f;
static const float PITS = 1.0f;
#include "limestone.hpp"
#include "kernels.hpp"

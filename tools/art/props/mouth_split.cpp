// 洞口·斜裂口：左边一整块厚石头像船头一样探出来，右边那摞岩层滑下去大半米、一级一级往里缩，
// 中间张开一道往右歪的口子，下宽上尖，顶上收成一条缝；口里卡着一块掉下来的大石，底下黑到底。
// 八米宽八米高，两头照崖那条串的办法往里折成竖缝。
#include "core.hpp"
static const box BOX = {{-4.26f, -0.34f, -3.10f}, {4.26f, 8.60f, 1.36f}};
#include "erode.hpp"
#include "cave.hpp"

static const float DIP = 0.158f, LEAN = 0.185f;                                    // 岩层右低左高斜九度；竖缝往右歪
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.09f * gn(p * 0.42f, 71) + 0.022f * gn(p * 1.7f, 72); }
static const float SLIP = 0.74f;                                                   // 右边滑下去多少

// ---------------- 几整块石头。头一个面朝镜头，第二个是顶 ----------------
static const plane PROW[] = {                                                       // 船头：裂口左边这一大块，上头往前探
	through(-0.15f, -0.050f, 1.0f,  0.10f, 4.60f, 0.40f), through(0.17f, 1.0f, 0.10f, -0.6f, 7.98f, 0),
	through(1.0f, -0.262f, 0.22f,  -1.02f, 0.0f, 0.10f), through(-1.0f, 0.10f, 0.22f, -3.30f, 4.0f, -0.2f),
	through(0.62f, -0.12f, 0.80f,   0.02f, 4.60f, 0.36f), through(-0.62f, 0.12f, 0.70f, -3.02f, 4.6f, -0.12f), through(-0.75f, 0.85f, 0.15f, -2.75f, 7.62f, 0),
	through(0.75f, 0.60f, 0.10f,  0.86f, 7.50f, 0)};
static const plane PIER[] = {                                                       // 左头一根矮些的，缩在后头
	through(-0.34f, 0.05f, 1.0f,  -3.55f, 3.0f, -0.56f), through(-0.42f, 1.0f, 0.10f, -3.70f, 7.02f, 0), through(1, 0, 0, -2.6f, 0, 0), through(-1.0f, 0.03f, 0.10f, -4.16f, 3.0f, 0)};
static const plane PIER2[] = {
	through(-0.20f, 0.02f, 1.0f,  -3.60f, 2.0f, -0.24f), through(-0.30f, 1.0f, 0.35f, -3.55f, 3.62f, -0.3f), through(1, 0, 0, -2.6f, 0, 0), through(-1.0f, 0.12f, 0.30f, -4.02f, 2.0f, -0.4f)};
static const plane FOOT[] = {                                                       // 船头底下那一层，矮，往前多出来一截
	through(0.10f, 0.10f, 1.0f,  -2.60f, 0.70f, 0.52f), through(0.20f, 1.0f, 0.24f, -2.50f, 1.30f, 0.3f), through(1.0f, 0.25f, 0.55f, -1.22f, 0.6f, 0.2f), through(-1.0f, 0.10f, 0.45f, -3.72f, 0.6f, 0.1f)};
static const plane RD[] = {                                                         // 右边最底下一级
	through(-0.20f, 0.06f, 1.0f,   2.70f, 1.0f, 0.34f), through(0.20f, 1.0f, 0.12f, 2.5f, 1.72f, 0), through(-1.0f, 0.05f, 0.42f, 1.42f, 0.8f, -0.10f), through(1.0f, 0.10f, 0.30f, 3.88f, 0.8f, -0.1f), through(0.62f, 0.2f, 0.72f, 3.45f, 0.9f, 0.16f)};
static const plane RE[] = {                                                         // 中间一级
	through(-0.27f, -0.03f, 1.0f,  2.80f, 3.0f, 0.02f), through(0.19f, 1.0f, 0.12f, 2.4f, 4.28f, 0), through(-1.0f, 0.24f, 0.55f, 1.16f, 2.8f, -0.42f), through(1.0f, 0.03f, 0.34f, 3.74f, 3.0f, -0.4f), through(0.66f, 0.05f, 0.66f, 3.40f, 3.0f, -0.10f)};
static const plane RF[] = {                                                         // 上头一级
	through(-0.12f, -0.05f, 1.0f,  2.10f, 5.0f, -0.34f), through(0.30f, 1.0f, 0.14f, 2.0f, 6.02f, 0), through(-1.0f, 0.25f, 0.40f, 0.72f, 5.0f, -0.55f), through(1.0f, 0.12f, 0.30f, 3.05f, 5.0f, -0.6f), through(0.70f, 0.45f, 0.40f, 2.92f, 5.45f, -0.5f)};
static const plane RG[] = {                                                         // 右头
	through(0.22f, 0.10f, 1.0f,   3.70f, 3.0f, -0.80f), through(0.55f, 1.0f, 0.10f, 3.62f, 4.72f, 0), through(-1, 0, 0, 2.6f, 0, 0), through(1.0f, 0.03f, 0.10f, 4.16f, 3.0f, 0)};
static const plane CORE[] = {                                                       // 后头垫着的
	through(0.0f, 0.03f, 1.0f, 0, 3.0f, -1.25f), through(0.24f, 1.0f, 0.1f, 0.0f, 6.10f, 0), through(-1, 0, 0, -3.5f, 0, 0), through(1, 0, 0, 3.6f, 0, 0)};
static const fallen CAP = {{2.18f, 6.52f, -0.98f}, {0.62f, 0.50f, 0.55f}, 0.22f, 0.10f, 0.13f, 21, 0.03f};       // 顶上松脱的一块，歪着没掉下来

// 每一面上节理怎么裂：calm 大的面安静，靠裂口和边上碎
static float crest(v3 p, float tall) {                                              // 顶上让雨啃出来的尖和槽
	float a = ridge(V(p.x * 0.95f + 0.3f * p.z, 0.4f, p.z * 0.75f), 2, 65), b = std::fabs(gn(V(p.x * 2.9f, 0.2f, p.z * 1.4f), 67));
	return tall * (0.62f - 0.75f * a + 0.55f * b);
}
static inline float lip_l(float y) { return -1.02f + 0.262f * y; }
static float relief_on(v3 w, float slip, int seed, float calm_, float amp) {
	float y = w.y + slip, near_lip = bell(w.x - lip_l(w.y) - (seed > 20 ? 0.6f : -0.2f), 0.75f);
	shard s = shards(w.x, y, -4.6f, -0.8f, 4.6f, 8.8f, 9, seed, LEAN, DIP, [&](float cx, float cy, float a, float b) {
		float small = step01(1.5f, 0.55f, std::fmin(a, b));                          // 已经小了就多半停
		return sat(small * 0.9f + calm_ * step01(3.4f, 1.4f, std::fmax(a, b)) - 0.45f * bell(cx - lip_l(cy) - (seed > 20 ? 0.6f : -0.2f), 0.7f));
	});
	return shard_out(s, w.x, y, amp, 0.12f + 0.12f * near_lip, 0.20f, 0.060f);
}
static float rocks(v3 p, float* in_hole = nullptr) {
	v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	float fine_ = 0.030f * facets(p * V(1, 0.8f, 1), 0.36f, 9);
	float rl = relief_on(w, 0.0f, 3, 0.62f, 0.17f), rr = relief_on(w, SLIP, 24, 0.50f, 0.15f);
	float k = 0.045f;
	float top = crest(w, 0.42f);
	// 两边本来是同一层：中间夹着的那摞薄层，左边在上头，右边跟着滑下去大半米，一眼看得出这儿断过
	float bl = lay_of(w), br = bl + SLIP;
	rl -= thin_beds(bl, w.x, 5.02f, 5.52f, 0.24f, 31); rr -= thin_beds(br, w.x, 5.02f, 5.52f, 0.22f, 31);
	// 船头上新崩掉的一片（掉下来的就是靠在右壁上的那块大板）：上头平着断，左边斜着断，往右下敞开
	{
		float u = w.x + 1.05f, v = w.y - 3.30f, hole_ = std::fmax(std::fmax(v - 0.62f + 0.12f * u, -u - 0.95f - 0.45f * v), std::fmax(u - 1.7f, -v - 0.95f));
		rl -= 0.23f * step01(0.02f, -0.03f, hole_ + 0.03f * gn(w * 4.0f, 95)) * (1.0f + 0.30f * facets(w * V(1, 1, 0.4f), 0.42f, 96));
	}
	// 左
	float a = mass(w, PROW, rl, top, k);
	// 船头底下掏进去：人那么高的地方往里缩，靠裂口最深
	float under = 0.50f * bell(w.y - 1.35f, 0.95f) * step01(-3.3f, -1.4f, w.x) + 0.24f * bell(w.y - 0.7f, 0.9f);
	a = std::fmax(a, a + under);
	a = std::fmin(a, mass(w, PIER, rl * 0.8f, 0.7f * top, k));
	a = std::fmin(a, mass(w, PIER2, rl * 0.6f, 0.4f * top, k));
	a = std::fmin(a, mass(w, FOOT, rl * 0.7f, 0.25f * top, k));
	// 右
	float b = mass(w, RD, rr * 0.8f, 0.22f * top, k);
	b = std::fmin(b, mass(w, RE, rr, 0.22f * top, k));
	b = std::fmin(b, mass(w, RF, rr, 0.75f * top, k));
	b = std::fmin(b, mass(w, RG, rr * 0.8f, 0.5f * top, k));
	b = std::fmin(b, fallen_d(p, CAP));
	float core = mass(w, CORE, 0.0f, 0.3f * top, k);
	// 洞：左边贴着船头的里侧，右边跟着一级一级的岩层，往里走往左拐，后头是死的
	float in = std::fmax(-0.15f - w.z, 0.0f);
	float xa = lip_l(w.y) - 0.10f * in, xb = 1.62f - 0.05f * w.y * w.y * 0.62f - 0.10f * in;
	float hole = smax(xa - w.x, w.x - xb, 0.10f) * 0.93f;
	hole = smax(hole, (0.02f + 0.13f * in + 0.07f * gn(p * 1.7f, 31)) - p.y, 0.16f);
	hole = std::fmax(hole, -2.78f - p.z);
	if (in_hole) *in_hole = hole;
	core = smax(core, -hole, 0.05f);
	b = smax(b, -(hole + 0.05f), 0.05f);
	return std::fmin(std::fmin(a, b), core) + fine_;
}
static const fallen F[] = {
	{{ 1.10f, 0.42f,  0.08f}, {0.80f, 0.13f, 0.46f},  0.35f, -0.30f,  0.88f, 1, 0.02f},          // 靠在右壁上的一块大板
	{{-0.62f, 0.10f,  0.62f}, {0.40f, 0.24f, 0.30f}, -0.30f,  0.15f, -0.16f, 2, 0.03f},
	{{ 2.02f, 0.12f,  0.80f}, {0.50f, 0.32f, 0.34f},  0.22f,  0.12f,  0.20f, 3, 0.03f},
	{{ 0.42f, 4.05f, -0.42f}, {0.40f, 0.30f, 0.36f},  0.30f,  0.30f,  0.62f, 4, 0.02f},          // 卡在上头的一块
	{{-3.12f, 0.02f,  0.86f}, {0.30f, 0.20f, 0.22f},  0.55f,  0.12f,  0.20f, 5, 0.03f},
	{{ 0.20f, 0.03f,  0.92f}, {0.20f, 0.12f, 0.16f},  0.85f,  0.12f,  0.10f, 6, 0.02f},
	{{ 2.95f, 0.04f,  0.92f}, {0.24f, 0.17f, 0.20f},  0.15f,  0.22f, -0.30f, 7, 0.02f},
};
static float shape(v3 p) {
	float d = rocks(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.02f); }
	float foot = p.y - 0.14f + 0.40f * step01(0.10f, 1.20f, p.z) - 0.09f * gn(p * 1.3f, 61) - 0.05f * gn(p * 3.1f, 62);
	return smin(d, std::fmax(foot, std::fabs(p.x) - 3.6f), 0.08f);
}
static bool slid(v3 p) { return p.x > lip_l(p.y) + 0.12f; }
static float bed(v3 p) { return lay_of(p) + (slid(p) ? SLIP : 0.0f); }
static float inside(v3 p) { return step01(-0.75f, -1.6f, p.z) * step01(3.2f, 2.6f, std::fabs(p.x)); }      // 进到洞里几成
static float fresh(v3 p) { return step01(0.18f, 0.32f, gn(p * 0.8f + V(0, 9, 4), 91)) * step01(0.4f, 1.0f, p.y); }

extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * (1.0f - 0.6f * fresh(p)); };
	const float c = QUICK ? 0.048f : 0.032f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.012f * gn(p * 5.0f, 81); }, 2.0f);
	if (!DRY) erode(G, QUICK ? 30000 : 60000, QUICK ? 280 : 420, 0.0016f, 0.12f, 1.60f, 0.55f, 1, rainy);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	field big = G;
	fill(G, BOX.lo, BOX.hi, c * 0.5f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.14f) return d;
		return d + 0.0050f * gn(p * 15.0f, 83) + 0.012f * facets(p * V(1.3f, 1, 1.3f), 0.20f, 97) * step01(-0.1f, 0.25f, gn(p * 1.4f, 98)) + nicks(big, p, d, 0.10f, 0.045f, 101);
	});
	erode(G, QUICK ? 60000 : 130000, QUICK ? 280 : 420, 0.0009f, 0.055f, 0.70f, 0.45f, 2, rainy);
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
static const seam SEAM[] = {{2.05f, 0.030f, 0.028f, 171}, {6.45f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
// 黑水痕从薄层那道坎底下挂下来，一宽三细，长短不一
static const inkline INK[] = {{1, -2.42f, 0.15f, 5.30f, 2.9f, 1}, {1, -2.02f, 0.045f, 5.22f, 3.8f, 2}, {1, -2.78f, 0.035f, 5.36f, 4.3f, 3}, {1, 2.30f, 0.09f, 4.05f, 2.4f, 4}, {1, -1.45f, 0.030f, 5.14f, 4.4f, 5}};
static float crown(v3 p) { return step01(1.9f, 0.1f, (slid(p) ? 7.55f - 0.55f * step01(1.0f, 3.0f, p.x) : 8.05f) - bed(p)); }
static float sore(v3 p) { return step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * std::fmax(bell(bed(p) - 1.62f, 0.28f), bell(bed(p) - 4.92f, 0.16f)); }
static float dry(v3 p, float flow) { return step01(3.6f, 1.9f, p.y) * step01(0.40f, 0.10f, flow) * step01(-3.6f, -2.6f, p.x) * step01(2.9f, 1.9f, p.x); }
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) {                                                          // 洞里没有光：越往里越黑，光照不照都黑
	return step01(-0.45f, -1.7f, p.z) * step01(1.95f, 1.5f, p.x) * step01(-3.0f, -2.4f, p.x) * step01(6.0f, 5.2f, p.y);
}
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

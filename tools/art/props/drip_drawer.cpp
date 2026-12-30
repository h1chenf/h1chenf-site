// 接漏的抽屉：从柜子上抽下来的，一个角垫着半块砖，水只存得住低的那头。
#include "core.hpp"
static const box BOX{V(-0.38f, -0.05f, -0.30f), V(0.40f, 0.30f, 0.36f)};
static const float CELL = 0.0040f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const seat DR = {V(0.0f, 0.108f, 0.0f), 0.32f, 0.030f, 0.105f}; static const v3 R = V(0.262f, 0.076f, 0.186f); static const float T = 0.0075f, LEVEL = 0.110f;
static float inner(v3 q) { return std::fmax(std::fabs(q.x) - R.x + 2 * T, std::fabs(q.z) - R.z + 2 * T); }
static void build(v3 p, hit& h) {
	v3 q = in_(p, DR); float far = brick(q, R + V(0.05f, 0.03f, 0.03f), 0.0f);
	if (far > 0.05f) h.d = std::fmin(h.d, far); else {
		for (float g : {1.0f, -1.0f}) put(h, board(q, {V(0.004f, 0.0f, g * (R.z - T)), V(R.x - 0.004f, R.y - 0.006f, T), 0, 0, 0.0f, g > 0 ? 1 : 2, false, 0.003f}));
		put(h, board(q, {V(-R.x + T, 0.002f, 0.0f), V(R.z - 2 * T, R.y - 0.010f, T), Q, 0, 0, 3, false, 0.003f}));
		put(h, board(q, {V(R.x + 0.006f, 0.006f, 0.0f), V(R.z + 0.012f, R.y + 0.010f, 0.0110f), Q, 0, 0, 4, false, 0.006f}));                                   // 脸板厚一点，四边都宽出来
		put(h, board(q, {V(0.0f, -R.y + 0.010f, 0.0f), V(R.x - 2 * T, 0.0050f, R.z - 2 * T), 0, 0, 0, 5, true, 0.002f}));
		v3 k = q - V(R.x + 0.020f, -0.004f, 0.030f); float o = std::sqrt(sqr(std::sqrt(sqr(k.y + 0.026f) + sqr(k.z)) - 0.026f) + sqr(k.x - 0.006f - 0.10f * std::fmax(-k.y, 0.0f))) - 0.0052f; put(h, iron(o, k, 11, 0.7f)); put(h, nail(q, V(R.x + 0.019f, -0.002f, 0.030f), V(1, 0, 0), 0.014f, 12));     // 铁环拉手
		put(h, water(p, std::fmax(inner(q), -R.y + 0.010f - q.y), LEVEL));
	}
	{ hit b; b.mat = STONE; b.id = 21; b.tone = 0.7f; v3 l = into(p - V(0.215f, 0.034f, -0.060f), 0.7f, 0.0f, 0.02f); b.t = l.x; b.a = l.y; b.b = l.z; b.d = smax(brick(l, V(0.085f, 0.040f, 0.058f), 0.006f), -(l.x + 0.030f + 0.030f * gn(l * 24.0f, 803)), 0.003f) + 0.003f * gn(l * 40.0f, 804); put(h, b); }
	if (p.y < 0.10f) { v3 l = in_(p, DR); float o = std::fmax(std::fabs(l.x + 0.10f) - R.x + 0.10f, std::fabs(l.z) - R.z); if (o < 0.12f) put(h, silt(p, std::fmax(o, -0.03f), 0.020f, 0.08f, 91)); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"

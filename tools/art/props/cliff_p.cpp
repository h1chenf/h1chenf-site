// 斜铺崖头（吊桥的左岸，四米宽、八米高）：一张一张大石板斜着叠，全往沟里、往镜头这边栽，像一沓快滑下去的瓦。
// 到了断口，底下的比上头的伸得远，露出三道斜面，背光全打在这上头，一道比一道往右下；每道断头是一个黑立面。
// 原点在路中线、走路的面上，右边 x = 2 是断口，上沿往外探 10 到 20 厘米，正好接上桥的头一块板；伸出去的石板都在 -1.9 以下，那儿没有桥。桥桩压在崖沿后头 0.3 到 2.2 米，那一截台面是平的。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-2.66f, -8.60f, -2.60f}, {4.70f, -0.44f, 3.05f}};
#include "cliff.hpp"
#include "pile.hpp"
#define SIDE_U 0.42f
#include "scan.hpp"

static const tumbled B_ = {V(2.0f, -1.95f, 0.0f), 0.0f, 0.46f, -0.535f, 0, 0, 20.0f, 1.1f, 671, V(0, 0, 0)};
// 从下往上：顶在第几层（量到石板面，0 是最上头那块的底）、断口（z = 0 那儿的 x）、断面往前每米往左多少、前脸 z
struct slab_ { float top, x, turn, z; int seed; };
static const slab_ T_[] = { {-4.55f, 4.55f, 0.34f, 2.08f, 1}, {-2.50f, 4.42f, 0.44f, 1.82f, 2}, {-2.16f, 2.90f, 0.40f, 1.16f, 3}, {-1.02f, 4.02f, 0.46f, 1.60f, 4}, {-0.86f, 2.60f, 0.40f, 1.34f, 5}, {0.0f, 3.34f, 0.42f, 1.86f, 6}, {9.0f, 2.17f, 0.10f, 1.68f, 7} };
static float form(v3 w) {
	const v3 q = lie(w - B_.at, B_); float d = 9, last = -14.0f;
	for (const slab_& t : T_) {
		const float s = q.y + 20.0f, a = notches(s, 0.40f, 700 + t.seed) - 0.5f, b = notches(s, 0.13f, 710 + t.seed) - 0.5f, u = 0.05f * gn(V(q.x * 0.6f, t.seed * 7.0f, q.z * 0.8f), 73);
		const float r = (w.x - t.x + t.turn * w.z * step01(-1.8f, 0.6f, w.z) + 0.14f * a + 0.05f * b + (t.seed == 7 ? 0.08f : 0.30f) * (notches(w.z + 9.0f, 0.90f, 720 + t.seed) - 0.5f)) / std::sqrt(1 + t.turn * t.turn);
		const float f = w.z - t.z + 0.05f * (w.x + 1.0f) - 0.24f * (notches(q.x + 40.0f, 2.4f, 730 + t.seed) - 0.5f) - 0.06f * a;
		d = std::fmin(d, smax(smax(r, f, 0.025f), std::fmax(q.y - t.top - u, last - 0.05f - q.y), 0.02f)); last = t.top;
	}
	return d;
}
static const shards S = shatter(V(0.6f, -4.4f, 0.0f), V(4.6f, 6.2f, 3.6f), norm(V(0.51f, 0.77f, 0.38f)), 8, {V(5.2f, 3.4f, 3.2f), V(0.44f, 0.28f, 0.36f), 0.040f, 3.0f, 0.12f, 0.12f}, 677, [](v3 p) {
	return 0.75f * step01(0.26f, 0.46f, gn(p * V(0.42f, 0.48f, 0.4f) + V(9, 0, 7), 95)); });
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-1.56f, -2.0f, 1.66f));
static float ends(v3 p) { return std::fmax(out(p, LEFT) + 0.42f * (notches(p.y + 0.5f, 1.55f, 125) - 0.4f), -p.x - 2.12f - 0.34f * notches(p.y, 1.35f, 135)); }
static const lumpq BITS[] = { knock({{3.36f, -5.35f, 0.62f}, {0.34f, 0.22f, 0.28f}, 0.4f, 0.30f, -0.5f, 87}), knock({{2.62f, -3.52f, 0.86f}, {0.20f, 0.13f, 0.17f}, -0.5f, 0.32f, -0.5f, 89}) };
static float stone(v3 p) { return cracked(warped(p, 2.1f, 0.08f, 1), S, form); }
static float base(v3 p) {
	const float gone = 0.34f * sat(1.5f * notches(p.x + 60.0f + 0.12f * gn(p * 1.3f, 12), 0.95f, 447) - 0.55f);
	const float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float d = stone(p) + 0.07f * chips(p * V(0.9f, 0.7f, 1.0f), 1.30f, 21) + 0.04f * fbm(p * 0.62f, 2, 77);
	d = smax(smax(d, ends(p), 0.03f), top, 0.035f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.015f * chips(p, 0.22f, 43), 0.010f);
	return d;
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) {                       // 石纹顺着石板斜
	n = lie(n, B_);
	return lie(p - B_.at, B_) + B_.at;
}
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) V(mix(0.35f, 1.0f, step01(-1.0f, -1.9f, (p).y)), step01(-0.72f, -1.15f, (p).y), 1)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -4.4f, V(50.6f, 5.6f, 0), V(52.0f, 7.4f, 0), V(50.0f, 7.8f, 0), 5.0f, 0.0f, 1.15f, 0.75f, 0.20f); return c; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.7f; SLIM = 0.14f;
	hew(BOX, {0.028f, 0.0105f, 2.6f, 500, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * step01(1.30f, 1.70f, std::fmax(p.z, p.x) + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, -30.0f, 1.3f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(SHELF - p.y, 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

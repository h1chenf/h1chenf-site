// 崖头（桥的左岸，路到这儿断了，四米宽、八米高）：崖角上劈下来一整根石柱，脚还踩着，头已经往外歪了，中间一道黑缝越往上张得越大。
// 上沿是一整块往外探的硬层，底下的角掉了一大片，斜着一个大三角面，朝右朝上，背光正好打亮；柱子右边也亮，中间那道缝黑到底。
// 原点在路中线、走路的面上，右边 x = 2 是断口，上沿往外探 10 到 20 厘米，正好接上桥的头一块板；歪出去的石柱在 -2.7 以下，那儿没有桥。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-2.62f, -8.60f, -2.60f}, {3.95f, -0.44f, 3.05f}};
#include "cliff.hpp"
#define SIDE_U 0.45f
#include "scan.hpp"

static const v3 LAY = norm(V(0.155f, 1.0f, 0.05f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }

static const plane FRONT = thru(V(-0.13f, 0.070f, 0.99f), V(-0.6f, -0.6f, 1.66f)), RIGHT = thru(V(0.99f, 0.020f, 0.10f), V(2.15f, -0.6f, 0.4f));
static const plane SOCKET = thru(V(0.985f, 0.055f, 0.12f), V(1.70f, -3.0f, 0.2f)), OVER = thru(V(0.30f, -1.0f, 0.05f), V(1.9f, -2.46f, 0.0f));      // 石柱原来贴着的那面：比上头缩进去三十公分；OVER 是它上头那道顶
// 角上掉了的一大片：上头齐着硬层的底，里头是一个大斜面
static const plane CAPBED = thru(V(0.20f, 1.0f, 0.10f), V(1.4f, -1.42f, 1.4f)), FACET = thru(V(0.80f, 0.34f, 0.50f), V(0.30f, -1.45f, 1.62f));
static const plane NICK[] = { thru(V(-0.70f, -0.60f, -0.2f), V(-0.95f, -0.6f, 1.6f)), thru(V(0.75f, -0.60f, -0.1f), V(0.05f, -0.62f, 1.7f)), thru(V(0.1f, -0.50f, -0.86f), V(-0.4f, -0.86f, 1.66f)) };      // 上沿磕掉一口
static const plane BEHIND = thru(V(0.72f, 0.03f, -0.69f), V(2.10f, -0.6f, -0.95f));                           // 右边那面往里走一米就往左收：再往后的石头镜头只看得见一条边，立在右上角像片叶子
static const plane SILL = thru(V(0.14f, 1.0f, 0.62f), V(-0.8f, -6.05f, 2.0f));                              // 底下一级坎：往外多出来半米
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-1.56f, -2.0f, 1.66f));
static float ends(v3 p) { return std::fmax(out(p, LEFT) + 0.42f * (notches(p.y, 1.65f, 125) - 0.4f), -p.x - 2.12f - 0.34f * notches(p.y, 1.25f, 135)); }

static float broken(v3 p) {
	float g = std::fmin(std::fabs(out(p, CAPBED)) + 0.5f * sat(0.4f - p.x), std::fabs(inside(p, NICK, 3)));
	g = std::fmin(g, std::fabs(ends(p)) + 0.12f); g = std::fmin(g, std::fabs(out(p, RIGHT)) + 0.10f + 0.4f * step01(-2.4f, -3.2f, p.y));
	g = std::fmin(g, std::fabs(out(p, SILL)) + 0.15f);
	return sat(step01(0.60f, 0.08f, g) + 0.4f * step01(0.22f, 0.42f, gn(p * V(0.6f, 0.8f, 0.6f) + V(5, 0, 7), 95)));
}
static const shards S = shatter(V(0, -4.4f, 0.0f), V(4.0f, 6.4f, 4.0f), LAY, -7, {V(3.4f, 3.0f, 1.3f), V(0.36f, 0.28f, 0.26f), 0.050f, 5.0f, 0.16f, 0.14f}, 41, broken);
static float form(v3 z) {
	float d = smax(smax(out(z, FRONT), out(z, RIGHT), 0.03f), out(z, BEHIND), 0.06f);
	d = carve(d, smax(-out(z, SOCKET), out(z, OVER), 0.03f), 0.02f);                                               // 石柱走了以后留下的坑
	d = carve(d, smax(out(z, CAPBED), -out(z, FACET), 0.02f), 0.02f);
	d = std::fmin(d, smax(smax(out(z, FRONT) - 0.40f, out(z, SILL), 0.05f), smax(out(z, FACET) - 0.10f, out(z, SOCKET), 0.03f), 0.04f));
	d = carve(d, inside(z, NICK, 3), 0.02f);
	return smax(d, ends(z), 0.03f);
}
// 歪出去的石柱：自己的坐标里是直的，脚在崖根上，头往右歪十一度、往前歪一点
static const v3 FOOT = V(1.98f, -8.9f, 0.10f);
static inline v3 lie(v3 p) { return into(p, 0.05f, 0.045f, -0.185f); }
static const plane COL[] = { side(1.0f, 0.040f, 0.12f, 0.80f), side(-1.0f, 0.03f, 0.05f, 0.70f), side(0.12f, 0.045f, 1.0f, 1.00f), side(-0.60f, 0.05f, 0.80f, 1.02f), side(0.0f, 0.0f, -1.0f, 1.20f), side(0.87f, 0.17f, 0.46f, 0.78f) };
static float column(v3 q) {                                  // q：柱子自己的坐标，从脚往上
	float d = -9; for (const plane& k : COL) d = smax(d, out(q - V(0, 3.0f, 0), k), 0.03f);
	return smax(d, q.y - 5.72f + 0.62f * q.x + 0.12f * q.z, 0.03f);                                              // 顶上是一个往右塌的断口
}
static const shards S2 = shatter(V(0, 3.0f, 0), V(1.5f, 3.8f, 1.6f), V(0.12f, 1, 0.03f), 4, {V(2.6f, 2.9f, 2.8f), V(0.36f, 0.28f, 0.34f), 0.050f, 4.0f, 0.45f, 0.10f}, 58, [](v3 p) { return 0.75f * step01(0.45f, 0.02f, std::fabs(p.y - 5.6f + 0.6f * p.x)); });
static float pillar(v3 w) { v3 q = lie(w - FOOT); const float l = len(q - V(0, 3.0f, 0)) - 4.4f; return l > 0.3f ? l : cracked(q, S2, column) + 0.05f * chips(q * V(1, 0.7f, 1), 0.80f, 41); }
static const lumpq BITS[] = { knock({{0.98f, -5.55f, 1.98f}, {0.40f, 0.24f, 0.30f}, 0.5f, 0.15f, 0.25f, 17}), knock({{0.25f, -5.52f, 2.22f}, {0.24f, 0.15f, 0.20f}, -0.4f, 0.1f, -0.1f, 19}), knock({{1.50f, -5.78f, 2.05f}, {0.19f, 0.13f, 0.16f}, 1.1f, -0.2f, 0.3f, 23}),
	knock({{2.02f, -3.9f, -0.15f}, {0.30f, 0.22f, 0.34f}, 0.3f, 0.1f, 0.6f, 29}) };                         // 最后一块掉进缝里，卡住了
static const field& APART();                                 // 负的地方是柱子
static bool fallen(v3 p) { return APART().at(p) < 0; }
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { if (!fallen(p)) return p; n = lie(n); return lie(p - FOOT) + V(3.7f, -8.9f, 1.3f); }

static float base(v3 p) {
	v3 w = warped(p, 1.9f, 0.09f, 1);
	float gone = 0.34f * sat(1.5f * notches(p.x + 40.0f + 0.12f * gn(p * 1.3f, 12), 0.80f, 147) - 0.55f);
	float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float d = cracked(w, S, form);
	static const fan F1 = {-1.9f, 0.3f, 4, 1, 0.15f, 4.2f, 0.06f, 131};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, SHELF - 0.9f - p.y, F1);
	d += 0.08f * chips(p * V(1.0f, 0.55f, 1.0f), 1.20f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
	d = smin(d, pillar(w), 0.015f);
	d = smin(d, smax(p.y + 7.7f + 0.55f * std::fabs(p.x - 1.9f) + 0.25f * p.z, d - 0.6f, 0.1f), 0.10f);              // 柱脚跟崖脚的碎石埋在一起
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.015f * chips(p, 0.22f, 43), 0.010f);
	return d;
}
static float fresh(v3 p) {                                   // 新崩开的：大三角面、石柱原来贴着的那面
	float g = std::fmin(std::fmax(-out(p, FACET) - 0.05f, out(p, CAPBED)), std::fmax(-out(p, SOCKET) - 0.05f, out(p, OVER)));
	return fallen(p) ? 0.0f : step01(0.16f, 0.02f, g) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91));
}
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

static float palm(v3 p) { return step01(1.0f, 0.4f, len((p - V(0.40f, -2.05f, 1.35f)) * V(1.2f, 0.8f, 0.6f))); }           // 大斜面左上角：扫描上有个窝，长出几根像手指的东西，按平
#define LULL(p) (V(mix(0.35f, 1.0f, step01(-1.0f, -1.9f, (p).y)), step01(-0.72f, -1.15f, (p).y), 1) * mix(1.0f, 0.15f, palm(p)))                    // 台面要平，嘴上那条边要准：桥接在这儿
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -4.4f, V(60.5f, 3.5f, 0), V(48.4f, 5.6f, 0), V(47.0f, 5.0f, 0), 5.0f, 5.0f, 1.10f, 0.80f, 0.28f); return c; }
static const field& APART() { static const field f = whose([](v3 p) { const v3 w = warped(p, 1.9f, 0.09f, 1); return pillar(w) - cracked(w, S, form); }); return f; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.7f; SLIM = 0.16f;
	hew(BOX, {0.028f, 0.0105f, 2.6f, 500, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * step01(1.30f, 1.70f, std::fmax(p.z, p.x) + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 55.0f, 0.3f, 0.6f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(SHELF - p.y, 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

// 斜劈崖头（桥的右岸，四米宽、八米高）：整整一座厚崖，朝沟的这一面让一刀斜着劈进去，从沿口一直劈到沟底，底下全是空的。
// 劈面上只缺了一块：早年掉下去一个大石头，留下一个三角的窝。正面是一整面素的，一道竖缝把它分成一宽一窄，窄的那半往后错了一拃。
// 跟左岸那座（越往下越往外迈）正好顺着一个方向斜，两边一合，当中的空是斜的。
// 原点在路中线、走路的面上，左边 x = -2 是断口，上沿往外探 10 到 20 厘米，正好接上桥的头一块板。桥桩压在崖沿后头 0.3 到 2.2 米，那一截台面是平的。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-3.30f, -8.60f, -2.60f}, {2.66f, -0.44f, 3.05f}};
#include "cliff.hpp"
#define SIDE_U 0.45f
#include "scan.hpp"

static const v3 LAY = norm(V(0.150f, 1.0f, 0.04f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
// 一层一层：底在第几层（dot(LAY, p)）、前脸在哪儿。厚的三层，下头夹一道薄的往里抠
struct course { float s, z; };
static const course C_[] = { {-2.30f, 1.68f}, {-5.62f, 1.60f}, {-5.86f, 1.40f}, {-9.80f, 1.54f} };
static const plane CUT = thru(V(-0.935f, -0.355f, 0.10f), V(-2.12f, -1.12f, 0.0f));                                       // 那一刀
static const plane LOST_[] = { thru(V(-0.30f, 0.95f, 0.10f), V(-1.15f, -3.55f, 0)), thru(V(0.42f, -0.90f, 0.05f), V(-0.50f, -5.25f, 0)), thru(V(0.93f, 0.33f, -0.16f), V(-0.62f, -4.3f, 0)) };        // 掉下去的那块留下的窝
static const plane RIGHT = thru(V(0.93f, 0.03f, 0.36f), V(1.60f, -2.0f, 1.60f)), SLANT = thru(V(0.74f, 0.42f, 0.52f), V(0.95f, -2.62f, 1.40f));
static float ends(v3 p) { return std::fmax(out(p, RIGHT) + 0.40f * (notches(p.y + 0.4f, 1.55f, 225) - 0.4f), p.x - 2.12f - 0.34f * notches(p.y, 1.35f, 235)); }
static inline float joint(v3 p) { return p.x - 0.92f + 0.085f * (p.y + 4.0f) - 0.10f * p.z + 0.06f * gn(V(1.0f, p.y * 0.9f, p.z * 0.7f), 33) + 0.16f * (notches(p.y + 12.0f, 1.7f, 35) - 0.5f); }      // 那道竖缝
static float courses(v3 z) {
	const float s = dot(LAY, z), back = joint(z) > 0 ? 0.17f : 0.0f; float d = 9, hi = 0.2f;
	for (const course& c : C_) {
		const float lo = c.s + 0.05f * gn(V(z.x * 0.7f, z.z * 0.7f, c.s), 311), front = z.z - c.z + back + 0.05f * z.x + 0.035f * (z.y + 2.5f);
		d = std::fmin(d, smax(smax(s - hi - 0.02f, lo - s, 0.025f), front, 0.03f)); hi = c.s;
	}
	return d;
}
static float broken(v3 p) {
	float g = 9; for (const course& c : C_) g = std::fmin(g, std::fabs(dot(LAY, p) - c.s) + 0.22f);
	g = std::fmin(g, std::fabs(inside(p, LOST_, 3)) + 0.06f); g = std::fmin(g, std::fabs(ends(p)) + 0.12f); g = std::fmin(g, std::fabs(joint(p)) + 0.24f);
	return sat(step01(0.65f, 0.08f, g) + 0.4f * step01(0.22f, 0.42f, gn(p * V(0.6f, 0.8f, 0.6f) + V(3, 0, 1), 95)));
}
static const shards S = shatter(V(0, -4.4f, 0.0f), V(4.0f, 6.4f, 4.0f), LAY, 9, {V(3.6f, 2.8f, 1.6f), V(0.36f, 0.27f, 0.28f), 0.050f, 5.0f, 0.16f, 0.14f}, 67, broken);
static float form(v3 z) {
	float d = smax(courses(z), std::fmax(-2.16f - z.x, out(z, CUT) + 0.05f * gn(z * V(0.8f, 0.8f, 1.1f), 75)), 0.03f);
	d = carve(d, inside(z, LOST_, 3), 0.02f);
	d = carve(d, smax(-out(z, SLANT), dot(LAY, z) + 2.30f, 0.02f), 0.02f);                                         // 右边那只角斜着掉了一大片：不然右棱、层线、左断口框成一个方块
	return smax(d, ends(z), 0.03f);
}
static float base(v3 p) {
	v3 w = warped(p, 1.9f, 0.09f, 1);
	float gone = 0.34f * sat(1.5f * notches(p.x + 60.0f + 0.12f * gn(p * 1.3f, 12), 0.85f, 247) - 0.55f);
	float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float d = cracked(w, S, form);
	d = std::fmax(d, 0.030f - std::fabs(joint(w)) - 2.0f * step01(1.0f, 0.4f, p.z));
	d += 0.08f * chips(p * V(1.0f, 0.55f, 1.0f), 1.20f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
	return d;
}
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

#define LULL(p) V(mix(0.35f, 1.0f, step01(-1.0f, -1.9f, (p).y)) * mix(0.55f, 1.0f, step01(0.2f, 1.0f, (p).x)), step01(-0.72f, -1.15f, (p).y), 1)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -4.4f, V(25.6f, 5.3f, 0), V(38.5f, 5.0f, 0), V(47.0f, 5.0f, 0), 5.0f, 5.0f, 1.10f, 0.80f, 0.26f); return c; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.7f; SLIM = 0.16f;
	hew(BOX, {0.028f, 0.0105f, 2.6f, 500, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * step01(1.30f, 1.70f, std::fmax(p.z, -p.x) + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, -65.0f, 0.7f, 1.1f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return std::fmax(SHELF - p.y, 0.0f); }
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

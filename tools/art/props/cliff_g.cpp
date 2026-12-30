// 鹰嘴崖头（桥的右岸，四米宽、八米高）：上头两层硬石头往左探出去，像一张鸟嘴的上半边；底下两层软，掏进去一米半，黑到底；
// 再往下又鼓出来一大块，肩膀上搁着掉下来的几块，像下半边。左边的影子就是一张张着的嘴，正对断口。正面是一整面素的，只有一道斜的层。
// 原点在路中线、走路的面上，左边 x = -2 是断口，嘴尖往外探 10 到 20 厘米，正好接上桥的头一块板。桥桩压在崖沿后头 0.3 到 2.2 米，那一截台面是平的。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-3.30f, -8.60f, -2.60f}, {2.66f, -0.44f, 3.05f}};
#include "cliff.hpp"
#define SIDE_U 0.45f
#include "scan.hpp"

static const v3 LAY = norm(V(0.150f, 1.0f, 0.04f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
// 一层一层：底在第几层（dot(LAY, p)）、左边断在哪儿、断口往哪边歪、前脸在哪儿
struct course { float s, x, lean, z; };
static const course C_[] = { {-1.62f, -2.16f, -0.14f, 1.68f}, {-2.28f, -1.62f, -0.46f, 1.52f}, {-3.40f, -0.62f, -0.30f, 1.30f}, {-4.40f, -0.36f, 0.34f, 1.36f} };
static const plane BELLY[] = { thru(V(-0.36f, 1.0f, 0.46f), V(-1.4f, -4.95f, 1.4f)), thru(V(-0.985f, 0.12f, 0.14f), V(-1.98f, -6.0f, 0.5f)), thru(V(-0.06f, 0.10f, 0.99f), V(0.0f, -5.8f, 1.86f)) };      // 五米往下鼓出来的一大块
static const plane RIGHT = thru(V(0.93f, 0.03f, 0.36f), V(1.60f, -2.0f, 1.60f)), SLANT = thru(V(0.74f, 0.42f, 0.52f), V(0.95f, -2.62f, 1.40f));
static float ends(v3 p) { return std::fmax(out(p, RIGHT) + 0.40f * (notches(p.y + 0.4f, 1.55f, 225) - 0.4f), p.x - 2.12f - 0.34f * notches(p.y, 1.35f, 235)); }
static float courses(v3 z) {
	const float s = dot(LAY, z); float d = 9, hi = 0.2f;
	for (const course& c : C_) {
		const float lo = c.s + 0.03f * gn(V(z.x * 0.9f, z.z * 0.9f, c.s), 311), left = (c.x - z.x - c.lean * (s - 0.5f * (c.s + hi))) * 0.93f, front = z.z - c.z + 0.05f * z.x + 0.045f * (z.y + 2.5f);
		d = std::fmin(d, smax(smax(s - hi - 0.02f, lo - s, 0.025f), smax(left, front, 0.03f), 0.03f)); hi = c.s;
	}
	return d;
}
static float broken(v3 p) {
	float g = 9; for (const course& c : C_) g = std::fmin(g, std::hypot(std::fabs(dot(LAY, p) - c.s), std::fmax(p.x - c.x - 0.25f, 0.0f)) + 0.05f);
	g = std::fmin(g, std::fabs(inside(p, BELLY, 3)) + 0.10f); g = std::fmin(g, std::fabs(ends(p)) + 0.12f);
	return sat(step01(0.65f, 0.08f, g) + 0.4f * step01(0.22f, 0.42f, gn(p * V(0.6f, 0.8f, 0.6f) + V(3, 0, 1), 95)));
}
static float jaw(v3 p);
static const shards S = shatter(V(0, -4.4f, 0.0f), V(4.0f, 6.4f, 4.0f), LAY, 9, {V(3.6f, 2.8f, 1.6f), V(0.36f, 0.27f, 0.28f), 0.050f, 5.0f, 0.16f, 0.14f}, 67, [](v3 p) { return broken(p) * (1.0f - jaw(p)); });
static float form(v3 z) {
	float d = courses(z);
	d = std::fmin(d, smax(smax(dot(LAY, z) + 4.40f, z.z - 1.40f, 0.03f), -0.50f - z.x, 0.03f));
	d = carve(d, smax(-out(z, SLANT), dot(LAY, z) + 2.30f, 0.02f), 0.02f);                                         // 右边那只角斜着掉了一大片：不然右棱、层线、左断口框成一个方块
	d = smin(d, inside(z, BELLY, 3, 0.04f), 0.03f);
	return smax(d, ends(z), 0.03f);
}
static const lumpq BITS[] = { knock({{-1.30f, -4.98f, 1.10f}, {0.44f, 0.28f, 0.36f}, 0.4f, 0.10f, 0.30f, 87}), knock({{-0.62f, -5.12f, 1.52f}, {0.26f, 0.17f, 0.22f}, -0.5f, 0.12f, 0.1f, 89}), knock({{-1.72f, -5.06f, 0.55f}, {0.20f, 0.14f, 0.18f}, 0.9f, -0.1f, 0.25f, 93}) };

static float base(v3 p) {
	v3 w = warped(p, 1.9f, 0.09f, 1);
	float gone = 0.34f * sat(1.5f * notches(p.x + 60.0f + 0.12f * gn(p * 1.3f, 12), 0.85f, 247) - 0.55f);
	float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float d = cracked(w, S, form);
	static const fan F1 = {-1.2f, 0.9f, 4, 2, 0.15f, 2.6f, 0.06f, 231};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, -5.0f - p.y, F1);
	d += 0.08f * chips(p * V(1.0f, 0.55f, 1.0f), 1.20f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.015f * chips(p, 0.22f, 43), 0.010f);
	return d;
}
static float throat(v3 p) { return step01(0.0f, -0.35f, dot(LAY, p) + 2.05f) * step01(-0.55f, -0.1f, dot(LAY, p) + 4.75f) * step01(0.05f, -0.45f, p.x); }       // 嘴里头
static float fresh(v3 p) { return 0.7f * throat(p) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91)); }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

static float jaw(v3 p) { return step01(1.05f, 0.45f, len((p - V(-1.65f, -2.05f, 0.4f)) * V(0.9f, 1.2f, 0.15f))); }        // 嘴尖底下：扫描上这儿正好有个窝，长出一个像骷髅的疙瘩，按平
#define LULL(p) (V(mix(0.35f, 1.0f, step01(-1.0f, -1.9f, (p).y)), step01(-0.72f, -1.15f, (p).y), 1) * mix(1.0f, 0.12f, jaw(p)))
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
#define DEEP(p) (0.75f * throat(p) * step01(1.45f, 0.9f, (p).z))                                                        // 越往嘴里越黑
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

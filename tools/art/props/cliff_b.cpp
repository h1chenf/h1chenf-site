// 剥皮崖（人身后的崖，十二米宽、近十米高）：岩石一层一层贴着崖面长，从右边一层一层剥掉，剩下的边一级一级往左上退；顶也是从左往右两大级掉下来。
// 正中剥下来整整一大片，墙上留着一个跟它一样大的坑，那一片没碎，斜靠在坑底下，背后黑到底。
// 背光从右后来，照亮的是朝右的那几道断边和台阶的沿。原点在底面正中，y = 0 是地面，正面大约在 z = 0。
#include "core.hpp"
static const box BOX = {{-6.72f, -0.34f, -2.70f}, {6.72f, 10.05f, 2.20f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.165f, 1.0f, -0.05f));
static float bed(v3 p) { return dot(LAY, p) + 0.07f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.4f, 72); }

// 三层：里头的、中间的、最外头的，都往后仰一点
static const plane CORE = thru(V(0.07f, 0.100f, 0.99f), V(0.0f, 4.0f, -0.98f)), SKIN1 = thru(V(0.05f, 0.095f, 0.99f), V(0.0f, 4.0f, -0.36f)), SKIN2 = thru(V(0.03f, 0.085f, 0.99f), V(0.0f, 4.0f, 0.20f));
// 每层剩到哪儿：断边都朝右、往左上斜
static const plane EDGE1 = thru(V(0.94f, 0.33f, 0.10f), V(-0.75f, 4.0f, 0)), EDGE2 = thru(V(0.95f, 0.28f, 0.14f), V(-3.05f, 4.0f, 0));
static const plane UNDER2 = thru(V(0.25f, -0.96f, 0.10f), V(-4.2f, 1.35f, 0));                                  // 最外头那层底下也掉了一截，悬着
// 顶：两大级
static const plane LID0 = thru(V(0.24f, 1.0f, 0.22f), V(-3.6f, 9.25f, -0.6f)), LID1 = thru(V(0.17f, 1.0f, 0.20f), V(0.6f, 6.95f, -0.8f)), LID2 = thru(V(0.20f, 1.0f, 0.25f), V(4.2f, 4.75f, -0.8f));
static const plane STEP1 = thru(V(0.93f, 0.33f, 0.16f), V(-1.25f, 8.0f, 0)), STEP2 = thru(V(0.95f, 0.27f, 0.12f), V(2.95f, 5.8f, 0));
static float top(v3 p) { return std::fmin(smax(out(p, LID0), out(p, STEP1), 0.03f), std::fmin(smax(out(p, LID1), out(p, STEP2), 0.03f), out(p, LID2))); }
// 掉下来的那一片原来在的地方：六条边围着。坑和石板用同一圈边
static const plane RIM[] = { side(0.96f, 0.28f, 0, 1.42f), side(0.72f, -0.69f, 0, 1.86f), side(-0.20f, -0.98f, 0, 2.20f), side(-0.985f, -0.17f, 0, 1.30f), side(-0.84f, 0.54f, 0, 1.92f), side(0.36f, 0.93f, 0, 1.95f) };
static float rim(v3 p) { float r = -9; for (const plane& q : RIM) r = std::fmax(r, out(p, q)); return r; }
static const v3 HOLE = V(1.90f, 4.20f, 0.0f), FELL = V(2.35f, 1.50f, 0.72f);
static float hole(v3 z) { return smax(rim(z - HOLE), -(z.z + 1.56f + 0.10f * (z.y - 4.0f)), 0.02f); }
static const plane LEFT = thru(V(-0.93f, 0.02f, 0.36f), V(-5.58f, 4.0f, 0.10f)), RIGHT = thru(V(0.94f, 0.05f, 0.34f), V(5.50f, 3.0f, -0.70f));
static const lumpq BITS[] = { knock({{4.55f, 0.16f, 0.55f}, {0.62f, 0.36f, 0.45f}, 0.6f, 0.15f, 0.25f, 17}), knock({{0.02f, 0.06f, 0.85f}, {0.40f, 0.24f, 0.32f}, -0.4f, 0.1f, -0.2f, 19}),
	knock({{-0.62f, 7.36f, -1.05f}, {0.52f, 0.20f, 0.42f}, 0.5f, 0.10f, -0.62f, 53}), knock({{3.70f, 4.98f, -1.15f}, {0.40f, 0.17f, 0.36f}, -0.3f, 0.12f, -0.30f, 57}),
	knock({{3.92f, 0.02f, 1.22f}, {0.23f, 0.16f, 0.19f}, 1.1f, -0.1f, 0.3f, 27}), knock({{-1.75f, 0.02f, 0.62f}, {0.30f, 0.18f, 0.22f}, 0.3f, 0.2f, 0.1f, 35}) };

// 两头：往里折，后头那条边一级一级进进出出（最少伸过格线 5 厘米，跟旁边一块插得上）
static float sides(v3 p) { return std::fmax(std::fmax(out(p, LEFT) + 0.40f * (notches(p.y, 1.9f, 5) - 0.4f), out(p, RIGHT) + 0.36f * (notches(p.y + 0.6f, 1.6f, 9) - 0.4f)), std::fabs(p.x) - 6.10f - 0.40f * notches(p.y + (p.x > 0 ? 3.1f : 0.0f), 1.35f, 15)); }
static float broken(v3 p) {                                  // 断边、坑边、顶边碎；大面上不碎
	float g = std::fmin(std::fabs(out(p, EDGE1)) + 0.6f * std::fmax(out(p, SKIN1), 0.0f), std::fabs(out(p, EDGE2)) + 0.6f * std::fmax(out(p, SKIN2), 0.0f));
	g = std::fmin(g, std::fmin(std::fabs(rim(p - HOLE)), std::fabs(top(p))));
	g = std::fmin(g, std::fabs(sides(p)) + 0.15f);
	return sat(step01(0.95f, 0.10f, g) + 0.35f * step01(0.15f, 0.40f, gn(p * 0.45f + V(2, 0, 7), 95)));
}
static const shards S1 = shatter(V(0, 4.6f, 0), V(8.5f, 8.0f, 4.5f), LAY, 6, {V(3.4f, 3.0f, 1.1f), V(0.34f, 0.26f, 0.24f), 0.055f, 5.0f, 0.20f, 0.16f}, 313, broken);
static const shards S2 = shatter(V(0, 0, 0), V(3.0f, 3.0f, 1.0f), V(0.1f, 1, 0), 0, {V(2.2f, 1.6f, 0.6f), V(0.30f, 0.30f, 0.25f), 0.050f, 5.0f, 0.10f, 0.10f}, 329, [](v3 p) { return step01(0.6f, 0.05f, std::fabs(rim(p))); });

static float form(v3 z) {                                    // 没劈碎以前的大形
	float t = top(z);
	float d = smax(out(z, CORE), t, 0.04f);
	d = std::fmin(d, smax(smax(out(z, SKIN1), out(z, EDGE1), 0.02f), t + 0.30f, 0.04f));
	d = std::fmin(d, smax(smax(smax(out(z, SKIN2), out(z, EDGE2), 0.02f), t + 0.95f, 0.04f), out(z, UNDER2), 0.03f));
	return smax(carve(d, hole(z), 0.03f), sides(z), 0.03f);
}
static float base(v3 p) {
	v3 w = warped(p, 2.4f, 0.10f, 1);
	float d = cracked(w, S1, form);
	static const fan F1 = {-0.55f, 1.15f, 3, 1, 0.17f, 2.6f, 0.05f, 41}, F2 = {3.4f, 4.6f, 2, 1, 0.15f, 2.2f, 0.05f, 47};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, -out(w, LID1), F1) + fan_d(w.x, -out(w, LID2), F2);
	float y = bed(p);
	d += 0.07f * bell(y - 2.35f, 0.035f) * step01(-0.05f, 0.30f, gn(p * V(0.6f, 0.3f, 0.5f), 73)) + 0.06f * bell(y - 6.30f, 0.030f) * step01(0.0f, 0.30f, gn(p * V(0.6f, 0.3f, 0.5f) + V(5, 0, 0), 74));
	d += 0.10f * chips(p * V(0.9f, 0.6f, 0.9f), 1.55f, 21) + 0.08f * fbm(p * 0.5f, 2, 77);
	// 掉下来的那一片
	v3 q = into(w - FELL, 0.10f, -0.31f, 0.27f);
	if (len(q) < 3.6f) d = smin(d, cracked(q, S2, [](v3 z) { return smax(rim(z), std::fabs(z.z) - 0.29f - 0.045f * z.y, 0.03f); }) + 0.05f * chips(q, 0.70f, 41), 0.012f);
	for (const lumpq& b : BITS) d = smin(d, lump_d(p, b, 0.015f) + 0.020f * chips(p, 0.22f, 43), 0.012f);
	// 脚下的土坡，埋住接头
	float foot = p.y - 0.02f - 0.50f * step01(1.3f, -0.9f, p.z) - 0.09f * gn(p * V(0.6f, 0, 0.6f), 61) - 0.03f * gn(p * V(2.6f, 0, 2.6f), 62);
	return smin(d, foot * 0.85f, 0.07f);
}
static float fresh(v3 p) { return step01(0.10f, -0.05f, hole(p)) * step01(-0.75f, 0.0f, gn(p * 0.7f, 91)); }
// 一层比一层浅：最外头那层晒了几百年，结了黑垢；剥开的里子浅；新掉那一片的坑最浅
static float shade(v3 p) {
	float w = 0.10f * gn(p * 1.1f, 97) + 0.03f * gn(p * 5.0f, 98), mid = step01(-0.05f, 0.05f, out(p, EDGE2) + w), in = step01(-0.05f, 0.05f, out(p, EDGE1) + w);
	return mix(mix(0.62f, 0.95f, mid), 1.30f, in) * mix(1.0f, 1.25f, fresh(p));
}
#define SHADE(p) shade(p)
static float zone(v3 p) { return 0.06f + 0.94f * step01(0.06f, 0.30f, gn(V(p.x * 0.6f, p.y * 0.08f, p.z * 0.3f + 5.0f), 87)); }

static const coat& MAIN() { static const coat c("marble_cliff_03", 0.90f, 1.0f, -7.0f, 1.0f, 3.2f); return c; }
#include "dress.hpp"
extern "C" void prepare() {
	quarry(BOX, {0.036f, 0.0130f, 1.6f, 420, 0.0012f, 0.120f, 2.0f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.9f * fresh(p)) * zone(p) * step01(0.4f, 1.2f, p.y) * step01(0.15f, -0.25f, p.z - 0.1f * (4.0f - p.y)); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.1f, -30.0f, 0.4f, 0.9f, 0.8f, 0.3f); return c; }
static const float TONE = 1.0f;
static float lip(v3 p) { return std::fmax(-top(p), 0.0f); }
static float wetfoot(v3 p) { return step01(0.55f, 0.10f, p.y + 0.2f * gn(p * 1.3f, 233)); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

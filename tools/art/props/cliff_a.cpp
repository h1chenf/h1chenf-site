// 探头崖（路底下的崖，八米宽）：左边一整块大斜板往前探，板上冲出一簇大雨沟；右半边底下掉空了一大块，只剩上沿一道石檐悬着，
// 掉下来的一块卡在缺口底下的台子上。背光从右后来，照亮的是大板右边那道立棱和檐口。
// 台面 y = -0.60，z 到 1.55 为止是平的（路压在上头），再往前是崖口。
#include "core.hpp"
#define FLOOR_Y -8.60f
static const box BOX = {{-4.62f, -8.60f, -1.70f}, {4.62f, -0.44f, 3.00f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.160f, 1.0f, 0.06f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }     // 层理往右低

// 左边的大板：正面、右边那道立面
static const plane SLAB[] = { thru(V(-0.17f, 0.075f, 0.983f), V(-4.0f, -0.6f, 1.58f)), thru(V(0.955f, 0.150f, 0.25f), V(0.85f, -0.6f, 2.30f)) };
static const plane BACK = thru(V(-0.13f, -0.025f, 0.99f), V(1.0f, -0.6f, 1.50f));                      // 右边：退进去一截
// 掉空的那一大块：上头是层理面，左边、后头是节理面，底下是台子
static const plane GAP[] = {
	thru(V(0.150f, 1.0f, 0.22f), V(2.5f, -1.30f, 1.5f)), thru(V(-0.97f, -0.20f, 0.05f), V(1.50f, -2.5f, 1.2f)),
	thru(V(0.10f, 0.05f, -1.0f), V(2.6f, -2.3f, -0.35f)), thru(V(-0.06f, -1.0f, -0.17f), V(2.6f, -3.35f, 1.5f)) };
static const plane GAP2[] = { thru(V(-0.72f, 1.0f, 0.10f), V(3.35f, -1.18f, 1.5f)), thru(V(-0.90f, -0.35f, 0.0f), V(2.75f, -2.0f, 1.2f)), thru(V(0.0f, 0.1f, -1.0f), V(3.2f, -2.2f, 0.62f)), thru(V(0.0f, -1.0f, -0.1f), V(3.0f, -2.9f, 1.2f)) };
// 底下那道坎以下，左边又剥掉一层：上头齐着坎，右边是一道斜的竖缝
static const plane PEEL[] = { thru(V(0.98f, -0.20f, 0.05f), V(-0.55f, -5.6f, 1.6f)), thru(V(0.10f, 0.05f, -1.0f), V(-2.4f, -6.0f, 1.62f)), thru(V(0.16f, 1.0f, 0.0f), V(-2.0f, -4.72f, 1.6f)) };
// 上沿磕掉的两口
static const plane BITE1[] = { thru(V(-0.80f, -0.45f, -0.10f), V(-1.02f, -0.6f, 1.6f)), thru(V(0.78f, -0.55f, -0.2f), V(-0.30f, -0.6f, 1.7f)), thru(V(0.0f, -0.62f, -0.78f), V(-0.7f, -0.95f, 1.80f)) };
static const plane BITE2[] = { thru(V(-0.85f, -0.35f, -0.2f), V(2.15f, -0.6f, 1.6f)), thru(V(0.55f, -0.75f, -0.3f), V(3.10f, -0.62f, 1.7f)), thru(V(0.1f, -0.45f, -0.89f), V(2.6f, -0.82f, 1.62f)) };
// 两头往里折成缝，后头那条边一级一级进进出出，跟旁边一块插得上
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.56f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.58f, -2.0f, 1.70f));

static float sides(v3 p) { return std::fmax(std::fmax(out(p, LEFT) + 0.42f * (notches(p.y, 1.75f, 25) - 0.4f), out(p, RIGHT) + 0.40f * (notches(p.y + 0.6f, 1.45f, 29) - 0.4f)), std::fabs(p.x) - 4.12f - 0.34f * notches(p.y + (p.x > 0 ? 3.1f : 0.0f), 1.3f, 35)); }
static const lumpq FALLEN = knock({{2.95f, -2.86f, 1.18f}, {0.66f, 0.40f, 0.46f}, 0.35f, 0.18f, -0.50f, 11});
static const lumpq SMALL[] = { knock({{2.02f, -3.20f, 1.42f}, {0.25f, 0.17f, 0.22f}, -0.5f, 0.1f, 0.3f, 23}), knock({{3.42f, -3.42f, 1.45f}, {0.21f, 0.14f, 0.18f}, 0.9f, -0.2f, 0.1f, 29}), knock({{2.36f, -3.25f, 1.72f}, {0.12f, 0.09f, 0.11f}, 0.2f, 0.3f, -0.2f, 37}) };

// 碎的地方：缺口的边、崖口、坎。大面上基本不碎
static float broken(v3 p) {
	float g = std::fmin(std::fabs(inside(p, GAP, 4)), std::fmin(std::fabs(inside(p, GAP2, 4)), std::fabs(inside(p, PEEL, 3))));
	g = std::fmin(g, std::fmin(std::fabs(inside(p, BITE2, 3)), std::fabs(inside(p, BITE1, 3))));
	g = std::fmin(g, std::fabs(sides(p)) + 0.12f);
	g = std::fmin(g, std::fabs(out(p, SLAB[1])) + 0.20f);
	return sat(step01(0.70f, 0.10f, g) + 0.5f * step01(0.20f, 0.42f, gn(p * V(0.55f, 0.8f, 0.55f) + V(2, 0, 7), 95)));
}
static const shards S = shatter(V(0, -4.4f, 0.4f), V(6.5f, 6.4f, 3.6f), LAY, -8, {V(3.6f, 3.0f, 1.2f), V(0.38f, 0.30f, 0.26f), 0.050f, 5.0f, 0.16f, 0.14f}, 3, broken);
static float form(v3 z) {
	float a = smax(out(z, SLAB[0]), out(z, SLAB[1]), 0.02f), b = out(z, BACK);
	b = carve(b, inside(z, GAP, 4), 0.02f);
	b = carve(b, inside(z, GAP2, 4), 0.02f);
	float d = std::fmin(a, b);
	d = carve(d, inside(z, PEEL, 3), 0.02f);
	d = carve(d, inside(z, BITE1, 3), 0.02f);
	d = carve(d, inside(z, BITE2, 3), 0.02f);
	return smax(d, sides(z), 0.03f);
}
static float base(v3 p) {
	v3 w = warped(p, 1.9f, 0.10f, 1);
	// 崖口往外低一点，雨往外淌；路压不到的那一条，上沿一截一截地崩掉了，高高低低
	float gone = 0.36f * sat(1.5f * notches(p.x + 20.0f + 0.12f * gn(p * 1.3f, 12), 0.92f, 47) - 0.55f);
	float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.12f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
	float below = SHELF - p.y;
	float d = cracked(w, S, form);
	static const fan F1 = {-3.40f, -1.30f, 5, 2, 0.20f, 5.0f, 0.05f, 31};
	if (d < 0.8f && d > -0.8f) d += fan_d(w.x, below, F1);
	float y = bed(p);
	d += 0.20f * step01(-5.02f, -5.10f, y) * step01(-6.9f, -5.3f, y) * step01(-0.35f, 0.15f, gn(p * V(0.45f, 0.2f, 0.4f) + V(3, 0, 0), 75));              // 底下一级坎，坎下头缩进去
	d += 0.09f * chips(p * V(1.0f, 0.55f, 1.0f), 1.30f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);                                                       // 面自己的高低：一片一片大的斜面接着
	d = smax(d, top, 0.035f);
	d = smin(d, lump_d(w, FALLEN, 0.02f) + 0.03f * chips(p, 0.45f, 41), 0.012f);
	for (const lumpq& q : SMALL) d = smin(d, lump_d(p, q) + 0.012f * chips(p, 0.20f, 43), 0.010f);
	return d;
}
// 新崩开的：缺口里头、剥掉的那片
static float fresh(v3 p) {
	float g = std::fmin(inside(p, GAP, 4), inside(p, GAP2, 4)), k = std::fmin(g, inside(p, PEEL, 3) + 0.02f);
	return step01(0.16f, 0.02f, k) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91));
}
// 雨从哪几条道上往下冲：别处的面留着歇眼
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }

#define LULL(p) V(1, step01(-0.72f, -1.15f, (p).y), 1)                                                            // 台面是压路的，不许起伏
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -4.5f, V(24.6f, 4.7f, 0), V(31.5f, 4.6f, 0), V(34.0f, 5.0f, 0), 6.5f, 6.0f, 1.15f, 0.80f, 0.30f); return c; }
extern "C" void prepare() {
	SHUT = 0.15f; EDGE = 0.7f;
	hew(BOX, {0.030f, 0.0110f, 3.0f, 500, 0.0011f, 0.100f, 1.5f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * step01(1.30f, 1.70f, p.z + 4.0f * step01(-0.75f, -1.6f, p.y)) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 20.0f, 0, 0, 0.8f, 0.3f); return c; }
static const float TONE = 0.66f;
static float lip(v3 p) {                                      // 水从崖口往下挂；缺口底下那个台子的边又是一道
	float s = SHELF - p.y;
	if (inside(p, GAP, 4) < 0.25f || (p.x > 1.7f && p.y < -1.3f)) s = p.y < -3.35f ? -3.35f - p.y : 99.0f;
	return std::fmax(s, 0.0f);
}
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

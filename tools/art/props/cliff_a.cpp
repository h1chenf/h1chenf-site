// 探头崖（路底下的崖，八米宽）：左边一整块大斜板往前探，板上冲出一簇大雨沟；右半边底下掉空了一大块，只剩上沿一道石檐悬着，
// 掉下来的一块卡在缺口底下的台子上。背光从右后来，照亮的是大板右边那道立棱和檐口。
// 台面 y = -0.60，z 到 1.55 为止是平的（路压在上头），再往前是崖口。
#include "core.hpp"
static const box BOX = {{-4.24f, -8.60f, -1.70f}, {4.24f, -0.44f, 3.00f}};
#include "cliff.hpp"

static const v3 LAY = norm(V(0.160f, 1.0f, 0.06f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }     // 层理往右低
static const jointed BIG = grain(LAY, -8, V(1.25f, 0.80f, 0.90f), V(0.15f, 0.10f, 0.045f), 3), MID = grain(LAY, -8, V(0.42f, 0.27f, 0.36f), V(0.055f, 0.045f, 0.016f), 4);

// 左边的大板：正面、右边那道立面
static const plane SLAB[] = { thru(V(-0.17f, 0.075f, 0.983f), V(-4.0f, -0.6f, 1.58f)), thru(V(0.955f, 0.150f, 0.25f), V(0.85f, -0.6f, 2.30f)) };
static const plane BACK = thru(V(-0.13f, -0.025f, 0.99f), V(1.0f, -0.6f, 1.50f));                      // 右边：退进去一截
// 掉空的那一大块：上头是层理面，左边、后头是节理面，底下是台子
static const plane GAP[] = {
	thru(V(0.150f, 1.0f, 0.10f), V(2.5f, -1.42f, 1.5f)), thru(V(-0.97f, -0.13f, 0.05f), V(1.62f, -2.5f, 1.2f)),
	thru(V(0.10f, 0.12f, -1.0f), V(2.6f, -2.3f, 0.35f)), thru(V(-0.06f, -1.0f, -0.17f), V(2.6f, -3.25f, 1.5f)) };
static const plane GAP2[] = { thru(V(-0.72f, 1.0f, 0.10f), V(3.35f, -1.18f, 1.5f)), thru(V(-0.90f, -0.35f, 0.0f), V(2.75f, -2.0f, 1.2f)), thru(V(0.0f, 0.1f, -1.0f), V(3.2f, -2.2f, 0.62f)), thru(V(0.0f, -1.0f, -0.1f), V(3.0f, -2.9f, 1.2f)) };
// 左下角剥掉的一片，薄薄一层：上头是弧的
static float flake(v3 p) {
	float r = std::sqrt(sqr((p.x + 2.3f) / 1.45f) + sqr((p.y + 6.6f) / 2.05f)) - 1.0f;
	return std::fmax(std::fmax(r * 1.2f, out(p, thru(V(0.14f, 0.10f, -1.0f), V(-2.4f, -5.6f, 1.70f)))), out(p, thru(V(0.98f, -0.12f, 0.0f), V(-0.95f, -5.6f, 1.6f))));
}
// 上沿磕掉的两口
static const plane BITE1[] = { thru(V(-0.80f, -0.45f, -0.10f), V(-1.02f, -0.6f, 1.6f)), thru(V(0.78f, -0.55f, -0.2f), V(-0.30f, -0.6f, 1.7f)), thru(V(0.0f, -0.62f, -0.78f), V(-0.7f, -0.95f, 1.80f)) };
static const plane BITE2[] = { thru(V(-0.85f, -0.35f, -0.2f), V(2.15f, -0.6f, 1.6f)), thru(V(0.55f, -0.75f, -0.3f), V(3.10f, -0.62f, 1.7f)), thru(V(0.1f, -0.45f, -0.89f), V(2.6f, -0.82f, 1.62f)) };
// 两头往里折成缝
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.60f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.62f, -2.0f, 1.80f));

static const lumpq FALLEN = knock({{2.95f, -2.86f, 1.18f}, {0.66f, 0.40f, 0.46f}, 0.35f, 0.18f, -0.50f, 11});
static const lumpq SMALL[] = { knock({{2.02f, -3.20f, 1.42f}, {0.25f, 0.17f, 0.22f}, -0.5f, 0.1f, 0.3f, 23}), knock({{3.62f, -3.42f, 1.55f}, {0.21f, 0.14f, 0.18f}, 0.9f, -0.2f, 0.1f, 29}), knock({{2.36f, -3.25f, 1.72f}, {0.12f, 0.09f, 0.11f}, 0.2f, 0.3f, -0.2f, 37}) };

static float base(v3 p) {
	v3 w = warped(p, 1.9f, 0.10f, 1);
	block B = jog(p, BIG), M = jog(p, MID);
	v3 z = w + B.slip + M.slip;
	float top = p.y - SHELF - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) - 0.10f * step01(1.62f, 2.5f, p.z);         // 崖口往外低一点，雨往外淌
	float below = SHELF - p.y;
	float a = smax(out(z, SLAB[0]), out(z, SLAB[1]), 0.03f);
	if (a < 0.8f && a > -0.8f) {
		static const fan F1 = {-3.40f, -1.30f, 5, 2, 0.34f, 5.0f, 0.05f, 31};
		a += fan_d(w.x, below, F1);
	}
	float b = out(z, BACK);
	b = carve(b, inside(z, GAP, 4), 0.03f);
	b = carve(b, inside(z, GAP2, 4), 0.03f);
	float d = smin(a, b, 0.03f);
	d = carve(d, flake(z), 0.02f);
	d = carve(d, inside(z, BITE1, 3), 0.02f);
	d = carve(d, inside(z, BITE2, 3), 0.02f);
	// 两道层：上头那道细，底下那道是一级坎，坎下头缩进去
	float y = bed(p);
	d += 0.055f * bell(y + 2.62f, 0.035f) * step01(-0.10f, 0.25f, gn(p * V(0.9f, 0.3f, 0.5f), 73));
	d += 0.20f * step01(-5.02f, -5.10f, y) * step01(-6.9f, -5.3f, y) * step01(-0.35f, 0.15f, gn(p * V(0.45f, 0.2f, 0.4f) + V(3, 0, 0), 75));
	// 面自己的高低：一片一片大的斜面接着，不是平的
	d += 0.11f * chips(p * V(1.0f, 0.55f, 1.0f), 1.30f, 21) + 0.05f * fbm(p * 0.62f, 2, 77);
	d = smax(d, top, 0.035f);
	d = smax(d, out(z, LEFT), 0.03f);
	d = smax(d, out(z, RIGHT), 0.03f);
	d = smin(d, lump_d(w, FALLEN, 0.02f) + 0.03f * facets(p, 0.30f, 41), 0.015f);
	for (const lumpq& q : SMALL) d = smin(d, lump_d(p, q) + 0.012f * facets(p, 0.13f, 43), 0.012f);
	return d;
}
// 新崩开的：缺口里头、剥掉的那片
static float fresh(v3 p) {
	float g = std::fmin(inside(p, GAP, 4), inside(p, GAP2, 4)), k = std::fmin(g, flake(p) + 0.02f);
	return step01(0.16f, 0.02f, k) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91));
}

extern "C" void prepare() {
	auto any = [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.80f * fresh(p)) * step01(1.30f, 1.70f, p.z + 4.0f * step01(-0.75f, -1.6f, p.y)); };
	fill(G, BOX.lo, BOX.hi, cellof(0.020f), [](v3 p) { return base(p); }, 1.4f);
	erode(G, 60000, 260, 0.0006f, 0.075f, 1.2f, 0.55f, 1, any);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = { {norm(V(0.965f, 0.19f, 0.10f)), -1.92f, 0.10f, 1.0f, 141}, };
static const seam SEAM[] = {{-2.62f, 0.05f, 0.05f, 171}};
static const float LOW = 0.26f;
#define FOOT(p) ((p).y + 9.0f)
static const inkline INK[] = { {1, -0.40f, 0.30f, -0.70f, -5.6f, 1}, {1, -2.20f, 0.10f, -0.70f, -3.4f, 2} };
static float crown(v3 p) { return step01(-1.5f, -0.6f, p.y) * 0.8f; }
static float sore(v3 p) { return 0.2f; }
static const float FILM = 1.0f, PITS = 0.4f;
#include "limestone.hpp"
#include "kernels.hpp"
#include "peek.hpp"

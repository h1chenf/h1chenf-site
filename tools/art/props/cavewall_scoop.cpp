// 洞壁·贝壳窝：水泡过的地方磨圆了、一窝一窝地凹进去，三道老水位咬出横槽；水没到过的上头还是崩开的方棱石头，
// 斜着裂开一道缝，光从那儿漏下来，水也从那儿渗下来。四米宽五米高，两头往里折成竖缝。
#include "core.hpp"
static const box BOX = {{-2.24f, -0.34f, -1.36f}, {2.24f, 5.36f, 0.66f}};
#include "erode.hpp"
#include "cave.hpp"

static const float DIP = -0.120f;                                                  // 这一带岩层左低右高
static float bed(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }

// 三道横槽：槽顶多高（水是平的，槽也是平的，不跟岩层走）、多高、多深、从哪儿到哪儿、有几处断开
struct groove { float y, tall, deep, x0, x1; int seed; };
static const groove GROOVE[] = {{0.74f, 0.46f, 0.40f, -2.6f, 2.6f, 1}, {1.68f, 0.62f, 0.46f, -2.6f, 0.95f, 2}, {2.96f, 0.40f, 0.22f, -0.55f, 2.6f, 3}};
static float grooves(float x, float y) {
	float r = 0;
	for (const groove& g : GROOVE) {
		float on = step01(g.x0 - 0.02f, g.x0 + 0.5f, x) * step01(g.x1 + 0.02f, g.x1 - 0.5f, x) * (0.72f + 0.55f * gn(V(x * 0.9f, 0.4f, g.seed * 3.1f), 21));
		float top = g.y + 0.018f * gn(V(x * 2.6f, 0.2f, g.seed * 1.7f), 22);
		r = std::fmax(r, g.deep * on * notch(top - y, g.tall * (0.8f + 0.5f * gn(V(x * 0.7f, 0.9f, g.seed * 2.3f), 23))));
	}
	return r;
}
// 上头那道漏光的裂缝：从左边水线上头斜着上去，中间宽两头尖，里头拐一下，看不穿
static float gash(v3 p, float* wide_ = nullptr) {
	float s = (p.x + 1.15f) * 0.80f + (p.y - 3.30f) * 0.60f;                        // 顺着缝走了多远
	float off = -(p.x + 1.15f) * 0.60f + (p.y - 3.30f) * 0.80f + 0.10f * gn(V(s * 1.3f, 0.3f, 0.8f), 31) + 0.045f * gn(V(s * 4.1f, 0.3f, 0.8f), 32) - 0.16f * p.z;
	float wide = 0.17f * step01(-0.25f, 0.55f, s) * step01(3.15f, 1.7f, s) * (0.72f + 0.6f * gn(V(s * 1.9f, 1.3f, 0.2f), 33)) + 0.012f;
	if (wide_) *wide_ = wide;
	return std::fabs(off) - wide;
}
static const float FLOOD = 3.02f;                                                  // 水到过这儿
static float face(v3 p) {
	float x = p.x, y = p.y;
	float up = step01(FLOOD - 0.10f, FLOOD + 0.35f, y + 0.12f * gn(V(x * 1.1f, 0.6f, 0.1f), 11));                 // 1 = 水没泡过的
	// 大形：底下一条石脚，中间一道斜着上去的半圆水道，上头往外探
	float f = 0.10f * step01(0.75f, 0.0f, y) + 0.06f * gn(V(x * 0.55f, y * 0.45f, 0.2f), 12);
	float tube = (y - 2.18f - 0.24f * x) / 0.62f;                                     // 半圆的水道
	f -= 0.30f * std::sqrt(std::fmax(0.0f, 1.0f - tube * tube)) * step01(-2.3f, -0.9f, x) * step01(2.9f, 1.4f, x);
	f += 0.26f * step01(2.9f, 4.6f, y);
	f -= grooves(x, y);
	// 磨出来的：先是半米一窝的大窝，再是一拃一窝的贝壳窝，只在槽底下和水道的下半边
	float big = scoop(x + 0.3f * y, y, 0.78f, 41), here = sat(std::fmax(std::fmax(bell(y - 1.16f, 0.30f), 0.8f * bell(tube + 0.62f, 0.42f)), 0.7f * bell(y - 0.30f, 0.22f)) * 1.5f - 0.25f + 0.55f * gn(V(x * 0.9f, y * 0.9f, 0.6f), 42));
	float flat = 1.0f - up;
	f -= flat * (0.125f * big + 0.070f * here * scoop(x, y + 0.05f * x, 0.23f, 43));
	// 没泡过的：崩开的方棱
	shard s = shards(x, bed(p), -3.4f, 2.0f, 2.6f, 6.4f, 6, 57, -0.22f, -DIP, [](float cx, float cy, float a, float b) { return step01(2.0f, 0.7f, std::fmin(a, b)) * 0.95f + 0.05f; });
	f += up * (0.06f + shard_out(s, x, bed(p), 0.34f, 0.20f, 0.22f, 0.045f) - thin_beds(bed(p), x, 4.36f, 4.60f, 0.14f, 58));
	// 裂缝底下渗水冲出来的几道沟
	float drip = std::fabs(gn(V(x * 5.2f + 0.5f * gn(V(x, y * 1.4f, 0), 52), y * 0.35f, 0.4f), 53));
	f -= 0.030f * bell(x + 0.72f - 0.06f * y, 0.55f) * step01(3.4f, 2.6f, y) * step01(0.35f, 1.2f, y) * sqr(1.0f - sat(drip * 2.6f));
	// 两头折进去
	float e = std::fabs(x) + 0.09f * gn(V(x, y * 1.2f, 0.7f), 61) + 0.05f * gn(V(x, y * 3.4f, 0.7f), 62);
	f -= 1.15f * sqr(step01(1.62f, 2.12f, e)) + 0.10f * step01(1.2f, 1.7f, e);
	return f;
}
static float shape(v3 p) {
	v3 w = p + V(gn(p * 1.1f, 1), 0.3f * gn(p * 1.1f + V(31, 0, 0), 2), 0) * 0.05f;
	float d = (w.z - face(w)) * 0.62f;
	float up = step01(FLOOD, FLOOD + 0.4f, p.y);
	d += 0.018f * up * facets(p, 0.30f, 71);
	d = smax(d, -gash(p) * 0.9f, 0.03f);
	d = smax(d, p.y - 5.04f - 0.10f * p.x * 0.6f + 0.14f * facets(p * V(1, 0.4f, 1), 0.7f, 72), 0.05f);
	d = std::fmax(d, std::fabs(p.x) - 2.15f);
	d = std::fmax(d, -1.26f - p.z);
	// 脚下的泥
	float foot = p.y - 0.08f + 0.44f * step01(-0.05f, 0.42f, p.z + 0.16f * gn(V(p.x * 1.1f, 0.3f, 0.6f), 65)) - 0.05f * gn(p * 1.7f, 63) - 0.02f * gn(p * 5.1f, 64);
	d = smin(d, std::fmax(foot, std::fabs(p.x) - 2.05f), 0.08f);
	static const fallen F[] = {{{-1.18f, 0.03f, 0.34f}, {0.34f, 0.15f, 0.17f}, 0.25f, 0.10f, 0.14f, 1, 0.018f}, {{-0.70f, 0.01f, 0.45f}, {0.13f, 0.09f, 0.10f}, 0.9f, 0.10f, 0.20f, 2, 0.014f}, {{1.42f, 0.04f, 0.32f}, {0.20f, 0.17f, 0.15f}, -0.5f, 0.15f, -0.25f, 3, 0.016f}};
	for (const fallen& k : F) d = smin(d, fallen_d(p, k), 0.015f);
	return d;
}
extern "C" void prepare() {
	const float c = QUICK ? 0.026f : 0.016f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.004f * gn(p * 11.0f, 81); }, 2.2f);
	if (!DRY) erode(G, QUICK ? 9000 : 20000, 300, 0.0008f, 0.055f, 1.10f, 0.45f, 1, [](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * step01(FLOOD - 0.4f, FLOOD + 0.5f, p.y); });
	redistance(G, 6);
	keep_big(G);
	redistance(G, 3);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float dryland(v3 p) { return step01(FLOOD - 0.02f, FLOOD + 0.22f, p.y + 0.10f * gn(V(p.x * 1.1f, 0.6f, 0.1f), 11)); }      // 水没到过的
static float fresh(v3 p) { return dryland(p) * step01(0.12f, 0.30f, gn(p * 0.9f + V(0, 9, 4), 91)) * step01(0.75f, 0.35f, std::fabs(gash(p))); }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 0.90f, 0.05f, 0.9f, 141}, {norm(V(0.80f, 0.55f, 0.1f)), 3.05f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{2.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.16f;
// 裂缝底头渗下来的水，挂出一道宽的两道细的
static const inkline INK[] = {{1, -0.86f, 0.11f, 3.42f, 1.00f, 1}, {1, -0.60f, 0.035f, 3.60f, 2.1f, 2}, {1, -1.10f, 0.030f, 3.20f, 2.3f, 3}, {1, 0.42f, 0.05f, 4.50f, 3.15f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float dry(v3 p, float flow) { return 0.55f * dryland(p); }
static float polish(v3 p) { return 0.85f * (1.0f - dryland(p)); }
static float flood(v3 p) { return 1.0f - dryland(p); }
static float gloom(v3 p) { return step01(-0.35f, -0.95f, p.z) * step01(1.9f, 1.6f, std::fabs(p.x)) * step01(0.05f, -0.02f, gash(p) - 0.06f) * 0.9f; }
#define FLOOD_Y FLOOD
static const float FILM = 1.0f;
static const float PITS = 0.3f;
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

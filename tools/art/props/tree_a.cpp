// 枯树：五股粗细不一的线拧成一根，从根到散开转了半圈多；半腰裂得能看穿；到上头各走各的：一股往左伸出去老远，一股往上，一股断在右边，断茬朝天。
// 皮只剩根上那三成，翘着边；上头是光的，银灰，一丝一丝的。常年的风从右往左，枝梢都往左甩、往上勾。
#include "core.hpp"
static const box BOX = {{-3.05f, -0.16f, -0.95f}, {1.45f, 5.05f, 0.95f}};
#include "tubes.hpp"

static int MAIN = 0;                                             // 前头这几股是主干和根，后头都是枝
static int plant() {
	const float thin = 0.044f;
	thread({{0.74f, -0.14f, 0.34f, 0.045f}, {0.40f, 0.02f, 0.22f, 0.095f}, {0.18f, 0.28f, 0.10f, 0.145f}, {0.13f, 0.68f, 0.06f, 0.132f}, {0.05f, 1.12f, 0.09f, 0.122f}, {-0.12f, 1.58f, 0.09f, 0.116f}, {-0.31f, 2.03f, 0.03f, 0.110f}, {-0.46f, 2.42f, -0.03f, 0.100f},
		{-0.80f, 2.80f, -0.10f, 0.084f}, {-1.18f, 2.98f, -0.06f, 0.068f}, {-1.52f, 3.34f, 0.05f, 0.054f}, {-1.94f, 3.38f, 0.12f, 0.041f}, {-2.28f, 3.66f, 0.06f, 0.028f}, {-2.62f, 3.56f, 0.00f, 0.015f}}, 0.030f, false, thin, 1);
	thread({{-0.92f, -0.13f, 0.14f, 0.040f}, {-0.50f, 0.03f, 0.10f, 0.080f}, {-0.25f, 0.32f, 0.05f, 0.115f}, {-0.26f, 0.78f, 0.02f, 0.103f}, {-0.31f, 1.24f, -0.05f, 0.095f}, {-0.27f, 1.70f, -0.10f, 0.090f}, {-0.18f, 2.12f, -0.09f, 0.086f}, {-0.12f, 2.58f, -0.03f, 0.079f},
		{-0.20f, 3.04f, 0.05f, 0.067f}, {-0.04f, 3.46f, 0.10f, 0.054f}, {-0.16f, 3.88f, 0.08f, 0.040f}, {0.05f, 4.24f, 0.04f, 0.026f}, {-0.05f, 4.62f, 0.02f, 0.012f}}, 0.030f, false, thin, 2);
	thread({{0.42f, -0.13f, -0.52f, 0.040f}, {0.28f, 0.05f, -0.26f, 0.080f}, {0.25f, 0.40f, -0.12f, 0.098f}, {0.27f, 0.86f, -0.06f, 0.090f}, {0.20f, 1.30f, -0.05f, 0.083f}, {0.05f, 1.74f, -0.02f, 0.080f}, {-0.10f, 2.12f, 0.08f, 0.077f}, {-0.04f, 2.46f, 0.14f, 0.072f},
		{0.20f, 2.76f, 0.15f, 0.066f}, {0.52f, 2.94f, 0.10f, 0.059f}, {0.84f, 3.20f, 0.08f, 0.054f}}, 0.026f, true, 0.010f, 3);
	thread({{0.06f, -0.14f, 0.72f, 0.030f}, {0.00f, 0.02f, 0.38f, 0.058f}, {-0.10f, 0.32f, 0.20f, 0.070f}, {-0.12f, 0.66f, 0.17f, 0.064f}, {-0.04f, 1.02f, 0.16f, 0.057f}, {0.03f, 1.38f, 0.14f, 0.052f}, {0.02f, 1.74f, 0.13f, 0.049f}, {-0.08f, 2.08f, 0.15f, 0.046f}, {-0.20f, 2.42f, 0.13f, 0.042f},
		{-0.42f, 2.78f, 0.18f, 0.036f}, {-0.50f, 3.22f, 0.22f, 0.030f}, {-0.78f, 3.52f, 0.22f, 0.022f}, {-0.84f, 3.92f, 0.20f, 0.012f}}, 0.024f, false, thin, 4);
	thread({{-0.46f, -0.13f, -0.46f, 0.028f}, {-0.31f, 0.08f, -0.22f, 0.054f}, {-0.36f, 0.50f, -0.12f, 0.060f}, {-0.42f, 0.96f, -0.08f, 0.054f}, {-0.47f, 1.36f, -0.02f, 0.050f}, {-0.60f, 1.70f, 0.05f, 0.046f}, {-0.82f, 1.96f, 0.08f, 0.040f}}, 0.022f, true, 0.010f, 5);
	// 根：从几条腿的脚踝上再分出去，贴着地爬一段，扎进土里
	thread({{0.28f, 0.26f, 0.16f, 0.060f}, {0.50f, 0.07f, 0.40f, 0.047f}, {0.66f, -0.01f, 0.62f, 0.033f}, {0.70f, -0.12f, 0.84f, 0.018f}}, 0.020f, false, 0.0f, 61);
	thread({{0.28f, 0.22f, 0.08f, 0.062f}, {0.60f, 0.06f, 0.08f, 0.048f}, {0.90f, 0.022f, 0.00f, 0.036f}, {1.16f, 0.000f, 0.05f, 0.026f}, {1.36f, -0.10f, 0.00f, 0.014f}}, 0.022f, false, 0.0f, 62);
	thread({{-0.34f, 0.24f, 0.06f, 0.055f}, {-0.64f, 0.06f, 0.26f, 0.043f}, {-0.94f, 0.018f, 0.35f, 0.032f}, {-1.20f, 0.000f, 0.29f, 0.023f}, {-1.42f, -0.10f, 0.32f, 0.013f}}, 0.022f, false, 0.0f, 63);
	thread({{-0.31f, 0.26f, 0.08f, 0.050f}, {-0.45f, 0.06f, 0.36f, 0.041f}, {-0.43f, -0.01f, 0.60f, 0.029f}, {-0.50f, -0.12f, 0.80f, 0.016f}}, 0.020f, false, 0.0f, 64);
	thread({{-0.06f, 0.20f, 0.26f, 0.044f}, {-0.17f, 0.03f, 0.50f, 0.034f}, {-0.21f, -0.10f, 0.76f, 0.020f}}, 0.016f, false, 0.0f, 65);
	MAIN = (int)T.size();
	// 枝：从哪一股、走到几成、往哪边（度）、前后、多长、多粗、籽、几根梢
	sprout(0, 0.660f, 118, 0.15f, 1.00f, 0.034f, 11, 1, 3);
	sprout(0, 0.735f, 235, 0.10f, 0.62f, 0.026f, 12, 1, 2);
	sprout(0, 0.795f, 100, -0.20f, 1.05f, 0.030f, 13, 1, 4);
	sprout(0, 0.875f, 205, 0.15f, 0.70f, 0.022f, 14, 1, 3);
	sprout(0, 0.930f, 120, 0.10f, 0.52f, 0.017f, 15, 1, 2);
	sprout(1, 0.610f, 32, -0.15f, 0.86f, 0.034f, 21, 1, 3);
	sprout(1, 0.700f, 150, 0.10f, 0.95f, 0.031f, 22, 1, 4);
	sprout(1, 0.790f, 48, 0.20f, 0.92f, 0.026f, 23, 1, 3);
	sprout(1, 0.880f, 140, -0.10f, 0.66f, 0.020f, 24, 1, 3);
	sprout(2, 0.905f, 62, -0.10f, 0.55f, 0.024f, 31, 1, 2);
	sprout(3, 0.760f, 168, 0.25f, 0.58f, 0.019f, 41, 1, 2);
	sprout(3, 0.880f, 98, 0.10f, 0.50f, 0.015f, 42, 1, 2);
	hash_all(BOX);
	return (int)T.size();
}
static const int PLANTED = plant();

static const float PITH[2] = {0.004f, -0.003f};
static const float RINGW = 0.020f, RELIEF = 0.0024f;
static tim frame(v3 p) { spot h; bunch(p, &h); return {h.s + 3.7f * h.t, h.a, h.b}; }
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim&) { return std::fmax(step01(0.55f, 0.02f, p.y), 0.55f * step01(0.10f, 0.45f, gn(p * V(3.0f, 0.8f, 3.0f), 71)) * step01(2.9f, 2.2f, p.y)); }
static const knot KNOT[] = {{0, 0, 0}};
static const split SPLIT[] = {{0, 0, 0, 0, 0, 0}};
// ==== 往下只管细处和颜色 ====
#define ROUND
#include "timber.hpp"

// 皮还剩在哪儿：根上三成，边是利的；half 是离皮的边多近
static float bark(v3 p, const spot& h) {
	if (h.t < 0 || h.t >= MAIN || p.y > 1.9f) return 0.0f;
	float w = gn(V(h.a * 5.0f + h.t * 3.0f, h.s * 1.5f, h.b * 5.0f), 621) + 0.35f * gn(V(h.a * 17.0f, h.s * 6.0f, h.b * 17.0f + h.t), 622) + 0.95f * (0.62f - p.y) * (p.y < 0.62f ? 0.8f : 0.55f) + (h.t > 4 ? 0.25f : 0.0f);
	return step01(0.00f, 0.045f, w);
}
static float body(v3 p) {
	spot h;
	float d = bunch(p, &h);
	if (d > 0.03f || h.t < 0 || h.t >= MAIN) return d;
	return d - 0.013f * bark(p, h) * step01(0.02f, 0.05f, h.r) - swell(0, h.r);
}
static float limb(v3 p) {                                          // 只要粗的那一截，网格照它建
	spot h;
	float d = bunch(p, &h, true);
	if (d > 0.03f || h.t < 0) return d;
	return d - 0.013f * bark(p, h) * step01(0.02f, 0.05f, h.r) - swell(0, h.r);
}
static float skin(v3 p) {
	spot h;
	bunch(p, &h);
	float d = body(p);
	if (d > 0.03f || d < -0.03f || h.t < 0) return d;
	float big = step01(0.007f, 0.055f, h.r), bk = bark(p, h);
	tim q = {h.s + 3.7f * h.t, h.a, h.b};
	float wd = d;
	if (bk < 0.999f) {                                                // 光的：一丝一丝的肉，深沟顺着拧
		float k = clampf(0.055f / h.r, 0.8f, 4.0f);
		wd += mix(0.0010f, 0.0110f, big) * gullies({q.t, q.a * k, q.b * k});
		float f = std::fabs(gn(V(q.a * 60.0f * k * 0.7f, q.t * 1.2f, q.b * 60.0f * k * 0.7f), 631));
		wd += mix(0.0008f, 0.0040f, big) * step01(0.16f, 0.0f, f);
		if (h.r > 0.022f) wd = wood_skin(p, wd);
		else wd += 0.0006f * gn(V(q.a * 300.0f, q.t * 14.0f, q.b * 300.0f), 632);
	}
	if (bk <= 0.001f) return wd;
	// 皮：一片一片竖着的厚鳞，缝很深
	v3 u = V(q.a * 17.0f, q.t * 6.5f, q.b * 17.0f) + V(gn(p * 14.0f, 641), gn(p * 14.0f, 642), gn(p * 14.0f, 643)) * 0.45f;
	cell c = worley(u, 645), c2 = worley(u * V(2.6f, 2.2f, 2.6f), 647);
	float bd = d + 0.0110f * step01(0.30f, 0.02f, c.f2 - c.f1) + 0.0035f * step01(0.22f, 0.02f, c2.f2 - c2.f1) - 0.0040f * (rnd(c.id) - 0.5f) + 0.0022f * fbm(p * 60.0f, 3, 649);
	return mix(wd, bd, bk);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	(void)ao;
	spot h;
	bunch(p, &h);
	float bk = h.t < 0 ? 0.0f : bark(p, h);
	Paint c = wood_paint(p, n, flow, cave, edge);
	float thin = step01(0.030f, 0.012f, h.r);
	c.alb = c.alb * mix(0.66f * (1.0f + 0.55f * edge), 0.28f, thin);                          // 细梢是黑的，衬着雾才像墨线
	if (bk > 0.001f) {
		tim q = {h.s + 3.7f * h.t, h.a, h.b};
		v3 u = V(q.a * 17.0f, q.t * 6.5f, q.b * 17.0f) + V(gn(p * 14.0f, 641), gn(p * 14.0f, 642), gn(p * 14.0f, 643)) * 0.45f;
		cell e = worley(u, 645);
		float t = 0.20f * (0.75f + 0.6f * rnd(mixh(e.id + 5))) * (1.0f + 0.5f * fbm(p * 30.0f, 3, 651)) * mix(1.0f, 0.22f, step01(0.26f, 0.04f, e.f2 - e.f1)) * (1.0f + 0.9f * edge) * mix(1.0f, 0.4f, cave);
		Paint b; b.alb = V(1.08f, 1.0f, 0.88f) * t; b.rough = 0.93f; b.damp = 0.55f;
		float m = step01(0.0f, 0.3f, gn(p * 5.0f, 653) + 0.5f * n.y + 0.3f * step01(0.4f, 0.0f, p.y) - 0.15f);
		b.alb = mix(b.alb, V(0.080f, 0.104f, 0.050f) * (1.0f + 0.8f * gn(p * 80.0f, 655)), 0.75f * m);
		c = {mix(c.alb, b.alb, bk), mix(c.rough, b.rough, bk), mix(c.damp, b.damp, bk)};
	}
	return c;
}
#include "kernels.hpp"
// 网格只照粗的那一截建
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) out[((size_t)k * ny + j) * nx + i] = limb(V(ox + i * h, oy + j * h, oz + k * h));
}

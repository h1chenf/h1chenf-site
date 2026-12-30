// 撕断的树桩：大风把树干从半腰拧断，木头是一条一条撕开的——右边扯得老长，尖茬朝天，往左一条比一条矮；
// 扯下来的一条长木片斜靠在左边。底下六条粗根抓着地，皮厚，左前那一片皮掉了。
#include "quick.hpp"
static const box BOX = {{-1.35f, -0.20f, -0.95f}, {1.20f, 2.12f, 1.00f}};
#include "grow.hpp"
// 断口：绕着树干一条一条的木片，朝哪边（度，0 右、90 朝镜头）、半边占几度、顶多高、尖偏在哪一侧
struct slat { float az, half, top, tip; };
static const slat SLAT[] = {{-22, 18, 1.93f, 0.45f}, {15, 15, 1.50f, -0.55f}, {-56, 15, 1.66f, -0.3f}, {-88, 15, 1.22f, 0.5f}, {45, 14, 1.16f, 0.6f}, {-119, 15, 1.04f, -0.5f}, {74, 15, 0.86f, -0.4f}, {106, 16, 0.66f, 0.3f}, {-151, 16, 0.84f, 0.4f}, {141, 18, 0.74f, -0.6f}, {177, 16, 1.02f, 0.2f}};
static float brink(float a, float b, float r, float y, float& in) {      // 这一点上头的顶有多高；in = 离两条的交界多远（度）
	float th = std::atan2(b, a) * 57.29578f + 5.0f * gn(V(y * 2.6f, 1.3f, a * 3.0f), 907) + 2.0f * gn(V(y * 9.0f, 2.3f, b * 5.0f), 908), l = std::sqrt(a * a + b * b) / r;
	float best = 9, second = 9, x = 0; int k = 0;
	for (int i = 0; i < 11; i++) { float e = std::remainder(th - SLAT[i].az, 360.0f), q = std::fabs(e) / SLAT[i].half; if (q < best) { second = best; best = q; k = i; x = e / SLAT[i].half; } else second = std::fmin(second, q); }
	in = (second - best) * SLAT[k].half * 0.5f;
	float c = std::cos(th * 0.01745329f) * 4.6f, s = std::sin(th * 0.01745329f) * 4.6f;
	cell e = worley(V(c, l * 4.0f, s), 902, 0.95f), f = worley(V(c * 2.6f, l * 8.0f, s * 2.6f), 903, 0.95f);
	float base = 0.55f, tall = SLAT[k].top - base, off = std::fabs(x - SLAT[k].tip) / (1.0f + std::fabs(SLAT[k].tip));
	float top = SLAT[k].top - tall * (0.42f * off * off + 0.16f * off) - (0.08f + 0.14f * tall) * rnd(e.id) - 0.19f * e.f1 - 0.09f * rnd(f.id) - 0.10f * f.f1;
	float thick = mix(0.40f, 0.80f, sat((y - base) / std::max(tall, 0.1f)));                                              // 木片越往上越薄；里头先烂下去
	return top - 1.5f * tall * sat((thick - l) * 3.0f) - 0.10f * sat(1.0f - l * 1.6f);
}
static int plant(int sd) {
	thread({{0.02f, -0.20f, 0.00f, 0.400f}, {0.02f, 0.10f, 0.00f, 0.365f}, {0.00f, 0.42f, 0.00f, 0.325f}, {-0.02f, 0.85f, 0.00f, 0.308f}, {-0.05f, 1.35f, -0.01f, 0.300f}, {-0.09f, 2.20f, -0.02f, 0.296f}}, 41, {0.020f, 0.2f, false, 0.0f, 0.55f, 0, 1.15f});
	bend r{0.028f, 0.2f, false, 0.0f, 0.5f, 1, 1.0f};
	thread({{0.10f, 0.46f, 0.06f, 0.150f}, {0.34f, 0.20f, 0.10f, 0.150f}, {0.62f, 0.06f, 0.20f, 0.105f}, {0.92f, -0.02f, 0.22f, 0.070f}, {1.14f, -0.14f, 0.30f, 0.045f}}, 51, r);
	thread({{-0.10f, 0.42f, 0.08f, 0.140f}, {-0.36f, 0.17f, 0.16f, 0.140f}, {-0.66f, 0.05f, 0.16f, 0.100f}, {-0.98f, 0.00f, 0.28f, 0.064f}, {-1.24f, -0.14f, 0.28f, 0.040f}}, 52, r);
	thread({{0.00f, 0.38f, 0.14f, 0.130f}, {0.06f, 0.14f, 0.38f, 0.125f}, {-0.04f, 0.02f, 0.66f, 0.080f}, {0.06f, -0.12f, 0.92f, 0.050f}}, 53, r);
	thread({{0.12f, 0.40f, -0.10f, 0.140f}, {0.40f, 0.14f, -0.28f, 0.130f}, {0.70f, 0.00f, -0.50f, 0.085f}, {0.92f, -0.14f, -0.66f, 0.050f}}, 54, r);
	thread({{-0.12f, 0.40f, -0.10f, 0.140f}, {-0.36f, 0.13f, -0.30f, 0.130f}, {-0.62f, -0.02f, -0.54f, 0.085f}, {-0.84f, -0.16f, -0.70f, 0.050f}}, 55, r);
	thread({{-0.06f, 0.36f, 0.12f, 0.110f}, {-0.24f, 0.10f, 0.40f, 0.100f}, {-0.48f, 0.00f, 0.62f, 0.062f}, {-0.62f, -0.12f, 0.82f, 0.040f}}, 56, r);
	// 断口上支棱着的木刺：从每条木片的顶上扎出来，长短不一，多半在高的那一侧
	dice d(sd + 700); const strand q = T[0];
	for (int i = 0; i < 17; i++) {
		float th = (i < 10 ? d(-75.0f, 35.0f) : d(35.0f, 285.0f)) * 0.01745329f, y = 1.0f, in; v3 c, k; float r;
		float l = d(0.55f, 0.92f);
		for (int n = 0; n < 4; n++) { c = along(q, (y + 0.20f) / 2.40f, &r, &k); y = clampf(brink(std::cos(th) * l * r, std::sin(th) * l * r, r, y, in), 0.60f, 1.95f); }
		v3 N = q.n[4], B = cross(q.k[4], N), o = N * std::cos(th) + B * std::sin(th); float x = d();
		sliver(c + o * (l * r * 0.93f) - k * 0.12f, norm(k + o * d(-0.04f, 0.16f)), 0.12f + mix(0.05f, 0.27f, x * x), d(0.013f, 0.026f), 900 + i, 0);
	}
	return (int)T.size();
}
static const int PLANTED = plant(1);
static float snapped(int t, v3 p, float a, float b, float r, float d, float& end) {
	if (t != 0 || p.y < 0.22f || d > 0.4f) return d;
	float in, top = brink(a, b, r, p.y, in), gap = 0.030f * step01(4.5f, 0.0f, in) * step01(top - 0.75f, top - 0.10f, p.y);      // 一条和一条之间裂开的缝，越往上越开
	end = std::fmax(top - p.y, 0.0f) * 0.9f + 0.02f;
	return smax(d + gap, (p.y - top) * 0.15f, 0.002f);
}
#define TRIM(t, p, a, b, r, d, end) snapped(t, p, a, b, r, d, end)
#define EXTRA
#define MOSS(p, up) (0.62f * (up) + 1.05f * step01(0.62f, 0.02f, (p).y) + 0.25f * step01(0.0f, -0.4f, (p).x) - 0.95f)
#include "deadwood.hpp"
const hide HIDE = {0.055f, 0.22f, 0.026f, 0.015f, 0.35f, 0.8f};
static const bool HASHED = (SOIL = {{0.0f, 0.05f, 0.80f, 0.62f, 0.10f}, {0.72f, 0.24f, 0.40f, 0.30f, 0.05f}, {-0.78f, 0.24f, 0.40f, 0.30f, 0.05f}},
	hash_all(BOX), true);
static float leaning(v3 p, spot* h, float d0) {                              // 斜靠着的那条木片：一头戳在泥里，一头搭在断口上
	const v3 A = V(-0.98f, -0.06f, 0.44f), B = V(-0.20f, 0.96f, 0.20f), k = norm(B - A);
	v3 e = p - A; float L = len(B - A), s = dot(e, k) / L;
	if (len(e - k * (L * sat(s))) > 0.25f) return 0.12f;
	v3 out = norm(cross(k, V(0.5f, 0.2f, 0.85f))), n = cross(out, k);
	float bow = 0.055f * std::sin(3.14159f * sat(s)), x = dot(e, out) + 0.020f * gn(V(s * 3.0f, 0.4f, 0), 911), y = dot(e, n) - bow;
	float w = 0.088f * (1.0f - 0.60f * s) * (1.0f + 0.30f * gn(V(s * 5.0f, 1.4f, 0), 912)), t = 0.024f * (1.0f - 0.3f * s) * (1.0f + 0.35f * gn(V(s * 4.0f, 2.4f, x * 20.0f), 913));
	float d = smax(std::fabs(x) - w, std::fabs(y) - t, 0.014f);
	cell c = worley(V(x * 42.0f, 0.5f, y * 60.0f), 914, 0.9f);
	d = smax(d, (s * L - L + 0.05f + 0.26f * rnd(c.id) + 0.10f * c.f1) * 0.30f, 0.003f) * 0.85f;
	if (d < d0) { h->t = 0; h->mat = 0; h->s = h->w = 9.0f + s * L; h->a = x; h->b = y; h->r = 0.06f; h->N = out; h->B = n; h->k = k; h->end = 0.4f; }      // 纹理顺着这条木片走
	return d;
}
static float extra(v3 p, float d, spot* h, bool) {
	return smin(d, leaning(p, h, d), 0.008f);
}
// 皮：断口往下一拃都扯掉了；左前那一片也掉了
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	if (h.s > 8.5f) return h.b < 0.004f ? 0.4f : -1.0f;                 // 那条木片：背面还带着皮
	if (T[h.t].role == 1) return 0.38f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	float bald = 1.25f * bell(q.x + 0.20f, 0.24f) * bell(q.y - 0.62f, 0.34f) * step01(-0.05f, 0.15f, q.z);
	return std::fmin(0.55f, 1.6f * (h.end < 9.0f ? h.end - 0.30f : 0.5f)) - bald + 0.55f * gn(q * V(3.2f, 1.6f, 3.2f), 721) + 0.2f * gn(q * 9.0f, 722);
}

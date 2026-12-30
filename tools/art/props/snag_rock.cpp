// 从石头缝里长出来、把石头撑成两半的树：一块大石头让它劈开，两半往外歪倒；根从缝里翻出来，趴在石头上往下爬，扎进泥里。
// 干粗、短、憋得疙疙瘩瘩，坐在石头上再往上拔；顶上断了，剩两根往上挑的大枝。
#include "quick.hpp"
static const box BOX = {{-2.25f, -0.25f, -1.40f}, {2.25f, 5.05f, 1.50f}};
#include "grow.hpp"
// ---- 石头：先当一整块捏好，从当中劈开，两半各往外歪一个角度 ----
static float whole(v3 p) {                                         // 没劈开的那块，正中在（0，0.46，0）
	v3 e = (p - V(-0.04f, 0.46f, 0.0f)) * V(1.0f / 1.62f, 1.0f / 1.16f, 1.0f / 0.94f); float d = -9;
	static const float F[][4] = {{0.96f, 0.22f, 0.18f, 0.90f}, {-0.98f, 0.14f, 0.10f, 0.95f}, {-0.70f, 0.70f, 0.10f, 0.92f}, {0.60f, 0.76f, 0.16f, 0.82f}, {-0.12f, 0.99f, -0.06f, 0.92f}, {0.10f, 0.16f, 0.98f, 0.86f}, {-0.62f, 0.22f, 0.75f, 0.90f}, {0.66f, 0.10f, 0.74f, 0.88f}, {-0.05f, 0.66f, 0.75f, 0.96f}, {0.12f, 0.20f, -0.97f, 0.90f}, {-0.60f, 0.22f, -0.77f, 0.94f}, {0.66f, 0.30f, -0.69f, 0.93f}, {-0.84f, 0.36f, 0.40f, 0.97f}, {0.80f, 0.52f, -0.28f, 0.90f}, {0.40f, 0.56f, 0.72f, 0.90f}, {-0.36f, 0.86f, 0.36f, 0.98f}};
	for (auto& f : F) d = smax(d, dot(e, norm(V(f[0], f[1], f[2]))) - f[3], 0.035f);
	return d * 0.92f;
}
// 左半块：一面墙一样立着，上头还往外探一点；顶上差不多是平的，往树根那边慢慢高上去
static float cliff(v3 p) {
	static const float F[][6] = {{-1.50f, 0.60f, 0.0f, -0.975f, -0.220f, 0.04f}, {-1.20f, 1.40f, 0.0f, -0.10f, 0.985f, 0.12f}, {-1.64f, 1.36f, 0.2f, -0.72f, 0.66f, 0.20f}, {-1.36f, 0.6f, 0.62f, -0.70f, -0.06f, 0.71f}, {-0.7f, 0.6f, 0.90f, 0.02f, 0.08f, 0.997f}, {-0.7f, 1.27f, 0.74f, -0.05f, 0.70f, 0.71f}, {-1.36f, 0.6f, -0.62f, -0.70f, 0.02f, -0.71f}, {-0.7f, 0.6f, -0.86f, 0.02f, 0.10f, -0.995f}, {-0.6f, 1.30f, -0.60f, 0.05f, 0.78f, -0.62f}, {-1.50f, 0.16f, 0.3f, -0.80f, -0.52f, 0.28f}};
	float d = -9; for (auto& f : F) d = smax(d, dot(p - V(f[0], f[1], f[2]), norm(V(f[3], f[4], f[5]))), 0.035f); return d * 0.95f;
}
static v3 tip(v3 p, float px, float deg) { float a = deg * 0.01745329f, c = std::cos(a), s = std::sin(a), x = p.x - px; return V(px + x * c + p.y * s, -x * s + p.y * c, p.z); }      // 把歪倒的那半扳回原位
static float layers(v3 q, float d, int s) {                        // 岩层是斜的，只在几处崩出台阶；顶上让雨水冲出几道沟；棱上磕掉的角
	if (d > 0.18f || d < -0.20f) return d;
	v3 w = q + V(gn(q * 1.3f, 861), gn(q * 1.3f, 862), gn(q * 1.3f, 863)) * 0.16f;
	float y = w.y + 0.36f * w.x - 0.12f * w.z, lay = gn(V(0.3f, y * 2.7f, s * 1.7f), 842), thin = gn(V(1.3f, y * 9.0f, s * 1.7f), 843), here = step01(-0.12f, 0.22f, gn(q * 1.25f, 864)), there = step01(-0.02f, 0.20f, gn(q * 2.1f, 844));
	d += here * (0.055f * step01(-0.03f, 0.05f, lay) + 0.035f * bell(lay, 0.035f) * there) + 0.013f * there * step01(-0.02f, 0.04f, thin);
	float a = std::fabs(gn(V(w.x * 3.7f, y * 0.4f, w.z * 3.7f), 845) + 0.20f * gn(q * 5.0f, 846)), top = step01(0.80f, 1.35f, q.y);
	d += 0.050f * top * sqr(1.0f - std::fmin(1.0f, a * 3.6f));
	float cr = std::fabs(gn(w * V(1.5f, 0.8f, 1.5f), 865)); d += 0.030f * step01(0.030f, 0.004f, cr) * there;      // 几条细裂
	float b1 = std::fabs(gn(w * 2.6f, 848)), b2 = std::fabs(gn(w * 6.1f, 849));
	return d + 0.10f * (0.20f - b1) + 0.034f * (0.20f - b2) + 0.020f * fbm(q * 11.0f, 3, 850);
}
static float split_at(v3 q) { return q.x - 0.06f - 0.09f * gn(V(0.4f, q.y * 1.6f, q.z * 1.6f), 851) - 0.030f * gn(V(1.4f, q.y * 6.0f, q.z * 6.0f), 852); }      // 劈开的面
static float stone(v3 p) {
	v3 l = tip(p, -1.10f, -8.0f), r = tip(p, 1.10f, 17.0f);
	float a = cliff(p), b = whole(r); a = layers(l, smax(a, split_at(l) + 0.02f, 0.03f), 1); b = layers(r, smax(b, -split_at(r) + 0.02f, 0.03f), 2);
	return std::fmin(a, b) * 0.80f;
}
static void hug(int t, float from = 0.0f, float to = 1.0f) {                        // 根贴着石头爬：离石头远了拽回来，埋进去了顶出来
	strand& q = T[t]; float keep = q.till, S = q.s.back();
	for (int n = 0; n < 5; n++) for (size_t i = 0; i < q.p.size(); i++) if (q.s[i] > from * S && q.s[i] < to * S && q.p[i].y > 0.02f) {
		v3 p = q.p[i]; const float h = 0.012f; float d = stone(p); if (d > 0.45f) continue;
		v3 g = norm(V(stone(p + V(h, 0, 0)) - stone(p - V(h, 0, 0)), stone(p + V(0, h, 0)) - stone(p - V(0, h, 0)), stone(p + V(0, 0, h)) - stone(p - V(0, 0, h))));
		q.p[i] = p - g * clampf((d / 0.80f - 0.42f * q.r[i]) * 0.7f, -0.07f, 0.07f);
	}
	for (int n = 0; n < 2; n++) for (size_t i = 1; i + 1 < q.p.size(); i++) q.p[i] = q.p[i] * 0.5f + (q.p[i - 1] + q.p[i + 1]) * 0.25f;
	finish(q); q.till = keep > S ? q.s.back() + 1.0f : keep;
}
static int plant(int sd) {
	int a = thread({{0.10f, 0.10f, 0.02f, 0.120f}, {0.10f, 0.50f, 0.03f, 0.150f}, {0.08f, 0.95f, 0.04f, 0.190f}, {0.05f, 1.40f, 0.03f, 0.236f}, {-0.08f, 1.86f, 0.00f, 0.252f}, {-0.22f, 2.28f, -0.04f, 0.212f}, {-0.18f, 2.70f, -0.04f, 0.180f}, {0.06f, 3.06f, -0.02f, 0.150f}, {0.38f, 3.36f, 0.02f, 0.118f}, {0.48f, 3.76f, 0.03f, 0.086f}, {0.78f, 4.06f, 0.00f, 0.058f}, {0.86f, 4.38f, -0.02f, 0.032f}}, 241, {0.030f, 0.42f, false, 0.030f, 0.9f, 0, 1.35f});
	int b = thread({{-0.10f, 2.86f, -0.03f, 0.112f}, {-0.30f, 3.20f, 0.08f, 0.096f}, {-0.34f, 3.60f, 0.12f, 0.076f}, {-0.64f, 3.88f, 0.12f, 0.054f}, {-0.70f, 4.18f, 0.10f, 0.032f}}, 243, {0.024f, 0.55f});
	// 左边那根大枝：齐肘断了，茬子朝外
	int c = thread({{-0.18f, 2.16f, 0.00f, 0.140f}, {-0.48f, 2.36f, 0.12f, 0.124f}, {-0.86f, 2.44f, 0.20f, 0.106f}, {-1.08f, 2.66f, 0.22f, 0.094f}}, 244, {0.022f, 0.50f, true});
	fray(c, 7, 2.2f, 242);
	peg(a, 0.55f, -8, 0.45f, 0.26f, 0.074f, 0.054f, 245); peg(a, 0.79f, 14, -0.25f, 0.22f, 0.050f, 0.036f, 247);
	SCAR.push_back({V(-0.10f, 1.98f, 0.22f), V(-0.25f, 0.15f, 1.0f), V(0, 1, 0), 0.075f, 1.2f, 0.034f, 0.055f}); SCAR.push_back({V(0.22f, 1.62f, 0.16f), V(0.8f, 0.1f, 0.7f), V(0, 1, 0), 0.055f, 1.2f, 0.030f, 0.0f});      // 憋出来的瘤
	bend r{0.030f, 0.30f, false, 0.030f, 0.7f, 1, 1.0f};
	hug(thread({{0.02f, 1.90f, 0.02f, 0.140f}, {-0.18f, 1.82f, 0.07f, 0.158f}, {-0.50f, 1.67f, 0.20f, 0.142f}, {-0.86f, 1.57f, 0.38f, 0.120f}, {-1.16f, 1.47f, 0.62f, 0.102f}, {-1.36f, 1.20f, 0.84f, 0.088f}, {-1.44f, 0.84f, 0.80f, 0.076f}, {-1.62f, 0.52f, 0.68f, 0.068f}, {-1.66f, 0.20f, 0.70f, 0.058f}, {-1.82f, -0.16f, 0.76f, 0.044f}}, 251, r), 0.24f, 0.66f);      // 过了石头前头的沿往下挂，到底下才离开石头
	int f = thread({{0.03f, 1.70f, 0.04f, 0.120f}, {0.02f, 1.50f, 0.20f, 0.132f}, {-0.05f, 1.24f, 0.46f, 0.116f}, {-0.24f, 0.94f, 0.74f, 0.092f}, {-0.38f, 0.52f, 0.92f, 0.074f}, {-0.36f, 0.14f, 1.02f, 0.060f}, {-0.46f, -0.14f, 1.12f, 0.044f}}, 252, r); hug(f, 0.34f);
	hug(thread({{-0.05f, 1.22f, 0.50f, 0.070f}, {0.10f, 0.96f, 0.70f, 0.066f}, {0.16f, 0.60f, 0.84f, 0.058f}, {0.12f, 0.28f, 0.92f, 0.050f}, {0.24f, -0.12f, 1.06f, 0.036f}}, 253, r), 0.12f);      // 从前头那根上岔出来的
	hug(thread({{0.04f, 1.86f, 0.00f, 0.130f}, {0.22f, 1.74f, 0.03f, 0.146f}, {0.50f, 1.49f, 0.10f, 0.126f}, {0.88f, 1.20f, 0.26f, 0.099f}, {1.24f, 0.80f, 0.46f, 0.077f}, {1.42f, 0.32f, 0.62f, 0.058f}, {1.58f, -0.12f, 0.70f, 0.042f}}, 254, r), 0.30f);
	thread({{0.06f, 1.16f, -0.14f, 0.130f}, {0.06f, 0.78f, -0.52f, 0.100f}, {-0.06f, 0.30f, -0.82f, 0.074f}, {0.02f, -0.14f, -1.00f, 0.050f}}, 257, r);
	habit h; h.seed = sd; h.pull = V(-0.30f, 0.62f, 0); h.drag = 0.30f; h.longy = 0.90f; h.ang0 = 24; h.ang1 = 54; h.side = 0.55f; h.snap = 0.40f; h.lost = 0.18f; h.stub = 0.26f; h.room = 0.105f; h.kink = 0.38f;
	h.in = [](v3 p) { return p.y > 2.35f && p.y < 4.60f && p.x > -1.88f && p.x < 1.82f && std::fabs(p.z) < 0.85f ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.66f, 0.98f, 0.32f, 0.32f, 0.56f, 0.5f); g.dress(b, 0.30f, 0.98f, 0.32f, 0.34f, 0.58f, 0.5f); g.dress(c, 0.35f, 0.75f, 0.30f, 0.26f, 0.42f, 0.9f); g.lead(a); g.lead(b); g.run();
	for (strand& q : T) if (q.kind == 2 && len(q.p[0] - V(1.43f, 3.84f, -0.07f)) < 0.03f && q.s.back() > 0.35f) {      // 右边枝上有一根细条长得笔直朝天，像根针：折弯它
		const int m = (int)q.p.size(); for (int i = 0; i < m; i++) { const float f = i / (m - 1.0f); q.p[i] = q.p[i] + V(0.24f * f * f - 0.10f * std::sin(3.1416f * std::fmin(f * 1.25f, 1.0f)), -0.07f * f * f, 0); }
		finish(q);
	}
	return (int)T.size();
}
static const int PLANTED = plant(10);
#define EXTRA
#define STONE_TONE 0.50f
#define MUD(p) step01(0.50f, 0.04f, (p).y)
#define MOSS(p, up) (0.60f * (up) + 0.8f * step01(1.5f, 0.2f, (p).y) - 0.72f)
#define TEXEL 0.0041f
#include "deadwood.hpp"
const hide HIDE = {0.044f, 0.19f, 0.018f, 0.011f, 0.45f, 0.9f};
static const rock CHIP[] = {{V(1.62f, 0.02f, 0.66f), 0.130f, 0.9f, 1.3f, 1.0f, 21}, {V(-1.72f, 0.00f, 0.72f), 0.095f, 0.9f, 1.4f, 1.0f, 22}, {V(0.62f, 0.00f, 1.12f), 0.110f, 0.8f, 1.4f, 1.0f, 23}, {V(-0.16f, 0.00f, 1.20f), 0.060f, 0.9f, 1.3f, 1.0f, 24}, {V(1.30f, 0.00f, 0.98f), 0.055f, 0.9f, 1.2f, 1.0f, 25}};
static float extra(v3 p, float d, spot* h, bool) {
	if (p.y > 2.1f) return d;
	float s = stone(p); for (const rock& q : CHIP) s = std::fmin(s, boulder(p, q));
	if (s < d) h->mat = 2;
	return smin(d, s, 0.012f);                                      // 根是压在石头上的，交界留一道缝，不揉在一起
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.30f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	return 0.40f + (h.end < 9.0f ? -1.3f * step01(0.55f, 0.12f, h.end) : 0.0f) + 0.66f * gn(q * V(2.8f, 1.6f, 2.8f), 721) + 0.22f * gn(q * 9.0f, 722) - 0.34f * step01(2.3f, 3.6f, q.y) - (h.r < 0.045f ? 0.35f : 0.0f);
}
static const bool HASHED = (SOIL = {{0.05f, 0.45f, 1.10f, 0.72f, 0.09f}, {-1.45f, 0.30f, 0.55f, 0.50f, 0.07f}, {1.40f, 0.25f, 0.55f, 0.50f, 0.06f}}, hash_all(BOX), true);

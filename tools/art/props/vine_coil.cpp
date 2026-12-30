// 缠在柱子上的老藤：一股粗的贴着地爬过来，斜斜地绕着往上走，缠得陡，不是一圈挨一圈；走到半腰有一截松开了，离开柱子坠成一个兜；
// 到上头又离开柱子往右伸出去，断在半空，耷拉着几根细的。另一股细些的差不多直着往上，两回从粗的外头跨过去，到顶上才绕到背后，断口散开。
// 中间是空的，柱子另摆：圆的方的都行，粗 0.32 到 0.36 米，高 2.6 米往上，正中在（0，0，0）。柱子烂没了，光立着这圈藤也行。
#include "quick.hpp"
static const box BOX = {{-1.22f, -0.12f, -0.50f}, {1.40f, 3.06f, 0.52f}};
#include "vine.hpp"
static const float POLE = 0.175f;
static void on(std::vector<pin>& c, float a, float y, float gap, float r) { a *= 0.01745329f; const float R = POLE + 0.92f * r + gap; c.push_back({R * std::sin(a), y, R * std::cos(a), r}); }      // 角度：0 正前，90 右，180 背后，270 左
static int plant(int sd) {
	std::vector<pin> A, B, C;
	add(A, {{-1.12f, -0.09f, 0.20f, 0.040f}, {-0.94f, 0.015f, 0.17f, 0.046f}, {-0.70f, 0.045f, 0.25f, 0.050f}, {-0.45f, 0.060f, 0.24f, 0.052f}});
	on(A, -38, 0.12f, 0.03f, 0.052f); on(A, 5, 0.27f, 0.0f, 0.050f); on(A, 48, 0.46f, 0.0f, 0.048f); on(A, 92, 0.60f, 0.012f, 0.047f); on(A, 138, 0.80f, 0.0f, 0.046f); on(A, 184, 0.96f, 0.0f, 0.045f);
	on(A, 222, 1.10f, 0.05f, 0.044f); on(A, 250, 1.12f, 0.17f, 0.044f); on(A, 274, 1.07f, 0.25f, 0.043f); on(A, 298, 1.12f, 0.27f, 0.043f); on(A, 322, 1.30f, 0.17f, 0.042f); on(A, 350, 1.50f, 0.04f, 0.042f);      // 松开的一截
	on(A, 390, 1.70f, 0.0f, 0.041f); on(A, 430, 1.92f, 0.0f, 0.040f);
	add(A, {{0.29f, 2.13f, 0.03f, 0.039f}, {0.49f, 2.21f, 0.05f, 0.037f}, {0.61f, 2.43f, 0.03f, 0.035f}, {0.80f, 2.52f, 0.06f, 0.033f}, {0.97f, 2.40f, 0.05f, 0.031f}, {1.15f, 2.40f, 0.05f, 0.028f}, {1.25f, 2.22f, 0.07f, 0.025f}});
	int a = thread(A, 101, {0.013f, 0.06f, true, 0.0f, 8.0f, 2, 0.6f, 0.045f}); T[a].tear = 1.5f;
	// 细些的一股：从右边差不多直着上，两回从粗的外头跨过去，到顶上才斜着绕到背后，断口散开
	add(B, {{0.56f, -0.10f, 0.14f, 0.030f}, {0.41f, 0.03f, 0.13f, 0.034f}});
	on(B, 76, 0.18f, 0.02f, 0.034f); on(B, 88, 0.38f, 0.05f, 0.033f); on(B, 90, 0.60f, 0.103f, 0.032f); on(B, 82, 0.82f, 0.03f, 0.031f); on(B, 64, 1.02f, 0.0f, 0.031f); on(B, 54, 1.22f, 0.0f, 0.030f); on(B, 38, 1.44f, 0.03f, 0.029f); on(B, 22, 1.64f, 0.092f, 0.028f);
	on(B, -4, 1.84f, 0.03f, 0.027f); on(B, -34, 2.00f, 0.0f, 0.026f); on(B, -70, 2.14f, 0.0f, 0.025f); on(B, -106, 2.28f, 0.03f, 0.024f); on(B, -140, 2.46f, 0.0f, 0.0235f); on(B, -172, 2.62f, 0.0f, 0.023f);
	add(B, {{0.05f, 2.80f, -0.16f, 0.021f}, {-0.01f, 2.95f, -0.10f, 0.0195f}});
	int b = thread(B, 102, {0.011f, 0.08f, true, 0.0f, 9.0f, 2, 0.6f, 0.04f}); T[b].tear = 1.8f;
	// 细的一股：从松开的兜上耷拉下去，快到地
	{ const strand m = T[a]; float s0 = 0; for (size_t i = 0; i < m.p.size(); i++) if (s0 == 0 && m.p[i].x < -0.40f && m.p[i].y > 0.95f) s0 = m.s[i];
		v3 k, p = along(m, s0 / m.s.back(), nullptr, &k); C.push_back({p.x, p.y, p.z, 0.017f}); }
	add(C, {{-0.54f, 0.94f, -0.02f, 0.0165f}, {-0.50f, 0.76f, 0.00f, 0.0160f}, {-0.61f, 0.58f, 0.02f, 0.0150f}, {-0.56f, 0.40f, 0.03f, 0.0135f}, {-0.63f, 0.27f, 0.04f, 0.0115f}});
	int c = thread(C, 103, {0.014f, 0.10f, false, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	fray(a, 5, 3.0f, 104); fray(b, 5, 3.6f, 105);
	habit h; h.seed = sd; h.role = 2; h.pull = V(-0.12f, -0.9f, 0); h.drag = 0.50f; h.longy = 0.50f; h.ang0 = 26; h.ang1 = 60; h.side = 0.26f; h.snap = 0.35f; h.lost = 0.06f; h.stub = 0.30f; h.kink = 0.50f; h.flat = 1.0f; h.wig = 0.14f; h.gap = 0.085f; h.tip = 0.0064f; h.room = 0.045f;
	h.in = [](v3 p) { return p.y > 0.16f && p.y < 2.98f && p.x > -1.10f && p.x < 1.30f && std::fabs(p.z) < 0.44f && p.x * p.x + p.z * p.z > sqr(POLE + 0.035f) ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.40f, 0.62f, 0.22f, 0.26f, 0.42f); g.dress(a, 0.78f, 0.98f, 0.16f, 0.30f, 0.46f); g.dress(b, 0.30f, 0.97f, 0.34f, 0.36f, 0.54f); g.dress(c, 0.30f, 0.95f, 0.24f, 0.55f, 0.75f); g.lead(c); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(4);
#define MOSS(p, up) (0.50f * (up) + 0.5f * step01(0.5f, 0.05f, (p).y) - 0.66f)
#include "deadwood.hpp"
const hide HIDE = {0.027f, 1.10f, 0.013f, 0.008f, 1.0f, 0.4f, 0.95f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	return 0.10f + 0.95f * gn(q * V(5.0f, 2.2f, 5.0f), 721) + 0.25f * gn(q * 16.0f, 722) - (h.r < 0.016f ? 0.6f : 0.0f);
}
static const bool HASHED = (SOIL = {{-1.00f, 0.19f, 0.17f, 0.12f, 0.045f}, {0.47f, 0.14f, 0.13f, 0.11f, 0.045f}}, hash_all(BOX), true);

// 缠在柱子上的老藤，照残石古亭那根圆木柱的粗细做的：一股粗的从左边的土里出来，贴着地爬到柱脚，跨过柱脚的石头，斜着绕到柱子右边；从人的腰到头顶那一截早就松了，
// 像张弓一样离开柱子，中间透一条长长的亮缝；再从背后绕上去，横过柱子前头，断在右上头。粗的硬，弯子都大。
// 另一股细的从背后上来，紧紧地贴着柱子绕了一圈多，在人头顶上滑脱了，软软地耷拉在左边。
// 中间是空的，柱子另摆：圆柱，粗 0.30 米上下（往上收到 0.27），正中在（0，0，0）；柱脚的石头不超过半径 0.29、高 0.24 就碰不着。最高 2.55 米，碰不着残亭的横木和托木。单独立着不像样，一定配柱子用。
#include "quick.hpp"
static const box BOX = {{-1.20f, -0.12f, -0.56f}, {0.86f, 2.62f, 0.56f}};
#include "vine.hpp"
static const float POLE = 0.153f;
static void on(std::vector<pin>& c, float a, float y, float gap, float r) { a *= 0.01745329f; const float R = POLE - 0.010f * y + 0.90f * r + gap; c.push_back({R * std::sin(a), y, R * std::cos(a), r}); }      // 角度：0 正前，90 右，180 背后，270 左
static int plant(int sd) {
	std::vector<pin> A, B, C;
	add(A, {{-1.05f, -0.11f, 0.22f, 0.050f}, {-0.92f, 0.00f, 0.20f, 0.060f}, {-0.70f, 0.050f, 0.27f, 0.062f}, {-0.47f, 0.090f, 0.29f, 0.058f}, {-0.27f, 0.20f, 0.265f, 0.055f}});
	on(A, -14, 0.35f, 0.03f, 0.053f); on(A, 22, 0.49f, 0.0f, 0.051f); on(A, 56, 0.65f, 0.015f, 0.050f);
	on(A, 74, 0.82f, 0.085f, 0.049f); on(A, 84, 1.02f, 0.150f, 0.048f); on(A, 90, 1.23f, 0.170f, 0.047f); on(A, 96, 1.44f, 0.130f, 0.046f); on(A, 110, 1.62f, 0.050f, 0.045f);      // 松开的一截，像张弓
	on(A, 144, 1.77f, 0.0f, 0.045f); on(A, 188, 1.92f, 0.0f, 0.044f); on(A, 230, 2.05f, 0.0f, 0.043f); on(A, 270, 2.16f, 0.0f, 0.042f); on(A, 312, 2.25f, 0.0f, 0.041f); on(A, 352, 2.33f, 0.0f, 0.040f); on(A, 392, 2.40f, 0.01f, 0.039f);
	add(A, {{0.215f, 2.455f, 0.155f, 0.038f}, {0.335f, 2.49f, 0.165f, 0.036f}});
	int a = thread(A, 101, {0.012f, 0.06f, true, 0.0f, 3.2f, 2, 0.6f, 0.045f}); T[a].tear = 1.6f;
	thread({{-0.63f, 0.055f, 0.285f, 0.046f}, {-0.74f, 0.025f, 0.385f, 0.042f}, {-0.90f, -0.06f, 0.43f, 0.034f}}, 111, {0.012f, 0.06f, false, 0.0f, 3.0f, 2, 0.6f, 0.045f});      // 脚上分出来的一条
	// 细些的一股：从背后上来，贴着柱子绕，到头顶上滑脱了
	add(B, {{0.16f, -0.10f, -0.44f, 0.031f}, {0.10f, 0.08f, -0.35f, 0.034f}, {0.02f, 0.24f, -0.27f, 0.033f}});
	on(B, 206, 0.42f, 0.01f, 0.032f); on(B, 250, 0.60f, 0.0f, 0.032f); on(B, 296, 0.78f, 0.0f, 0.031f); on(B, 340, 0.98f, 0.0f, 0.031f); on(B, 384, 1.13f, 0.0f, 0.030f); on(B, 428, 1.31f, 0.0f, 0.029f); on(B, 474, 1.46f, 0.0f, 0.028f); on(B, 520, 1.60f, 0.0f, 0.027f);
	on(B, 566, 1.72f, 0.0f, 0.026f); on(B, 604, 1.86f, 0.01f, 0.025f);
	add(B, {{-0.225f, 2.00f, 0.02f, 0.024f}, {-0.300f, 2.09f, 0.06f, 0.0235f}, {-0.385f, 2.06f, 0.09f, 0.0230f}, {-0.425f, 1.90f, 0.10f, 0.0225f}, {-0.390f, 1.66f, 0.10f, 0.0220f}, {-0.455f, 1.41f, 0.11f, 0.0215f}, {-0.415f, 1.14f, 0.11f, 0.0205f}, {-0.465f, 0.90f, 0.12f, 0.0185f}});
	int b = thread(B, 102, {0.010f, 0.08f, true, 0.0f, 4.5f, 2, 0.6f, 0.04f}); T[b].tear = 1.8f;
	// 细的一股：挂在弓背上，耷拉下去
	{ const strand m = T[a]; float s0 = 0; for (size_t i = 0; i < m.p.size(); i++) if (s0 == 0 && m.p[i].x > 0.28f && m.p[i].y > 1.12f) s0 = m.s[i];
		v3 k, p = along(m, s0 / m.s.back(), nullptr, &k); C.push_back({p.x, p.y, p.z, 0.0165f}); }
	add(C, {{0.47f, 1.10f, 0.04f, 0.0160f}, {0.45f, 0.92f, 0.06f, 0.0155f}, {0.54f, 0.74f, 0.07f, 0.0145f}, {0.51f, 0.58f, 0.08f, 0.0130f}});
	int c = thread(C, 103, {0.014f, 0.10f, false, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	fray(a, 5, 3.0f, 104); fray(b, 5, 3.6f, 105);
	habit h; h.seed = sd; h.role = 2; h.pull = V(-0.12f, -0.9f, 0); h.drag = 0.50f; h.longy = 0.50f; h.ang0 = 26; h.ang1 = 60; h.side = 0.26f; h.snap = 0.35f; h.lost = 0.06f; h.stub = 0.30f; h.kink = 0.50f; h.flat = 1.0f; h.wig = 0.14f; h.gap = 0.085f; h.tip = 0.0064f; h.room = 0.045f;
	h.in = [](v3 p) { return p.y > 0.30f && p.y < 2.52f && p.x > -0.98f && p.x < 0.76f && std::fabs(p.z) < 0.40f && p.x * p.x + p.z * p.z > sqr(POLE + 0.035f) ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.30f, 0.60f, 0.30f, 0.24f, 0.40f); g.dress(a, 0.88f, 0.99f, 0.16f, 0.30f, 0.44f); g.dress(b, 0.22f, 0.55f, 0.34f, 0.36f, 0.54f); g.dress(b, 0.66f, 0.95f, 0.24f, 0.28f, 0.46f); g.dress(c, 0.25f, 0.95f, 0.20f, 0.55f, 0.75f); g.lead(c); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(3);
#define MOSS(p, up) (0.50f * (up) + 0.5f * step01(0.5f, 0.05f, (p).y) - 0.66f)
#include "deadwood.hpp"
const hide HIDE = {0.027f, 1.10f, 0.013f, 0.008f, 1.0f, 0.4f, 0.95f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	return 0.10f + 0.95f * gn(q * V(5.0f, 2.2f, 5.0f), 721) + 0.25f * gn(q * 16.0f, 722) - (h.r < 0.016f ? 0.6f : 0.0f);
}
static const bool HASHED = (SOIL = {{-0.98f, 0.22f, 0.17f, 0.12f, 0.045f}, {0.15f, -0.42f, 0.12f, 0.10f, 0.045f}}, hash_all(BOX), true);

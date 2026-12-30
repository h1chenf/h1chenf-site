// 挂着的老藤：四根粗细不一的一起搭在枝子（或者崖沿、墙头）上，绕过去垂下来，到腰上拧成一股，底下又散开，长短不齐，头都是断的；
// 一拃一个鼓起来的节，节上有掉叶子留下的疤和一撮短须。整根是歪的、有肉的，不是一条直线；不打圈，免得像绳套。
// 搭的那根枝子要粗 8 到 14 厘米，正中在（0，3.02，-0.07）；挂崖沿的话把背后那截埋进去。
#include "quick.hpp"
static const box BOX = {{-0.95f, 0.05f, -0.60f}, {0.85f, 3.32f, 0.60f}};
#define KNEE(q, s) (0.13f + 1.9f * (q).r[0] + 0.03f * std::sin((q).seed * 2.1f))                 // 隔多远一个节：粗的隔得远
struct strand; static float knees(const strand& q, float s, float u, float v, float r);
#define FLESH(q, s, x, u, v, r) knees(q, s, u, v, r)
#define FLESH_TOP 1.5f
#include "grow.hpp"
static float node_at(const strand& q, float s, int& i) { float g = KNEE(q, s); i = (int)std::lround(s / g); return s - (i + 0.30f * (rnd1(i, q.seed + 921) - 0.5f)) * g; }      // 离最近的节多远
// 藤的横断面：四五缕拧在一起，像拧过的湿麻，不是圆的；隔一截鼓一个节，节偏在一边
static float knees(const strand& q, float s, float u, float v, float r) {
	int i; float e = node_at(q, s, i), w = 0.95f * r + 0.007f, a = 2.399f * i + q.seed, side = 0.5f + 0.5f * (u * std::cos(a) + v * std::sin(a)), big = step01(0.009f, 0.024f, r);
	float th = std::atan2(v, u) - (q.twist * s + q.seed * 0.731f), z = q.seed * 1.37f;
	float lob = std::fabs(std::cos(2.5f * th + 0.7f * gn(V(s * 2.1f, z, 0.4f), 923))), fat = 0.65f + 1.3f * gn(V(std::cos(th) * 1.2f, s * 0.9f + z, std::sin(th) * 1.2f), 924);
	return 0.97f + big * 0.24f * fat * (std::sqrt(lob) - 0.74f) + (0.13f + 0.24f * side * side) * std::exp(-sqr(e / w) * (e > 0 ? 1.25f : 0.75f));      // 节底下慢慢鼓起来，过了节收回去
}
// 搭过枝子的那截：背后断头、翻过去、垂到前头。x 在哪儿，lift 摞在别的藤上头高多少，back 背后垂多长
static std::vector<pin> over(float x, float r, float lift, float back) {
	float R = 0.115f + r + lift; std::vector<pin> c;
	c.push_back({x - 0.05f, 3.02f - back, -0.07f - R * 1.25f, r * 0.92f}); c.push_back({x - 0.03f, 3.02f - back * 0.45f, -0.07f - R * 1.06f, r * 0.96f});
	for (int i = 0; i <= 4; i++) { float a = (190.0f - 47.0f * i) * 0.01745329f; c.push_back({x + 0.012f * i, 3.02f + R * std::sin(a), -0.07f + R * std::cos(a), r}); }
	return c;
}
static int plant(int sd) {
	std::vector<pin> A = over(-0.04f, 0.050f, 0.0f, 0.34f), B = over(0.09f, 0.035f, 0.0f, 0.22f), D = over(-0.15f, 0.023f, 0.004f, 0.46f), E = over(0.18f, 0.018f, 0.0f, 0.30f), G = over(0.03f, 0.014f, 0.085f, 0.18f);
	auto add = [](std::vector<pin>& a, std::initializer_list<pin> b) { a.insert(a.end(), b); };
	// 两根粗的：搭过来以后互相拧着往下走，拧了一圈半，中间有的地方贴死、有的地方透亮；齐腰分开
	add(A, {{-0.03f, 2.74f, 0.09f, 0.050f}}); add(B, {{0.13f, 2.76f, 0.10f, 0.035f}});
	auto core = [](float y) { return V(0.05f + 0.075f * std::sin(2.3f * (y - 1.15f)) - 0.09f * sat(1.75f - y), y, 0.06f + 0.02f * std::sin(3.1f * y)); };
	for (int i = 0; i <= 11; i++) {
		float f = i / 11.0f, y = mix(2.56f, 1.24f, f), g = 2.75f + 9.8f * f + 0.5f * std::sin(5.0f * f), gap = 0.010f + 0.014f * std::sin(6.5f * f + 0.6f); v3 c = core(y), o = V(std::cos(g), 0.10f * std::sin(g), std::sin(g));
		v3 p = c + o * (0.036f + 0.4f * gap), q = c - o * (0.046f + 0.6f * gap);
		A.push_back({p.x, p.y, p.z, mix(0.049f, 0.042f, f)}); B.push_back({q.x, q.y + 0.02f, q.z, mix(0.034f, 0.028f, f)});
	}
	// 粗的接着往下垂到底，头往左翘起来，断了；细一点的往右一撇，断在膝盖上头
	add(A, {{-0.07f, 0.98f, 0.06f, 0.040f}, {0.03f, 0.72f, 0.07f, 0.037f}, {0.00f, 0.48f, 0.05f, 0.034f}, {-0.14f, 0.33f, 0.04f, 0.031f}, {-0.31f, 0.36f, 0.05f, 0.028f}});
	add(B, {{0.10f, 1.04f, 0.08f, 0.026f}, {0.21f, 0.88f, 0.09f, 0.024f}, {0.20f, 0.70f, 0.08f, 0.023f}, {0.28f, 0.55f, 0.07f, 0.021f}});
	int a = thread(A, 71, {0.016f, 0.06f, true, 0.0f, 8.0f, 2, 0.6f, 0.045f}), b = thread(B, 72, {0.012f, 0.0f, true, 0.0f, 10.0f, 2, 0.6f, 0.045f});
	// 左边单挂着的一根，右边早断了的半截，前头搭过去的一根细的
	add(D, {{-0.20f, 2.72f, 0.10f, 0.0225f}, {-0.30f, 2.36f, 0.08f, 0.022f}, {-0.26f, 1.98f, 0.06f, 0.021f}, {-0.35f, 1.58f, 0.07f, 0.020f}, {-0.44f, 1.20f, 0.08f, 0.018f}, {-0.38f, 0.86f, 0.07f, 0.016f}, {-0.47f, 0.60f, 0.06f, 0.014f}});
	int d = thread(D, 73, {0.030f, 0.10f, true, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	add(E, {{0.24f, 2.74f, 0.11f, 0.0175f}, {0.35f, 2.44f, 0.09f, 0.017f}, {0.31f, 2.14f, 0.07f, 0.016f}, {0.40f, 1.86f, 0.07f, 0.015f}, {0.37f, 1.66f, 0.08f, 0.014f}});
	int e = thread(E, 74, {0.026f, 0.10f, true, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	add(G, {{0.05f, 2.70f, 0.19f, 0.0138f}, {-0.09f, 2.30f, 0.17f, 0.0134f}, {-0.12f, 1.90f, 0.13f, 0.013f}, {0.02f, 1.52f, 0.12f, 0.0125f}, {0.12f, 1.42f, 0.14f, 0.0122f}, {0.06f, 1.02f, 0.13f, 0.011f}});
	int f = thread(G, 75, {0.024f, 0.10f, true, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	fray(a, 5, 2.2f, 76); fray(b, 4, 2.4f, 77);
	// 须：从节上出来，软的，往下耷拉
	habit h; h.seed = sd; h.role = 2; h.pull = V(-0.12f, -1.0f, 0); h.drag = 0.62f; h.longy = 0.42f; h.ang0 = 24; h.ang1 = 58; h.side = 0.20f; h.snap = 0.35f; h.lost = 0.06f; h.stub = 0.40f; h.kink = 0.55f; h.flat = 1.0f; h.wig = 0.16f; h.gap = 0.085f; h.tip = 0.0064f; h.room = 0.035f;
	h.in = [](v3 p) { return p.y > 0.14f && p.y < 3.26f && std::fabs(p.x) < 0.80f && std::fabs(p.z) < 0.45f ? 1.0f : 0.0f; };
	grower g(h); g.dress(a, 0.24f, 0.97f, 0.34f, 0.22f, 0.36f); g.dress(b, 0.70f, 0.98f, 0.26f, 0.34f, 0.50f); g.dress(d, 0.26f, 0.98f, 0.34f, 0.42f, 0.62f); g.dress(e, 0.34f, 0.98f, 0.32f, 0.45f, 0.66f); g.dress(f, 0.30f, 0.98f, 0.40f, 0.50f, 0.70f); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(7);
#define MOSS(p, up) (0.55f * (up) - 0.62f)
#include "deadwood.hpp"
const hide HIDE = {0.027f, 1.10f, 0.013f, 0.008f, 1.0f, 0.4f, 0.95f};      // 皮是一长条一长条的，边上翘着
static float cover(v3 q, const spot& h) {                          // 藤皮一条一条地翘，掉得一块有一块没有
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	return 0.10f + 0.95f * gn(q * V(5.0f, 2.2f, 5.0f), 721) + 0.25f * gn(q * 16.0f, 722) - (h.r < 0.016f ? 0.6f : 0.0f);
}
static const bool HASHED = (hash_all(BOX), true);

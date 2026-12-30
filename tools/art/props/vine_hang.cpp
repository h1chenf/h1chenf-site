// 搭在横枝上的老藤：一股粗的从左头绕着枝子缠一圈半，松开，在底下垂一个又宽又浅的弯兜，再从右边翻过枝子搭下来，断在离地一米；
// 左右各有一股细些的单搭着，长短错开，离得开开的；还有一股细的松松地缠在弯兜上。中间透得出天，哪儿都不拧成一把。
// 一拃一个鼓起来的节，节上有掉叶子留下的疤和一撮短须。整根是歪的、有肉的，不是一条直线。
// 搭的那根枝子（梁、崖沿也行）要平着，至少一米八长，粗 8 到 14 厘米，正中在（0，3.02，0）。
#include "quick.hpp"
static const box BOX = {{-1.30f, 0.80f, -0.42f}, {1.20f, 3.36f, 0.45f}};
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
// 贴着枝子绕：从 x0 走到 x1，角度从 a0 到 a1（0 = 前头，90 = 顶上，180 = 背后，270 = 底下），离枝子的芯子 R
static void wind_on(std::vector<pin>& c, float x0, float x1, float a0, float a1, float R, float r) {
	int n = std::max(2, (int)std::lround(std::fabs(a1 - a0) / 45.0f));
	for (int i = 0; i <= n; i++) { float f = i / (float)n, a = mix(a0, a1, f) * 0.01745329f, g = R * (1.0f + 0.05f * std::sin(5.0f * f + r * 90.0f)); c.push_back({mix(x0, x1, f), 3.02f + g * std::sin(a), g * std::cos(a), r}); }
}
static int plant(int sd) {
	auto add = [](std::vector<pin>& a, std::initializer_list<pin> b) { a.insert(a.end(), b); };
	const float bar = 0.064f; std::vector<pin> A, B, C, D;
	// 粗的那股：背后一个断头，绕一圈半，松开垂成弯兜（低处偏左），从背后翻上来，搭到前头往下
	add(A, {{-0.76f, 2.56f, -0.10f, 0.020f}, {-0.74f, 2.66f, -0.12f, 0.044f}, {-0.69f, 2.84f, -0.125f, 0.049f}});
	wind_on(A, -0.65f, -0.34f, 180, -350, bar + 0.052f, 0.050f);
	add(A, {{-0.31f, 2.83f, 0.120f, 0.049f}, {-0.29f, 2.63f, 0.110f, 0.048f}, {-0.20f, 2.46f, 0.085f, 0.047f}, {-0.02f, 2.385f, 0.055f, 0.046f}, {0.19f, 2.44f, 0.015f, 0.045f}, {0.36f, 2.57f, -0.040f, 0.045f}, {0.48f, 2.79f, -0.095f, 0.044f}});
	wind_on(A, 0.53f, 0.58f, 176, 10, bar + 0.046f, 0.044f);
	add(A, {{0.62f, 2.80f, 0.115f, 0.043f}, {0.57f, 2.52f, 0.100f, 0.042f}, {0.65f, 2.22f, 0.085f, 0.041f}, {0.61f, 1.94f, 0.075f, 0.039f}, {0.71f, 1.66f, 0.080f, 0.037f}, {0.68f, 1.40f, 0.075f, 0.035f}, {0.56f, 1.20f, 0.070f, 0.032f}, {0.53f, 1.08f, 0.075f, 0.029f}});
	int a = thread(A, 71, {0.013f, 0.04f, true, 0.0f, 8.0f, 2, 0.6f, 0.045f});
	// 左头单搭着的一股，到齐胸高
	add(B, {{-0.84f, 2.72f, -0.085f, 0.012f}, {-0.86f, 2.82f, -0.100f, 0.028f}});
	wind_on(B, -0.87f, -0.90f, 170, 5, bar + 0.033f, 0.031f);
	add(B, {{-0.93f, 2.78f, 0.100f, 0.030f}, {-0.89f, 2.50f, 0.085f, 0.029f}, {-0.98f, 2.20f, 0.075f, 0.027f}, {-0.94f, 1.94f, 0.070f, 0.025f}, {-1.05f, 1.72f, 0.075f, 0.023f}, {-1.11f, 1.58f, 0.080f, 0.020f}});
	int b = thread(B, 72, {0.016f, 0.05f, true, 0.0f, 9.0f, 2, 0.6f, 0.045f});
	// 右头短的一股
	add(C, {{0.80f, 2.58f, -0.075f, 0.009f}, {0.78f, 2.74f, -0.085f, 0.018f}});
	wind_on(C, 0.79f, 0.83f, 172, 8, bar + 0.022f, 0.020f);
	add(C, {{0.86f, 2.78f, 0.085f, 0.0195f}, {0.93f, 2.54f, 0.075f, 0.019f}, {0.90f, 2.30f, 0.070f, 0.018f}, {0.98f, 2.10f, 0.075f, 0.017f}, {0.95f, 1.98f, 0.080f, 0.015f}});
	int c = thread(C, 73, {0.022f, 0.07f, true, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	// 细的一股：从枝子上下来，在弯兜上松松地缠两圈，头耷拉下来一截
	add(D, {{-0.18f, 2.80f, -0.080f, 0.007f}, {-0.17f, 2.90f, -0.085f, 0.013f}});
	wind_on(D, -0.17f, -0.14f, 168, 20, bar + 0.016f, 0.0145f);
	add(D, {{-0.12f, 2.84f, 0.090f, 0.0142f}, {-0.20f, 2.66f, 0.160f, 0.0140f}, {-0.14f, 2.50f, 0.155f, 0.0138f}, {-0.07f, 2.35f, 0.070f, 0.0136f}, {0.02f, 2.37f, -0.012f, 0.0134f}, {0.12f, 2.50f, 0.010f, 0.0132f}, {0.20f, 2.50f, 0.070f, 0.0130f}, {0.27f, 2.38f, 0.070f, 0.0128f}, {0.25f, 2.20f, 0.050f, 0.0125f}, {0.32f, 2.05f, 0.050f, 0.0120f}, {0.29f, 1.93f, 0.055f, 0.0110f}});
	int d = thread(D, 74, {0.016f, 0.10f, true, 0.030f, 9.0f, 2, 0.6f, 0.04f});
	fray(a, 5, 2.2f, 76); fray(b, 4, 2.2f, 77);
	// 须：从节上出来，软的，往下耷拉
	habit h; h.seed = sd; h.role = 2; h.pull = V(-0.16f, -1.0f, 0); h.drag = 0.62f; h.longy = 0.40f; h.ang0 = 24; h.ang1 = 58; h.side = 0.20f; h.snap = 0.35f; h.lost = 0.06f; h.stub = 0.40f; h.kink = 0.55f; h.flat = 1.0f; h.wig = 0.16f; h.gap = 0.085f; h.tip = 0.0064f; h.room = 0.035f;
	h.in = [](v3 p) { return p.y > 0.95f && p.y < 3.28f && p.x > -1.20f && p.x < 1.10f && std::fabs(p.z) < 0.36f && !(p.y > 2.52f && p.y < 2.93f && p.x > -0.20f && p.x < 0.38f) ? 1.0f : 0.0f; };      // 弯兜里头空着
	grower g(h); g.dress(a, 0.42f, 0.98f, 0.30f, 0.26f, 0.42f); g.dress(b, 0.30f, 0.98f, 0.30f, 0.32f, 0.50f); g.dress(c, 0.34f, 0.98f, 0.28f, 0.42f, 0.62f); g.dress(d, 0.62f, 0.98f, 0.24f, 0.50f, 0.70f); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(6);
#define MOSS(p, up) (0.55f * (up) - 0.62f)
#include "deadwood.hpp"
const hide HIDE = {0.027f, 1.10f, 0.013f, 0.008f, 1.0f, 0.4f, 0.95f};      // 皮是一长条一长条的，边上翘着
static float cover(v3 q, const spot& h) {                          // 藤皮一条一条地翘，掉得一块有一块没有
	if (h.t < 0 || T[h.t].role == 3) return -1.0f;
	return 0.10f + 0.95f * gn(q * V(5.0f, 2.2f, 5.0f), 721) + 0.25f * gn(q * 16.0f, 722) - (h.r < 0.016f ? 0.6f : 0.0f);
}
static const bool HASHED = (hash_all(BOX), true);

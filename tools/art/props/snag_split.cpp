// 让雷劈开的树：劈口从半空一直撕到膝盖底下，底下收成一个尖；左边半棵还站着、带着树冠，右边半棵往外倒，顶上断成一把茬，
// 只剩根上一片没扯断的皮拽着。朝里的两面是平的生木头，一条条竖着起毛茬；口子当中还立着几片没跟着走的木片。
#include "quick.hpp"
static const box BOX = {{-3.35f, -0.22f, -1.10f}, {3.30f, 6.00f, 1.15f}};
#include "grow.hpp"
static const float FORK = 0.24f;                                   // 口子的尖离地多高
static int plant(int sd) {
	thread({{0.06f, -0.20f, 0.00f, 0.440f}, {0.05f, 0.12f, 0.00f, 0.392f}, {0.03f, 0.46f, 0.00f, 0.350f}, {0.03f, 0.82f, 0.00f, 0.300f}}, 81, {0.022f, 0.2f, false, 0.0f, 0.55f});
	int a = thread({{-0.03f, 0.36f, 0.00f, 0.310f}, {-0.10f, 0.80f, 0.00f, 0.292f}, {-0.23f, 1.35f, -0.01f, 0.266f}, {-0.40f, 1.92f, -0.01f, 0.236f}, {-0.60f, 2.46f, 0.00f, 0.205f}, {-0.76f, 2.95f, 0.03f, 0.176f}, {-0.86f, 3.42f, 0.04f, 0.146f}, {-1.02f, 3.86f, 0.00f, 0.114f}, {-1.32f, 4.28f, -0.05f, 0.084f}, {-1.36f, 4.70f, -0.06f, 0.056f}, {-1.60f, 5.06f, -0.04f, 0.032f}}, 82, {0.026f, 0.42f});
	int b = thread({{0.07f, 0.36f, 0.00f, 0.300f}, {0.20f, 0.74f, 0.00f, 0.278f}, {0.46f, 1.22f, -0.02f, 0.250f}, {0.80f, 1.72f, -0.05f, 0.222f}, {1.13f, 2.16f, -0.06f, 0.196f}, {1.45f, 2.56f, -0.04f, 0.170f}, {1.74f, 2.94f, -0.02f, 0.146f}}, 83, {0.022f, 0.35f, true});
	T[b].tear = 2.6f;
	int c = thread({{-0.71f, 2.62f, 0.04f, 0.110f}, {-0.98f, 2.88f, 0.10f, 0.098f}, {-1.42f, 3.03f, 0.16f, 0.082f}, {-1.98f, 3.00f, 0.20f, 0.066f}, {-2.42f, 3.16f, 0.20f, 0.046f}, {-2.80f, 3.22f, 0.18f, 0.030f}}, 84, {0.020f, 0.45f});
	int e = thread({{-0.94f, 3.60f, 0.02f, 0.090f}, {-0.70f, 3.96f, -0.08f, 0.078f}, {-0.36f, 4.18f, -0.14f, 0.062f}, {-0.26f, 4.56f, -0.16f, 0.046f}, {0.02f, 4.82f, -0.14f, 0.030f}}, 85, {0.020f, 0.55f});
	int f = thread({{1.36f, 2.29f, -0.03f, 0.088f}, {1.64f, 2.38f, 0.06f, 0.075f}, {1.98f, 2.24f, 0.14f, 0.059f}, {2.26f, 2.34f, 0.16f, 0.041f}, {2.52f, 2.20f, 0.14f, 0.028f}}, 86, {0.020f, 0.50f});      // 原来朝上的枝，跟着倒下去放平了
	peg(a, 0.36f, 168, 0.35f, 0.34f, 0.066f, 0.048f, 87, 0.55f); peg(b, 0.62f, -52, 0.40f, 0.22f, 0.050f, 0.036f, 88, 0.62f);
	int n0 = (int)T.size(); fray(b, 13, 2.6f, 89);
	for (int i = (int)T.size(); i-- > n0;) { float r; v3 c2 = along(T[b], 0.96f, &r); if (dot(T[i].p[0] - c2, V(-0.80f, 0.60f, 0)) > 0.10f * r) T.erase(T.begin() + i); }      // 朝里那半边已经劈掉了，上头不长刺
	// 口子当中没跟着两边走的木片：高的一片立着，旁边几片矮的；左边墙上翘出来两条，右边墙上翘出来一条
	strap({{0.05f, 0.14f, 0.03f, 0.075f}, {0.04f, 0.56f, 0.04f, 0.072f}, {0.06f, 1.04f, 0.05f, 0.064f}, {0.10f, 1.52f, 0.04f, 0.048f}, {0.12f, 1.92f, 0.03f, 0.022f}}, 101, 0.30f, 0.9f, 0.10f);
	strap({{0.08f, 0.14f, -0.08f, 0.060f}, {0.16f, 0.50f, -0.08f, 0.058f}, {0.29f, 0.86f, -0.08f, 0.046f}, {0.38f, 1.18f, -0.07f, 0.024f}}, 102, 0.32f, -0.9f, 0.10f);
	strap({{0.02f, 0.14f, -0.12f, 0.050f}, {-0.01f, 0.44f, -0.12f, 0.046f}, {-0.04f, 0.70f, -0.12f, 0.034f}, {-0.03f, 0.92f, -0.11f, 0.018f}}, 107, 0.36f, 1.2f, 0.10f);
	strap({{-0.28f, 1.16f, 0.04f, 0.070f}, {-0.27f, 1.62f, 0.07f, 0.062f}, {-0.25f, 2.08f, 0.09f, 0.044f}, {-0.18f, 2.46f, 0.10f, 0.020f}}, 103, 0.30f, 0.8f, 0.15f);
	strap({{-0.52f, 2.12f, 0.02f, 0.050f}, {-0.48f, 2.46f, 0.03f, 0.042f}, {-0.42f, 2.76f, 0.04f, 0.028f}, {-0.38f, 2.98f, 0.04f, 0.014f}}, 108, 0.32f, -0.8f, 0.15f);
	strap({{0.58f, 1.36f, 0.02f, 0.064f}, {0.70f, 1.74f, 0.04f, 0.054f}, {0.78f, 2.10f, 0.05f, 0.036f}, {0.79f, 2.38f, 0.05f, 0.016f}}, 104, 0.32f, -0.8f, 0.15f);
	strap({{-0.19f, 0.86f, 0.12f, 0.018f}, {-0.02f, 0.80f, 0.15f, 0.017f}, {0.16f, 0.86f, 0.13f, 0.016f}, {0.30f, 0.98f, 0.10f, 0.016f}}, 105, 0.60f, 2.0f, 0.0f, false);      // 还拽着两边的一缕
	// 右边半棵底下没扯断的皮：从根上连着，中间鼓开一条缝，上头又接回树身上
	strap({{0.44f, 0.16f, 0.12f, 0.120f}, {0.58f, 0.50f, 0.13f, 0.110f}, {0.77f, 0.84f, 0.12f, 0.100f}, {0.94f, 1.14f, 0.09f, 0.085f}, {1.05f, 1.44f, 0.05f, 0.066f}, {1.07f, 1.80f, 0.02f, 0.046f}}, 106, 0.22f, 0.10f, 0.20f, false);
	bend r{0.030f, 0.2f, false, 0.0f, 0.5f, 1, 1.0f};
	thread({{0.14f, 0.42f, 0.06f, 0.150f}, {0.42f, 0.20f, 0.12f, 0.150f}, {0.76f, 0.05f, 0.18f, 0.104f}, {1.08f, -0.01f, 0.14f, 0.068f}, {1.36f, -0.14f, 0.20f, 0.042f}}, 91, r);
	thread({{-0.12f, 0.42f, 0.08f, 0.145f}, {-0.36f, 0.18f, 0.20f, 0.135f}, {-0.66f, 0.04f, 0.26f, 0.092f}, {-0.94f, -0.12f, 0.38f, 0.054f}}, 92, r);
	thread({{0.02f, 0.34f, 0.18f, 0.115f}, {0.12f, 0.12f, 0.44f, 0.110f}, {0.06f, 0.00f, 0.70f, 0.074f}, {0.16f, -0.14f, 0.92f, 0.046f}}, 93, r);
	thread({{0.10f, 0.38f, -0.12f, 0.130f}, {0.34f, 0.12f, -0.34f, 0.115f}, {0.58f, -0.04f, -0.60f, 0.072f}}, 94, r);
	thread({{-0.12f, 0.38f, -0.10f, 0.130f}, {-0.40f, 0.12f, -0.26f, 0.115f}, {-0.72f, -0.06f, -0.40f, 0.070f}}, 95, r);
	habit h; h.seed = sd; h.pull = V(-0.55f, 0.45f, 0); h.drag = 0.26f; h.longy = 1.05f; h.ang0 = 26; h.ang1 = 58; h.side = 0.58f; h.snap = 0.38f; h.lost = 0.16f; h.room = 0.105f; h.kink = 0.36f;
	h.in = [](v3 p) { return p.y > 1.85f && p.y < 5.50f && p.x > -3.05f && p.x < 2.80f && std::fabs(p.z) < 0.85f && !(p.x > -0.62f && p.x < 1.30f && p.y < 3.75f) && !(p.x < -0.70f && p.y < 2.95f) ? 1.0f : 0.0f; };      // 口子里、口子上头那片天空着；左边大枝底下也空着，留给挂的藤
	grower g(h); g.dress(a, 0.62f, 0.98f, 0.34f, 0.36f, 0.60f, 0.3f); g.dress(c, 0.34f, 0.98f, 0.32f, 0.36f, 0.60f, 1.0f); g.dress(e, 0.35f, 0.98f, 0.30f, 0.38f, 0.62f, 0.6f); g.dress(f, 0.30f, 0.98f, 0.28f, 0.38f, 0.62f, 0.7f);
	g.lead(a); g.lead(c); g.lead(e); g.lead(f); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(8);
// 劈开的两面墙。每一面都是一片平的，靠着自己那半棵的芯子，往镜头这边转过来一点；墙上是顺着木纹一条条撕开的台阶，边上缺一块有一块
static float wall(int t, v3 p, float& s, float& u, v3& k) {        // 正的 = 劈掉了。s 走了多高，u 横着在哪儿
	const strand& q = T[t]; size_t i = 1; while (i + 1 < q.p.size() && q.p[i].y < p.y) i++;
	const float f = (p.y - q.p[i - 1].y) / std::max(q.p[i].y - q.p[i - 1].y, 1e-4f), y = p.y; const v3 c = mix(q.p[i - 1], q.p[i], clampf(f, i == 1 ? -3.0f : 0.0f, 1.0f)); const float r = mix(q.r[i - 1], q.r[i], sat(f));
	k = norm(mix(q.k[i - 1], q.k[i], sat(f))); const float side = t == 1 ? 1.0f : -1.0f, turn = mix(4.0f, t == 1 ? 22.0f : 36.0f, step01(0.50f, 1.40f, y)) * 0.01745329f;
	const v3 N = norm(V(k.y, -k.x, 0)) * side, n = N * std::cos(turn) + V(0, 0, std::sin(turn)), m = cross(k, n), e = p - c; s = y; u = dot(e, m);
	const float x0 = 0.030f, open = side > 0 ? x0 - T[1].p[0].x : T[2].p[0].x - x0;                    // 两面墙在尖上碰头
	float up = t == 1 ? step01(2.75f, 3.55f, y) : 0.0f, o = mix(open * 0.95f, r * (t == 1 ? -0.02f : -0.16f), sat((y - FORK) / 0.45f)) + r * 1.45f * up;
	const float a = gn(V(u * 7.0f, s * 0.70f, t * 3.1f), 933), b = gn(V(u * 19.0f, s * 1.3f, t * 5.7f), 934), g = gn(V(u * 46.0f, s * 2.4f, t * 1.7f), 935), live = step01(FORK, FORK + 0.35f, y);
	o += live * (0.026f * step01(0.02f, 0.05f, a + 0.22f * b) + 0.018f * step01(0.24f, 0.27f, a + 0.26f * b) - 0.022f * step01(-0.14f, -0.17f, a + 0.26f * b) + 0.010f * b + 0.005f * g + 0.05f * gn(V(t * 7.0f, s * 1.9f, 0.5f), 936));
	return dot(e, n) - o;
}
static float cleft(v3 p) {                                         // 两面墙中间那一块；尖底下接着一道往下收的裂缝
	float s, u; v3 k; float c = std::fmin(wall(1, p, s, u, k), wall(2, p, s, u, k)) * 0.85f;
	if (p.y < FORK + 0.12f) { float w = 0.016f * step01(0.02f, FORK, p.y), x = p.x - 0.030f - 0.028f * gn(V(1.3f, p.y * 4.0f, 0.2f), 931); c = std::fmax(c, std::fmin(w - std::fabs(x), (p.z - 0.14f) * 0.7f)); }
	return c;
}
static float torn_open(int t, v3 p, float d) { return t > 2 || p.y < 0.02f || p.y > 3.7f || d > 0.35f ? d : smax(d, cleft(p), 0.008f); }
#define TRIM(t, p, a, b, r, d, end) torn_open(t, p, d)
#define EXTRA
#define RAW_TONE 1.95f
#define MOSS(p, up) (0.50f * (up) + 0.95f * step01(0.55f, 0.0f, (p).y) + 0.25f * step01(0.2f, -0.5f, (p).x) - 0.92f)
#include "deadwood.hpp"
const hide HIDE = {0.050f, 0.20f, 0.021f, 0.013f, 0.40f, 0.9f};
static float extra(v3 p, float d, spot* h, bool) {
	if (h->t < 0 || d > 0.05f || h->mat) return d;
	if (T[h->t].flat > 0) { h->raw = h->t != 0 && T[h->t].seed != 106; return d; }
	if (h->t > 2 || p.y < 0.02f || p.y > 3.7f) return d;
	float c = cleft(p); if (c < -0.10f) return d;
	h->raw = c > -0.022f;
	h->burn = h->raw ? 0.9f * step01(0.78f, 0.34f, p.y + 0.35f * gn(p * V(3.0f, 1.2f, 3.0f), 941)) : 0.0f;      // 只有口子的尖上烧成了炭
	return d;
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.raw || T[h.t].role == 3) return -1.0f;
	if (T[h.t].flat > 0) return T[h.t].seed == 106 ? 0.6f : -1.0f;
	if (T[h.t].role == 1) return 0.35f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	float bald = h.end < 9.0f ? 1.4f * step01(0.50f, 0.10f, h.end) : 0.0f;
	if (h.t <= 2 && q.y > 0.2f && q.y < 3.7f) bald += 0.75f * step01(-0.075f, -0.015f, cleft(q));      // 劈口两边的皮也掀掉一窄条
	return 0.52f - bald + 0.60f * gn(q * V(2.8f, 1.5f, 2.8f), 721) + 0.22f * gn(q * 9.0f, 722) - 0.34f * step01(2.6f, 4.2f, q.y) - (h.r < 0.045f ? 0.35f : 0.0f);
}
static const bool HASHED = (SOIL = {{0.05f, 0.05f, 0.85f, 0.66f, 0.10f}, {0.85f, 0.16f, 0.45f, 0.30f, 0.05f}, {-0.70f, 0.26f, 0.42f, 0.30f, 0.05f}}, hash_all(BOX), true);

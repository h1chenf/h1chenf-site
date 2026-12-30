// 岸塌了露出来的根：水把底下的土掏空了，剩上头一块土檐子探出去悬着，左边还是实的，一直到地；再往左是塌下来的土，一截斜坡收进地里。
// 一条粗根顺着沿口爬到右头，拱出去又扎回地里，这块土就靠它吊着；肚子底下还垂着一条扎到地的、一条绕了个弯又回去的、一条断的和几撮细须。
// 顶上左高右低：最高 1.6 米，右头的沿 1.35 米。左头的坡脚已经收进地里，单摆着就行，也可以拿崖壁、大石头压住左边；底下可以是地，也可以是水。
#include "quick.hpp"
static const box BOX = {{-3.22f, -0.04f, -1.02f}, {2.12f, 1.78f, 0.98f}};
#include "grow.hpp"
// 土檐子的肚子：靠左是陡的，往右越来越平
static float belly(float x) { const float u = sat((x + 0.86f) / 2.10f); return 1.17f * (1.0f - std::pow(1.0f - u, 2.5f)); }
static int plant(int sd) {
	bend r{0.034f, 0.32f, false, 0.0f, 0.5f, 1, 1.0f}, x = r; x.torn = true; r.torn = true;
	// 顺着沿口爬的那条粗的，到右头拱出去，扎回地里
	int a = thread({{-1.75f, 0.96f, 0.20f, 0.112f}, {-1.20f, 1.10f, 0.42f, 0.104f}, {-0.62f, 1.02f, 0.55f, 0.097f}, {-0.05f, 1.15f, 0.52f, 0.090f}, {0.50f, 1.09f, 0.40f, 0.083f}, {0.98f, 1.19f, 0.25f, 0.077f}, {1.36f, 1.14f, 0.16f, 0.071f}, {1.63f, 0.94f, 0.17f, 0.064f}, {1.74f, 0.66f, 0.20f, 0.058f}, {1.67f, 0.36f, 0.22f, 0.055f}, {1.80f, 0.06f, 0.22f, 0.060f}, {1.90f, -0.20f, 0.20f, 0.064f}}, 701, r);
	int b = thread({{0.14f, 1.24f, -0.12f, 0.062f}, {0.33f, 0.98f, -0.03f, 0.055f}, {0.27f, 0.72f, 0.05f, 0.047f}, {0.43f, 0.46f, 0.08f, 0.039f}, {0.39f, 0.22f, 0.08f, 0.033f}, {0.52f, 0.00f, 0.09f, 0.032f}, {0.57f, -0.16f, 0.09f, 0.032f}}, 702, r);
	int c = thread({{-0.44f, 1.00f, 0.22f, 0.050f}, {-0.32f, 0.71f, 0.36f, 0.046f}, {-0.09f, 0.55f, 0.43f, 0.042f}, {0.10f, 0.64f, 0.35f, 0.038f}, {0.13f, 0.87f, 0.17f, 0.035f}, {0.03f, 1.12f, 0.00f, 0.032f}}, 703, {0.028f, 0.32f, false, 0.0f, 0.5f, 1, 1.0f});      // 绕个弯又扎回去的
	int e = thread({{0.74f, 1.30f, -0.32f, 0.064f}, {0.86f, 1.04f, -0.28f, 0.058f}, {0.80f, 0.84f, -0.24f, 0.053f}}, 704, x); fray(e, 5, 2.0f, 714);
	int f = thread({{1.00f, 1.24f, 0.06f, 0.034f}, {1.14f, 0.96f, 0.08f, 0.029f}, {1.06f, 0.72f, 0.10f, 0.023f}, {1.17f, 0.48f, 0.10f, 0.017f}, {1.11f, 0.30f, 0.11f, 0.012f}}, 705, r);
	int g = thread({{0.60f, 1.24f, 0.12f, 0.030f}, {0.66f, 1.00f, 0.16f, 0.026f}, {0.58f, 0.80f, 0.17f, 0.021f}, {0.67f, 0.60f, 0.17f, 0.015f}, {0.64f, 0.46f, 0.17f, 0.011f}}, 706, r);
	thread({{-1.12f, 1.00f, 0.42f, 0.050f}, {-0.96f, 0.76f, 0.58f, 0.046f}, {-1.05f, 0.48f, 0.63f, 0.041f}, {-0.86f, 0.24f, 0.68f, 0.037f}, {-0.80f, 0.02f, 0.74f, 0.036f}, {-0.76f, -0.16f, 0.76f, 0.036f}}, 707, r);      // 贴着土壁往下走的
	thread({{-0.98f, 0.62f, 0.58f, 0.032f}, {-0.78f, 0.52f, 0.60f, 0.028f}, {-0.66f, 0.30f, 0.58f, 0.024f}, {-0.50f, 0.12f, 0.62f, 0.021f}, {-0.44f, -0.10f, 0.64f, 0.020f}}, 709, r);
	// 横在裂口里绷着的几根
	thread({{-0.26f, 1.33f, 0.36f, 0.013f}, {-0.05f, 1.31f, 0.40f, 0.012f}, {0.14f, 1.25f, 0.39f, 0.012f}, {0.36f, 1.24f, 0.34f, 0.013f}}, 721, {0.010f, 0.12f, false, 0.0f, 0.5f, 1, 1.0f});
	thread({{-0.24f, 1.36f, 0.05f, 0.017f}, {-0.02f, 1.345f, 0.08f, 0.016f}, {0.16f, 1.29f, 0.07f, 0.016f}, {0.38f, 1.27f, 0.05f, 0.017f}}, 722, {0.010f, 0.12f, false, 0.0f, 0.5f, 1, 1.0f});
	thread({{-0.22f, 1.22f, 0.44f, 0.010f}, {-0.01f, 1.23f, 0.47f, 0.009f}, {0.15f, 1.15f, 0.46f, 0.009f}, {0.34f, 1.18f, 0.38f, 0.010f}}, 723, {0.012f, 0.12f, false, 0.0f, 0.5f, 1, 1.0f});
	// 土底下吊着的细须，一小撮一小撮的
	const float hx[][3] = {{-0.14f, 0.10f, 0.30f}, {-0.07f, 0.04f, 0.20f}, {0.50f, 0.10f, 0.38f}, {0.56f, 0.06f, 0.25f}, {0.93f, -0.20f, 0.46f}, {1.22f, 0.02f, 0.36f}, {1.28f, 0.05f, 0.23f}, {1.02f, -0.34f, 0.30f}, {0.26f, 0.30f, 0.24f}, {0.40f, -0.30f, 0.48f}};
	for (int i = 0; i < 10; ++i) { const float X = hx[i][0], Z = hx[i][1], L = hx[i][2], y = belly(X) + 0.12f, s = 0.18f * (rnd(mixh(910 + i)) - 0.5f), u = 0.14f * (rnd(mixh(930 + i)) - 0.5f); thread({{X, y, Z, 0.0100f}, {X + u, y - 0.12f - 0.30f * L, Z, 0.0092f}, {X + s, y - 0.12f - 0.66f * L, Z + 0.03f, 0.0082f}, {X + s + 0.6f * u, y - 0.12f - L, Z + 0.02f, 0.0068f}}, 950 + i, {0.016f, 0.12f, false, 0.0f, 0.5f, 1, 1.0f}); }
	habit h; h.seed = sd; h.role = 1; h.pull = V(0.0f, -1.0f, 0); h.drag = 0.66f; h.longy = 0.62f; h.ang0 = 22; h.ang1 = 58; h.side = 0.30f; h.snap = 0.32f; h.lost = 0.06f; h.stub = 0.30f; h.kink = 0.42f; h.flat = 1.0f; h.room = 0.075f; h.wig = 0.17f; h.gap = 0.11f; h.tip = 0.0070f;
	h.in = [](v3 p) { return p.y > 0.03f && p.y < 1.25f && p.x > -0.60f && p.x < 2.00f && p.z > -0.70f && p.z < 0.78f ? 1.0f : 0.0f; };
	grower q(h); q.dress(a, 0.58f, 0.92f, 0.22f, 0.20f, 0.40f); q.dress(b, 0.30f, 0.86f, 0.20f, 0.26f, 0.48f); q.dress(c, 0.25f, 0.62f, 0.24f, 0.24f, 0.44f); q.dress(e, 0.50f, 0.90f, 0.20f, 0.26f, 0.44f); q.dress(f, 0.36f, 0.96f, 0.20f, 0.34f, 0.58f); q.dress(g, 0.30f, 0.96f, 0.22f, 0.36f, 0.60f); q.run();
	// 坡上头露着的：一条从坎子底下钻出来，顺着坡往下爬，到坡脚又扎回去；一条横过去的细的
	thread({{-1.42f, 1.18f, 0.22f, 0.054f}, {-1.66f, 1.12f, 0.40f, 0.052f}, {-1.86f, 0.95f, 0.46f, 0.048f}, {-2.05f, 0.83f, 0.44f, 0.044f}, {-2.28f, 0.66f, 0.48f, 0.040f}, {-2.46f, 0.43f, 0.44f, 0.036f}, {-2.60f, 0.08f, 0.44f, 0.032f}}, 731, r);
	thread({{-1.62f, 0.98f, 0.58f, 0.024f}, {-1.78f, 0.82f, 0.66f, 0.023f}, {-1.98f, 0.74f, 0.64f, 0.021f}, {-2.12f, 0.52f, 0.66f, 0.019f}, {-2.34f, 0.38f, 0.62f, 0.017f}, {-2.44f, 0.18f, 0.60f, 0.016f}}, 732, r);
	return (int)T.size();
}
static const int PLANTED = plant(3);
#define EXTRA
#define OTHER
#define MOSS(p, up) (0.55f * (up) + 0.55f * step01(0.95f, 1.35f, (p).y) - 0.72f)
#define TEXEL 0.0039f
#include "deadwood.hpp"
const hide HIDE = {0.040f, 0.16f, 0.013f, 0.008f, 0.5f, 0.7f};
static const rock STONES[] = {{V(-0.60f, 0.62f, 0.44f), 0.135f, 0.8f, 1.15f, 1.0f, 41}, {V(0.44f, 1.06f, 0.24f), 0.105f, 1.0f, 1.3f, 0.9f, 42}, {V(-1.42f, 0.52f, 0.60f), 0.170f, 1.0f, 0.85f, 1.1f, 43}, {V(1.20f, 1.235f, 0.02f), 0.085f, 0.9f, 1.2f, 1.0f, 44}, {V(-0.28f, 1.24f, 0.52f), 0.070f, 1.0f, 1.2f, 1.0f, 45}, {V(0.02f, 0.06f, 0.44f), 0.130f, 0.8f, 1.1f, 1.0f, 46}, {V(0.86f, 0.04f, 0.20f), 0.090f, 0.8f, 1.2f, 1.0f, 47},
	{V(-1.98f, 0.60f, 0.52f), 0.130f, 0.9f, 1.1f, 1.0f, 48}, {V(-2.50f, 0.36f, 0.20f), 0.150f, 0.8f, 1.15f, 1.0f, 49}, {V(-2.86f, 0.05f, 0.40f), 0.100f, 0.8f, 1.2f, 1.0f, 50}};
// 滑到坡上的两块草皮，还没散
static const rock CLODS[] = {{V(-2.03f, 0.74f, 0.02f), 0.160f, 0.75f, 1.05f, 0.8f, 61}, {V(-2.55f, 0.33f, -0.22f), 0.130f, 0.75f, 1.1f, 0.9f, 62}};
// 顶上那条线：左高右低；左头是塌下来的坡，上头一道小陡坎，底下缓缓收进地里
static float crest(float x) {
	static const float X[] = {-3.30f, -3.06f, -2.80f, -2.46f, -2.16f, -1.92f, -1.76f, -1.60f, -1.40f, -0.70f, 0.03f, 2.40f}, Y[] = {-0.20f, -0.06f, 0.12f, 0.42f, 0.66f, 0.86f, 1.22f, 1.48f, 1.58f, 1.51f, 1.43f, 1.43f};
	if (x <= X[0]) return Y[0]; for (int i = 0; i < 11; i++) if (x < X[i + 1]) { const float t = (x - X[i]) / (X[i + 1] - X[i]); return mix(Y[i], Y[i + 1], t); } return Y[11];
}
// 土：上头平，前头直，底下掏空；最上头一拃是草根缠着的皮，比底下的土多探出去一点
static float bank(v3 p) {
	const float n0 = gn(V(p.x * 1.7f, 0.3f, p.z * 1.7f), 731), n1 = gn(p * 4.5f, 732), peak = 0.25f * (crest(p.x - 0.05f) + crest(p.x + 0.05f)) + 0.5f * crest(p.x), lean = (crest(p.x + 0.06f) - crest(p.x - 0.06f)) / 0.12f, sod = step01(peak - 0.23f, peak - 0.13f, p.y + 0.05f * gn(V(p.x * 3.0f, 0.7f, p.z * 3.0f), 737)) * step01(-1.80f, -1.55f, p.x);
	// 檐子已经跟里头的土裂开一道口子，右边整块往下坐了一点，还没掉，全靠根拉着
	const float split = 0.03f + 0.13f * gn(V(0.7f, p.y * 2.2f, p.z * 1.6f), 739) + 0.035f * gn(p * V(3.0f, 9.0f, 7.0f), 740), gap = 0.055f * sat((p.y - 0.96f) / 0.44f), past = step01(split - 0.01f, split + 0.01f, p.x);
	const float top = peak - past * (0.045f + 0.070f * sat((p.x - split) / 1.3f)) + 0.040f * n0 + 0.022f * gn(V(p.x * 5.0f, 1.3f, p.z * 5.0f), 733) + step01(-1.5f, -1.9f, p.x) * (0.07f * gn(V(p.x * 2.6f, 4.1f, p.z * 2.2f), 743) + 0.10f * (p.z < 0.1f ? 0.1f - p.z : 0.0f));      // 坡是歪的：靠后头高一点
	const float q = p.x + 0.22f * gn(V(0.8f, p.y * 1.6f, p.z * 1.9f), 734) - 0.18f * step01(0.1f, 0.6f, p.z);
	const float bot = belly(q) + 0.07f * gn(V(p.x * 3.4f, 2.3f, p.z * 3.4f), 738), slope = 1.0f + 1.9f * std::pow(1.0f - sat((q + 0.86f) / 2.10f), 1.5f) * (q > -0.86f ? 1.0f : 0.0f);
	const float under = q < -0.86f ? -(0.10f - (q + 0.86f)) : (bot - p.y) / slope;
	const float front = 0.60f - 0.16f * step01(-0.4f, 1.4f, p.x) + 0.10f * gn(V(p.x * 1.9f, p.y * 1.4f, 0.6f), 735) + 0.05f * n1 + 0.10f * step01(0.7f, 0.0f, p.y) + 0.055f * sod;
	const float right = 1.36f + 0.12f * gn(V(0.3f, p.y * 3.0f, p.z * 2.4f), 736) - 0.34f * sqr(p.z + 0.15f) + 0.07f * sod;
	float d = smax((p.y - top) / std::sqrt(1.0f + lean * lean), under, 0.05f); d = smax(d, p.z - front, 0.06f); d = smax(d, p.x - right, 0.06f); d = smax(d, -0.80f - p.z, 0.05f); 
	if (gap > 0) d = smax(d, gap - std::fabs(p.x - split), 0.015f);
	return d * 0.72f;
}
static float extra(v3 p, float d, spot* h, bool) {
	float e = bank(p); if (e < 0.09f) e = crumb(p, e, 0.036f, 5.5f) * 0.88f;
	if (p.x < -1.6f) for (const rock& q : CLODS) if (dot(p - q.c, p - q.c) < sqr(q.r * 2.4f)) e = smin(e, crumb(p, boulder(p, q), 0.020f, 9.0f) * 0.9f, 0.015f);
	int m = 3; for (const rock& q : STONES) { if (dot(p - q.c, p - q.c) > sqr(q.r * 2.4f)) continue; float s = boulder(p, q); if (s < e) m = 2; e = smin(e, s, 0.012f); }
	if (e < d) h->mat = m;
	return smin(d, e, 0.028f);
}
// 土：上头一拃是黑的腐土，扎满细须；底下是黄土，浅一些，夹着小石子
static float other_skin(v3 p, const spot&, float d) {
	const cell c = worley(p * 30.0f, 683, 1.0f);
	return d + 0.0080f * fbm(p * 26.0f, 4, 684, 0.62f) + 0.0045f * std::fabs(gn(p * 60.0f, 685)) - 0.0085f * step01(0.32f, 0.18f, c.f1) * (rnd(c.id) < 0.26f ? 1.0f : 0.0f) + 0.0014f * gn(p * 170.0f, 686);
}
static Paint other_paint(v3 p, v3 n, const spot&, float cave, float edge) {
	const cell c = worley(p * 30.0f, 683, 1.0f); const float grit = rnd(c.id) < 0.26f && c.f1 < 0.26f ? 1.0f : 0.0f, dark = std::max(step01(-1.85f, -1.60f, p.x) * step01(crest(p.x) - 0.31f, crest(p.x) - 0.17f, p.y + 0.10f * gn(p * V(2.2f, 3.0f, 2.2f), 741)), 0.8f * step01(0.24f, 0.17f, std::min(len(p - CLODS[0].c), len(p - CLODS[1].c) + 0.04f))), dry = step01(-0.10f, 0.35f, gn(p * 3.7f, 704) + 0.35f * n.y + 0.4f * edge - 0.3f * cave);
	float t = mix(0.150f, 0.080f, dark) * mix(0.72f, 1.30f, dry) * (1.0f + 0.45f * gn(p * 11.0f, 701) + 0.5f * gn(p * 70.0f, 702)) * mix(1.0f, 0.34f, cave) * (1.0f + 0.7f * edge); t = mix(t, 0.24f * (0.7f + 0.6f * rnd(mixh(c.id + 3))), grit);
	return {V(1.10f, 1.0f, 0.86f) * t, mix(0.98f, 0.80f, step01(0.05f, 0.40f, gn(p * 6.0f, 703) + 0.4f * cave)), 0.50f};
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	return 0.18f + 0.75f * gn(q * V(3.4f, 3.0f, 3.4f), 721) + 0.2f * gn(q * 12.0f, 722) - (h.r < 0.020f ? 0.5f : 0.0f);
}
static const bool HASHED = (SOIL = {{0.46f, 0.16f, 0.62f, 0.44f, 0.13f}, {-0.62f, 0.42f, 0.46f, 0.40f, 0.20f}, {1.80f, 0.20f, 0.22f, 0.24f, 0.08f}}, hash_all(BOX), true);

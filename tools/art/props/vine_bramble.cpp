// 往外走的枯刺藤：右边一丛根上抽出几条长藤，拱出去、梢头扎进土里，在那儿又长出一丛，再拱、再扎，一拱比一拱矮，往左走。
// 拱有高有低，往前往后岔着，不排成一溜；最高那拱旁边有一条从半腰折了，折下来的半截倒挂着。拱底下透得出天。藤上长着粗短的倒钩刺。
// 摆法：扎在泥地、墙根、路边都行，矮的那头朝人走的方向。脚在地里。
#include "quick.hpp"
static const box BOX = {{-1.72f, -0.10f, -0.62f}, {1.62f, 1.24f, 0.66f}};
#define KNEE(q, s) 0.11f
struct strand; static float knees(const strand& q, float s, float u, float v, float r);
#define FLESH(q, s, x, u, v, r) knees(q, s, u, v, r)
#define FLESH_TOP 1.4f
#include "grow.hpp"
static float knees(const strand& q, float s, float u, float v, float r) {      // 五棱的藤：棱不是一样高，隔一拃一个节
	const float th = std::atan2(v, u) - q.twist * s, e = s - 0.11f * std::round(s / 0.11f), big = step01(0.007f, 0.016f, r);
	return 0.98f + big * 0.09f * std::cos(5.0f * th + 0.6f * std::sin(9.0f * s + q.seed)) + 0.17f * std::exp(-sqr(e / (0.010f + 0.4f * r)));
}
// 一拱：从（x0，z0）拱到（x1，z1），最高 h，走到 top 成到顶。先直着往上冲，过了顶慢慢坠下来；末了那 lie 成贴着地拖一截，梢扎进土里。
// 弯得顺，隔一拃轻轻拐一下，不是一条圆弧。upto = 走到几成就断了
static int arch(float x0, float z0, float x1, float z1, float h, float top, float lie, float r0, float r1, int seed, float upto = 1.0f, float wave = 0.015f) {
	dice d(seed * 37 + 5); std::vector<pin> c; const float dx = x1 - x0, dz = z1 - z0, w0 = d(0.0f, 6.28f), w1 = d(0.0f, 6.28f), land = 1.0f - lie; const int n = std::max(8, (int)std::lround((std::fabs(dx) + 1.6f * h) / 0.13f));
	for (int i = 0; i <= n; i++) {
		const float u = i / (float)n; if (u > upto) break;
		const float up = u < top ? std::pow(std::sin(1.5708f * u / top), 0.80f) : u < land ? 1.0f - std::pow((u - top) / (land - top), 1.9f) : 0.0f, x = std::pow(u, 1.30f), on = (i && i < n) ? 1.0f : 0.0f;
		float y = i == 0 ? -0.10f : i == n ? -0.045f : h * up + on * d(-wave, wave) + 0.030f * h * std::sin(9.0f * u + w0); if (i && i < n) y = std::max(y, 0.012f);
		c.push_back({x0 + dx * x + on * (d(-wave, wave) + 0.03f * std::sin(7.0f * u + w1)), y, z0 + dz * x + on * (d(-wave, wave) + 0.05f * std::sin(6.0f * u + w0)), mix(r0, r1, u)});
	}
	return thread(c, seed, {0.006f, 0.14f, upto < 1.0f, 0.030f, 1.2f, 2, 0.6f, 0.04f});
}
// 倒钩刺：长在棱上，尖往根那边钩
static void thorns(int t, float f0, float f1, float every, int seed) {
	const strand q = T[t]; dice d(seed); const float L = q.s.back(); int n = 0;
	for (float at = f0 * L; at < f1 * L; at += every * d(0.6f, 1.5f), n++) {
		float R; v3 k, p = along(q, at / L, &R, &k); v3 u = norm(cross(k, std::fabs(k.z) < 0.9f ? V(0, 0, 1) : V(1, 0, 0))), b = cross(k, u); const float a = 2.51f * n + d(-0.4f, 0.4f); v3 o = u * std::cos(a) + b * std::sin(a);
		if (p.y < 0.03f) continue;
		const float l = d(0.016f, 0.026f); strand w; w.seed = seed * 41 + n; w.kind = 2; w.role = 3; w.from = t; w.born = at; w.root = R; w.till = -1;
		w.p = {p + o * (0.4f * R), p + o * (R + 0.45f * l) - k * (0.10f * l), p + o * (R + l) - k * (0.55f * l)}; w.r = {0.0066f, 0.0050f, 0.0016f}; finish(w); T.push_back(w);
	}
}
static int plant(int sd) {
	std::vector<int> all; auto put = [&](int t) { all.push_back(t); return t; };
	// 右边老的一丛
	put(arch(1.02f, 0.02f, -0.02f, 0.06f, 1.04f, 0.40f, 0.00f, 0.0155f, 0.0088f, 201));
	put(arch(1.06f, -0.07f, 0.16f, -0.36f, 0.80f, 0.46f, 0.12f, 0.0135f, 0.0080f, 202));
	put(arch(1.10f, 0.08f, 0.46f, 0.44f, 0.50f, 0.36f, 0.16f, 0.0120f, 0.0078f, 203));
	put(arch(1.12f, 0.00f, 1.54f, 0.20f, 0.40f, 0.44f, 0.10f, 0.0110f, 0.0076f, 204));
	T[put(arch(0.98f, 0.10f, 0.10f, 0.30f, 0.92f, 0.52f, 0.00f, 0.0125f, 0.0090f, 215, 0.52f))].tear = 2.4f;      // 走到半路断了的
	int up = put(thread({{1.05f, -0.10f, 0.03f, 0.0155f}, {1.07f, 0.24f, 0.02f, 0.0150f}, {1.12f, 0.50f, 0.03f, 0.0145f}, {1.15f, 0.76f, 0.03f, 0.0138f}, {1.22f, 0.98f, 0.04f, 0.0130f}, {1.23f, 1.02f, 0.04f, 0.0125f}}, 205, {0.008f, 0.30f, true, 0.030f, 1.2f, 2, 0.6f, 0.04f})); T[up].tear = 2.6f;      // 折了的一条：半截连着皮倒挂着，折的地方是个尖角
	put(thread({{1.214f, 0.968f, 0.045f, 0.0118f}, {1.262f, 0.880f, 0.065f, 0.0118f}, {1.318f, 0.740f, 0.09f, 0.0112f}, {1.290f, 0.600f, 0.11f, 0.0104f}, {1.372f, 0.460f, 0.11f, 0.0092f}, {1.350f, 0.350f, 0.13f, 0.0080f}}, 206, {0.008f, 0.40f, false, 0.030f, 1.2f, 2, 0.6f, 0.04f}));
	T[put(thread({{1.13f, -0.10f, -0.05f, 0.0140f}, {1.16f, 0.12f, -0.06f, 0.0135f}, {1.23f, 0.27f, -0.08f, 0.0130f}}, 216, {0.006f, 0.30f, true, 0.030f, 1.2f, 2, 0.6f, 0.04f}))].tear = 2.4f;
	// 中间一丛：头一拱扎下来的地方
	put(arch(-0.02f, 0.04f, -0.96f, 0.10f, 0.64f, 0.38f, 0.00f, 0.0130f, 0.0082f, 207));
	put(arch(-0.06f, 0.00f, -0.66f, -0.32f, 0.44f, 0.46f, 0.20f, 0.0110f, 0.0076f, 208));
	put(arch(0.02f, 0.09f, 0.42f, 0.22f, 0.27f, 0.42f, 0.14f, 0.0100f, 0.0074f, 209));
	T[put(arch(-0.03f, 0.09f, -0.90f, 0.40f, 0.56f, 0.44f, 0.00f, 0.0118f, 0.0086f, 210, 0.62f))].tear = 2.2f;
	T[put(thread({{0.01f, -0.10f, 0.03f, 0.0125f}, {0.03f, 0.18f, 0.03f, 0.0120f}, {-0.03f, 0.40f, 0.02f, 0.0112f}, {0.02f, 0.54f, 0.03f, 0.0105f}}, 217, {0.006f, 0.30f, true, 0.030f, 1.2f, 2, 0.6f, 0.04f}))].tear = 2.4f;
	// 左边最嫩的一丛
	put(arch(-0.96f, 0.10f, -1.60f, 0.04f, 0.35f, 0.40f, 0.10f, 0.0102f, 0.0072f, 211, 1.0f, 0.016f));
	put(arch(-0.93f, 0.06f, -1.34f, -0.24f, 0.21f, 0.46f, 0.16f, 0.0090f, 0.0070f, 212, 1.0f, 0.014f));
	put(thread({{-0.95f, -0.08f, 0.12f, 0.0092f}, {-0.98f, 0.12f, 0.13f, 0.0088f}, {-0.93f, 0.27f, 0.15f, 0.0080f}, {-0.97f, 0.38f, 0.15f, 0.0070f}}, 218, {0.005f, 0.30f, false, 0.030f, 1.2f, 2, 0.6f, 0.04f}));
	// 躺在地上的老藤
	put(thread({{0.88f, -0.03f, 0.18f, 0.0125f}, {0.72f, 0.035f, 0.24f, 0.0120f}, {0.44f, 0.020f, 0.12f, 0.0115f}, {0.18f, 0.060f, 0.20f, 0.0105f}, {-0.12f, 0.018f, 0.28f, 0.0095f}}, 213, {0.008f, 0.30f, true, 0.030f, 1.2f, 2, 0.6f, 0.04f}));
	put(thread({{-0.30f, -0.03f, -0.10f, 0.0110f}, {-0.50f, 0.045f, -0.06f, 0.0105f}, {-0.74f, 0.018f, 0.22f, 0.0100f}, {-1.06f, 0.050f, 0.30f, 0.0085f}}, 214, {0.008f, 0.30f, false, 0.030f, 1.2f, 2, 0.6f, 0.04f}));
	habit h; h.seed = sd; h.role = 2; h.pull = V(-0.35f, 0.7f, 0); h.drag = 0.34f; h.longy = 0.62f; h.ang0 = 34; h.ang1 = 70; h.side = 0.22f; h.snap = 0.30f; h.lost = 0.10f; h.stub = 0.30f; h.kink = 0.42f; h.flat = 0.9f; h.wig = 0.10f; h.gap = 0.070f; h.tip = 0.0062f; h.room = 0.040f;
	h.in = [](v3 p) { return p.y > 0.03f && p.y < 1.18f && std::fabs(p.x) < 1.56f && std::fabs(p.z) < 0.54f ? 1.0f : 0.0f; };
	grower g(h); for (int t : all) g.dress(t, 0.16f, 0.90f, 0.155f, 0.56f, 0.78f, 0.85f); g.run();
	for (size_t i = 0; i < all.size(); i++) thorns(all[i], 0.06f, 0.94f, 0.062f, 300 + (int)i);
	return (int)T.size();
}
static const int PLANTED = plant(3);
#define MOSS(p, up) (0.40f * (up) + 0.4f * step01(0.3f, 0.05f, (p).y) - 0.74f)
#include "deadwood.hpp"
const hide HIDE = {0.020f, 1.6f, 0.006f, 0.004f, 1.0f, 0.3f, 0.95f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	return 0.20f + 0.9f * gn(q * V(6.0f, 6.0f, 6.0f), 721);
}
static const bool HASHED = (SOIL = {{1.05f, 0.02f, 0.22f, 0.15f, 0.075f}, {0.01f, 0.05f, 0.16f, 0.12f, 0.05f}, {-0.92f, 0.09f, 0.12f, 0.09f, 0.035f}}, hash_all(BOX), true);

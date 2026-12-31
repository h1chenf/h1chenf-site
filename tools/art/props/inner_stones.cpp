// 路里头那半边，拾（泥路用）：从路上捡出来扔到里头的石头，年深日久堆成断断续续的一溜，跟地里长出来的一样。
// 谁做的：走路的人、赶车的人，绊了脚就捡起来往里一扔。怎么坏的：没人管，底下的陷进土里，草从缝里长出来，有几颗又滚回路上。
// 影子：往里一溜高高低低的石头，一堆大、一堆小，当中豁着一段空的；最大的一块半埋着，坐得下人。
static const int VAR = 167;
#define INNER_MUD(x) 1.0f
#define VERGE_TOP 0.52f
#include "inner.hpp"
static float LAND(float x, float z, float y) {
	const float in = step01(-1.80f, -2.60f, z), n = gn(V(x * 0.8f, 0.5f, z * 1.5f), 16711), m = gn(V(x * 2.4f, 0.5f, z * 3.2f), 16712);
	y += in * (0.028f * n + 0.022f * m) + 0.012f * gn(V(x * 1.6f, 0.5f, z * 4.0f), 16713) * step01(-1.15f, -1.45f, z);
	y += hump(x, z, 2.05f, -2.98f, 1.10f, 0.42f, 0.085f) + hump(x, z, 5.80f, -3.00f, 1.25f, 0.44f, 0.100f) + hump(x, z, 3.85f, -3.12f, 0.50f, 0.30f, 0.035f);              // 石头底下淤起来的土
	return y - 0.026f * bell(std::hypot((x - 3.95f) / 0.62f, (z + 2.45f) / 0.24f), 0.8f);
}
static float SPARED(float, float z) { return 0.45f * step01(-1.5f, -2.1f, z); }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float in = step01(-1.9f, -2.6f, z), pile = std::fmax(hump(x, z, 2.05f, -2.98f, 1.2f, 0.5f, 1.0f), hump(x, z, 5.80f, -3.00f, 1.35f, 0.52f, 1.0f)); m.sod = -0.28f + 0.46f * in; m.grit = 0.05f + 0.10f * pile; m.litter = -0.06f + 0.20f * in; return m; }
static float BRIGHT(float, float z) { return mix(0.75f, 0.25f, step01(-1.5f, -2.4f, z)); }
static void STONES(std::vector<block>& q) {
	PAVED = 0;
	// 两堆：底下的大、埋得深，上头的小、搁着。一颗不压着一颗悬空
	struct heap { float x0, x1, z, big; int n, s; }; static const heap H[] = {{1.15f, 3.00f, -2.92f, 0.150f, 26, 0}, {4.75f, 6.95f, -2.95f, 0.185f, 34, 100}};
	std::vector<v3> put;
	for (const heap& h : H) for (int i = 0; i < h.n * 6; i++) {
		if ((int)put.size() >= (h.s ? H[0].n + h.n : h.n)) break;
		const int s = 16720 + h.s * 7 + i; const float t = rnd1(s, 16721), x = mix(h.x0, h.x1, t), r = h.big * (0.34f + 0.66f * std::pow(rnd1(s, 16722), 1.6f)) * (0.75f + 0.5f * std::sin(3.14f * t)), z = h.z + 0.30f * (rnd1(s, 16723) - 0.5f) * (1.0f + 0.4f * std::sin(3.14f * t));
		float base = set_on(x, z); bool on = false; bool clash = false;
		for (const v3& o : put) { const float d = std::hypot(x - o.x, z - o.z), R = o.y; if (d < 0.62f * (r + R)) { clash = true; break; } if (d < 0.95f * (r + R)) on = true; } (void)on;
		if (clash) continue; put.push_back(V(x, r, z));
		const float hy = r * (0.62f + 0.25f * rnd1(s, 16724)); q.push_back({V(x, base + hy * (0.30f + 0.35f * rnd1(s, 16725)), z), V(r * (1.05f + 0.45f * rnd1(s, 16726)), hy, r * (0.85f + 0.2f * rnd1(s, 16727))), 1.4f * (rnd1(s, 16728) - 0.5f), 0.5f * (rnd1(s, 16729) - 0.5f), 0.5f * (rnd1(s, 16730) - 0.5f), 16800 + (int)q.size(), 0.85f + 0.2f * rnd1(s, 16731), 3, 0.0f, 0.66f + 0.30f * rnd1(s, 16732), 0.0f, 0.0f, rnd1(s, 16733) < 0.5f ? 0.012f : 0.0f, 0.0f});
	}
	drop_stone(q, 5.950f, -2.700f, V(0.300f, 0.150f, 0.200f), 0.22f, 0.06f, -0.08f, 16741, 0.36f, 0.86f, 0.95f, 3, 0.016f);                       // 最大的一块，两个人才抬得动
	drop_stone(q, 6.900f, -2.480f, V(0.110f, 0.070f, 0.090f), 1.2f, 0.08f, 0.12f, 16742, 0.28f, 0.80f, 1.0f, 3, 0.010f);
	drop_stone(q, 3.500f, -2.240f, V(0.095f, 0.058f, 0.075f), 0.4f, -0.08f, 0.10f, 16743, 0.26f, 0.78f, 1.0f, 2, 0.010f);
	drop_stone(q, 4.250f, -1.960f, V(0.060f, 0.034f, 0.050f), 2.0f, 0.08f, 0.08f, 16744, 0.28f, 0.76f, 1.0f, 2, 0.006f);
	for (int i = 0; i < 40; i++) { const float x = 0.30f + 7.4f * rnd1(i, 16751), z = -1.20f - 1.7f * rnd1(i, 16752), r = 0.010f + 0.034f * std::pow(rnd1(i, 16753), 2.2f); drop_stone(q, x, z, V(r * 1.35f, r * 0.8f, r), 6.28f * rnd1(i, 16754), 0.4f * (rnd1(i, 16755) - 0.5f), 0.4f * (rnd1(i, 16756) - 0.5f), 16900 + i, 0.36f, 0.62f + 0.3f * rnd1(i, 16757), 1.0f, 1, 0); }
}
static void GRASS(std::vector<tuft>& q) {
	static const float T[14][4] = {{1.020f, -2.860f, 0.040f, 0.150f}, {1.720f, -3.140f, 0.044f, 0.185f}, {2.420f, -3.180f, 0.042f, 0.175f}, {3.120f, -2.920f, 0.036f, 0.135f}, {3.620f, -3.080f, 0.044f, 0.165f}, {4.220f, -3.020f, 0.038f, 0.140f}, {4.620f, -2.880f, 0.034f, 0.120f}, {5.300f, -3.200f, 0.048f, 0.200f}, {6.260f, -3.180f, 0.046f, 0.190f}, {7.080f, -3.020f, 0.042f, 0.160f}, {7.420f, -2.700f, 0.034f, 0.115f}, {0.560f, -2.480f, 0.030f, 0.090f}, {2.000f, -2.560f, 0.030f, 0.100f}, {6.520f, -2.420f, 0.028f, 0.090f}};
	for (int i = 0; i < 14; i++) tuft_at(q, T[i][0], T[i][1], T[i][2], T[i][3], 0.25f + 0.55f * rnd1(i, 16761), 6.28f * rnd1(i, 16762), 16765 + i);
}
#include "inner_skin.hpp"

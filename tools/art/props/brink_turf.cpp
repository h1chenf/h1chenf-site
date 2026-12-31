// 路沿底下水边上，捌：路沿上长的草皮连着一层土，整张滑下来。一头还挂在路沿上，另一头扎进水里，当中撕开一道口；底下是空的，黑的，断根一缕一缕垂着。往右一溜草皮边子还扒在路沿上，毛毛糙糙地耷拉着。
// 谁做的：草。根扎不透石头，只好在石头面上织成一张皮。怎么坏的：底下的土让水掏走了，皮吃不住自己的分量。头里那一坨早断开了，在水里自己又活了，长成个小墩子。
// 影子：一条软的斜坡从路沿搭进水里，边上毛毛糙糙；左边水里孤零零一个矮墩子，跟它隔着一道水。
#define VERGE_TOP 0.06f
#define VERGE_LEN 4.6f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.85f}}
static const int VAR = 111;
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#include "brink.hpp"
static float LAND(float x, float z, float y) {
	const float u = x + 0.12f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 11301), v = z + 0.08f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 11302), a = std::hypot((u - 2.75f) / 1.75f, (v - 0.92f) / 0.42f);
	// 水里的矮墩子：三坨长在一起，一坨高两坨矮
	const auto clod = [&](float cx, float cz, float a_, float b_, float top) { const float q = std::hypot((u - cx) / a_, (v - cz) / b_) + 0.16f * gn(V(x * 5.0f, cx * 7.0f, z * 5.0f), 11303); return top - 0.10f * sqr(q) - 0.34f * step01(0.65f, 1.65f, q); };
	const float isle = smax(smax(clod(0.66f, 1.96f, 0.29f, 0.25f, -0.185f), clod(1.06f, 2.10f, 0.25f, 0.21f, -0.232f), 0.03f), clod(0.38f, 2.22f, 0.20f, 0.17f, -0.262f), 0.03f);
	y = std::fmax(y, mix(-0.275f, -0.66f, step01(0.30f, 1.20f, a)));
	return std::fmax(y, isle + 0.034f * gn(V(x * 7.0f, 0.5f, z * 5.0f), 11304)) + 0.016f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 11305) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 11306);
}
// 一张皮：上头正中、下头正中、半宽、从哪儿搭到哪儿、上头多高下头多高、多厚
struct hide { float x0, x1, w0, w1, z0, z1, y0, y1, fall, thick; int seed; };
static const hide HIDE[] = {{2.52f, 1.98f, 0.90f, 0.66f, 0.84f, 2.22f, -0.012f, -0.400f, 1.35f, 0.098f, 1}, {2.86f, 2.92f, 1.52f, 1.44f, 0.84f, 1.135f, -0.004f, -0.150f, 1.90f, 0.052f, 2}};
static float top_(const hide& h, float x, float z) {
	const float v = clampf((z - h.z0) / (h.z1 - h.z0), 0.0f, 1.15f), c = mix(h.x0, h.x1, v), s = (x - c) / mix(h.w0, h.w1, sat(v));
	return h.y0 + (h.y1 - h.y0) * std::pow(v, h.fall) - 0.045f * sqr(s) * (0.3f + v) + 0.030f * gn(V(x * 1.9f, h.seed * 1.7f, z * 1.9f), 11310) * step01(0.05f, 0.35f, v) + (0.062f * std::fmax(gn(V(x * 5.9f + 1.3f * gn(V(z * 2.0f, 0.5f, x), 11321), h.seed * 1.7f, z * 2.7f), 11311), -0.12f) + 0.026f * gn(V(x * 13.0f, h.seed * 1.7f, z * 6.0f), 11319)) * step01(0.05f, 0.30f, v);          // 草墩子
}
static float skin_(v3 p) {
	float d = 9.0f;
	for (const hide& h : HIDE) {
		if (p.x < std::fmin(h.x0 - h.w0, h.x1 - h.w1) - 0.3f || p.x > std::fmax(h.x0 + h.w0, h.x1 + h.w1) + 0.3f || p.z > h.z1 + 0.35f) continue;
		const float v = clampf((p.z - h.z0) / (h.z1 - h.z0), 0.0f, 1.0f), c = mix(h.x0, h.x1, v), y = top_(h, p.x, p.z), k = 0.86f;
		const float side = std::fabs(p.x - c) - mix(h.w0, h.w1, v) + 0.085f * gn(V(p.z * 2.4f, p.x > c ? 3.5f : 7.5f, h.seed * 2.3f), 11312) + 0.034f * gn(V(p.z * 8.5f, p.y * 5.0f, p.x > c ? 3.5f : 7.5f), 11313) + 0.012f * chips(p, 0.05f, 11314);
		const float end = p.z - h.z1 + (h.seed == 1 ? 0.150f : 0.115f) * gn(V(p.x * 2.2f, 0.5f, h.seed * 2.3f), 11315) + (h.seed == 1 ? 0.0f : 0.26f * step01(0.55f, 1.0f, std::fabs(p.x - c) / h.w0)) + 0.055f * gn(V(p.x * 7.5f, p.y * 5.0f, 0.5f), 11316) + 0.022f * gn(V(p.x * 21.0f, p.y * 9.0f, 0.5f), 11320);
		// 撕开的口子：从底边往上，越往上越窄
		const float rip = h.seed == 1 ? 0.012f + 0.115f * sat((v - 0.42f) / 0.58f) - std::fabs(p.x - (c + 0.235f + 0.10f * (1.0f - v) + 0.045f * gn(V(p.z * 4.0f, 0.5f, 0.5f), 11317))) - 0.30f * step01(0.46f, 0.34f, v) : -0.3f;
		const float thick = h.thick * (1.0f - 0.30f * v) + 0.020f * gn(V(p.x * 4.0f, 0.5f, p.z * 4.0f), 11318);
		d = std::fmin(d, smax(smax((p.y - y) * k, (y - thick - p.y) * k, 0.022f), smax(smax(side, end, 0.040f), std::fmax(rip, h.z0 - p.z), 0.018f), 0.026f));
	}
	return d;
}
static std::vector<v3> HAIR[80]; static std::vector<strand> ROOTS;
static bool hairs() {                                                    // 断根：从皮的两边、底边、口子里垂下来，长短不齐，三五根一缕
	int n = 0;
	for (int g = 0; g < 20; g++) {
		const hide& h = HIDE[g < 10 ? 0 : 1]; const float v = g < 10 ? 0.30f + 0.62f * rnd1(g, 11330) : 0.80f, side = g >= 10 ? -0.92f + 1.86f * (g - 10 + 0.7f * rnd1(g, 11329)) / 10.0f : g % 3 == 0 ? 1.0f : g % 3 == 1 ? -1.0f : 0.34f; if (g >= 10 && std::fabs(mix(h.x0, h.x1, v) + side * h.w1 - 2.5f) < 0.75f) continue;          // 大的那张底下看不见，省了
		for (int k = 0; k < 3; k++) {
			const int s = g * 5 + k; const float z = h.z0 + (h.z1 - h.z0) * v + 0.07f * (rnd1(s, 11331) - 0.5f), x = mix(h.x0, h.x1, v) + side * (mix(h.w0, h.w1, v) - 0.050f) + 0.05f * (k - 1), y = top_(h, x, z) - 0.055f, l = 0.10f + 0.16f * std::pow(rnd1(s, 11332), 1.5f), out = 0.020f * side; std::vector<v3>& q = HAIR[n++];
			q = {V(x - 0.02f * side, y + 0.02f, z), V(x + out, y - 0.35f * l, z + 0.015f), V(x + out + 0.030f * (rnd1(s, 11333) - 0.5f), y - 0.72f * l, z + 0.012f + 0.03f * (rnd1(s, 11334) - 0.5f)), V(x + out + 0.055f * (rnd1(s, 11335) - 0.5f), y - l, z + 0.05f * (rnd1(s, 11336) - 0.5f))};
			ROOTS.push_back({q.data(), 4, 0.0115f, 0.0080f, 10, 10 + s});
		}
	}
	string_up(ROOTS.data(), (int)ROOTS.size(), 0.35f); return true;
}
static const bool STRUNG = hairs();
static const float STONE_LIT = 0.66f;
#define STONE_DIM 0.46f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return 0.75f * step01(0.46f, 0.16f, std::fabs((x - 2.25f) + 0.42f * (z - 1.5f) + 0.12f)) * step01(0.98f, 1.25f, z); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float on = std::fmax(step01(1.0f, 0.7f, std::fabs(x - 2.3f)) * step01(2.3f, 2.1f, z), step01(0.8f, 0.5f, std::hypot(x - 0.86f, z - 2.02f))); m.sod = 0.55f * on + 0.10f; m.grit = -0.20f; m.litter = 0.16f * on - 0.05f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(3.180f, -0.360f, 1.360f), V(0.170f, 0.120f, 0.120f), 0.35f, 0.14f, -0.10f, 11350, 0.72f, 3, 0, 0.86f, 0, 0, 0.012f, 0.0f});                                 // 跟着滑下来的两块路沿石
	q.push_back({V(1.240f, -0.420f, 1.520f), V(0.130f, 0.130f, 0.095f), -0.50f, 0.10f, 0.12f, 11351, 0.80f, 2, 0, 0.80f, 0, 0, 0.0f, 0.0f});
	for (int i = 0; i < 14; i++) { const float x = 1.4f + 2.9f * rnd1(i, 11352), z = 1.02f + 0.30f * rnd1(i, 11353), r = 0.018f + 0.036f * std::pow(rnd1(i, 11354), 2.0f); drop_stone(q, x, z, V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 11355), 0.4f * (rnd1(i, 11356) - 0.5f), 0.4f * (rnd1(i, 11357) - 0.5f), 11360 + i, 0.30f, 0.6f + 0.35f * rnd1(i, 11358), 1.0f, 1, 0); }
}
static float extra(v3 p, int* k) { const float h = skin_(p), c = cords(p).d; *k = c < h ? 10 : 21; return std::fmin(h, c); }
static float ground_skin(v3 p, float d); static Paint ground_coat(v3 p, v3 n, float flow, float cave, float edge);
// 皮的断口：一截一截的断根头、夹着的碎石子
static float extra_skin(v3 p, float d, int k) {
	if (k == 10) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
	return ground_skin(p, d) - 0.0050f * std::fmax(gn(V(p.x * 60.0f, p.y * 60.0f, p.z * 60.0f), 11340), 0.0f);
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k == 10) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
	Paint c = ground_coat(p, n, flow, cave, edge); const float torn = step01(0.55f, 0.15f, n.y); c.alb = c.alb * mix(1.0f, 0.62f, torn); c.rough = std::fmax(c.rough, 0.86f); return c;
}
#include "verge_skin.hpp"

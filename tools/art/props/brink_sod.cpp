// 路沿底下水边上，贰拾叁：一长条草皮从路根上探出来，八米长，宽一截窄一截；底下的土让水舀空了，黑的，断根一缕一缕垂着。当中一片太宽，吃不住自己，耷拉下去，边子已经泡进水里；两处豁口是整块掉下去的，掉下去的那块平躺在水面上。
// 谁做的：草。根扎不透石头，在石头面上织成一张皮。怎么坏的：水把底下掏空了，皮自己往下坠。
// 影子：路沿底下又多出一条软的边，忽宽忽窄，毛毛糙糙；当中往下一兜，兜进水里；断根短短地挂着，不成排。
#define VERGE_TOP 0.05f
#define VERGE_LEN 8.0f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.45f}}
static const int VAR = 150;
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float LAND(float x, float z, float y) { return std::fmax(y, mix(-0.440f, -0.65f, step01(1.00f, 2.05f, z + 0.22f * gn(V(x * 0.8f, 0.5f, 0.5f), 15000)))) + 0.018f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 15001) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 15002); }
static float flap(float x) { const float u = x + 0.10f * gn(V(x * 2.1f, 9.5f, 0.5f), 15032); return std::pow(step01(3.35f, 4.90f, u), 1.4f) * step01(5.34f, 5.06f, u); }          // 耷拉下去的那一片：左边慢慢往下斜，右边是撕开的，陡
static float reach(float x) {          // 皮从路沿探出来多宽
	const float in = step01(0.05f, 0.95f, x) * step01(7.95f, 7.05f, x), gap = std::fmax(step01(0.42f, 0.16f, std::fabs(x - 2.72f)), step01(0.30f, 0.08f, std::fabs(x - 6.42f)));
	const float w = 0.24f + 0.30f * gn(V(x * 0.62f, 0.5f, 0.5f), 15003) + 0.22f * gn(V(x * 1.6f, 4.5f, 0.5f), 15004) + 0.060f * gn(V(x * 5.2f, 8.5f, 0.5f), 15005) + 0.40f * flap(x) + 0.10f * bell(x - 1.85f, 0.45f);
	return mix(-0.10f, std::fmax(w, 0.05f), in) * (1.0f - gap) - 0.10f * gap;
}
static float root_y(float x) { return -0.018f - 0.105f * step01(-0.25f, 0.35f, gn(V(x * 0.47f, 6.5f, 0.5f), 15019)) - 0.020f * gn(V(x * 1.9f, 6.5f, 0.5f), 15019); }          // 从路沿上头长出来的，也有从底下那道石缝里长出来的
static float sag(float x) { return 0.045f + 0.050f * gn(V(x * 0.9f, 2.5f, 0.5f), 15006) + 0.245f * flap(x) + 0.045f * bell(x - 1.92f, 0.36f) + 0.030f * bell(x - 7.05f, 0.30f); }
static float top_(float x, float z) {
	const float v = clampf((z - 0.90f) / (std::fmax(reach(x), 0.0f) + 0.10f), 0.0f, 1.25f);
	return root_y(x) - 0.020f * v - sag(x) * std::pow(v, 1.9f) + 0.022f * std::fmax(gn(V(x * 7.5f, 0.5f, z * 7.5f), 15007), -0.12f) * step01(0.1f, 0.5f, v) + 0.014f * gn(V(x * 17.0f, 0.5f, z * 17.0f), 15009) * step01(0.1f, 0.5f, v);
}
static float slab_(v3 p, v3 at, float hw, float hd, float yaw, float pitch, float roll, float th, int s) {          // 掉在水里的一块皮
	const v3 g = p - at; if (len(g) > hw + hd + 0.3f) return len(g) - hw - hd; v3 q = into(g, yaw, pitch, roll); const float e = std::hypot(q.x / hw, q.z / hd) - 1.0f + 0.30f * gn(V(q.x * 3.0f, s * 1.3f, q.z * 3.0f), 15010) + 0.12f * gn(V(q.x * 9.0f, q.y * 5.0f, q.z * 9.0f), 15011);
	const float y = 0.045f * std::fmax(gn(V(q.x * 6.0f, s * 1.7f, q.z * 6.0f), 15012), -0.1f) + 0.020f * gn(V(q.x * 14.0f, 0.5f, q.z * 14.0f), 15013) - 0.05f * sqr(std::fmax(e + 1.0f, 0.0f));
	return smax(smax(q.y - y, y - th - q.y, 0.02f), e * std::fmin(hw, hd) * 0.8f, 0.030f);
}
static thread_local float DEEP = 0;          // 离草皮的面有多深：头两公分是草根织的皮，再往下是土
static float mat_(v3 p) {
	float d = 9.0f; DEEP = 0;
	if (p.z < 2.10f) {
		const float w = reach(p.x), y = top_(p.x, p.z), thick = (0.066f + 0.034f * gn(V(p.x * 2.3f, 0.5f, p.z * 2.3f), 15014) + 0.022f * gn(V(p.x * 9.0f, 0.5f, p.z * 8.0f), 15015)) * mix(0.45f, 1.0f, step01(0.0f, 0.22f, w));
		const float end = p.z - 1.0f - w + 0.034f * gn(V(p.x * 8.5f, p.y * 6.0f, 0.5f), 15016) + 0.018f * gn(V(p.x * 23.0f, p.y * 10.0f, 0.5f), 15017) + 0.010f * chips(p, 0.05f, 15018);
		d = smax(smax((p.y - y) * 0.84f, (y - thick - p.y) * 0.84f, 0.020f), smax(end * 0.72f, 0.86f - p.z, 0.01f), 0.020f); DEEP = y - p.y;
	}
	d = std::fmin(d, slab_(p, V(2.560f, -0.262f, 1.780f), 0.420f, 0.270f, 0.22f, 0.085f, -0.050f, 0.085f, 1));
	return std::fmin(d, slab_(p, V(6.560f, -0.300f, 1.620f), 0.250f, 0.190f, -0.40f, -0.060f, 0.120f, 0.080f, 2));
}
static std::vector<v3> HAIR[96]; static std::vector<strand> ROOTS;
static bool hairs() {
	int n = 0;
	static const float AT_[][3] = {{0.86f, 3, 0.16f}, {1.30f, 5, 0.22f}, {1.92f, 4, 0.26f}, {3.34f, 4, 0.20f}, {4.16f, 6, 0.28f}, {5.52f, 3, 0.24f}, {5.98f, 4, 0.15f}, {7.02f, 5, 0.22f}};          // 一丛一丛的：正中、几根、最长多长
	for (int g = 0; g < 8; g++) for (int k = 0; k < (int)AT_[g][1]; k++) {
		const int s = g * 9 + k; const float u = AT_[g][0] + 0.34f * (rnd1(s, 15024) - 0.5f) * (0.5f + rnd1(s, 15020)), w = reach(u); if (w < 0.08f) continue; const float z = 1.0f + w * (0.45f + 0.45f * rnd1(s, 15023)), y = top_(u, z) - 0.045f, l = AT_[g][2] * (0.35f + 0.65f * std::pow(rnd1(s, 15025), 1.4f)), away = 0.10f * (rnd1(s, 15026) - 0.5f); std::vector<v3>& q = HAIR[n++];
		q = {V(u, y + 0.02f, z - 0.03f), V(u + 0.2f * away, y - 0.30f * l, z + 0.010f), V(u + 0.7f * away + 0.02f * (rnd1(s, 15027) - 0.5f), y - 0.70f * l, z + 0.03f * (rnd1(s, 15028) - 0.5f)), V(u + away, y - l, z + 0.05f * (rnd1(s, 15030) - 0.5f))};
		ROOTS.push_back({q.data(), 4, 0.0135f - 0.005f * rnd1(s, 15031), 0.0070f, 10, 10 + s});
	}
	string_up(ROOTS.data(), (int)ROOTS.size(), 0.35f); return true;
}
static const bool STRUNG = hairs();
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return 0.80f * step01(0.30f, 0.08f, std::fabs((z - 1.24f) - 0.10f * gn(V(x * 0.7f, 0.5f, 0.5f), 15040))) * (0.45f + 0.55f * step01(-0.15f, 0.20f, gn(V(x * 0.55f, 0.5f, 0.5f), 15041))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float on = std::fmax(step01(reach(x) + 1.12f, reach(x) + 0.95f, z), step01(0.6f, 0.4f, std::hypot(x - 2.56f, z - 1.78f))); m.sod = 0.62f * on + 0.05f; m.grit = -0.20f; m.litter = 0.14f * on - 0.05f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(2.980f, -0.400f, 1.300f), V(0.150f, 0.110f, 0.105f),  0.35f, 0.14f, -0.10f, 15050, 0.74f, 3, 0, 0.82f, 0, 0, 0.012f, 0.0f});                                 // 豁口底下：跟着皮掉下去的路基石
	q.push_back({V(5.880f, -0.450f, 1.780f), V(0.170f, 0.110f, 0.130f), -0.60f, 0.08f, 0.10f, 15051, 0.78f, 2, 0, 0.78f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 34, 15060, 0.4f, 7.6f, 1.02f, 1.7f, 0.016f, 0.042f, [](float x, float) { return reach(x) < 0.20f ? 1.0f : 0.6f; });
}
static float extra(v3 p, int* k) { const float h = mat_(p), c = cords(p).d; *k = c < h ? 10 : 21; return std::fmin(h, c); }
static float ground_skin(v3 p, float d); static Paint ground_coat(v3 p, v3 n, float flow, float cave, float edge);
static float extra_skin(v3 p, float d, int k) {
	if (k == 10) { on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
	mat_(p); if (DEEP < 0.024f + 0.010f * gn(p * 12.0f, 15071)) return ground_skin(p, d) - 0.0030f * std::fmax(gn(p * 60.0f, 15070), 0.0f);
	const cell g = worley(p * 23.0f, 15072); return d + 0.0035f * gn(V(p.x * 17.0f, p.y * 30.0f, p.z * 17.0f), 15073) - 0.0060f * step01(0.30f, 0.12f, g.f1) * (rnd(g.id) < 0.25f ? 1.0f : 0.0f) + 0.0030f * step01(0.05f, 0.0f, std::fabs(gn(V(p.x * 26.0f, p.y * 5.0f, p.z * 26.0f), 15074)));          // 断口：夹着石子、断根
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k == 10) { on_cord o = cords(p); return o.which < 0 ? Paint{V(0.06f, 0.055f, 0.05f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
	mat_(p); const float soil = step01(0.018f, 0.032f, DEEP + 0.010f * gn(p * 12.0f, 15071)); Paint a = ground_coat(p, n, flow, cave, edge); a.alb = a.alb * mix(1.0f, 0.70f, step01(0.55f, 0.15f, n.y)); a.rough = std::fmax(a.rough, 0.86f);
	const cell g = worley(p * 23.0f, 15072); const bool bit = g.f1 < 0.28f && rnd(g.id) < 0.25f; const float wet = step01(0.12f, 0.0f, p.y - SEA + 0.03f * gn(p * 6.0f, 15075)), t = 0.052f * (1.0f + 0.35f * fbm(p * V(6.0f, 13.0f, 6.0f), 3, 15076) + 0.45f * edge) * mix(1.0f, 0.42f, cave) * mix(1.0f, 0.62f, wet) * (bit ? 1.8f : 1.0f);
	Paint c; c.alb = mix(a.alb, V(1.08f, 1.0f, 0.86f) * t, soil); c.rough = mix(a.rough, 0.90f, soil); c.damp = mix(a.damp, 0.25f + 0.3f * wet, soil); return c;
}
#include "verge_skin.hpp"

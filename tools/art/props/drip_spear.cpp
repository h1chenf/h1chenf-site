// 钟乳石·单独的一根大的：一层一层的石幔越往下越细，外头的短里头的长，下沿一根根尖脊参差着；下半截让洞里的穿堂风吹得往右歪。
// 最后半米一路收成一个尖。左边半腰上并着长过一根，断了，只剩个茬，看得见晶体一圈一圈的带。
// 三米长，原点在尖底下，根在 y = 3.0，上头带一块洞顶的岩石，好塞进顶上去。
#include "core.hpp"
static const box BOX = {{-0.92f, -0.06f, -0.72f}, {0.92f, 3.46f, 0.74f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#include "cave_drip.hpp"
#include "cave_tier.hpp"
#include "cave_scan.hpp"

static const float ROOF = 3.0f;
static inline float lean(float y) { return 0.30f * sqr(sat((2.35f - y) / 2.2f)) + 0.010f * gn(V(y * 2.3f, 0.3f, 0.7f), 11); }      // 越往下越往右歪
static inline v3 straight(v3 p) { return V(p.x + 0.16f - lean(p.y), p.y, p.z - 0.02f * gn(V(p.y * 2.0f, 0.3f, 0.2f), 12)); }
static const tier T[] = {{0.060f, 0.34f, -0.003f, 0.00f, 6}, {0.096f, 0.66f, 0.006f, 0.00f, 6}, {0.130f, 1.00f, 0.010f, -0.01f, 7}, {0.175f, 1.40f, -0.012f, 0.01f, 8}, {0.225f, 1.96f, 0.018f, 0.00f, 10}, {0.290f, 2.46f, -0.02f, 0.01f, 12}, {0.350f, 2.78f, 0.03f, 0.02f, 14}};
static const drip SIDE = {V(-0.310f, 3.04f, 0.10f), 1.70f, 0.120f, 0.03f, 0.0f, 7, 0.52f, 71}, REST[] = {      // 并着的那根，断了；旁边几根小的
	{V(0.335f, 3.04f, 0.16f), 0.62f, 0.056f, 0.01f, 0.0f, 6, 0.0f, 73}, {V(0.460f, 3.04f, 0.05f), 0.30f, 0.042f, 0.0f, 0.0f, 5, 0.0f, 74}, {V(-0.500f, 3.04f, 0.18f), 0.36f, 0.044f, 0.0f, 0.0f, 5, 0.0f, 76}};
static float grown(v3 p, on_mite* at = nullptr) {
	const v3 q = straight(p);
	on_mite o{0, 0, 9, 1, 0, 0, 0};
	float d = tier_d(q, T, ROOF + 0.05f, 0.42f, 900, at ? &o : nullptr, 60, 0.62f);
	if (q.y < 1.0f) {                                                               // 当中的芯子一路收到头，是个完整的尖
		const float v = sat(q.y / 0.86f), a = std::atan2(q.z, q.x), R = 0.0075f + 0.094f * std::pow(v, 0.88f) * (1.0f + 0.10f * gn(V(std::cos(a) * 1.4f, q.y * 5.0f, std::sin(a) * 1.4f), 13));
		const float e = std::fmax((std::hypot(q.x, q.z) - R) * 0.92f, std::fmax(-q.y, q.y - 0.90f));
		if (at && e < d) o = {61, 1.0f - v, std::hypot(q.x, q.z), R, a, 0, 0};
		d = smin(d, e, 0.022f);
	}
	auto add = [&](const drip& k, v3 w) {
		if (std::hypot(w.x - k.at.x, w.z - k.at.z) > 2.6f * k.r + 0.14f) return;
		on_drip g{0, 0, 9, 1, 0, 0}; const float e = drip_d(w, k, at ? &g : nullptr);
		if (at && e < d && g.i) o = {80 + g.i, g.t, g.r, g.R, g.ang, 0, 0};
		d = smin(d, e, 0.014f);
	};
	add(SIDE, p);
	for (const drip& k : REST) add(k, p);
	if (at) *at = o;
	return d;
}
static float bed(v3 p) { return p.y + 0.10f * p.x + 0.05f * gn(p * 0.6f, 71); }
static float roof(v3 p) {                                                          // 带着的那块洞顶：两三层石头，一层比一层伸得短，底面是崩开的
	if (p.y < 2.75f) return 2.85f - p.y;
	const v3 w = p + V(gn(p * 1.6f, 1), 0.4f * gn(p * 1.6f, 2), gn(p * 1.6f, 3)) * 0.05f;
	const float b = bed(w), a = std::atan2(w.z, w.x), r = std::hypot(w.x, w.z * 1.30f);
	auto edge = [&](int i, float R) { return (r - R * (1.0f + 0.22f * gn(V(std::cos(a) * 1.3f, i * 2.0f, std::sin(a) * 1.3f), 21)) - 0.05f * facets(w * V(1, 0.4f, 1), 0.24f, 22 + i)) * 0.85f; };
	const float under = ROOF + 0.03f + 0.05f * facets(V(w.x, 0, w.z), 0.36f, 25) + 0.03f * gn(V(w.x * 2.0f, 0.3f, w.z * 2.0f), 26);
	static const layer L[] = {{3.16f, false}, {3.24f, true}, {9.0f, false}};
	float d = pile(b, L, [&](int i) { return edge(i, i == 0 ? 0.56f : (i == 1 ? 0.44f : 0.62f)); });
	d = std::fmax(d, (under - w.y) * 0.85f);
	return std::fmax(d, p.y - 3.38f - 0.03f * gn(p * 2.0f, 27));
}
static float shape(v3 p) { return smin(grown(p), roof(p), 0.030f); }
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.10f, 0.0f, 0.4f, 0.1f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.62f, 0.0f, 0.6f, 0.9f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return mix(0.36f, 1.0f, step01(0.015f, 0.05f, grown(p))); }
extern "C" void prepare() {
	const float c = QUICK ? 0.0090f : 0.0058f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.6f);
	redistance(G, 4);
	if (!DRY) knock(G, 90, 0.015f, 0.055f, 5, [](v3 p, v3 n) { return step01(0.02f, 0.05f, grown(p)); });
	keep_big(G, 0.02f, 300);
	redistance(G, 3);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) {
	float r = 0.0f;
	on_drip g{0, 0, 9, 1, 0, 0};
	if (std::fabs(p.x - SIDE.at.x) < 0.3f && drip_d(p, SIDE, &g) < 0.02f) r = std::fmax(r, g.face);
	return r;
}
#define SNAPPED
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.45f + 0.6f * gn(p * V(5.0f, 0.6f, 5.0f), 222) + 0.3f * step01(1.2f, 0.4f, p.y)); }
static float polish(v3 p) { return 0.45f * step01(0.05f, 0.02f, grown(p)); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.8f;
static const float PITS = 0.1f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

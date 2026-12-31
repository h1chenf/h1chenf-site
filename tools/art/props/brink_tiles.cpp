// 路沿底下水边上，贰拾肆：翻修屋顶换下来的碎瓦，一筐一筐往路外头倒，倒了多少年。瓦都是弯的，青灰，巴掌半长；有的还一摞一摞套着，没散；多数碎成半片。堆从路根往右前头滑进水里。
// 谁做的：补屋顶的人。怎么坏的：没有人理。水把堆脚泡松了，每年往外滑一点。
// 影子：一溜碎碎的弯边，左后头高，往右前头矮下去；几摞套着的瓦斜出来，一眼认得出是瓦。
#define VERGE_TOP 0.05f
#define VERGE_LEN 4.8f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.15f}}
#define KNOCKS 30
static const int VAR = 147;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
static float far_(float x, float z) { const float u = x - 1.60f - 0.62f * (z - 0.95f), v = z - 0.90f; return std::hypot(u / (u > 0 ? 2.45f : 1.45f), v / 1.95f) + 0.13f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 14701); }
static float heap(float x, float z) { return mix(-0.070f, -0.66f, std::pow(sat(far_(x, z)), 1.95f)) + 0.022f * gn(V(x * 3.4f, 0.5f, z * 3.4f), 14702); }
static float LAND(float x, float z, float y) { return std::fmax(y, heap(x, z) - 0.030f) + 0.010f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 14703) + 0.012f * chips(V(x, 0.3f, z), 0.07f, 14704); }
// 一片瓦：正中、转、半宽（顺着弯量）、半长、断口从哪个方向切掉多少
struct tile { v3 at; float yaw, pitch, roll, R, hw, hl, cut, dir, tone; int seed; };
static const float THICK = 0.0085f;                          // 半厚
static std::vector<tile> TILE; static const int GX = 22, GZ = 11; static const float G0X = -0.15f, G0Z = 0.80f, GC = 0.24f; static std::vector<uint16_t> TBIN[GX * GZ];
static void lay(const tile& t) {
	const int id = (int)TILE.size(); TILE.push_back(t); const float r = 0.17f;
	for (int j = std::max(0, (int)((t.at.z - r - G0Z) / GC)); j <= std::min(GZ - 1, (int)((t.at.z + r - G0Z) / GC)); j++) for (int i = std::max(0, (int)((t.at.x - r - G0X) / GC)); i <= std::min(GX - 1, (int)((t.at.x + r - G0X) / GC)); i++) TBIN[j * GX + i].push_back((uint16_t)id);
}
static bool pile() {
	const auto lean_ = [](float x, float z, float* px, float* pz) { const float e = 0.10f; *px = (heap(x + e, z) - heap(x - e, z)) / (2 * e); *pz = (heap(x, z + e) - heap(x, z - e)) / (2 * e); };
	int s = 14800;
	// 几摞套着的：正中、朝向、几片、往哪边滑散
	static const float STACK[][7] = {{1.22f, 1.20f, 0.30f, 5, 0.020f, 0.012f, 0.24f}, {2.26f, 1.36f, -0.50f, 6, 0.026f, 0.010f, -0.30f}, {2.98f, 1.92f, 0.86f, 4, 0.030f, 0.014f, 0.36f}, {1.66f, 1.92f, -0.95f, 3, 0.022f, 0.020f, 0.20f}};
	for (const auto& k : STACK) for (int i = 0; i < (int)k[3]; i++) {
		s++; const float x = k[0] + k[4] * i + 0.010f * (rnd1(s, 1) - 0.5f), z = k[1] + k[5] * i + 0.010f * (rnd1(s, 2) - 0.5f); float a, b; lean_(k[0], k[1], &a, &b);
		lay({V(x, heap(k[0], k[1]) + 0.012f + 0.0225f * i, z), k[2] + 0.10f * (rnd1(s, 3) - 0.5f), 0.5f * b + 0.14f, 0.6f * a + k[6] + 0.05f * (rnd1(s, 4) - 0.5f), 0.155f, 0.108f, 0.112f, i == (int)k[3] - 1 ? 0.045f : 9.0f, 1.1f + 2.0f * rnd1(s, 5), 0.8f + 0.4f * rnd1(s, 6), s});
	}
	for (int i = 0; i < 980; i++) {
		s++; const float x = 0.10f + 4.5f * rnd1(i, 14711), z = 0.98f + 2.0f * rnd1(i, 14712), f = far_(x, z); if (f > 0.84f || rnd1(i, 14713) < 0.70f * f * f || rnd1(i, 14714) < 0.62f) continue;
		bool crowded = false; for (const auto& k : STACK) if (std::hypot(x - k[0], z - k[1]) < 0.13f) crowded = true; if (crowded) continue; float a, b; lean_(x, z, &a, &b);
		const bool back = rnd1(i, 14715) < 0.42f, whole = rnd1(i, 14716) < 0.30f; const float big = whole ? 1.0f : 0.62f + 0.34f * rnd1(i, 14717);          // 四成仰着，像一只浅碗
		lay({V(x, heap(x, z) + mix(-0.012f, 0.040f, rnd1(i, 14718)), z), 6.28f * rnd1(i, 14719), 0.0f, (back ? 3.1416f : 0.0f) + 0.5f * a * (back ? -1.0f : 1.0f) + 0.55f * (rnd1(i, 14720) - 0.5f), 0.150f + 0.02f * rnd1(i, 14721), 0.106f * big, 0.112f * big, whole ? 9.0f : 0.012f + 0.050f * rnd1(i, 14722), 6.28f * rnd1(i, 14723), 0.60f + 0.75f * rnd1(i, 14724), s});
		TILE.back().pitch = 0.6f * b + 0.55f * (rnd1(i, 14725) - 0.5f);
	}
	return true;
}
static float one(const tile& t, v3 p) {
	const v3 g = p - t.at; const float far = len(g) - 0.17f; if (far > 0.10f) return far;
	const v3 q = into(g, t.yaw, t.pitch, t.roll), o = V(t.seed * 0.37f, 0, 0); const float up = q.y + t.R, r = std::hypot(q.x, up), a = std::atan2(q.x, up) * t.R, w = t.hw * (1.0f - 0.07f * q.z / t.hl);
	const float wall = std::fabs(r - t.R - 0.0022f * gn(V(a * 9.0f, q.z * 9.0f, 0.5f) + o, 14731)) - THICK, side = std::fmax(std::fabs(a) - w, std::fabs(q.z) - t.hl) + 0.0035f * gn(V(a * 30.0f, 0.5f, q.z * 30.0f) + o, 14732);
	const float broke = t.cut > 5.0f ? -1.0f : a * std::cos(t.dir) + q.z * std::sin(t.dir) - t.cut + 0.030f * chips(V(a, 0.3f, q.z) + o, 0.075f, 14733) + 0.008f * gn(V(a, 0.5f, q.z) * 34.0f + o, 14734);
	return smax(wall, std::fmax(side, broke), 0.0030f);
}
static float tiles(v3 p, int* which) {
	static const bool LAID = pile(); (void)LAID; *which = -1; const int i = (int)((p.x - G0X) / GC), j = (int)((p.z - G0Z) / GC); if (i < 0 || j < 0 || i >= GX || j >= GZ) return 0.10f; float d = 0.10f;
	for (const uint16_t id : TBIN[j * GX + i]) { const float t = one(TILE[id], p); if (t < d) { d = t; *which = id; } } return d;
}
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.44f, 0.16f, std::fabs((z - 1.60f) - 0.42f * (x - 2.1f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float, float) { mixes m{0, 0, 0}; m.sod = -0.3f; m.grit = 0.40f; m.litter = -0.05f; return m; }
static void STONES(std::vector<block>& q) { crumbs(q, 46, 14740, 0.3f, 4.4f, 1.02f, 2.7f, 0.012f, 0.026f, [](float x, float z) { return far_(x, z) < 0.92f ? 1.0f : 0.0f; }); }
static float extra(v3 p, int* k) { int w; *k = 33; return tiles(p, &w); }
static float extra_skin(v3 p, float d, int) {          // 布纹、拉坯的道道，都很浅
	int w; tiles(p, &w); if (w < 0) return d; const tile& t = TILE[w]; const v3 q = into(p - t.at, t.yaw, t.pitch, t.roll); return d + 0.0006f * gn(V(q.x * 20.0f, q.y * 20.0f, q.z * 170.0f), 14751) + 0.0010f * step01(0.35f, 0.6f, gn(p * 95.0f, 14752));
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	int w; tiles(p, &w); const float tone = w < 0 ? 0.8f : TILE[w].tone, off = 1.0f - BRIGHT(p.x, p.z), core = step01(0.35f, 0.9f, edge), grime = step01(-0.10f, 0.35f, fbm(p * 8.0f, 3, 14753)) * 0.6f; (void)flow;
	const float t = 0.092f * tone * (1.0f + 0.25f * gn(p * 24.0f, 14754) + 0.35f * core) * mix(1.0f, 0.45f, cave); Paint c{V(0.96f, 1.0f, 1.04f) * t, 0.66f, 0.42f};
	c.alb = mix(c.alb, V(0.036f, 0.036f, 0.030f), grime); c.rough = mix(c.rough, 0.92f, grime); c.alb = c.alb * mix(1.0f, 0.50f, off); c.rough = mix(c.rough, 0.88f, off); c.damp *= mix(1.0f, 0.4f, off); LEANING = 0.30f * off * step01(0.4f, 0.95f, n.y); return c;
}
#include "verge_skin.hpp"

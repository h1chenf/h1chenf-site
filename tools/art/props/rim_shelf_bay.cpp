// 水边·薄石檐，往里缺一口的那块：当中两米多的檐子整截掉下去了。大的那截整个躺进水里，只露着后头半片，水线斜着切过去；小的那截歪在它旁边。
// 断的地方看得见石头是一层一层的：最上头那层缩得最多，底下一层比一层探得长。左边留下的檐头断口朝右，接得到光。
// 后头的台子矮矮一溜，上头歪着一大块滚下来的石头。
// 接口跟 rim_shelf 一样。人踩的面是 y = 0，水面在 -0.60，底下做到 -1.0，插在水里。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.06f, -1.30f}, {2.24f, 0.50f, 2.10f}};
// 从哪到哪、探到多前、整截沉了多少、前头再往下垂多少、断缝斜多少、多厚
#define LIPS \
	{-2.40f, -1.60f, 1.50f, 0.000f, 0.015f,  0.18f, 0.21f, 11}, \
	{-1.575f,-1.02f, 1.62f, 0.012f, 0.060f, -0.24f, 0.18f, 12}, \
	{ 1.30f,  2.40f, 1.46f, 0.000f, 0.030f,  0.20f, 0.22f, 13},
#define FALLS \
	{{ 0.50f, -0.640f, 1.62f}, {0.21f, 0.085f, 0.15f}, -0.40f,  0.20f,  0.20f, 21, 0.012f}, \
	{{ 1.42f, -0.600f, 1.70f}, {0.13f, 0.075f, 0.11f},  0.70f, -0.20f,  0.26f, 22, 0.010f}, \
	{{-1.30f, -0.655f, 1.78f}, {0.17f, 0.070f, 0.13f},  0.30f,  0.16f, -0.12f, 23, 0.010f}, \
	{{ 0.34f, -0.020f, 0.10f}, {0.13f, 0.055f, 0.10f},  0.50f,  0.10f,  0.20f, 24, 0.010f}, \
	{{ 0.84f,  0.235f, -1.00f}, {0.38f, 0.165f, 0.22f}, -0.16f,  0.10f, -0.26f, 25, 0.016f},  /* 后头台子上滚下来的一大块，歪着 */ \
	{{ 1.42f,  0.140f, -0.94f}, {0.15f, 0.070f, 0.11f},  0.50f,  0.10f,  0.20f, 26, 0.010f},
#define OFF 31.7f
#define SCAN_X 2.3f
#define SCAN_Y 4.1f
#define HARD(p) (0.9f * bell(p.x + 1.62f + 0.05f * gn(p * 2.0f, 69), 0.22f))
#define LEDGE(x) (-0.34f * bell(x - 0.55f, 0.62f))
#define UPPER(x) 0.9f
#define CRACKS {norm(V(0.94f, 0.05f, -0.30f)), -1.30f, 0.03f, 0.8f, 241}, {norm(V(0.62f, 0.10f, 0.78f)), 1.06f, 0.05f, 0.7f, 251}, {norm(V(0.80f, 0.0f, -0.55f)), 0.52f, 0.06f, 0.6f, 261}
// 缺口：最上头那层缩得最多。一层一个断法
static inline float bay(v3 p) {
	const float in = step01(-1.10f, -0.90f, p.x) * step01(1.42f, 1.18f, p.x); if (in <= 0.0f) return 0.0f;
	const int k = p.y > -0.075f ? 0 : p.y > -0.150f ? 1 : 2; const float out[3] = {0.56f, 0.42f, 0.30f};
	return in * (out[k] + 0.15f * gn(V(p.x * 1.5f, 3.0f * k, 0.4f), 401) + 0.055f * facets(V(p.x, 0.7f * k, 0.5f * p.z), 0.24f, 402 + k));
}
#include "cave.hpp"
#define BITE(p) bay(p)
// 掉下去的那两截朝着镜头仰着，面上起皮要是弯弯的边，看着像蚯蚓爬过：换成一角一角直着断开的
static inline float torn(int s, float x, float z) {
	const v3 q = V(x, 0.3f * s, z);
	const float a = 0.80f * x + 0.60f * z, b = -0.55f * x + 0.83f * z, w = 0.075f * facets(q, 0.33f, 421) + 0.030f * facets(q, 0.13f, 422);
	return s == 14 ? -0.034f * step01(-0.005f, 0.005f, a + w - 5.94f) - 0.022f * step01(-0.004f, 0.004f, -b - w - 2.92f) : -0.030f * step01(-0.005f, 0.005f, b + w + 2.78f);
}
#define FLAKE(k, x, z) (k.s >= 14 ? torn(k.s, x, z) : peel(x, z))
#define OWN_ROCK
#define OWN_TONE
#include "rim_shelf.hpp"
// 掉下去的两截就是原先那截檐子：照檐子的样子做，再挪下去、歪过来
struct slid { lip_ k; v3 from, to; float yaw, pitch, roll; };
static const slid DOWN[] = {
	{{-0.94f, 0.44f, 1.56f, 0, 0.02f,  0.20f, 0.20f, 14}, V(-0.25f, -0.10f, 1.08f), V(-0.25f, -0.570f, 1.20f),  0.18f, 0.27f, -0.09f},
	{{ 0.47f, 1.16f, 1.46f, 0, 0.02f, -0.26f, 0.19f, 15}, V( 0.82f, -0.10f, 1.03f), V( 0.90f, -0.590f, 1.26f), -0.50f, 0.30f,  0.05f},
};
// 大的那截朝上翘的那个角磕掉了：斜斜一道茬口
static float knocked(const slid& s, v3 q) { return s.k.s == 14 ? dot(q, norm(V(-0.62f, 0.10f, -0.78f))) + 0.15f + 0.07f * facets(q, 0.24f, 431) + 0.02f * facets(q, 0.09f, 432) : -9.0f; }
static float own_rock(v3 p) {
	float d = 9.0f;
	for (const slid& s : DOWN) { const v3 q = into(p - s.to, s.yaw, s.pitch, s.roll); if (len(q) > 1.5f) { d = std::fmin(d, len(q) - 1.1f); continue; } d = std::fmin(d, smax(part(q + s.from + V(6.3f, 0, 0), {s.k.x0 + 6.3f, s.k.x1 + 6.3f, s.k.z, s.k.down, s.k.sag, s.k.lean, s.k.thick, s.k.s}), knocked(s, q + s.from), 0.012f)); }
	return d;
}
static bool own_turn(v3& p, v3& n) {
	for (const slid& s : DOWN) { const v3 q = into(p - s.to, s.yaw, s.pitch, s.roll); if (len(q) > 1.5f || part(q + s.from + V(6.3f, 0, 0), {s.k.x0 + 6.3f, s.k.x1 + 6.3f, s.k.z, s.k.down, s.k.sag, s.k.lean, s.k.thick, s.k.s}) > 0.03f) continue; p = q + s.from + V(3.1f, 0.0f, 0.0f); n = into(n, s.yaw, s.pitch, s.roll); return true; }
	return false;
}
// 躺在水里的那两片：泡透了的石头，比台面暗，不反光
static void own_tone(v3 p, Paint& c) {
	const float w = step01(0.016f, 0.004f, own_rock(p)); if (w <= 0.0f) return;
	const float up = p.y + 0.60f + 0.05f * gn(p * 2.2f, 441) + 0.018f * gn(p * V(9.0f, 3.0f, 9.0f), 442);          // 离水面多高：水舔着的那一截最黑
	c.alb = c.alb * mix(1.0f, 0.58f * mix(0.62f, 1.0f, step01(0.06f, 0.16f, up)), w); c.rough = mix(c.rough, std::fmax(c.rough, 0.80f), w); c.damp = mix(c.damp, 0.25f, w);
}

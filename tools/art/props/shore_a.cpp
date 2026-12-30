// 石台岸（路前头的水边，八米宽）：石头是一层一层斜着的，右头低、扎进水里，左头翘起来断掉。三层错着搭，像三颗歪牙：
// 左边一颗翘得最高，中间一颗薄，右边一颗断口最深。背光照亮的是每层往右斜下去的那片湿面，朝镜头的断口全黑。
// 原点在路中线、走路的面上。水面 y = -0.90，台面 -0.60；z 1.58 往后、-0.60 往上空出来给路。两头都低在水里，跟旁边一块隔一道水沟。
#include "core.hpp"
#define FLOOR_Y -0.90f
static const box BOX = {{-4.17f, -1.30f, 1.20f}, {4.17f, 0.16f, 4.05f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.90f;

static const v3 LAY = norm(V(0.208f, 0.973f, 0.10f));
struct ledge { plane top, scarp, front; };
static const ledge L[3] = {
	{thru(V(0.216f, 0.970f, 0.100f), V(0.10f, WATER, 2.80f)), thru(V(-0.95f, 0.16f, 0.27f), V(-3.68f, -0.50f, 2.4f)), thru(V(0.13f, 0.12f, 0.98f), V(-2.5f, -0.50f, 2.86f))},
	{thru(V(0.190f, 0.970f, 0.135f), V(0.98f, WATER, 2.45f)), thru(V(-0.90f, 0.24f, 0.36f), V(-1.72f, -0.40f, 2.2f)), thru(V(-0.10f, 0.18f, 0.97f), V(0.0f, -0.50f, 2.46f))},
	{thru(V(0.205f, 0.970f, 0.075f), V(3.86f, WATER, 2.95f)), thru(V(-0.96f, 0.10f, 0.24f), V(0.52f, -0.50f, 2.5f)), thru(V(0.17f, 0.09f, 0.98f), V(2.2f, -0.50f, 3.16f))},
};
static float edge_of(v3 p) {                                 // 离哪道断边多远：断口、前沿碎，斜面上不碎
	float r = 9;
	for (const ledge& q : L) { float t = out(p, q.top); if (t < 0.25f) r = std::fmin(r, std::fmin(std::fabs(out(p, q.scarp)), std::fabs(out(p, q.front)) + 0.10f) + std::fmax(t, 0.0f)); }
	return r;
}
static const shards S1 = shatter(V(0, -0.85f, 2.5f), V(4.8f, 1.5f, 1.9f), LAY, 9, {V(1.7f, 0.42f, 1.25f), V(0.34f, 0.15f, 0.28f), 0.050f, 3.0f, 0.26f, 0.07f}, 17,
	[](v3 p) { return sat(step01(0.55f, 0.06f, edge_of(p)) + 0.30f * step01(0.10f, 0.35f, gn(p * 0.8f, 95))); });
static const lumpq BITS[] = { knock({{-2.35f, -0.92f, 3.38f}, {0.36f, 0.21f, 0.27f}, 0.5f, 0.18f, 0.30f, 11}), knock({{-1.72f, -0.99f, 3.62f}, {0.20f, 0.14f, 0.17f}, -0.6f, 0.1f, -0.2f, 13}),
	knock({{0.30f, -0.88f, 3.22f}, {0.44f, 0.24f, 0.31f}, -0.35f, -0.12f, 0.24f, 19}), knock({{0.02f, -0.60f, 2.72f}, {0.20f, 0.13f, 0.17f}, 0.9f, 0.2f, 0.3f, 23}),
	knock({{3.36f, -0.95f, 3.30f}, {0.24f, 0.17f, 0.20f}, 0.3f, 0.2f, 0.1f, 29}) };

// 掉下来的石块翻过身，石纹跟着转
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) {
	for (const lumpq& b : BITS) if (len(p - b.at) < b.far + 0.05f && lump_d(p, b, 0.012f) < 0.03f) { n = V(n.y, -n.x, n.z); return V(p.y, -p.x, p.z) + b.at * 3.7f; }
	return p;
}

static float form(v3 z) {
	float d = 9;
	for (const ledge& q : L) d = std::fmin(d, smax(smax(out(z, q.top), out(z, q.scarp), 0.012f), out(z, q.front), 0.018f));
	return d;
}
static float base(v3 p) {
	v3 w = warped(p, 1.5f, 0.055f, 1);
	float d = cracked(w, S1, form);
	d += 0.045f * chips(p * V(0.8f, 1.6f, 0.9f), 0.85f, 21) + 0.035f * fbm(p * 0.8f, 2, 77);
	// 斜面上的雨沟：顺着坡往右、往镜头流，越往下越宽
	float run = p.x * 0.90f + p.z * 0.42f, across = p.z * 0.90f - p.x * 0.42f + 0.10f * gn(p * V(1.1f, 0, 1.1f), 81) + 0.03f * gn(p * V(4.0f, 0, 4.0f), 82);
	float g = std::fabs(std::fmod(across / 0.21f + 0.5f * gn(V(std::floor(across / 0.84f), run * 0.3f, 0), 83) + 100.0f, 1.0f) - 0.5f) * 2;          // 0 在沟底，1 在沟脊
	d += 0.026f * (1 - g * g) * step01(-0.10f, 0.25f, gn(p * V(0.7f, 0.2f, 0.7f), 85)) * step01(0.75f, 0.93f, LAY.y * 1.0f) * step01(0.10f, 0.02f, std::fabs(d));
	// 水线上啃进去一道，底下往外伸
	d += 0.075f * bell(p.y - WATER - 0.015f + 0.02f * gn(p * V(1.7f, 0, 1.7f), 87), 0.050f) * (0.5f + gn(p * V(1.1f, 0, 1.1f), 88));
	for (const lumpq& b : BITS) d = smin(d, lump_d(p, b, 0.012f) + 0.016f * chips(p, 0.17f, 43), 0.010f);
	// 路底下那一溜：两头高低前后都一样，跟旁边的接得上
	float at = 1.80f + 0.16f * gn(p * V(0.9f, 1.4f, 0.9f), 61) * step01(4.1f, 3.4f, std::fabs(p.x));
	d = smin(d, smax(p.z - at, p.y + 0.64f + 0.05f * chips(p, 0.5f, 63), 0.03f), 0.02f);
	d = smin(d, p.y - WATER + 0.07f + 0.09f * (p.z - 1.8f) + 0.03f * gn(p * V(1.3f, 0, 1.3f), 65), 0.05f);           // 水底：掉下来的石块坐在上头
	return carve(d, std::fmax(p.z - 1.58f, -0.605f - p.y), 0.012f);
}
static float fresh(v3 p) { return 0.45f * step01(0.10f, -0.02f, std::fmin(std::fabs(out(p, L[2].scarp)), std::fabs(out(p, L[2].front)))) * step01(-0.1f, 0.3f, gn(p * 0.9f, 91)); }

static float small(v3 p) { float d = 9; for (const lumpq& b : BITS) if (len(p - b.at) < b.far + 0.60f) d = std::fmin(d, lump_d(p, b, 0.012f)); return mix(0.12f, 1.0f, step01(0.05f, 0.55f, d)); }      // 小石头经不起推：整段崖的凹凸压上去会掏成空壳。轻重要慢慢过渡：半米里变完，陡了石头跟前会凭空长出一层皮
#define LULL_ALL
#define LULL(p) V(step01(4.12f, 3.60f, std::fabs((p).x)), 1, 1) * step01(1.92f, 2.20f, (p).z) * small(p)                               // 路底下那一溜、两头不动，跟旁边接得上
#include "crag.hpp"
// 立着的断口从真崖上取，朝天的石面从真的石头滩上取（退潮露出来的那种，一道一道的坑和裂）
static const crag& MAIN() { static const crag c("coastal_cliff_04", -0.7f, V(44.0f, 2.6f, 0), V(49.5f, 6.0f, 0), V(7.6f, 4.2f, 0), 5.5f, 4.0f, 1.0f, 0.60f, 0.12f, 0.55f, "coast_rocks_03", 0.8f); return c; }
extern "C" void prepare() {
	EDGE = 0.55f; SHUT = 0.05f;
	hew(BOX, {0.022f, 0.0085f, 1.5f, 900, 0.0009f, 0.060f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.12f, p.y) * (1 - 0.7f * fresh(p)); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 1.0f, 20.0f, 0.4f, 0.9f, 0.9f, 0.3f); return c; }
static const float TONE = 1.05f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = hide_paint(p, n, flow, ao, cave, edge);
	// 水边一道一道的：贴着水的一条黑苔，上头一线浅的水碱，再上头是溅湿的
	float up = p.y - WATER + 0.030f * gn(p * V(2.1f, 0.4f, 2.1f), 301) + 0.012f * gn(p * V(9.0f, 1.0f, 9.0f), 302);
	float slime = step01(0.105f, 0.060f, up), salt = bell(up - 0.150f, 0.026f) * step01(-0.05f, 0.25f, gn(p * V(1.4f, 0.3f, 1.4f), 303)), splash = step01(0.40f, 0.10f, up);
	c.alb = c.alb * mix(1.0f, 0.34f, slime) * mix(1.0f, 0.80f, splash) * (1.0f + 0.45f * salt);
	c.rough = clampf(mix(c.rough, 0.34f, 0.75f * slime) - 0.10f * splash, 0.22f, 1.0f);
	c.damp = sat(c.damp + 0.55f * slime + 0.30f * splash);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"

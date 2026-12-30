// 拖船石坡（路前头的水边，八米宽）：一整片石板从路边斜下来，往左、往镜头两头低，干干净净滑进水里。当中斜着一道让船底磨出来的槽，光溜溜的，槽底一线水；
// 槽边上三个脚窝，是拉船的人蹬出来的。左头横着裂开，裂下来的那一截沉了半脚；靠右前头崩掉一块，露出石板有多厚，崩下来的一片斜在水里。
// 右头压着一块立石，前棱上让缆绳勒出三道深浅不一的口子。船早没了，人也没了。
// 亮的是朝天的那一大片，船槽、裂口、断脸是黑的。原点在路中线、走路的面上。水面 y = -0.90，台面 -0.60；z 1.58 往后、-0.60 往上空出来给路。两头都低在水里，跟旁边一块隔一道水沟。
#include "core.hpp"
#define FLOOR_Y -0.90f
static const box BOX = {{-4.17f, -1.30f, 1.20f}, {4.17f, 0.16f, 4.55f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.90f;
static const v3 LAY = norm(V(-0.105f, 1.0f, 0.09f));

// ---- 石坡的面：槽、脚窝都是从这个面往下磨掉的 ----
static float split(float x, float z) { return x + 1.20f - 0.45f * (z - 2.2f) + 0.10f * gn(V(x * 1.1f, 1, z * 1.1f), 208) + 0.03f * chips(V(x, 0.3f, z), 0.22f, 209); }      // 横着裂开的那条线：小于零是沉下去的那一截
static float ramp(float x, float z) {
	const float a = -0.30f + 0.085f * (x - 2.55f) - 0.30f * (z - 1.75f) + 0.026f * gn(V(x * 0.55f, 0, z * 0.55f), 201), s = split(x, z);
	return s > 0.03f ? a : a - step01(0.02f, -0.02f, s) * (0.052f + 0.045f * std::fmax(-1.2f - x, 0.0f) + 0.03f * (z - 2.0f));
}
static const float DX = -0.894f, DZ = 0.447f;                    // 船槽往哪边走：从路边 (2.0, 1.85) 往左、往镜头下水
struct worn { float deep, rub, pool; };                          // 磨下去多深、磨得多光、存不存水
static const float PIT[3][4] = {{1.74f, 2.42f, 0.170f, 0.060f}, {1.20f, 2.62f, 0.150f, 0.050f}, {0.66f, 2.98f, 0.175f, 0.055f}};
static worn wear(float x, float z) {
	const float s = (x - 2.0f) * DX + (z - 1.85f) * DZ, t = (x - 2.0f) * DZ - (z - 1.85f) * DX + 0.07f * gn(V(s * 0.8f, 3, 0), 202);
	const float a = t / (0.205f * (1.0f + 0.16f * gn(V(s * 1.3f, 5, 0), 203))), on = step01(-0.45f, 0.35f, s);
	worn w{0.135f * on * sat(1 - a * a), on * step01(1.9f, 0.95f, std::fabs(a)), on * step01(0.46f, 0.28f, std::fabs(a + 0.10f))};
	for (const auto& q : PIT) { const float u = (x - q[0]) / q[2], v = (z - q[1]) / (0.72f * q[2]), r = u * u + v * v + 0.15f * gn(V(x * 9, 0, z * 9), 204); if (r > 2.2f) continue; w.deep = std::fmax(w.deep, q[3] * sat(1.15f * (1 - r))); w.rub = std::fmax(w.rub, 0.8f * step01(1.8f, 1.0f, r)); w.pool = std::fmax(w.pool, step01(0.62f, 0.45f, r)); }
	return w;
}
static float front(v3 p) {                                       // 靠右那一段前头崩掉了，露出石板的厚；往左整片滑进水里，没有断口
	return 2.98f + 0.26f * (notches(p.x + 20.0f, 0.95f, 71) - 0.5f) + 0.05f * gn(V(p.x * 1.7f, 1, 0), 206) + 3.0f * step01(0.99f, 0.93f, p.x + 0.35f * (p.z - 3.0f) + 0.03f * chips(p, 0.25f, 207));
}
// ---- 右头立着的那块 ----
static const plane H_[] = { thru(V(-0.06f, 0.99f, 0.12f), V(3.2f, -0.13f, 2.3f)), thru(V(-0.90f, 0.30f, 0.30f), V(2.50f, -0.30f, 2.4f)), thru(V(-0.12f, 0.16f, 0.98f), V(3.2f, -0.40f, 2.98f)), thru(V(0.93f, 0.18f, 0.32f), V(3.96f, -0.40f, 2.4f)), thru(V(-0.55f, 0.24f, 0.80f), V(2.70f, -0.40f, 2.84f)), thru(V(0.30f, 0.80f, 0.52f), V(3.62f, -0.24f, 2.72f)) };
// 缆绳勒出来的口子：从石头后头绷过来，压着前棱往左下的水面去。每道：过哪一点、多粗
static const float ROPE[3][4] = {{2.88f, -0.200f, 2.88f, 0.030f}, {3.14f, -0.190f, 2.90f, 0.048f}, {3.45f, -0.215f, 2.88f, 0.026f}};
static float ropes(v3 p) {
	float d = 9; const v3 D = norm(V(-0.42f, -0.20f, 0.88f));
	for (const auto& q : ROPE) { const v3 r = p - V(q[0], q[1], q[2]); d = std::fmin(d, len(r - D * dot(r, D)) - q[3]); }
	return d;
}
static float edge_of(v3 p) { return std::fmin(std::fmin(std::fabs(p.z - front(p)), std::fabs(split(p.x, p.z))) + 0.05f, std::fmin(std::fabs(out(p, H_[1])), std::fabs(out(p, H_[2])) + 0.10f)); }      // 离断边多远：断口、前沿碎，磨过的石面上不碎
static const shards S1 = shatter(V(0.6f, -0.85f, 2.7f), V(4.8f, 1.5f, 2.1f), LAY, -7, {V(1.9f, 0.40f, 1.35f), V(0.34f, 0.14f, 0.28f), 0.050f, 3.0f, 0.26f, 0.07f}, 117,
	[](v3 p) { return sat(step01(0.50f, 0.06f, edge_of(p)) + 0.25f * step01(0.14f, 0.38f, gn(p * 0.8f, 195))) * (1 - 0.9f * wear(p.x, p.z).rub); });
static const lumpq BITS[] = { knock({{-2.62f, -0.95f, 2.74f}, {0.44f, 0.24f, 0.31f}, 0.4f, 0.16f, 0.26f, 111}), knock({{-1.86f, -1.00f, 3.52f}, {0.22f, 0.15f, 0.18f}, -0.6f, 0.1f, -0.2f, 113}),
	knock({{1.62f, -0.945f, 3.52f}, {0.52f, 0.085f, 0.27f}, 0.30f, 0.15f, -0.10f, 119}), knock({{2.42f, -0.36f, 2.02f}, {0.17f, 0.11f, 0.13f}, 0.5f, 0.2f, 0.3f, 123}), knock({{-3.55f, -0.99f, 3.05f}, {0.20f, 0.14f, 0.16f}, 0.3f, 0.2f, 0.1f, 129}) };

// 掉下来的石块翻过身，石纹跟着转
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) {
	for (const lumpq& b : BITS) if (len(p - b.at) < b.far + 0.05f && lump_d(p, b, 0.012f) < 0.03f) { n = V(n.y, -n.x, n.z); return V(p.y, -p.x, p.z) + b.at * 3.7f; }
	return p;
}
static float form(v3 z) {
	float d = smax(smax((z.y - ramp(z.x, z.z)) * 0.985f, z.z - front(z), 0.014f), std::fmax(1.72f + 0.05f * gn(z * 1.6f, 207) - z.z, z.x - 3.4f), 0.02f);
	return std::fmin(d, inside(z, H_, 6, 0.016f));
}
static float base(v3 p) {
	const worn w = wear(p.x, p.z); const v3 q = mix(warped(p, 1.5f, 0.05f, 1), p, w.rub);
	float d = cracked(q, S1, form) + (0.040f * chips(p * V(0.8f, 1.6f, 0.9f), 0.85f, 121) + 0.030f * fbm(p * 0.8f, 2, 177)) * (1 - 0.85f * w.rub);
	if (p.x < 2.7f && p.y > ramp(p.x, p.z) - 0.30f) d = smax(d, (p.y - ramp(p.x, p.z) + w.deep) * 0.97f, 0.010f);                                // 磨下去的槽和脚窝，口沿是圆的
	d = carve(d, std::fmax(std::fabs(split(p.x, p.z) - 0.02f) - 0.036f - 0.030f * sat(p.z - 2.0f), ramp(p.x, p.z) - 0.19f - p.y), 0.008f);      // 横着裂开的那道口子，越往水里越宽
	d = carve(d, ropes(p), 0.006f);
	// 水线上啃进去一道，底下往外伸
	d += 0.075f * bell(p.y - WATER - 0.015f + 0.02f * gn(p * V(1.7f, 0, 1.7f), 87), 0.050f) * (0.5f + gn(p * V(1.1f, 0, 1.1f), 88)) * step01(0.10f, 0.35f, ramp(p.x, p.z) - WATER) * step01(-0.20f, -0.05f, p.z - front(p));
	for (const lumpq& b : BITS) d = smin(d, lump_d(p, b, 0.012f) + 0.016f * chips(p, 0.17f, 143), 0.010f);
	// 路底下那一溜：两头高低前后都一样，跟旁边的接得上
	const float at = 1.80f + 0.16f * gn(p * V(0.9f, 1.4f, 0.9f), 161) * step01(4.1f, 3.4f, std::fabs(p.x));
	d = smin(d, smax(p.z - at, p.y + 0.64f + 0.05f * chips(p, 0.5f, 163), 0.03f), 0.02f);
	d = smin(d, p.y - WATER + 0.07f + 0.09f * (p.z - 1.8f) + 0.03f * gn(p * V(1.3f, 0, 1.3f), 165), 0.05f);           // 水底：掉下来的石块坐在上头
	return carve(d, std::fmax(p.z - 1.58f, -0.605f - p.y), 0.012f);
}
static float fresh(v3 p) { return 0.0f; }

static float small(v3 p) { float d = 9; for (const lumpq& b : BITS) if (len(p - b.at) < b.far + 0.60f) d = std::fmin(d, lump_d(p, b, 0.012f)); return mix(0.12f, 1.0f, step01(0.05f, 0.55f, d)); }      // 小石头经不起推：整段崖的凹凸压上去会掏成空壳
#define LULL_ALL
#define LULL(p) V(step01(4.12f, 3.60f, std::fabs((p).x)), (1.0f - 0.90f * wear((p).x, (p).z).rub) * mix(0.50f, 0.62f, step01(2.45f, 2.65f, (p).x)), 1) * step01(1.92f, 2.20f, (p).z) * small(p) * step01(0.02f, 0.14f, ropes(p))      // 路底下那一溜、两头不动，跟旁边接得上；磨光的槽、绳口子也不动
#include "crag.hpp"
// 立着的断口从真崖上取，朝天的石面从真的石头滩上取（跟石台岸不是同一片滩）
static const crag& MAIN() { static const crag c("coastal_cliff_02", -0.7f, V(31.0f, 2.4f, 0), V(27.0f, 6.0f, 0), V(33.0f, 24.0f, 0), 5.5f, -6.0f, 0.9f, 0.60f, 0.12f, 0.55f, "coast_rocks_01", 0.7f); return c; }
extern "C" void prepare() {
	EDGE = 0.55f; SHUT = 0.05f;
	hew(BOX, {0.022f, 0.0085f, 1.5f, 700, 0.0009f, 0.060f, 1.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.12f, p.y) * (1 - 0.95f * wear(p.x, p.z).rub) * mix(0.05f, 0.03f, step01(2.60f, 2.45f, p.x)); });      // 雨几乎不淋：斜石板上淋出来一排排并着的细沟，像搓衣板；立石上淋成一道道圆褶子，像化了的蜡
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.10f, 1.0f, 140.0f, 0.4f, 0.9f, 0.9f, 0.3f); return c; }
static const float TONE = 0.74f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define OWN_SKIN
#include "hide.hpp"
static float onramp(v3 p) { return step01(2.62f, 2.48f, p.x) * step01(0.09f, 0.04f, std::fabs(p.y - ramp(p.x, p.z) + wear(p.x, p.z).deep)); }      // 是不是石坡的那片面（不是前头的断口）
static float skin(v3 p) { return hide_skin(p) * (1.0f - 0.75f * wear(p.x, p.z).rub * onramp(p)); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = hide_paint(p, n, flow, ao, cave, edge);
	// 磨光的槽：颜色匀、浅一点、滑；槽底、脚窝里存着水，黑亮的
	const worn w = wear(p.x, p.z); const float on = onramp(p) * step01(0.55f, 0.80f, n.y), rub = w.rub * on, pool = w.pool * on;
	c.alb = mix(c.alb, V(0.16f, 0.16f, 0.16f) * (1.0f + 0.25f * gn(p * V(1.2f, 0, 9.0f), 311)), 0.75f * rub); c.rough = mix(c.rough, 0.46f, rub); c.damp = mix(c.damp, 0.55f, rub);
	c.alb = c.alb * mix(1.0f, 0.30f, pool); c.rough = mix(c.rough, 0.16f, pool); c.damp = mix(c.damp, 1.0f, pool);
	// 水边一道一道的：贴着水的一条黑苔，上头一线浅的水碱，再上头是溅湿的
	const float up = p.y - WATER + 0.030f * gn(p * V(2.1f, 0.4f, 2.1f), 301) + 0.012f * gn(p * V(9.0f, 1.0f, 9.0f), 302);
	const float slime = step01(0.085f, 0.045f, up), salt = bell(up - 0.125f, 0.022f) * step01(-0.05f, 0.25f, gn(p * V(1.4f, 0.3f, 1.4f), 303)) * (1 - pool), splash = step01(0.40f, 0.10f, up);
	c.alb = c.alb * mix(1.0f, 0.36f, slime) * mix(1.0f, 0.78f, splash) * (1.0f + 0.35f * salt);
	c.rough = clampf(mix(c.rough, 0.34f, 0.75f * slime) - 0.10f * splash, 0.16f, 1.0f);
	c.damp = sat(c.damp + 0.55f * slime + 0.30f * splash);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"

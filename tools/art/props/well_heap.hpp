// 井底那两堆从上头掉下来的石头共用的：方棱大块压着大块，都带着自己的岩层；有几块的一面还留着凿子印，是井壁上掉下来的。原点在地面、石堆正中，底下埋一拃。
// .cpp 里先写：BOX、OFF、BLOCKS（见 cave.hpp 的 fallen）、BLOCK_N、HEWN（哪几块留着凿子印：{第几块, 哪一面 x/y/z = 0/1/2, 正反}）、heap(x, z)（碎石土堆多高）、WHERE(x, z)（哪儿撒碎石，0 到 1），再 include
#pragma once
#include "core.hpp"
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"
#ifndef SLAB
#define SLAB(p) 9.0f                                                                 // 另外还有一块长板：离它多远；SLAB_IN(p) 换成板自己的方向；SLAB_YPR 板怎么歪着
#define SLAB_IN(p) p
#define SLAB_YPR 0, 0, 0
#endif
static const fallen B[] = {BLOCKS};
struct marked { int i, axis; float side; };
static const marked MARK[] = {HEWN};
static inline v3 block_in(v3 p, const fallen& k) { return into(p - k.at, k.yaw, k.pitch, k.roll); }
static int near_block(v3 p, float* d_) {                                             // 离哪一块最近
	float d = 9.0f; int at = -1;
	for (int i = 0; i < (int)(sizeof(B) / sizeof(B[0])); i++) {
		const fallen& k = B[i]; const float big = k.r.x + k.r.y + k.r.z; if (len(p - k.at) > big + 0.3f) { d = std::fmin(d, len(p - k.at) - big); continue; }
		const v3 q = block_in(p, k); const v3 a = V(std::fabs(q.x) / k.r.x, std::fabs(q.y) / k.r.y, std::fabs(q.z) / k.r.z);
		const float e = fallen_d(p, k) - 0.024f * strata(q.y + 0.1f * k.seed, q, 0.15f, 91 + k.seed, 0.6f) * step01(0.92f, 0.70f, a.y);          // 侧面上一层一层
		if (e < d) d = e, at = i;
	}
	*d_ = d; return at;
}
static float blocks_d(v3 p) { float d; near_block(p, &d); return std::fmin(d, SLAB(p)); }
static float bed(v3 p) { float d; const int i = near_block(p, &d); return SLAB(p) < d ? SLAB_IN(p).y + 3.3f : i < 0 ? p.y : block_in(p, B[i]).y + 0.37f * B[i].seed; }          // 岩层跟着各自那块一起歪
static float shape(v3 p) {
	float d = blocks_d(p);
	const float low = (p.y - heap(p.x, p.z) - 0.016f * gn(p * 5.1f, 64)) * 0.9f;
	d = smin(d, low, 0.05f);
	if (p.y < 0.9f) d = std::fmin(d, scree(p, 0.105f, 319, [](float x, float z) { return 0.55f * WHERE(x, z); }, heap));
	if (p.y < 0.6f) d = std::fmin(d, scree(p, 0.045f, 323, [](float x, float z) { return 0.70f * WHERE(x, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) {
	if (SLAB(p) < 0.02f) { n = into(n, SLAB_YPR); n.z *= 2.0f; n = norm(n); v3 q = SLAB_IN(p); q.z *= 0.36f; return q + V(3.1f, 1.3f, 0.4f); }          // 大面是斜着瞟过去的，横着先压短，不然像木头纹
	return blocks_d(p) < 0.03f ? follow(B, p, n) : facing(p, n);
}
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, -3.0f + 2.3f * OFF, 5.1f + 1.7f * OFF, 3.4f); return c; }          // 跟井壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.30f, 1.05f, 3.0f + 2.0f * OFF, 0.7f, 2.1f, 1.0f, 0.55f); return c; }
// 凿子印：掉下来以前是井壁。返回这儿有几成是凿过的面，u v 是那一面上的位置
static float hewn_face(v3 p, float* u, float* v, int* id) {
	float d; const int i = near_block(p, &d); if (i < 0 || std::fabs(d) > 0.05f) return 0.0f;
	const v3 q = block_in(p, B[i]);
	for (const marked& m : MARK) {
		if (m.i != i) continue;
		const float at = m.axis == 0 ? q.x / B[i].r.x : m.axis == 1 ? q.y / B[i].r.y : q.z / B[i].r.z;
		*u = m.axis == 0 ? q.z : q.x; *v = m.axis == 1 ? q.z : q.y; *id = i;
		return step01(0.62f, 0.80f, at * m.side);
	}
	return 0.0f;
}
static float dent(float u, float v, int id) {                                        // 一道挨一道斜着的凿子印，跟井壁那面一个路数
	const float a = 0.86f + 0.5f * rnd1(id, 324), ca = std::cos(a), sa = std::sin(a), along = u * ca - v * sa, across = u * sa + v * ca;
	const float w = across / 0.070f + 0.85f * gn(V(along * 1.1f, across * 3.4f, (float)id), 325) + 0.24f * gn(V(along * 3.7f, across * 5.3f, (float)id), 330); const int j = (int)std::floor(w); const float f = w - j;
	const float s = along / mix(0.24f, 0.60f, rnd(hsh(j, id, 1, 326))) + 9.0f * rnd(hsh(j, id, 1, 327)); const int m = (int)std::floor(s);
	const float lk = rnd(hsh(j, id, 1, 329)), hk = rnd(hsh(j, m, id, 328));
	return 0.0090f * (lk < 0.20f ? 0.22f : mix(0.70f, 1.15f, lk)) * (hk < 0.24f ? 0.10f : mix(0.70f, 1.12f, hk)) * mix(1.0f, 0.74f, s - m) * (1.0f - sqr(2.0f * f - 1.0f));
}
static float grit(v3 p) { float u, v; int id; return mix(mix(0.60f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.6f, 93))), 0.26f, hewn_face(p, &u, &v, &id)); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 700, 0.028f, 0.12f, 5, [](v3 p, v3 n) { return step01(0.05f, 0.20f, p.y); });
	knock(G, QUICK ? 420 : 900, 0.016f, 0.07f, 7, [](v3 p, v3 n) { return 0.7f * step01(0.05f, 0.20f, p.y); }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0135f : 0.0085f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.0008f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return 0.45f * step01(0.02f, 0.30f, gn(p * 1.1f + V(0, 9, 4), 91)) * step01(0.20f, 0.45f, p.y); }          // 掉下来有年头了，断口只浅一点
static const crack CRACK[] = {{norm(V(0.90f, 0.20f, 0.3f)), 0.30f + 0.4f * OFF, 0.05f, 0.7f, 141}};
static const seam SEAM[] = {{9.0f, 0.024f, 0.022f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {                                          // 头顶上滴下来的水把朝上的面打湿了，底下吸着地上的潮气
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.20f + 0.45f * step01(0.34f, 0.05f, p.y) + 0.30f * hang + 0.22f * sat(n.y) * step01(-0.1f, 0.3f, gn(p * 1.3f, 228)) + 0.35f * sat(flow - 0.4f));
}
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.35f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) {
	const float d = rock_face(p); if (d > 0.05f || d < -0.05f) return d;
	float u, v; int id; const float w = hewn_face(p, &u, &v, &id); return w > 0.01f ? d + w * dent(u, v, id) : d;
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	float u, v; int id; const float w = hewn_face(p, &u, &v, &id);
	if (w > 0.01f) c.alb = c.alb * mix(1.0f, 0.95f * (1.0f - 0.28f * sat(dent(u, v, id) / 0.0085f)), w);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

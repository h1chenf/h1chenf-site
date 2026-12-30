// 洞壁·塌过的：右下角整块整块地掉下来了，掏空了一大块，断面朝右，一层探出一层，像倒着的台阶；最上头两层悬在外头两米来远，底下是空的，看得见后头。
// 掉下来的大方石头就堆在空处底下，一块压一块；最长的一块板从石堆里斜着戳上去，头顶在断面上，朝右朝上的大面接得着光。板和断面当中漏一个三角形的空。
// 五米宽、五米高。
#include "core.hpp"
static const box BOX = {{-2.80f, -0.34f, -1.50f}, {3.10f, 5.60f, 1.40f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.140f;                                                   // 岩层右低左高八度
static float bed(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const layer LAY[] = {{1.30f, false}, {2.30f, false}, {2.345f, true}, {3.34f, false}, {4.02f, false}, {4.08f, true}, {40.0f, false}};      // 就这么几层，厚的厚薄的薄；层多了再竖着一断，就像砌的墙
static const float OUT[] = {0.30f, 0.16f, 0.00f, 0.32f, 0.24f, 0.10f, 0.46f};
static const float END[] = {1.66f, 0.74f, 0.60f, 1.12f, 1.52f, 1.52f, 2.62f}, MID[] = {0.8f, 1.8f, 2.3f, 2.9f, 3.68f, 4.05f, 4.45f}, SKEW[] = {0.30f, -0.22f, 0.0f, 0.35f, -0.50f, 0.0f, -0.42f};          // 断口各歪各的：一层往外斜着崩，一层往里斜着崩
static const span EDGE[] = {{-0.30f, -2.46f, 9.0f}, {0.50f, -2.36f, 9.0f}, {1.20f, -2.04f, 9.0f}, {1.90f, -2.12f, 9.0f}, {2.50f, -1.84f, 9.0f}, {3.20f, -1.92f, 9.0f}, {3.90f, -1.62f, 9.0f}, {4.50f, -1.74f, 9.0f}, {5.40f, -1.46f, 9.0f}};
static inline float top_y(float x) {
	const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75);
	return 4.92f - 0.06f * u + 0.34f * step01(-0.66f, -0.30f, u) - 0.52f * sat((u + 0.02f) / 0.95f) - 0.16f * step01(1.30f, 1.42f, u) - 0.13f * step01(2.02f, 2.10f, u);          // 悬着那块的上角只崩掉一小级：崩多了往前收成尖，涂黑了就是一个兽头
}
static float wall(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.08f;
	const float b = bed(w);
	const shard s = shards(w.x, b, -3.2f, -0.6f, 3.2f, 6.2f, 6, 47, 0.42f, -DIP, [](float, float, float a, float h) { return step01(2.4f, 1.1f, std::fmin(a, h)) * 0.95f + 0.05f; });
	const float r = shard_out(s, w.x, b, 0.24f, 0.25f, 0.18f, 0.018f);
	float d = pile(b, LAY, [&](int i) {
		// 每一层只断一两处，断口是斜的，断开的两边一进一出，没有等宽的缝
		const float wide = 1.7f + 1.3f * rnd1(i, 81), q = (w.x + (rnd1(i, 86) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(w.x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		auto edge = [&](int k) { return k + 0.62f * (rnd1(k, 83 + i * 7) - 0.5f); };
		int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
		const float out = 0.30f * (rnd1(k, 84 + i * 7) - 0.5f) + 0.30f * (rnd1(k, 85 + i * 7) - 0.5f) * (q - k - 0.5f);
		const float front = (p.z - (OUT[i] + (LAY[i].soft ? 0.3f : 1.0f) * out + 0.7f * r + 0.05f * gn(V(w.x * 0.7f, b * 0.9f, i * 2.0f), 92))) * 0.92f;
		// 断面：顺着节理断开的立面，朝右也朝着镜头这边，一层一层断在不一样的地方；软的那层烂进去
		const float jag = 0.08f * gn(V(i * 3.1f, w.z * 1.7f, 0.3f), 87) + 0.11f * facets(w * V(0.5f, 1, 1), 0.55f, 88) + 0.03f * facets(w, 0.17f, 89);
		const float lo = i ? LAY[i - 1].hi : 0.3f, thick = std::fmin(LAY[i].hi, 4.95f) - lo, nose = LAY[i].soft ? 0.0f : 0.30f * snub((b - lo) / thick, thick, w, i, 461) + (i > 2 ? 0.15f * strata(b, w * V(0.3f, 1, 1), 0.15f, 437 + i, 1.1f) + 0.07f * gn(V(1.3f * i, b * 3.0f, w.z * 2.6f), 436) : 0.0f);          // 头别是方的，像切下来的面包：断面往里斜，一小层一小层长短不齐，角上崩过。也别收成尖，涂黑了像鸟嘴、像兽头
		const float end = (w.x - END[i] + 0.46f * (w.z - 0.2f) + SKEW[i] * (b - MID[i]) + jag + nose) / std::sqrt(1.0f + sqr(0.46f) + sqr(SKEW[i]));
		return std::fmax(front, end);
	});
	return d;
}
// 掉下来的大块。都带着自己的岩层，方棱，角上磕掉一点
static const fallen B[] = {
	{{ 1.62f, 0.42f, 0.28f}, {0.82f, 0.44f, 0.54f},  0.18f, -0.06f, -0.12f, 21, 0.020f},          // 底下最大的一块
	{{ 0.62f, 0.34f, 0.66f}, {0.46f, 0.30f, 0.38f}, -0.40f,  0.08f,  0.16f, 24, 0.018f},
	{{ 0.96f, 1.00f, 0.12f}, {0.40f, 0.25f, 0.34f},  0.55f,  0.12f,  0.30f, 22, 0.018f},          // 压在上头的一块
	{{ 2.58f, 0.20f, 0.62f}, {0.34f, 0.22f, 0.28f},  0.50f,  0.16f,  0.22f, 25, 0.018f},
	{{-0.20f, 0.17f, 0.80f}, {0.30f, 0.18f, 0.23f},  0.80f,  0.20f, -0.16f, 26, 0.016f},
	{{ 1.30f, 0.12f, 0.98f}, {0.22f, 0.13f, 0.17f},  0.30f,  0.20f,  0.16f, 28, 0.014f},
	{{-0.86f, 0.09f, 0.72f}, {0.17f, 0.10f, 0.13f}, -0.60f,  0.10f,  0.10f, 27, 0.012f},
};
// 斜着戳上去的长板：下头插在石堆里，上头顶着断面。一头厚一头薄，边是崩过的，两头斜着断开，当中裂了一道
static const v3 PROP_AT = V(1.90f, 1.56f, 0.16f);
static const float PY = 0.56f, PP = -0.06f, PR = -1.06f;                              // 板面朝右、朝上，也朝着镜头转过来三十度
static inline v3 prop_in(v3 p) { return into(p - PROP_AT, PY, PP, PR); }
static float prop(v3 p) {
	if (len(p - PROP_AT) > 1.90f) return len(p - PROP_AT) - 1.6f;
	v3 q = prop_in(p); q = q + V(gn(q * 1.3f, 101), gn(q * 1.3f, 102), gn(q * 1.3f, 103)) * 0.07f;
	const float wide = 0.50f + 0.10f * gn(V(q.x * 1.2f, 0.2f, q.z > 0 ? 0.3f : 5.3f), 104) + 0.09f * facets(V(q.x, 0, q.z), 0.52f, 105) - 0.16f * step01(0.2f, -1.2f, q.x);
	const float hi = 0.165f + 0.050f * q.x + 0.026f * facets(q * V(1, 0.3f, 1), 0.55f, 107), lo = -0.175f - 0.040f * q.x + 0.06f * facets(q * V(1, 0.3f, 1), 0.48f, 108);
	const float e1 = dot(q - V(-1.16f, 0, 0), norm(V(-1.0f, -0.62f, 0.45f))) + 0.03f * facets(q, 0.22f, 112), e2 = dot(q - V(1.30f, 0, 0), norm(V(1.0f, -0.35f, -0.30f)));
	const float side_ = std::fmax(std::fabs(q.z) - wide, std::fmax(e1, e2)) - 0.030f * strata(q.y, q, 0.115f, 109, 0.7f), top = std::fmax(q.y - hi, lo - q.y);
	return smax(top, side_, 0.014f) * 0.85f;
}
static float blocks_d(v3 p) {
	float d = prop(p);
	for (const fallen& k : B) {
		const float big = k.r.x + k.r.y + k.r.z; if (len(p - k.at) > big + 0.3f) { d = std::fmin(d, len(p - k.at) - big); continue; }
		const v3 q = into(p - k.at, k.yaw, k.pitch, k.roll);
		float e = fallen_d(p, k);
		e -= 0.026f * strata(q.y + 0.1f * k.seed, q, 0.16f, 91 + k.seed, 0.6f) * step01(0.92f, 0.70f, std::fabs(q.y) / k.r.y);                 // 侧面上一层一层
		d = std::fmin(d, e);
	}
	return d;
}
static inline float heap(float x, float z) { return 0.06f + 0.26f * bell(x - 1.4f, 1.3f) * step01(0.95f, -0.2f, z) - 0.42f * step01(0.75f, 1.30f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.05f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float shape(v3 p) {
	const float b = bed(p);
	float d = wall(p);
	const float in = from_side(p, EDGE, b, 0.120f, 61);
	d = trim(d, p, in, 0.62f, 1.75f);
	d = std::fmax(d, -1.30f - 0.30f * step01(2.4f, 3.4f, p.y) * step01(1.6f, 0.6f, p.x) - p.z);
	d = smax(d, (p.y - top_y(p.x) + 0.16f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.9f, 0.04f);
	d = std::fmin(d, blocks_d(p));
	const float ends = std::fmax(-2.30f - p.x, p.x - 2.66f + 0.12f * gn(V(p.z * 2.0f, 0.3f, 0.2f), 66));
	d = smin(d, std::fmax((p.y - heap(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.05f);
	if (p.y < 0.9f) d = std::fmin(d, scree(p, 0.110f, 319, [](float x, float z) { return step01(-2.2f, -2.0f, x) * step01(2.7f, 2.4f, x) * step01(1.20f, 0.85f, z) * (0.30f + 0.70f * step01(-0.6f, 0.6f, x)) * (0.45f + 0.7f * step01(-0.15f, 0.20f, gn(V(x * 1.4f, 0.2f, z * 1.4f), 67))); }, heap));
	if (p.y < 0.6f) d = std::fmin(d, scree(p, 0.048f, 323, [](float x, float z) { return 0.75f * step01(-2.1f, -1.9f, x) * step01(2.8f, 2.5f, x) * (0.4f + 0.6f * step01(-0.8f, 0.4f, x)) * step01(1.25f, 1.0f, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) {
	if (prop(p) < 0.02f) { n = into(n, PY, PP, PR); n.z *= 2.0f; n = norm(n); v3 q = prop_in(p); q.z *= 0.36f; return q + V(3.1f, 1.3f, 0.4f); }          // 大面是斜着瞟过去的，横着先压短，不然像木头纹
	return blocks_d(p) < 0.03f ? follow(B, p, n) : facing(p, n);
}
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, -6.0f, 9.1f, 3.4f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 21.0f, 0.2f, 0.9f, 0.9f, 0.45f); return c; }
static float grit(v3 p) { return mix(0.60f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.6f, 93))); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 700, 0.030f, 0.13f, 5, [](v3 p, v3 n) { return step01(0.05f, 0.25f, p.y); });
	knock(G, QUICK ? 420 : 900, 0.018f, 0.08f, 7, [](v3 p, v3 n) { return 0.6f * step01(0.05f, 0.25f, p.y); }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0135f : 0.0085f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
// 新崩开的断面：窝里头，和掉下来那几块的一两个面
static float hollow(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.08f;
	const float b = bed(w); const int i = layer_of(b, LAY, 7);
	return step01(-0.34f, -0.12f, w.x - END[i] + 0.46f * (w.z - 0.2f) + 0.08f * gn(p * 4.0f, 94)) * step01(0.9f, 1.3f, p.y);
}
static float fresh(v3 p) { return 0.75f * hollow(p) * step01(-0.15f, 0.20f, gn(p * 0.9f + V(0, 9, 4), 91)); }
static const crack CRACK[] = {{norm(V(0.90f, 0.20f, 0.3f)), -1.90f, 0.05f, 0.9f, 141}, {norm(V(0.86f, -0.40f, 0.1f)), -0.90f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{3.60f, 0.024f, 0.022f, 171}};
static const float LOW = 0.25f;
static const inkline INK[] = {{1, -1.36f, 0.10f, 4.30f, 2.0f, 1}, {1, -1.10f, 0.035f, 4.20f, 2.8f, 2}, {1, 0.12f, 0.06f, 3.30f, 1.7f, 3}, {1, 1.70f, 0.04f, 4.60f, 3.6f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.6f * step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * bell(bed(p) - 3.93f, 0.16f); }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.50f * step01(0.7f, 0.1f, p.y) + 0.35f * hang + 0.45f * sat(flow - 0.4f) + 0.15f);
}
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

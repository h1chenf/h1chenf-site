// 洞壁·水槽：底下一人多高的那截让水磨圆了，往后躺着，一窝一窝往里凹，头顶漏下来的光正好落在上头，人站在它前头看得清；
// 往上是老水位咬进去的一道深槽，左头深右头浅，槽顶是平的、利的；水没到过的上头还是崩开的方石头，斜着裂一道缝，后头有光就从那儿漏出来。
// 四米宽五米高，两头往里折成竖缝。
#include "core.hpp"
static const box BOX = {{-2.26f, -0.34f, -1.36f}, {2.26f, 5.40f, 0.80f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_drip.hpp"

static const float DIP = -0.120f;                                                  // 这一带岩层左低右高
static float bed(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const layer LAY[] = {{3.52f, false}, {3.62f, true}, {4.30f, false}, {4.52f, true}, {40.0f, false}};      // 上头那截的岩层
static const float FLOOD = 3.04f;                                                  // 水到过这儿
static const float ROOF = 2.78f;                                                   // 深槽的顶：水面是平的，它也是平的
static inline float roof_y(float x) { return ROOF + 0.020f * gn(V(x * 1.6f, 0.2f, 0.3f), 22) + 0.008f * gn(V(x * 6.0f, 0.2f, 0.3f), 24); }
static inline float deep_at(float x) { return mix(0.86f, 0.30f, step01(-0.6f, 1.7f, x + 0.25f * gn(V(x * 0.9f, 3.0f, 0.3f), 25))); }       // 槽有多深：左头深，右头浅
// 躺着的那截：越往下越往外，走到肩上圆圆地拐进槽里
static float bench(v3 p) {
	float x = p.x, y = p.y, dp = deep_at(x);
	float front = 0.43f - 0.200f * y + 0.07f * gn(V(x * 0.6f, y * 0.5f, 0.2f), 12) + 0.05f * step01(0.35f, 0.0f, y);
	float z0 = 0.43f - 0.200f * 1.95f, in = std::fmax(z0 - p.z, 0.0f);
	float floor_ = 1.90f + 0.10f * x * 0.6f + 0.42f * in + (0.86f - dp) * 0.75f * step01(0.0f, 0.5f, in) + 0.05f * gn(V(x * 1.1f, 0.7f, p.z), 13);
	// 顺着面走多远：先往上，到肩上再往里
	float s = y + in;
	float tide_ = 0.045f * notch(0.92f + 0.012f * gn(V(x * 2.0f, 0.1f, 0.4f), 26) - y, 0.22f) * step01(-2.0f, -1.3f, x) * step01(0.5f, -0.3f, x + 0.3f * gn(V(x * 2.0f, 0.4f, 0.4f), 27));
	// 贝壳窝：水从左往右流，一处一个大小。肩上水慢，窝大；底下水急，窝小
	float z_ = step01(-0.25f, 0.30f, gn(V(x * 0.7f + 3.0f, s * 0.8f, 0.6f), 42) + 0.55f * (1.15f - s)), low = step01(0.0f, 0.45f, y);
	float wx = x + 0.05f * gn(V(x * 2.1f, s * 2.1f, 0.3f), 46), ws = s + 0.05f * gn(V(x * 2.1f, s * 2.1f, 5.3f), 47);
	float bowl = low * (0.130f * scoop(wx + 0.30f * ws, ws, 0.60f, 41) * (1.0f - 0.80f * z_) + 0.085f * scoop(wx + 0.15f * ws, ws, 0.30f, 44) * z_ + 0.012f * scoop(wx, ws, 0.13f, 43));
	// 缝底下渗水冲出来的几道沟
	float drip_ = std::fabs(gn(V(x * 4.4f + 0.5f * gn(V(x, y * 1.4f, 0), 52), y * 0.30f, 0.4f), 53));
	float run = 0.045f * bell(x + 0.95f - 0.10f * y, 0.42f) * step01(0.30f, 0.9f, y) * sqr(1.0f - sat(drip_ * 2.4f));
	float d = smax((p.z - front) * 0.96f, (y - floor_) * 0.92f, 0.22f);
	return d + bowl + tide_ + run;
}
// 上头那道漏光的裂缝：从槽顶斜着上去，中间宽两头尖，里头拐一下
static float gash(v3 p) {
	float s = (p.x + 1.05f) * 0.76f + (p.y - 3.20f) * 0.65f;                        // 顺着缝走了多远
	float off = -(p.x + 1.05f) * 0.65f + (p.y - 3.20f) * 0.76f + 0.10f * gn(V(s * 1.3f, 0.3f, 0.8f), 31) + 0.050f * gn(V(s * 4.1f, 0.3f, 0.8f), 32) - 0.14f * p.z;
	float step_ = 0.05f * (rnd1((int)std::floor(s * 2.3f + 0.3f), 34) - 0.5f);                  // 一段一段错开，不是一刀
	float wide = 0.15f * step01(-0.35f, 0.40f, s) * step01(2.75f, 1.5f, s) * (0.70f + 0.7f * gn(V(s * 1.9f, 1.3f, 0.2f), 33)) + 0.010f;
	return std::fabs(off + step_ + 0.035f * facets(p, 0.24f, 35) + 0.018f * strata(bed(p), p, 0.11f, 36, 0.3f)) - wide;
}
static float upper(v3 p) {
	v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	float b = bed(w);
	static const float OUT[] = {0.22f, 0.10f, 0.34f, 0.08f, 0.44f};
	shard s = shards(w.x, b, -3.4f, 2.0f, 2.6f, 6.4f, 7, 57, -0.22f, -DIP, [](float, float, float a, float h) { return step01(1.6f, 0.6f, std::fmin(a, h)) * 0.95f + 0.05f; });
	float r = shard_out(s, w.x, b, 0.20f, 0.22f, 0.16f, 0.040f), th = thin_beds(b, w.x, 4.30f, 4.52f, 0.16f, 58);
	float d = pile(b, LAY, [&](int i) {
		// 每一层竖着再断几截，一截和一截错开半拃
		float wide = 0.62f + 0.35f * rnd1(i, 81), q = w.x / wide + 3.3f * i + 0.12f * gn(V(w.x * 3.0f, b * 2.0f, 0.4f), 82) + 0.20f * (b - 3.6f);
		auto edge = [&](int k) { return k + 0.62f * (rnd1(k, 83 + i * 7) - 0.5f); };
		int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
		float gap = std::fmin(q - edge(k), edge(k + 1) - q) * wide, out = 0.20f * (rnd1(k, 84 + i * 7) - 0.5f) + 0.16f * (rnd1(k, 85 + i * 7) - 0.5f) * (q - k - 0.5f);
		return (p.z - (OUT[i] + (LAY[i].soft ? 0.3f : 1.0f) * out + 0.6f * r - 0.045f * bell(gap, 0.020f) - th)) * 0.92f;
	});
	d = smax(d, (roof_y(p.x) - p.y) * 0.98f, 0.022f);
	return smax(d, -gash(p) * 0.9f, 0.02f);
}
static const drip D[] = {                                                          // 槽顶沿上渗水的地方挂着几根
	{{-1.02f, 2.80f, 0.06f}, 0.40f, 0.050f, 0.02f, 0.0f, 6, 0.0f, 1}, {{-0.90f, 2.80f, 0.12f}, 0.17f, 0.034f, 0.0f, 0.0f, 5, 0.0f, 2}, {{-1.20f, 2.80f, -0.04f}, 0.23f, 0.042f, 0.0f, 0.01f, 5, 0.0f, 3}, {{-0.42f, 2.80f, 0.10f}, 0.11f, 0.030f, 0.0f, 0.0f, 5, 0.0f, 4},
};
static float shape(v3 p) {
	float d = smin(bench(p), p.z + deep_at(p.x) + 0.05f * gn(p * 1.7f, 14) + 0.05f * scoop(p.x, p.y, 0.45f, 45), 0.10f);
	d = std::fmin(d, upper(p));
	if (p.y > 2.2f && p.y < 3.1f) for (const drip& k : D) d = smin(d, drip_d(p, k), 0.015f);
	// 两头折进去
	float e = std::fabs(p.x) + 0.09f * gn(V(p.x, p.y * 1.2f, 0.7f), 61) + 0.05f * gn(V(p.x, p.y * 3.4f, 0.7f), 62);
	float fold = 0.42f - 1.45f * sqr(step01(1.58f, 2.12f, e)) - 0.12f * step01(1.2f, 1.7f, e);
	d = smax(d, (p.z - fold) * 0.6f, 0.05f);
	d = smax(d, p.y - 5.06f - 0.12f * p.x + 0.16f * facets(p * V(1, 0.4f, 1), 0.7f, 72), 0.04f);
	d = std::fmax(d, std::fabs(p.x) - 2.15f);
	d = std::fmax(d, -1.26f - p.z);
	// 脚下的泥
	float foot = p.y - 0.09f + 0.46f * step01(0.20f, 0.70f, p.z + 0.16f * gn(V(p.x * 1.1f, 0.3f, 0.6f), 65)) - 0.05f * gn(p * 1.7f, 63) - 0.02f * gn(p * 5.1f, 64);
	d = smin(d, std::fmax(foot, std::fabs(p.x) - 2.05f), 0.08f);
	static const fallen F[] = {{{-1.22f, 0.10f, 0.50f}, {0.36f, 0.17f, 0.20f}, 0.25f, 0.14f, 0.16f, 11, 0.018f}, {{-0.68f, 0.05f, 0.60f}, {0.15f, 0.10f, 0.12f}, 0.9f, 0.10f, 0.20f, 2, 0.014f}, {{1.42f, 0.08f, 0.50f}, {0.24f, 0.19f, 0.18f}, -0.5f, 0.15f, -0.25f, 3, 0.016f}};
	for (const fallen& k : F) d = smin(d, fallen_d(p, k), 0.015f);
	if (p.y < 0.4f) d = std::fmin(d, scree(p, 0.060f, 317, [](float x, float z) { return step01(2.0f, 1.8f, std::fabs(x)) * step01(0.78f, 0.55f, z) * (0.35f + 0.6f * step01(-0.1f, 0.25f, gn(V(x * 1.6f, 0.2f, z * 1.6f), 67))); }, [](float x, float z) { return 0.09f - 0.46f * step01(0.20f, 0.70f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)); }));
	return d;
}
static float dryland(v3 p);
extern "C" void prepare() {
	const float c = QUICK ? 0.016f : 0.010f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	auto up = [](v3 p) { return step01(ROOF - 0.01f, ROOF + 0.06f, p.y); };
	knock(G, QUICK ? 260 : 420, 0.030f, 0.13f, 5, [&](v3 p, v3 n) { return up(p); });                       // 上头的方石头棱上磕碰；水磨过的不碰
	erode(G, QUICK ? 9000 : 20000, 200, 0.0005f, 0.035f, 0.8f, 0.45f, 1, [&](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * up(p) * 0.6f; });
	knock(G, QUICK ? 260 : 420, 0.018f, 0.08f, 7, [&](v3 p, v3 n) { return up(p) * 0.6f; }, true);
	redistance(G, 6);
	keep_big(G);
	redistance(G, 3);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float dryland(v3 p) { return step01(FLOOD - 0.02f, FLOOD + 0.14f, p.y + 0.05f * gn(V(p.x * 1.1f, 0.6f, 0.1f), 11)); }      // 水没到过的
static float fresh(v3 p) { return dryland(p) * step01(0.16f, 0.03f, gash(p)) * step01(-0.05f, 0.25f, gn(p * 1.1f + V(0, 9, 4), 91)); }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 0.90f, 0.05f, 0.9f, 141}, {norm(V(0.80f, 0.55f, 0.1f)), 3.05f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{2.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.16f;
// 裂缝底头渗下来的水，挂出一道宽的两道细的
static const inkline INK[] = {{1, -0.86f, 0.11f, 3.42f, 1.00f, 1}, {1, -0.60f, 0.035f, 3.60f, 2.1f, 2}, {1, -1.10f, 0.030f, 3.20f, 2.3f, 3}, {1, 0.42f, 0.05f, 4.50f, 3.15f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
// 渗水的地方：裂缝底头往下一片，槽里头，脚底下
static float seep(v3 p, v3 n, float flow) {
	float under = step01(0.75f, 0.15f, std::fabs(p.x + 0.80f - 0.10f * p.y)) * step01(3.45f, 3.1f, p.y), hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222);
	return sat(0.95f * under + 0.55f * step01(0.6f, 0.1f, p.y) + 0.35f * (1.0f - dryland(p)) + 0.45f * hang * (1.0f - dryland(p)) + 0.5f * sat(flow - 0.6f) * step01(4.6f, 4.0f, p.y));
}
static float polish(v3 p) { return 0.85f * (1.0f - dryland(p)); }
static float flood(v3 p) { return 1.0f - dryland(p); }
static float gloom(v3 p) { return step01(-0.35f, -0.95f, p.z) * step01(1.9f, 1.6f, std::fabs(p.x)) * step01(0.05f, -0.02f, gash(p) - 0.06f) * step01(ROOF, ROOF + 0.15f, p.y) * 0.9f; }
#define FLOOD_Y FLOOD
static const float FILM = 1.0f;
static const float PITS = 0.3f;
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

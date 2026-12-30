// 洞壁·水磨壁：底下那层石头软，水磨圆了，一窝一窝往里凹；上头那层硬，还是崩开的方石头，往左探出去大半米，脚下倒是收着的。
// 两层石头当中让水掏进去一道槽，顺着岩层斜着往右上走，左头最深、开着口，走到半当中就收没了；没了的那头接着一道斜裂缝，后头有光就从那儿漏出来。
// 四米多宽、五米高。两边的外沿都不直：左边上头探、脚下收，右边反过来。
#include "core.hpp"
static const box BOX = {{-2.84f, -0.34f, -1.36f}, {2.70f, 5.62f, 0.84f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = -0.260f;                                                  // 这一带岩层左低右高，斜十五度
static float bed(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const float ROOF = 2.70f;                                                   // 软层和硬层的交界（岩层里的高低）：槽的顶就是它
static inline float roof_y(float x) { return ROOF - DIP * x + 0.13f * gn(V(x * 0.7f, 0.2f, 0.3f), 22) + 0.045f * gn(V(x * 2.1f, 0.2f, 0.3f), 24); }
static inline float open_at(float x) { return step01(0.55f, -1.45f, x + 0.16f * gn(V(x * 1.1f, 3.0f, 0.3f), 25)); }                 // 槽开几成：左头 1，走到半当中收成 0
static const span EDGE[] = {{-0.30f, -1.66f, 2.50f}, {0.35f, -1.62f, 2.44f}, {1.05f, -1.44f, 2.06f}, {1.42f, -1.40f, 2.20f}, {1.85f, -1.24f, 2.14f}, {2.12f, -1.32f, 2.06f}, {2.26f, -1.62f, 2.02f}, {2.70f, -1.86f, 1.90f}, {3.30f, -2.26f, 2.18f}, {3.95f, -2.60f, 1.70f}, {4.60f, -2.56f, 1.82f}, {5.40f, -2.20f, 1.34f}};
static inline float top_y(float x) {                                                // 顶上：顺着岩层从左往右斜着高上去，右头断下来一截
	const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75);
	return 4.50f + 0.23f * u + 0.24f * step01(-0.62f, -0.40f, u) + 0.16f * step01(0.50f, 0.58f, u) - 0.85f * step01(1.42f, 1.60f, u);
}
// 底下水磨圆的那截：往后躺着，越往下越往外；走到肩上圆圆地拐进槽里
static float bench(v3 p) {
	const float x = p.x, y = p.y, op = open_at(x);
	auto lean = [&](float h) { return 0.44f - 0.185f * (h - 0.17f * x) + 0.24f * step01(-0.3f, 1.7f, x); };
	const float front = lean(y) + 0.08f * gn(V(x * 0.6f, y * 0.5f, 0.2f), 12) + 0.05f * step01(0.35f, 0.0f, y);
	const float ry = roof_y(x), z0 = lean(ry - 0.6f), in = std::fmax(z0 - p.z, 0.0f);
	const float floor_ = ry + 0.02f - 0.68f * op + 0.34f * in * op + 0.05f * gn(V(x * 1.1f, 0.7f, p.z), 13) * op;
	const float s = y + in * op;                                                    // 顺着面走多远：先往上，到肩上再往里
	// 贝壳窝：水从左往右流，一处一个大小
	const float z_ = step01(-0.25f, 0.30f, gn(V(x * 0.7f + 3.0f, s * 0.8f, 0.6f), 42) + 0.55f * (1.15f - s)), low = step01(0.0f, 0.45f, y);
	const float wx = x + 0.05f * gn(V(x * 2.1f, s * 2.1f, 0.3f), 46), ws = s + 0.05f * gn(V(x * 2.1f, s * 2.1f, 5.3f), 47);
	const float bowl = low * (0.125f * scoop(wx, ws, 0.44f, 41) * (1.0f - 0.80f * z_) + 0.080f * scoop(wx, ws, 0.235f, 44) * z_ + 0.012f * scoop(wx, ws, 0.10f, 43));
	// 裂缝底头渗下来的水冲出来的几道沟
	const float rx = x + 0.075f * gn(V(x * 1.3f, y * 1.9f, 0.7f), 52) + 0.030f * gn(V(x * 3.0f, y * 5.5f, 0.7f), 54), drip_ = std::fabs(gn(V(rx * 4.4f, y * 0.30f, 0.4f), 53));
	const float run = 0.040f * bell(x - 0.45f - 0.05f * y, 0.42f) * step01(0.30f, 0.9f, y) * bell(drip_, 0.16f) * step01(-0.35f, 0.25f, gn(V(rx * 2.0f, y * 2.2f, 1.4f), 55));
	return smax((p.z - front) * 0.96f, (y - floor_) * 0.92f, mix(0.03f, 0.22f, op)) + bowl + run;
}
// 漏光的裂缝：从槽收没了的地方斜着上去，中间宽两头尖，里头拐一下
static float gash(v3 p) {
	const float s = (p.x - 0.42f) * 0.46f + (p.y - 2.92f) * 0.888f;                  // 顺着缝走了多远
	const float off = -(p.x - 0.42f) * 0.888f + (p.y - 2.92f) * 0.46f + 0.10f * gn(V(s * 1.3f, 0.3f, 0.8f), 31) + 0.050f * gn(V(s * 4.1f, 0.3f, 0.8f), 32) - 0.14f * p.z;
	const float step_ = 0.05f * (rnd1((int)std::floor(s * 2.3f + 0.3f), 34) - 0.5f);         // 一段一段错开，不是一刀
	const float wide = 0.13f * step01(-0.30f, 0.35f, s) * step01(1.95f, 1.0f, s) * (0.70f + 0.7f * gn(V(s * 1.9f, 1.3f, 0.2f), 33)) + 0.008f;
	return std::fabs(off + step_ + 0.035f * facets(p, 0.24f, 35) + 0.018f * strata(bed(p), p, 0.11f, 36, 0.3f)) - wide;
}
// 上头的硬石头：三层，层和层的坎也让水磨圆过。横槽一共三道，各走各的：最底下那道就是大槽；当中一道浅浅的，越往右越浅，磨没了；最上头一道只有右半截，走到当中断掉
static float upper(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	const float b = bed(w), x = w.x;
	const shard s = shards(x, b, -3.4f, 2.0f, 3.0f, 6.4f, 5, 57, -0.45f, -DIP, [](float, float, float a, float h) { return step01(2.4f, 1.1f, std::fmin(a, h)) * 0.95f + 0.05f; });
	const float r = shard_out(s, x, b, 0.24f, 0.25f, 0.18f, 0.018f);
	const float b1 = 3.50f + 0.09f * gn(V(x * 0.9f, 0.4f, 2.0f), 101) + 0.03f * gn(V(x * 2.6f, 0.4f, 2.0f), 102), b2 = 4.26f + 0.10f * gn(V(x * 0.8f, 0.4f, 5.0f), 103) + 0.03f * gn(V(x * 2.9f, 0.4f, 5.0f), 104);
	const float in1 = step01(b1 - 0.10f, b1 + 0.08f, b), in2 = step01(b2 - 0.12f, b2 + 0.06f, b);
	// 每一层只断一两处，断口是斜的，断开的两边一进一出
	auto broke = [&](int i) {
		const float wide = 1.5f + 1.2f * rnd1(i, 81), q = (x + (rnd1(i, 86) < 0.5f ? 0.60f : -0.60f) * (b - 3.6f) + 0.10f * gn(V(x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		auto edge = [&](int k) { return k + 0.62f * (rnd1(k, 83 + i * 7) - 0.5f); };
		int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
		return 0.28f * (rnd1(k, 84 + i * 7) - 0.5f) + 0.28f * (rnd1(k, 85 + i * 7) - 0.5f) * (q - k - 0.5f);
	};
	const float out = mix(mix(0.34f + broke(0), 0.45f + broke(2), in1), 0.37f + broke(4), in2);
	const float u1 = b - b1, u2 = b - b2, w1 = 0.055f + 0.030f * gn(V(x * 1.3f, 3.0f, 0.1f), 105), w2 = 0.095f + 0.055f * gn(V(x * 1.1f, 4.0f, 0.1f), 106);
	const float slot = 0.115f * std::exp(-sqr(u1 / w1)) * step01(1.1f, -1.3f, x + 0.3f * gn(V(x * 0.9f, 1.0f, 0.1f), 107)) + 0.30f * std::exp(-sqr(u2 / w2)) * step01(-0.42f, 0.22f, x + 0.12f * gn(V(x * 2.0f, 2.0f, 0.1f), 108));
	float d = (p.z - (out - 0.10f * step01(0.3f, 1.8f, x) + 0.7f * r + 0.05f * gn(V(x * 0.7f, b * 0.9f, 2.0f), 92) + 0.02f * gn(V(x * 2.2f, b * 2.6f, 2.0f), 94) - slot)) * 0.72f;
	d = smax(d, (roof_y(p.x) - p.y) * 0.90f, 0.15f);                                // 槽口上沿是圆的
	return smax(d, -gash(p) * 0.9f, 0.035f);
}
static const fallen F[] = {{{-1.02f, 0.10f, 0.50f}, {0.36f, 0.17f, 0.20f}, 0.25f, 0.14f, 0.16f, 11, 0.018f}, {{-0.48f, 0.05f, 0.60f}, {0.15f, 0.10f, 0.12f}, 0.9f, 0.10f, 0.20f, 2, 0.014f}, {{1.86f, 0.13f, 0.46f}, {0.40f, 0.25f, 0.26f}, -0.5f, 0.15f, -0.25f, 3, 0.018f}, {{1.36f, 0.05f, 0.62f}, {0.17f, 0.11f, 0.13f}, 0.4f, 0.1f, 0.3f, 6, 0.014f}};
static float shape(v3 p) {
	const float b = bed(p);
	float d = smin(bench(p), p.z + mix(0.10f, 0.95f, open_at(p.x)) + 0.05f * gn(p * 1.7f, 14) + 0.05f * scoop(p.x, p.y, 0.36f, 45), 0.10f);
	d = std::fmin(d, upper(p));
	const float in = from_side(p, EDGE, b, mix(0.035f, 0.115f, step01(ROOF - 0.1f, ROOF + 0.2f, b)), 61);
	d = trim(d, p, in, 0.50f, 1.50f);
	d = smax(d, (p.y - top_y(p.x) + 0.15f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.85f, 0.04f);
	d = std::fmax(d, -1.26f - p.z);
	// 脚下的泥
	const float ends = std::fmax(-1.86f - p.x, p.x - 2.30f);
	auto mud = [](float x, float z) { return 0.09f - 0.46f * step01(0.20f, 0.70f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)); };
	d = smin(d, std::fmax(p.y - mud(p.x, p.z) - 0.05f * gn(p * 1.7f, 63) - 0.02f * gn(p * 5.1f, 64), ends), 0.08f);
	for (const fallen& k : F) d = smin(d, fallen_d(p, k), 0.015f);
	if (p.y < 0.4f) d = std::fmin(d, scree(p, 0.060f, 317, [](float x, float z) { return step01(-1.8f, -1.6f, x) * step01(2.2f, 2.0f, x) * step01(0.78f, 0.55f, z) * (0.35f + 0.6f * step01(-0.1f, 0.25f, gn(V(x * 1.6f, 0.2f, z * 1.6f), 67))); }, mud));
	return d;
}
static float dryland(v3 p) { return step01(-0.03f, 0.05f, p.y - roof_y(p.x) + 0.02f * gn(V(p.x * 3.1f, 0.6f, 0.1f), 11)); }      // 水没磨过的硬层
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, 6.0f, 4.9f, 9.7f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.30f, 1.15f, -9.0f, 0.2f, 1.1f, 1.0f, 0.55f); return c; }                          // 带小坑的石灰岩
static const coat& STAIN() { static const coat c("rock_06", 1.6f, 2.3f, 12.0f, 0.4f, 0.7f, 0.0f, 0.9f); return c; }                              // 只取深浅：水泡黑的一片一片
static float grit(v3 p) {                                                            // 水磨过的地方只剩一点；掉下来的石块照旧是崩开的
	float g = mix(0.28f, 1.0f, dryland(p));
	if (p.y < 0.55f) for (const fallen& k : F) g = std::fmax(g, 0.9f * step01(0.03f, 0.008f, fallen_d(p, k)));
	return g;
}
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.016f : 0.010f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	auto up = [](v3 p) { return dryland(p); };
	knock(G, QUICK ? 260 : 420, 0.030f, 0.13f, 5, [&](v3 p, v3 n) { return up(p); });                       // 上头的方石头棱上磕碰；水磨过的不碰
	erode(G, QUICK ? 9000 : 20000, 200, 0.0005f, 0.035f, 0.8f, 0.45f, 1, [&](v3 p, v3 n) { return (n.y > -0.3f ? 1.0f : 0.0f) * up(p) * 0.6f; });
	knock(G, QUICK ? 260 : 420, 0.018f, 0.08f, 7, [&](v3 p, v3 n) { return up(p) * 0.6f; }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.012f : 0.0075f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return dryland(p) * step01(0.16f, 0.03f, gash(p)) * step01(-0.05f, 0.25f, gn(p * 1.1f + V(0, 9, 4), 91)); }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), -1.35f, 0.05f, 0.9f, 141}, {norm(V(0.80f, 0.55f, 0.1f)), 1.55f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{2.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.16f;
// 裂缝底头渗下来的水，挂出一道宽的两道细的；槽顶沿上一道
static const inkline INK[] = {{1, 0.44f, 0.11f, 2.96f, 0.80f, 1}, {1, 0.66f, 0.035f, 3.05f, 1.7f, 2}, {1, 0.22f, 0.030f, 2.80f, 1.9f, 3}, {1, -1.32f, 0.05f, 4.10f, 2.5f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
// 渗水的地方：裂缝底头往下一片，槽里头，脚底下
static float seep(v3 p, v3 n, float flow) {
	const float x = p.x + 0.07f * gn(p * V(3.1f, 1.7f, 3.1f), 225) + 0.025f * gn(p * V(9.0f, 6.0f, 9.0f), 226);
	float under = std::fmax(step01(0.75f, 0.10f, std::fabs(x - 0.40f - 0.05f * p.y)) * step01(3.2f, 2.9f, p.y), 0.8f * open_at(p.x) * step01(0.75f, 0.45f, std::fabs(p.y - roof_y(p.x) + 0.35f))), hang = gn(V(x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.95f * under + 0.55f * step01(0.6f, 0.1f, p.y) + 0.35f * (1.0f - dryland(p)) + 0.45f * hang * (1.0f - dryland(p)) + 0.5f * sat(flow - 0.6f) * step01(4.6f, 4.0f, p.y));
}
static float polish(v3 p) { return 0.85f * (1.0f - dryland(p)); }
static float flood(v3 p) { return 1.0f - dryland(p); }
static float gloom(v3 p) { return step01(-0.35f, -0.95f, p.z) * step01(0.05f, -0.02f, gash(p) - 0.06f) * dryland(p) * 0.9f; }
#define FLOOD_Y 2.10f
static const float FILM = 1.0f;
static const float PITS = 0.3f;
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) { return rock_face(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	v3 m = G.up(p, 0.045f), q = turned(p, m);
	const float wet_zone = 1.0f - dryland(p), black = std::pow(clampf(STAIN().tone(q, m, 1.0f), 0.15f, 1.8f), 0.70f);          // 水泡过的那截一片一片发黑，窝和窝之间的棱磨得发白
	c.alb = c.alb * mix(1.0f, black, 0.75f * wet_zone) * (1.0f + 0.35f * wet_zone * edge);
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

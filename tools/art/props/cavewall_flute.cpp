// 洞壁·竖槽：水从顶上那个豁口淌下来，淌了几百年，在石头上冲出四道竖沟，两道宽、两道窄，沟和沟之间留着利棱。别的洞壁都是横的，就这一面是竖的。
// 最宽的那道沟里卡着一块大石头：从上头滚下来卡住的，上宽下窄，正卡在沟收细的地方，上头又兜住几块小的，它底下往里掏进去一窝。当中那条棱断过，断口是斜的，上半截缩在后头。
// 沟到脚下化开，冲出来一摊小石子。五米宽、五米半高。
#include "core.hpp"
static const box BOX = {{-2.80f, -0.34f, -1.50f}, {2.80f, 5.66f, 1.50f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.120f;                                                   // 岩层右低左高七度
static float bed(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.07f * gn(p * 0.5f, 71) + 0.018f * gn(p * 1.9f, 72); }
static const span EDGE[] = {{-0.30f, -2.36f, 2.52f}, {0.45f, -2.30f, 2.44f}, {1.10f, -2.02f, 2.30f}, {1.90f, -2.10f, 2.36f}, {2.60f, -1.86f, 2.08f}, {3.30f, -1.96f, 2.16f}, {4.00f, -1.70f, 1.92f}, {4.70f, -1.82f, 1.98f}, {5.60f, -1.62f, 1.76f}};
// 四道沟，没有两道一样宽、一样长：最宽的一路到底；它右边一道窄的从顶上斜着下来，半当中汇进去；左边一道从半腰才起，没到地就浅没了；右头一道中等的，也到底
struct bend { float y, x, w, deep; };                                              // 多高的地方，沟心在哪、半宽、多深。从下往上排
static const bend G0[] = {{0.80f, -1.78f, 0.10f, 0.02f}, {1.30f, -1.72f, 0.22f, 0.22f}, {2.10f, -1.58f, 0.30f, 0.36f}, {2.90f, -1.66f, 0.27f, 0.32f}, {3.50f, -1.60f, 0.16f, 0.12f}, {3.80f, -1.56f, 0.08f, 0.00f}};
static const bend G1[] = {{0.00f, -0.86f, 1.02f, 0.10f}, {0.55f, -0.80f, 0.92f, 0.42f}, {1.30f, -0.60f, 0.70f, 0.84f}, {1.95f, -0.45f, 0.58f, 0.96f}, {2.58f, -0.50f, 0.43f, 0.84f}, {3.20f, -0.52f, 0.74f, 0.96f}, {4.00f, -0.60f, 0.74f, 1.02f}, {5.60f, -0.44f, 0.58f, 0.96f}};
static const bend G2[] = {{2.30f, -0.30f, 0.12f, 0.30f}, {2.70f, 0.00f, 0.20f, 0.46f}, {3.40f, 0.42f, 0.26f, 0.44f}, {4.30f, 0.60f, 0.20f, 0.36f}, {5.60f, 0.78f, 0.17f, 0.30f}};
static const bend G3[] = {{0.00f, 1.42f, 0.70f, 0.06f}, {0.60f, 1.40f, 0.56f, 0.30f}, {1.60f, 1.24f, 0.40f, 0.58f}, {2.60f, 1.34f, 0.46f, 0.64f}, {3.60f, 1.52f, 0.38f, 0.52f}, {4.60f, 1.46f, 0.32f, 0.40f}, {5.60f, 1.50f, 0.28f, 0.34f}};
static const float LIPS_[] = {-0.4f, 0.98f, 1.86f, 2.56f, 3.52f, 4.30f, 5.9f};           // 沟里的坎：水一级一级往下跳，坎底下掏进去一窝
template <int N> static inline bend bend_at(const bend (&B)[N], float y) {
	int i = 0; while (i < N - 2 && y > B[i + 1].y) i++;
	float u = sat((y - B[i].y) / (B[i + 1].y - B[i].y)); u = 0.4f * u + 0.6f * u * u * (3 - 2 * u);
	return {y, mix(B[i].x, B[i + 1].x, u), mix(B[i].w, B[i + 1].w, u), y < B[0].y || y > B[N - 1].y ? 0.0f : mix(B[i].deep, B[i + 1].deep, u)};
}
template <int N> static inline float gully(const bend (&B)[N], v3 p, int s) {                 // 一根横着看是椭圆的管子，管心就在石头原来的正面上；里头是负的
	const float yy = p.y + 0.05f * gn(V(p.x * 1.6f, p.y * 1.2f, s * 1.7f), 25);
	const bend g = bend_at(B, yy), g2 = bend_at(B, yy + 0.10f);
	if (g.deep < 0.015f) return 9.0f;
	int k = 0; while (k < 5 && yy > LIPS_[k + 1] + 0.05f * s) k++;
	const float t = sat((LIPS_[k + 1] + 0.05f * s - yy) / (LIPS_[k + 1] - LIPS_[k])), under = step01(0.0f, 0.16f, t) * (1.0f - step01(0.24f, 0.92f, t));
	const float slope = (g2.x - g.x) * 10.0f, x0 = g.x + 0.05f * gn(V(yy * 1.5f, s * 3.1f, 0.4f), 22), ww = g.w * (1.0f + 0.16f * gn(V(yy * 1.7f, s * 3.1f, 2.4f), 24) + 0.10f * under);
	const float dp = g.deep * (0.86f + 0.34f * under) + 0.02f, axis = 0.42f, u = (p.x - x0) / std::sqrt(1.0f + slope * slope) / ww, ez = (p.z - axis) / dp;
	const float bowl = 0.042f * scoop(yy + 0.10f * gn(p * 3.1f, 28), p.x + 0.5f * p.z + 0.12f * gn(p * 2.7f + V(5, 1, 0), 29), 0.40f, 27 + s);          // 沟里头水磨的窝，别一个个滚圆的
	return p.z > axis ? (std::fabs(u) - 1.0f) * ww : (std::sqrt(u * u + ez * ez) - 1.0f) * std::fmin(ww, dp) + bowl - 0.03f;
}
static inline float top_y(float x) {                                                // 顶上：左高右低，最宽那道沟的顶上是个豁口，水从那儿来
	const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75);
	return 5.20f - 0.10f * u - 0.50f * step01(0.66f, 0.24f, std::fabs(u + 0.42f)) - 0.34f * step01(1.05f, 1.20f, u);          // 左肩是一整块，别在豁口边上剩一小条，像根手指
}
static const layer LAY[] = {{0.92f, false}, {1.86f, false}, {1.92f, true}, {3.02f, false}, {3.98f, false}, {4.05f, true}, {40.0f, false}};
static const float OUT[] = {0.40f, 0.34f, 0.24f, 0.46f, 0.30f, 0.18f, 0.44f};
// 石头原来的正面：一层一层厚石头，断断续续；沟和沟之间的棱就是它剩下来的那点
static float face(v3 p, float b, int i) {
	const float wide = 1.7f + 1.3f * rnd1(i, 81), q = (p.x + (rnd1(i, 86) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(p.x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
	const int k = (int)std::floor(q);
	return OUT[i] + (LAY[i].soft ? 0.3f : 1.0f) * (0.24f * (rnd1(k, 84 + i * 7) - 0.5f) + 0.22f * (rnd1(k, 85 + i * 7) - 0.5f) * (q - k - 0.5f));
}
// 卡在宽沟里的石头：从上头滚下来，上宽下窄，像个楔子，正好卡在沟收细的那道脖子上，两边的肩膀架在棱上；棱角磨钝了，面还是断开的面。上头又兜住几块小的
static const v3 WEDGE = V(-0.50f, 3.02f, 0.16f);
static float wedge(v3 p) {
	v3 q = into(p - WEDGE, 0.16f, 0.10f, -0.17f);
	if (len(q) > 1.7f) return len(q) - 1.3f;
	// 卡住的时候压裂了：一道缝从右上斜着劈到左下，右半边往下、往后沉了几公分。缝别横着，横着像张开的嘴
	const float split = dot(q - V(0.13f, 0, 0), norm(V(0.88f, -0.46f, 0.10f))) + 0.045f * facets(V(q.x, q.y, 0.3f * q.z), 0.26f, 88);
	if (split > 0) q = q + V(-0.010f, 0.062f, 0.050f);
	static const struct { v3 n; float far; } W[] = {
		{norm(V(0.10f, 1.0f, 0.14f)), 0.37f}, {norm(V(-0.52f, 0.84f, 0.10f)), 0.56f}, {norm(V(0.02f, -1.0f, 0.12f)), 0.50f}, {norm(V(-0.82f, -0.50f, 0.10f)), 0.56f}, {norm(V(0.70f, -0.70f, 0.08f)), 0.50f},
		{norm(V(-0.96f, 0.20f, 0.05f)), 0.74f}, {norm(V(0.98f, -0.10f, 0.14f)), 0.66f}, {norm(V(0.10f, 0.14f, 1.0f)), 0.40f}, {norm(V(-0.24f, -0.66f, 0.72f)), 0.45f}, {norm(V(0.70f, 0.02f, 0.72f)), 0.60f}, {norm(V(-0.62f, 0.30f, 0.74f)), 0.58f}, {V(0, 0, -1), 0.56f}};
	const v3 w = q + V(gn(q * 1.6f, 81), gn(q * 1.6f + V(0, 9, 0), 82), gn(q * 1.6f + V(0, 0, 9), 83)) * 0.018f;
	float d = -9.0f; for (const auto& k : W) d = d < -8.0f ? dot(w, k.n) - k.far : smax(d, dot(w, k.n) - k.far, 0.014f);
	d += 0.020f * facets(q * V(1, 1, 0.8f), 0.40f, 84) + 0.006f * facets(q, 0.13f, 85);          // 断开的面，别揉圆：圆了缩小看像兽头
	return smax(d, 0.015f - std::fabs(split), 0.008f);
}
static const fallen JAM[] = {{{-0.34f, 3.52f, -0.16f}, {0.26f, 0.15f, 0.20f}, 0.60f, 0.16f, 0.10f, 32, 0.014f}, {{-0.70f, 3.52f, 0.02f}, {0.17f, 0.12f, 0.15f}, -0.40f, 0.10f, -0.34f, 33, 0.014f}, {{-0.44f, 3.44f, 0.18f}, {0.10f, 0.075f, 0.09f}, 0.40f, 0.0f, 0.24f, 34, 0.012f}, {{-0.86f, 3.44f, 0.14f}, {0.08f, 0.06f, 0.07f}, 0.90f, 0.0f, 0.14f, 35, 0.014f},
	// 大石头底下那一窝不能空成一整片光的：上头圆石头、底下溜肩膀，缩小了像半身人。崩下来的一长条斜靠在左边沟壁上，脚底下卡着一块小的
	{{-0.90f, 1.34f, 0.20f}, {0.30f, 0.54f, 0.17f}, 0.30f, -0.16f, 0.52f, 43, 0.014f}, {{-0.46f, 1.04f, 0.26f}, {0.15f, 0.10f, 0.13f}, -0.50f, 0.42f, 0.26f, 37, 0.012f}};
static float wall(v3 p) {
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	const float b = bed(w), foot = step01(0.10f, 1.25f, p.y);
	const shard s = shards(w.x, b, -3.2f, -0.6f, 3.2f, 6.2f, 6, 63, 0.10f, -DIP, [](float, float, float a, float h) { return step01(2.0f, 0.9f, std::fmin(a, h)) * 0.90f + 0.05f; });
	const float r = shard_out(s, w.x, b, 0.24f, 0.25f, 0.18f, 0.018f);
	float d = pile(b, LAY, [&](int i) {
		const float lo = i ? LAY[i - 1].hi : -0.5f, hi = std::fmin(LAY[i].hi, 5.6f); return (p.z - face(w, clampf(b, lo + 0.01f, hi - 0.01f), i) - 0.7f * r) * 0.92f;
	});
	d -= 0.26f * sqr(1.0f - foot);                                                   // 脚下往外撇
	const float cut = std::fmin(std::fmin(gully(G0, p, 0), gully(G1, p, 1)), std::fmin(gully(G2, p, 2), gully(G3, p, 3)));
	d = smax(d, -cut, 0.022f);
	// 当中那条棱断过一截：顺着一道斜缝掉下去，断口朝右上
	const v3 c = p - V(0.44f, 1.86f, 0.34f);
	const float gone = std::fmax(std::fmax(dot(c, norm(V(0.30f, -0.86f, 0.10f))) - 0.38f, dot(c, norm(V(-0.50f, 0.90f, 0.30f))) - 0.34f), std::fmax(std::fabs(c.x + 0.10f * c.y) - 0.42f, -c.z - 0.20f)) + 0.05f * facets(p, 0.34f, 27);
	return smax(d, -gone, 0.020f);
}
static inline float heap(float x, float z) {                                         // 脚下：宽沟、窄沟底下各冲出来一摊小石子，往前摊开
	const float a = bell(x + 0.72f, 0.95f), c = bell(x - 1.36f, 0.62f);
	return 0.05f + (0.24f * a + 0.13f * c) * step01(1.05f, 0.05f, z) - 0.42f * step01(0.80f, 1.35f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.04f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63);
}
static const fallen B[] = {
	{{ 0.58f, 0.20f, 0.72f}, {0.30f, 0.20f, 0.24f},  0.30f,  0.14f, -0.20f, 21, 0.018f},          // 断下来的那截棱，碎成三块
	{{ 0.20f, 0.13f, 0.92f}, {0.19f, 0.13f, 0.15f}, -0.50f,  0.20f,  0.16f, 22, 0.016f},
	{{ 0.98f, 0.09f, 0.86f}, {0.15f, 0.09f, 0.12f},  0.80f,  0.10f,  0.12f, 23, 0.014f},
	{{-1.90f, 0.12f, 0.66f}, {0.22f, 0.13f, 0.17f},  0.44f, -0.12f,  0.22f, 24, 0.016f},
};
static float blocks_d(v3 p) {
	float d = 9.0f;
	for (const fallen& k : B) d = std::fmin(d, fallen_d(p, k));
	for (const fallen& k : JAM) d = std::fmin(d, fallen_d(p, k));
	d = std::fmin(d, wedge(p));
	return d;
}
static float shape(v3 p) {
	const float b = bed(p);
	float d = wall(p);
	const float in = from_side(p, EDGE, b, 0.110f, 61);
	d = trim(d, p, in, 0.70f, 1.75f);
	d = std::fmax(d, -1.30f - p.z);
	d = smax(d, (p.y - top_y(p.x) + 0.14f * std::fmax(-0.10f, facets(p * V(1, 0.4f, 1), 0.7f, 72))) * 0.9f, 0.04f);          // 只往下崩，不往上长：往上长的会剩一根细尖
	d = std::fmin(d, blocks_d(p));
	const float ends = std::fmax(-2.34f - p.x, p.x - 2.48f + 0.12f * gn(V(p.z * 2.0f, 0.3f, 0.2f), 66));
	d = smin(d, std::fmax((p.y - heap(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.05f);
	if (p.y < 0.7f) d = std::fmin(d, scree(p, 0.085f, 319, [](float x, float z) { return step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * step01(1.25f, 0.90f, z) * (0.25f + 0.75f * std::fmax(bell(x + 0.72f, 0.8f), bell(x - 1.36f, 0.5f))); }, heap));
	if (p.y < 0.5f) d = std::fmin(d, scree(p, 0.040f, 323, [](float x, float z) { return 0.85f * step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * (0.3f + 0.7f * std::fmax(bell(x + 0.72f, 1.0f), bell(x - 1.36f, 0.7f))) * step01(1.30f, 1.0f, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) {
	if (blocks_d(p) >= 0.03f) return facing(p, n);
	if (wedge(p) < 0.03f) { p = into(p - WEDGE, 0.16f, 0.10f, -0.17f) + V(7.3f, 2.1f, 0.4f); n = into(n, 0.16f, 0.10f, -0.17f); return facing(p, n); }
	for (const fallen& f : JAM) if (fallen_d(p, f) < 0.03f) return follow(JAM, p, n);
	return follow(B, p, n);
}
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, 3.0f, 12.6f, 1.4f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 13.0f, 4.2f, 2.9f, 0.9f, 0.45f); return c; }
// 沟里头水磨过：离原来那个正面越深越光
static float worn(v3 p) { return p.z > 0.26f || blocks_d(p) < 0.03f ? 0.0f : step01(0.26f, 0.02f, p.z) * step01(-0.9f, -0.5f, p.z) * step01(0.15f, 0.6f, p.y); }          // 掉进沟里的石头是新断的，不磨
static float grit(v3 p) { return mix(1.0f, 0.42f, worn(p)); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 700, 0.030f, 0.13f, 5, [](v3 p, v3 n) { return wedge(p) < 0.10f ? 0.0f : step01(0.05f, 0.25f, p.y) * step01(0.05f, 0.30f, p.z); });          // 卡着的大石头上不磕坑，磕一个像只眼睛
	knock(G, QUICK ? 420 : 900, 0.018f, 0.08f, 7, [](v3 p, v3 n) { return wedge(p) < 0.10f ? 0.0f : 0.6f * step01(0.05f, 0.25f, p.y) * step01(-0.10f, 0.20f, p.z); }, true);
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
static float fresh(v3 p) { const v3 c = p - V(0.24f, 2.72f, 0.34f); return 0.7f * step01(0.75f, 0.45f, len(c * V(1.3f, 0.9f, 1.2f))) * step01(-0.15f, 0.20f, gn(p * 0.9f + V(0, 9, 4), 91)); }
static const crack CRACK[] = {{norm(V(0.20f, 0.95f, 0.1f)), 3.90f, 0.05f, 0.9f, 141}, {norm(V(0.86f, -0.40f, 0.1f)), 1.30f, 0.06f, 0.7f, 145}};
static const seam SEAM[] = {{1.89f, 0.024f, 0.022f, 171}, {4.02f, 0.020f, 0.018f, 173}};
static const float LOW = 0.25f;
static const inkline INK[] = {{1, -0.74f, 0.16f, 4.60f, 1.2f, 1}, {1, -0.40f, 0.05f, 4.20f, 1.8f, 2}, {1, 1.36f, 0.10f, 4.30f, 1.5f, 3}, {1, -1.62f, 0.05f, 3.60f, 1.8f, 4}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.50f * step01(0.7f, 0.1f, p.y) + 0.55f * worn(p) + 0.35f * hang + 0.45f * sat(flow - 0.4f) + 0.10f);
}
static float polish(v3 p) { return 0.7f * worn(p); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.3f;
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

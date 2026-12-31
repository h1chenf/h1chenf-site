// 路前头的灰地：左右八米一块，从路沿底下一直铺到画面底下。靠路这边是一整片结了壳的灰，平平的，大半没有东西，眼睛有地方歇；再往镜头这边壳就断了，散在黑泥水里，画面底下多半是黑的。
// 壳三四厘米厚，断口立着；边上的壳先从后头拉开一道缝，再往水里坠。底下掏空的地方塌出几个窟窿，露着黑。旧石板、垒路基的石头埋了半截：这些是尺子，没有它们就像从天上往下看一片滩。
// 别画成水波纹：坎不许平着重复；别画成干裂的泥地：裂只在边上有；别满地细沟：像从高处看一片山；别像冰：断下来的壳泡了水就软了、化了，边是圆的，不是一块一块利利索索的冰排。
// 两头的断面（JOIN_L、JOIN_R）：0 泥，跟路和桥那几块前头的地一样（lie）；1 灰壳，从路沿铺到四米半，灰地和灰地之间用它。同一种的对同一种就接得上，左右翻过来也接得上。
// 用它的 .cpp 先写好 VAR、JOIN_L、JOIN_R，再写：
//   RUN[]     冲开壳的水：一条一条的折线，每个点 x、z、半宽
//   shore(x)  壳铺到哪儿（z），再往前是黑泥水
//   HOLE[]    塌下去的窟窿；ROCKS[] 埋了半截的石头、石板；SPILL[] 碎壳
//   SCARP     一道断坎：{z, 左头 x, 右头 x}，不要就写 {0, 0, 0}
#pragma once
#include "core.hpp"
#define FLOOR_Y -1.05f
static const float LEN = 8.0f;
static const box BOX = {{-0.05f, -1.06f, 0.92f}, {LEN + 0.05f, -0.36f, 10.34f}};
#include "erode.hpp"
#include "ashen.hpp"
struct stream { int n; float p[7][3]; };
struct pit_ { float x, z, r; };
struct cobble { v3 at, r; float yaw, pitch, roll; };
extern const std::vector<stream> RUN; extern const std::vector<pit_> HOLE; extern const std::vector<cobble> ROCKS; extern const std::vector<spill> SPILL; extern const float SCARP[3];
static float shore(float x);

static inline float lie(float z) {                                                            // 和路和桥的 verge.hpp 里那条一样，一个数都别改
	static const float K[][2] = {{0.80f, -0.590f}, {1.5f, -0.628f}, {2.4f, -0.690f}, {4.0f, -0.742f}, {6.0f, -0.782f}, {8.0f, -0.818f}, {10.5f, -0.868f}};
	int i = 0; while (i < 5 && z > K[i + 1][0]) i++;
	return mix(K[i][1], K[i + 1][1], (z - K[i][0]) / (K[i + 1][0] - K[i][0])) + 0.020f * gn(V(0.3f, 0.5f, z * 0.8f), 2001) + 0.008f * gn(V(0.3f, 0.5f, z * 2.6f), 2002);
}
static inline float near_l(float x) { return step01(1.30f, 0.45f, x); }                        // 靠左头、右头几成：1 就全照接头的来
static inline float near_r(float x) { return step01(LEN - 1.30f, LEN - 0.45f, x); }
static inline float loose(float x) { return step01(0.04f, 0.70f, x) * step01(LEN - 0.04f, LEN - 0.70f, x); }
static float stream_d(float x, float z) {                                                     // 正的在水里
	float d = -9.0f; const float wx = x + 0.16f * gn(V(x * 1.1f, 0.5f, z * 1.1f), 25 + VAR) + 0.05f * gn(V(x * 3.3f, 0.5f, z * 3.3f), 26 + VAR), wz = z + 0.14f * gn(V(x * 1.1f, 5.5f, z * 1.1f), 27 + VAR);
	for (const stream& s : RUN) for (int i = 0; i + 1 < s.n; i++) { const float *a = s.p[i], *b = s.p[i + 1], ex = b[0] - a[0], ez = b[1] - a[1], t = sat(((wx - a[0]) * ex + (wz - a[1]) * ez) / (ex * ex + ez * ez)); d = std::fmax(d, mix(a[2], b[2], t) - std::hypot(wx - a[0] - ex * t, wz - a[1] - ez * t)); }
	return d;
}
static sheet2 TOP, EDGE, SLOPE, UNDER;
static inline float scarp(float x, float z) {                                                 // 一道断坎：往前一步低一截。返回离坎沿多远，正的在低的那边
	if (SCARP[2] <= SCARP[1]) return -9.0f;
	const float at = SCARP[0] + 0.55f * gn(V(x * 0.42f, 0.5f, 1.0f), 31 + VAR) + 0.40f * gn(V(x * 1.1f, 0.5f, 1.0f), 32 + VAR), on = step01(SCARP[1] - 0.3f, SCARP[1] + 0.3f, x) * step01(SCARP[2] + 0.4f, SCARP[2] - 0.3f, x); return (z - at + 1.3f * ragged(x, z, 33 + VAR)) - (1.0f - on) * 1.6f;
}
static float relief(float x, float z, int s) {                                                // 壳面的起伏，不带坎
	const v3 q = V(x, 0.5f, z); return 0.034f + 0.014f * gn(q * 0.55f, 41 + s) + 0.010f * gn(q * 1.7f, 42 + s) + 0.004f * gn(q * 5.0f, 43 + s) + 0.005f * chips(q, 0.080f, 46 + s) - 0.012f * step01(0.050f, 0.075f, flaked(q, 44 + s));
}
static float level(float x, float z) {                                                        // 壳面多高
	const float l = near_l(x), r = near_r(x); float y = l + r < 1.0f ? relief(x, z, 100 * VAR) - 0.022f * step01(-0.008f, 0.008f, scarp(x, z)) : 0.0f; if (l > 0) y = mix(y, relief(x, z, 0), l); if (r > 0) y = mix(y, relief(x - LEN, z, 0), r);
	return lie(z) + y;
}
static float bare_own(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float out = z - shore(x); const int s = 100 * VAR; float d = stream_d(x, z) + 1.10f * ragged(x, z, 51 + s);
	const float isle = 0.42f * (gn(q * V(1.25f, 1, 1.05f), 56 + s) + 0.40f * chips(q, 0.42f, 57 + s) - 0.02f) + 0.30f * out * step01(0.0f, 0.5f, out) + 0.5f * ragged(x, z, 58 + s);          // 过了边：先断成几大块，再往前就没了
	d = std::fmax(d, out > 0.35f ? isle : std::fmin(out + 1.6f * ragged(x, z, 55 + s), out > 0 ? isle : 9.0f));
	for (const pit_& h : HOLE) { const float l = std::hypot(x - h.x, (z - h.z) * 1.25f); if (l < h.r + 0.4f) d = std::fmax(d, h.r - l + 0.9f * ragged(x, z, 59 + s)); }
	return d;
}
static inline float bare_seam(float u, float z) { return z - 4.55f + 1.6f * ragged(u, z, 55) + 0.15f * gn(V(u * 0.8f, 0.5f, z * 0.8f), 60); }
static float bare(float x, float z) {                                                         // 离壳的边多远：正的没有壳
	const float l = near_l(x), r = near_r(x); float d = bare_own(x, z);
	if (JOIN_L) d = mix(d, bare_seam(x, z), l); else d = std::fmax(d, 0.42f + 0.25f * gn(V(0.5f, 0.5f, z * 0.9f), 52) - x + 0.9f * ragged(x, z, 53));
	if (JOIN_R) d = mix(d, bare_seam(x - LEN, z), r); else d = std::fmax(d, 0.42f + 0.25f * gn(V(0.5f, 0.5f, z * 0.9f), 52) - (LEN - x) + 0.9f * ragged(x - LEN, z, 53));
	return d;
}
// 裂：只在边上，顺着边走的一道（壳往水里坠，先从后头拉开），再横着断几下，断成长短不一的条。不是满地龟裂
static float torn_off(float x, float z, float e, float* drop) {
	*drop = 0; if (e < -0.42f || e > 0.05f) return -0.5f;
	const v3 q = V(x, 0.5f, z); const float on = loose(x) * step01(-0.02f, 0.10f, gn(q * 0.9f, 54 + VAR)), back = 0.150f + 0.075f * gn(q * 1.9f, 55 + VAR) + 0.030f * chips(q, 0.16f, 56 + VAR), in = e + back;       // in > 0：拉开的那道缝往水这边
	if (on <= 0) return -0.5f;
	const float along = 0.0065f * on - std::fabs(in), cross = in > 0 ? 0.0045f * on - 0.16f * std::fabs(gn(q * 2.6f + V(9, 0, 0), 57 + VAR)) : -0.5f;
	*drop = on * step01(0.0f, 0.02f, in) * (0.012f + 0.16f * std::fmax(in, 0.0f)); return std::fmax(along, cross);
}
static inline float thinning(float x, float z) {                                              // 这一段的边是化下去的（1）还是断的（0）
	auto f = [](float u, float w, int s) { return gn(V(u * 0.85f, 4.5f, w * 0.85f), 58 + s) + 0.30f * gn(V(u * 2.6f, 4.5f, w * 2.6f), 59 + s); }; const float l = near_l(x), r = near_r(x); float v = f(x, z, 100 * VAR); if (l > 0) v = mix(v, f(x, z, 0), l); if (r > 0) v = mix(v, f(x - LEN, z, 0), r); return step01(-0.12f, 0.10f, v);
}
static float rocks(v3 p) { float d = 9.0f; int i = 0; for (const cobble& c : ROCKS) { i++; const v3 q = p - c.at; const float far = c.r.x + c.r.y + c.r.z; if (len(q) > far) { d = std::fmin(d, len(q) - 0.8f * far); continue; } d = std::fmin(d, hewn(into(q, c.yaw, c.pitch, c.roll), c.r, hsh(i, 5, VAR, 77))); } if (d < 0.08f) d += 0.012f * facets(p * V(1, 1.2f, 1), 0.105f, 53) + 0.004f * facets(p, 0.040f, 54); return d; }
static float hard(v3 p) { return std::fmin(rocks(p), boxes(PEB, p)); }
static float mud(v3 p) { return (p.y - UNDER.at(p.x, p.z)) * 0.8f; }                           // 壳底下的黑泥
static float crust(v3 p) {
	const float t = TOP.at(p.x, p.z), e = EDGE.at(p.x, p.z); if (p.y > t + 0.10f) return p.y - t - 0.03f;
	return smax((p.y - t) * 0.72f, 0.72f * (e + mix(0.35f, -0.90f, thinning(p.x, p.z)) * std::fmax(t - p.y, 0.0f) + 0.020f * step01(0.016f, 0.030f, t - p.y) + flutes(p)), 0.010f);
}
static float ash_0(v3 p) { return std::fmin(crust(p), mud(p)); }
static float ash_d(v3 p) { return std::fmin(ash_0(p), boxes(LUMP, p)); }
static bool is_ash(v3 p) { return std::fmin(crust(p), boxes(LUMP, p)) < std::fmin(hard(p), mud(p)) + 0.0015f; }
static float base(v3 p) { return std::fmin(hard(p), ash_d(p)); }
extern "C" void ready() {
	SLOPE.size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.011f); SLOPE.draw(level); PEB.clear(); sow(SLOPE, 60, VAR, 0.3f, LEN - 0.3f, 1.2f, 6.0f, 0.060f); pedestals(SLOPE);
	EDGE.size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.008f); EDGE.draw([](float x, float z) { return clampf(bare(x, z), -1.0f, 1.0f); });
	TOP = EDGE; TOP.draw([](float x, float z) { const float e = EDGE.at(x, z), a = scarp(x, z), near = std::fmax(e, a < 0.0f ? a : -1.0f); float drop; const float gap = torn_off(x, z, near, &drop); return SLOPE.at(x, z) - drop - 0.050f * thinning(x, z) * step01(-0.42f, -0.01f, e) - 0.034f * step01(-0.004f, 0.001f, gap); });
	UNDER = EDGE; UNDER.draw([](float x, float z) {                                            // 泥面只比两头的断面低一两厘米：低多了，接缝那儿就是一道田埂
		const v3 q = V(x, 0.5f, z); const float w = step01(0.0f, 1.4f, x) * step01(LEN, LEN - 1.4f, x), d = std::fmax(stream_d(x, z), z - shore(x)); return lie(z) - 0.004f + w * (-0.012f + 0.012f * gn(q * V(1.6f, 1, 0.9f), 62 + VAR) + 0.005f * gn(q * 5.0f, 63 + VAR) - 0.012f * step01(-0.05f, 0.30f, d)); });
	LUMP.clear(); strew(SPILL.data(), (int)SPILL.size(), VAR, -0.40f, -1.04f, [](v3 p) { return std::fmin(hard(p), ash_0(p)); }, V(0.4f, 0, 1.1f), V(LEN - 0.4f, 0, 10.2f));
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0100f, base, 3.0f);
	soften(G, 1, 0.30f, [](v3) { return 1.0f; }); keep_big(G); redistance(G, 5);
}
static float body(v3 p) { return G.at(p); }
#include "ash_rock.hpp"
// ---- 泥地接灰地的那一头（JOIN_L 是 0）：路和桥的泥是一坨一坨黑的，夹着碎石子，朝向往镜头歪着不接光。
// 灰浆先淤在坨子当中的低处，越往里淤得越满，坨子越露越少，过两米多才全是灰浆：两样地挨着才没有一条直缝。
// 坨子的花纹、颜色照抄 verge_skin.hpp 两头的那一份（那儿 loose 是 0，只剩这几样），一个数都别改，改了接缝就错开
struct clod { float sod, grit, mud, wet; };
static clod clods(v3 p) {
	const float x = p.x, z = p.z; const float n = 0.55f * gn(V(x * 1.1f, 0.5f, z * 0.8f), 2101) + 0.30f * gn(V(x * 3.7f, 0.5f, z * 3.0f), 2102) + 0.16f * gn(V(x * 12.0f, 0.5f, z * 12.0f), 2103), m = 0.6f * gn(V(x * 1.7f, 1.5f, z * 1.3f), 2104) + 0.30f * gn(V(x * 6.0f, 1.5f, z * 6.0f), 2105) + 0.14f * gn(V(x * 17.0f, 1.5f, z * 17.0f), 2106);
	clod q; q.sod = step01(0.02f, 0.26f, n + 0.10f); q.grit = step01(0.10f, 0.38f, m - 0.10f) * (1.0f - q.sod); q.mud = 1.0f - q.sod - q.grit; q.wet = sat(0.30f + 0.22f * n) * mix(1.0f, 0.62f, q.sod) * 0.80f; return q;
}
static float clod_up(v3 p) {                                                                  // 比平地高多少
	const clod q = clods(p); float d = 0;
	if (q.sod > 0.0f) { const v3 r = V(p.x * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2121), p.y * 9.0f, p.z * 55.0f + 5.0f * gn(p * V(7.0f, 7.0f, 7.0f), 2122)); d += q.sod * (0.0110f * chips(p, 0.060f, 2123) + 0.0060f * gn(p * 30.0f, 2124) - 0.0040f * step01(0.095f, 0.015f, std::fabs(gn(r, 2125)))); }
	if (q.grit > 0.0f) d -= q.grit * (0.0135f * std::fmax(chips(p * V(1.0f, 1.3f, 1.0f), 0.048f, 2126), -0.2f) + 0.0070f * std::fmax(chips(p, 0.021f, 2127), -0.2f) - 0.0030f);
	if (q.mud > 0.0f) { const cell g = worley(p * V(17.0f, 19.0f, 17.0f), 2128); d += q.mud * (0.0065f * fbm(p * 9.0f, 4, 2129, 0.55f) + 0.0018f * gn(p * 60.0f, 2130) - 0.0110f * step01(0.36f, 0.20f, g.f1 + 0.16f * chips(p, 0.030f, 2131)) * (rnd(g.id) < 0.14f ? 1.0f : 0.0f)); }
	return -d;
}
static Paint clod_paint(v3 p, float cave, float edge) {
	const clod q = clods(p); const float g = 1.0f + 0.30f * fbm(p * V(4.0f, 9.0f, 4.0f), 3, 2141) + 0.22f * gn(p * 33.0f, 2142) + 0.7f * edge;
	const float big = step01(-0.15f, 0.15f, chips(p * V(1.0f, 1.3f, 1.0f), 0.048f, 2126)), small = step01(-0.10f, 0.20f, chips(p, 0.021f, 2127)); const cell k = worley(p * V(17.0f, 19.0f, 17.0f), 2128);
	const float pebble = q.mud * step01(0.37f, 0.27f, k.f1 + 0.10f * gn(p * 60.0f, 2143)) * (rnd(k.id) < 0.14f ? 1.0f : 0.0f);
	const v3 sod = V(1.06f, 1.0f, 0.88f) * (0.042f * g), grit = mix(V(0.050f, 0.046f, 0.040f), V(0.185f, 0.183f, 0.175f) * (0.70f + 0.55f * gn(p * 11.0f, 2144)), std::fmax(big, 0.7f * small)), mud_ = mix(V(1.10f, 1.0f, 0.84f) * (0.070f * g), V(0.17f, 0.17f, 0.16f), 0.85f * pebble);
	Paint c; c.alb = (sod * q.sod + grit * q.grit + mud_ * q.mud) * mix(1.0f, 0.42f, cave) * mix(1.08f, 0.62f, q.wet) * 0.52f; c.rough = std::fmax(q.sod * 0.96f + q.grit * mix(0.86f, 0.62f, q.wet) + q.mud * mix(0.86f, 0.50f, q.wet), 0.90f); c.damp = sat(0.20f + 0.75f * q.wet) * 0.45f;
	LEANING = 0.32f + 0.36f * q.sod + 0.20f * q.grit; return c;
}
static inline float muddy(v3 p) { return JOIN_L ? 0.0f : step01(2.60f, 0.25f, p.x + 0.75f * gn(V(p.x * 0.7f, 0.5f, p.z * 0.75f), 86) + 0.22f * gn(V(p.x * 2.6f, 0.5f, p.z * 2.6f), 87)); }      // 泥地占几成：左头 1，往里两米多没了
static inline float clod_top(v3 p, float k) { return clod_up(p) - 0.030f * (1.0f - k); }                                                                                         // 坨子顶跟灰浆面差多少，灰浆面在 -0.030 k²
// 泥面矮的地方汪着一层水：水面顺着地势，平的。返回比水面高多少
static inline float film(v3 p) {
	const float x = p.x, z = p.z, w = step01(0.0f, 1.4f, x) * step01(LEN, LEN - 1.4f, x), d = std::fmax(stream_d(x, z), z - shore(x)); return p.y - (lie(z) - 0.004f + w * (-0.0150f - 0.012f * step01(-0.05f, 0.30f, d))) - 0.0005f * gn(V(x * 19.0f, 0.5f, z * 19.0f), 71);
}
static int what(v3 p) { return hard(p) < ash_d(p) ? 0 : is_ash(p) ? 1 : 2; }                  // 0 石头，1 灰，2 泥
static float skin(v3 p) {
	const float d = body(p); if (d > 0.05f || d < -0.05f) return d;
	const int k = what(p); if (k == 1) return ash_skin(p, d, body);
	if (k == 0) return old_stone_skin(p);
	const v3 q = V(p.x, 0.5f, p.z); float a, b; const float m = muddy(p); float r = d + 0.0030f * fbm(q * 7.0f, 3, 72) + 0.0012f * fbm(q * 42.0f, 2, 73) + pock(p, 27.0f, 831, 0.10f, &a) + pock(p, 54.0f, 841, 0.25f, &b);
	if (m > 0) r = std::fmin(r + 0.030f * m * m, d - clod_top(p, m));
	return std::fmin(r, std::fmax(film(p) + 0.045f * m, -0.012f));
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	const int k = what(p); if (k == 0) return old_stone_paint(p, n, flow, ao, cave, edge);
	const v3 q = V(p.x, 0.5f, p.z); const float e = EDGE.at(p.x, p.z), near = step01(3.6f, 8.5f, p.z);                                                      // near：越往镜头这边越暗，画面底下是黑的
	if (k == 1) { const float wet = 0.75f * step01(-0.20f, -0.015f, e + 0.05f * gn(q * 6.0f, 74)) + 0.30f * step01(0.05f, 0.40f, gn(q * 0.9f, 75)) + 0.45f * near; return ash_paint(p, n, cave, edge, 0.124f, wet); }
	// 泥：黑的、湿的；挨着壳的地方化着一层灰，灰白灰白地往外淡下去
	const float silt = step01(0.85f, 0.0f, e + 0.30f * gn(q * 1.7f, 76) + 0.12f * gn(q * 5.0f, 77)) * mix(1.0f, 0.5f, near), t = mix(0.028f, 0.072f, silt) * (1.0f + 0.35f * fbm(q * 2.4f, 3, 78) + 0.15f * gn(q * 60.0f, 79)) * mix(1.0f, 0.6f, cave) * mix(1.0f, 0.62f, near);
	Paint c; c.alb = V(1.0f, 0.98f, 0.95f) * t; c.rough = 0.72f; c.damp = 0.45f;
	const float m = muddy(p), h = film(p) + 0.045f * m, water = step01(0.0015f, -0.0010f, h);                             // 水：矮的地方汪着，一摊一摊
	if (h < 0.02f) c.alb = c.alb * mix(1.0f, 0.65f, step01(0.012f, 0.0f, h));
	c.alb = c.alb * (1.0f + 0.45f * step01(0.0012f, 0.0026f, h) * step01(0.0060f, 0.0036f, h) * step01(-0.10f, 0.25f, gn(q * 3.1f, 80)));                              // 水退下去留的一圈浅灰，断断续续
	if (water > 0) { const Paint w = {V(0.98f, 0.99f, 1.0f) * mix(0.030f, 0.052f, step01(-0.35f, 0.35f, gn(q * 0.8f, 81))) * mix(1.0f, 0.6f, near), 0.30f, 0.40f}; c = {mix(c.alb, w.alb, water), mix(c.rough, w.rough, water), mix(c.damp, w.damp, water)}; }      // 水面是平的一整块黑，不画波纹
	if (m > 0) { const float up = step01(-0.0015f, 0.0030f, clod_top(p, m) + 0.030f * m * m); if (up > 0) { const Paint t_ = clod_paint(p, cave, edge); LEANING *= up; c = {mix(c.alb, t_.alb, up), mix(c.rough, t_.rough, up), mix(c.damp, t_.damp, up)}; } }      // 露在灰浆外头的泥坨子
	return c;
}
#include "kernels.hpp"

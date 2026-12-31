// 灰坎：一层灰让风赶着积到路后头，一道长坎。左头八米外头就没进地里了，看不见头；往右慢慢厚起来，到右头齐齐断开，立着一尺来高的断茬，一层硬一层软，看得清清楚楚。
// 上头结的壳让底下泡胀的灰顶起来，裂成几大片，全是右边翘着、左边还连着。断口右头掉下来两块，平平地躺着。前头那道长边是雨啃的，坎脚是冲下来的灰。
// 影子：一条又长又缓的斜线，上头几处翘起来的薄边，右头一刀直下。别做成单独一个包、两头往下斜，也别拿石板压在上头：涂黑了像坟。
#include "core.hpp"
static const int VAR = 7;
static const box BOX = {{-6.20f, -0.24f, -0.98f}, {2.20f, 0.70f, 1.42f}};
#include "erode.hpp"
#include "ashen.hpp"
struct flake { int n; float at[7][2]; float x, z, y, yaw, pitch, roll, thick; };                // 断口上掉下来的整块：原来几个角（从后头左角起，往右、往跟前绕）、现在正中在哪、怎么歪、多厚
static const flake PLATE[] = {
	{4, {{0.86f, 0.06f}, {1.34f, -0.02f}, {1.20f, 0.46f}, {0.72f, 0.44f}}, 1.540f, 0.620f, 0.004f, 0.75f, 0.04f, 0.07f, 0.170f},
	{4, {{1.30f, -0.52f}, {1.56f, -0.56f}, {1.50f, -0.30f}, {1.22f, -0.26f}}, 2.000f, 0.180f, -0.012f, -0.50f, -0.05f, 0.05f, 0.100f},
};
struct heave { int n; float at[7][2]; float hinge, end, up, dip, thick; };                     // 顶起来的一片壳：几个角、左边连着的那条在哪儿、右头到哪儿、翘几成（弧度）、朝镜头歪几成、多厚
static const heave LIFT[] = {
	{5, {{-4.70f, -0.30f}, {-4.02f, -0.36f}, {-3.90f, 0.10f}, {-4.10f, 0.46f}, {-4.60f, 0.40f}}, -4.64f, -3.98f, 0.060f, 0.02f, 0.050f},
	{6, {{-3.34f, -0.40f}, {-2.56f, -0.46f}, {-2.28f, -0.16f}, {-2.34f, 0.34f}, {-2.78f, 0.52f}, {-3.26f, 0.38f}}, -3.28f, -2.36f, 0.085f, -0.02f, 0.060f},
	{4, {{-2.10f, -0.26f}, {-1.60f, -0.32f}, {-1.50f, 0.22f}, {-2.04f, 0.36f}}, -2.06f, -1.56f, 0.125f, 0.03f, 0.055f},
	{6, {{-0.92f, -0.42f}, {-0.10f, -0.50f}, {0.26f, -0.20f}, {0.18f, 0.30f}, {-0.34f, 0.52f}, {-0.84f, 0.38f}}, -0.86f, 0.18f, 0.090f, 0.02f, 0.066f},
	{5, {{0.52f, -0.36f}, {2.60f, -0.40f}, {2.60f, 0.46f}, {1.10f, 0.40f}, {0.60f, 0.24f}}, 0.58f, 2.90f, 0.098f, -0.02f, 0.060f},          // 一直翘到断口外头，探出去一巴掌
};
static const gully CUT[] = {{-0.92f, 0.40f, 0.036f, 0.24f}, {-1.36f, 0.16f, 0.018f, 0.10f}, {-3.62f, 0.34f, 0.034f, 0.18f}, {-2.20f, 0.17f, 0.020f, -0.15f}};
static const spill SPILL[] = {{1.72f, 0.86f, 0.22f, 0.10f, 12, 0.016f, 0.075f}, {2.00f, 0.12f, 0.06f, 0.16f, 8, 0.016f, 0.060f}, {-0.86f, 1.02f, 0.22f, 0.07f, 6, 0.014f, 0.045f}, {-3.56f, 0.90f, 0.20f, 0.07f, 5, 0.014f, 0.040f}};
struct cobble { v3 at, r; float yaw, pitch, roll; };
static const cobble ROCKS[] = {{{-1.72f, 0.030f, 0.960f}, {0.190f, 0.080f, 0.140f}, 0.5f, 0.1f, 0.18f}, {{0.36f, 0.015f, 1.060f}, {0.135f, 0.055f, 0.095f}, -0.5f, 0.1f, -0.12f}, {{-4.86f, -0.090f, 0.620f}, {0.150f, 0.070f, 0.110f}, 0.3f, 0.1f, 0.1f}};
static float REST[2] = {0, 0};                                                               // 那两块搁在多高：照底下的灰现算
static sheet2 TOP, SUNK, EDGE, MAIN, WX, WZ, SLOPE;          // TOP 原来的壳面，SUNK 壳顶起来以后底下剩的
static std::vector<gully> NICK;
// 前头那道长边怎么走；右头断口是一条斜线，从后头右边切到前头左边，断面朝右，又看得见
static inline float lip_z(float x) { return 0.560f + 0.10f * gn(V(x * 0.85f, 0.5f, 7.0f), 1) + 0.035f * gn(V(x * 2.9f, 0.5f, 7.0f), 2) - 0.10f * bell(x + 0.70f, 0.24f) - 0.13f * bell(x + 3.10f, 0.42f) - 0.20f * step01(-3.6f, -6.2f, x); }
static inline float snap_d(float x, float z) { return 0.92f * (x - 1.50f) + 0.39f * (z + 0.10f) + 0.030f * gn(V(x * 0.9f + 3.0f, 0.5f, z * 1.7f), 13); }
static inline float tall(float x) { return std::pow(sat((x + 6.10f + 0.12f * gn(V(x * 1.2f, 0.5f, 3.0f), 6)) / 7.40f), 1.12f); }          // 从左到右厚起来几成
static float top_of(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float back = step01(-0.34f, -0.96f, z + 0.10f * gn(q * 1.3f, 5)), t = tall(x);
	float y = -0.150f + 0.610f * t + (0.012f + 0.026f * t) * gn(q * 0.9f, 3) + 0.010f * gn(q * 2.6f, 4) + 0.004f * gn(q * 7.0f, 7); y -= 0.012f * step01(0.050f, 0.072f, flaked(q, 8));
	return mix(y, -0.16f, back * back);
}
static inline float bed_of(float x, float z) { return -0.150f + 0.610f * tall(x) + 0.012f * gn(V(x * 0.9f, 0.5f, z * 0.9f), 3); }          // 一层一层从哪儿往下数：不跟着后头那道坡往下弯
static float gully_d(float x, float z, const gully& g, int s) {
	const float in = lip_z(g.x) + 0.05f - z, t = in / g.run; if (t > 1.0f || std::fabs(x - g.x) > 0.7f) return -0.5f;
	const float xc = g.x + g.lean * std::fmax(in, 0.0f) + 0.10f * g.run * gn(V(z * 1.75f / std::sqrt(g.run + 0.05f), 0.5f, (float)s), 10) + 0.008f * gn(V(z * 26.0f, 0.5f, (float)s), 11), w = g.wide * (0.30f + 0.70f * std::pow(1.0f - std::fmax(t, 0.0f), 0.8f)) * (1.0f + 0.35f * gn(V(z * 17.0f, 3.5f, (float)s), 12));
	return std::fmin(w - std::fabs(x - xc), (1.0f - t) * g.run);
}
static float edge_of(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float w = 1.0f - step01(-0.22f, -0.06f, snap_d(x, z)); float d = smax(z - lip_z(x), snap_d(x, z), 0.02f) + mix(0.018f, 0.036f, w) * chips(q, 0.230f, 14) + 0.016f * w * chips(q, 0.080f, 15) + 0.004f * w * gn(q * 32.0f, 16);
	int s = 0; for (const gully& g : NICK) d = std::fmax(d, 0.9f * gully_d(x, z, g, ++s)); return clampf(d, -0.8f, 1.2f);
}
template <class K> static float outline(const K& k, float x, float z) { const float wx = x + WX.at(x, z), wz = z + WZ.at(x, z); float d = -9.0f; for (int i = 0; i < k.n; i++) { const float *a = k.at[i], *b = k.at[(i + 1) % k.n], ex = b[0] - a[0], ez = b[1] - a[1], l = std::sqrt(ex * ex + ez * ez); d = std::fmax(d, ((wx - a[0]) * ez - (wz - a[1]) * ex) / l); } return d; }
static inline v3 mid_of(const flake& k) { float x = 0, z = 0; for (int i = 0; i < k.n; i++) { x += k.at[i][0]; z += k.at[i][1]; } return V(x / k.n, 0, z / k.n); }
static float low_of(float x, float z) {                                                        // 底下的灰泡胀了，拱着壳往上顶：拱到离右头一拃的地方，前头那截壳悬着
	float y = TOP.at(x, z); for (const heave& k : LIFT) {
		const float o = outline(k, x, z), run = std::fmax(x - k.hinge, 0.0f), left = k.end - x + 0.05f * chips(V(x, 0.5f, z), 0.130f, 970); if (o > 0.02f) continue;
		y += (k.up * run * step01(0.050f, 0.110f, left) + k.dip * z - k.thick - 0.006f - 0.020f * sat(run / 0.7f) + 0.008f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 971)) * step01(0.010f, -0.006f, o);
	} return y;
}
static float main_of(float x, float z) { float d = EDGE.at(x, z); for (const flake& k : PLATE) d = std::fmax(d, 0.008f - outline(k, x, z)); return d; }
// 断口：最上头一层壳探出来，底下一层硬一层软，沿着断口从头连到尾；竖着裂的缝把它一段一段错开
// 厚的薄的差着好几倍，软层紧挨着硬层底下掏得最深、往下慢慢平；硬层的沿断断续续。深浅只有一两厘米，多半靠颜色一道一道地分。缩进去太深、又一样宽，就成了一格一格的架子
struct layer { float thick, out, tone; };                                                      // 多厚、探出来（正）还是缩进去（负）几米、比平常亮几成
static const layer BED[] = {{0.050f, 0.020f, 1.25f}, {0.092f, -0.013f, 0.62f}, {0.013f, 0.011f, 1.70f}, {0.034f, -0.009f, 0.95f}, {0.118f, -0.004f, 0.50f}, {0.021f, 0.017f, 1.60f}, {0.052f, -0.015f, 0.80f}, {0.010f, 0.006f, 1.45f}, {0.030f, -0.006f, 0.55f}, {0.240f, -0.009f, 0.75f}};
// 每一层自己碎自己的（平面上错开取），上一层碎得多、下一层碎得少，就露出一溜小台面
static float bedded(v3 p, float down, float snap, float* tone) {                              // 这一层探出来几米；snap 1 在断口上
	const v3 q = V(p.x, 0.5f, p.z); const float y = down + 0.010f * gn(q * 2.6f, 981) + 0.004f * gn(q * 9.0f, 982); float out = 0, top = 0, t = 1; int i = 0;
	for (const layer& b : BED) {
		const float in = sat((y - top) / b.thick), keep = b.out > 0 ? step01(-0.22f, 0.02f, gn(V(p.x * 3.4f, 5.0f * i, p.z * 3.4f), 983)) : 1.45f - 0.9f * in, here = step01(-0.0030f, 0.0030f, y - top);
		const float broke = snap > 0 && y > top - 0.004f && y < top + b.thick + 0.004f ? snap * (0.013f * chips(V(p.x + 3.7f * i, 0.8f * p.y, p.z + 1.9f * i), std::fmin(0.075f + 0.9f * b.thick, 0.160f), 986) + 0.004f * chips(V(p.x + 1.7f * i, 1.3f * p.y, p.z + 2.9f * i), 0.045f, 987)) : 0.0f;
		out = i ? mix(out, b.out * keep - broke, here) : b.out - broke; t = i ? mix(t, b.tone, here) : b.tone; top += b.thick; i++;
	}
	if (tone) *tone = t * (1.0f + 0.30f * gn(V(0.5f, y * 130.0f, 0.5f), 985));
	return out + 0.0016f * gn(V(0.5f, y * 95.0f, 0.5f), 984);
}
static inline float snapped(v3 p) { return step01(-0.20f, -0.05f, snap_d(p.x, p.z)); }         // 1 在右头断口上，0 在前头那道长边上
static inline float face_(v3 p, float down) { const float s = snapped(p); return 0.022f * (1.0f - s) * step01(0.040f, 0.062f, down) * step01(0.34f, 0.12f, down) - mix(0.60f, 1.0f, s) * bedded(p, down, s, nullptr) + mix(0.024f, 0.012f, s) * chips(p * V(1, 0.7f, 1), 0.120f, 24) + mix(0.010f, 0.004f, s) * chips(p, 0.045f, 25) + (1.0f - s) * flutes(p); }
static float mass(v3 p) {
	if (p.y > 0.62f) return p.y - 0.56f;
	const float t = SUNK.at(p.x, p.z), E = MAIN.at(p.x, p.z); if (E > 0.12f) return E - 0.07f;
	return smax((p.y - t) * 0.85f, 0.72f * (E + face_(p, bed_of(p.x, p.z) - p.y)), 0.010f);
}
static float chunks_(v3 p) {
	float d = 9.0f; for (const flake& k : PLATE) {
		const v3 m = mid_of(k), e = p - V(k.x, k.y + REST[&k - PLATE], k.z); const float far = len(e); if (far > 0.75f) { d = std::fmin(d, far - 0.60f); continue; }
		const v3 q = into(e, k.yaw, k.pitch, k.roll) + m; const float t = TOP.at(q.x, q.z) - TOP.at(m.x, m.z), down = t - q.y, o = std::fmax(outline(k, q.x, q.z), EDGE.at(q.x, q.z));
		d = std::fmin(d, smax(0.72f * (o + 0.004f + face_(q, down)), 0.85f * std::fmax(-down, down - k.thick * (1.0f + 0.25f * gn(q * 4.0f, 18))), 0.012f));
	} return d;
}
// 顶起来的壳：绕着左边那条转，右边翘。壳有两层，底下那层短一截
static float heaved(v3 p) {
	float d = 9.0f; for (const heave& k : LIFT) {
		const float hx = k.hinge, hy = TOP.at(hx, 0.0f); if (p.x < hx - 0.25f || p.x > hx + 1.40f) { d = std::fmin(d, std::fmax(hx - 0.20f - p.x, p.x - hx - 1.35f)); continue; }
		const float c = std::cos(k.up), s = std::sin(k.up), ex = p.x - hx, ey = p.y - hy - k.dip * p.z; const v3 q = V(hx + c * ex + s * ey, hy - s * ex + c * ey, p.z);
		const float t = TOP.at(q.x, q.z), down = t - q.y, o = std::fmax(outline(k, q.x, q.z), EDGE.at(q.x, q.z) - 0.030f - 0.045f * step01(1.10f, 1.35f, q.x) + 0.030f * step01(0.95f, 1.20f, q.x) * chips(V(q.x, 0.5f, q.z), 0.150f, 975)), thick = k.thick * (1.0f + 0.30f * gn(q * 5.0f, 972));
		const float up_ = smax(0.72f * (o + 0.010f * chips(q, 0.050f, 973)), 0.85f * std::fmax(-down, down - 0.55f * thick), 0.006f), lo_ = smax(0.72f * (o + 0.022f + 0.016f * chips(q, 0.075f, 974)), 0.85f * std::fmax(-down, down - thick), 0.006f);
		d = std::fmin(d, std::fmin(up_, lo_));
	} return d;
}
static float apron_of(float x, float z) {                                                      // 坎脚冲下来的灰：顺着坎的边铺一圈
	const float E = std::fmax(EDGE.at(x, z), 0.0f), by = step01(-0.42f, -0.06f, snap_d(x, z)), hi = 0.600f * tall(x) * mix(0.50f + 0.30f * gn(V(x * 1.7f, 0.5f, z * 0.8f), 19), 0.12f + 0.08f * gn(V(x * 2.3f, 0.5f, z * 2.3f), 26), by), far = mix(0.62f, 0.46f, by) + 0.14f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 20), u = 1.0f - E / far, base_ = -0.150f + 0.130f * step01(-6.0f, -2.6f, x) - 0.20f * step01(1.70f, 2.18f, x) - 0.12f * step01(1.05f, 1.40f, z);
	return (hi + 0.020f) * (u > 0 ? std::pow(u, 1.15f) : 0.5f * u) + base_ + 0.012f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 21) + 0.014f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 22) + 0.010f * chips(V(x, 0.5f, z), 0.170f, 27);
}
static float rocks(v3 p) { float d = 9.0f; int i = 0; for (const cobble& c : ROCKS) { i++; const v3 q = p - c.at; if (len(q) > 0.45f) { d = std::fmin(d, len(q) - 0.30f); continue; } d = std::fmin(d, hewn(into(q, c.yaw, c.pitch, c.roll), c.r, hsh(i, 5, VAR, 77))); } if (d < 0.08f) d += 0.012f * facets(p * V(1, 1.2f, 1), 0.105f, 53) + 0.004f * facets(p, 0.040f, 54); return d; }
static float slope_(v3 p) { return (p.y - SLOPE.at(p.x, p.z)) * 0.62f; }
static float hard(v3 p) { return std::fmin(rocks(p), boxes(PEB, p)); }
static float ash_0(v3 p) { return std::fmin(std::fmin(mass(p), heaved(p)), std::fmin(chunks_(p), slope_(p))); }
static float ash_d(v3 p) { return std::fmin(ash_0(p), boxes(LUMP, p)); }
static bool is_ash(v3 p) { return ash_d(p) < hard(p) + 0.0015f; }
static float base(v3 p) { return std::fmin(hard(p), ash_d(p)); }
extern "C" void ready() {
	NICK.assign(CUT, CUT + sizeof(CUT) / sizeof(CUT[0]));
	for (float x = -5.60f; x < 0.90f;) { const uint32_t h = hsh((int)(x * 1000 + 5000), 1, VAR, 911); const float run = 0.035f + 0.12f * sqr(rnd(mixh(h + 1))); NICK.push_back({x, run, 0.007f + 0.060f * run + 0.012f * rnd(mixh(h + 2)), 0.9f * (rnd(mixh(h + 3)) - 0.5f)}); x += 0.07f + 0.30f * sqr(rnd(mixh(h + 4))); }
	const size_t n = NICK.size(); for (size_t i = 0; i < n; i++) if (NICK[i].run > 0.22f) for (int j = 0; j < 2; j++) { const gully g = NICK[i]; const uint32_t h = hsh((int)i, j, VAR, 912); const float at = (0.25f + 0.45f * rnd(h)) * g.run; NICK.push_back({g.x + g.lean * at, at + 0.05f + (0.25f + 0.30f * rnd(mixh(h + 1))) * g.run, 0.45f * g.wide, g.lean + (j ? 1.1f : -1.1f) * (0.7f + 0.6f * rnd(mixh(h + 2)))}); }
	for (sheet2* s : {&TOP, &SUNK, &EDGE, &MAIN, &WX, &WZ}) s->size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.005f);
	WX.draw([](float x, float z) { const v3 q = V(x, 0.5f, z); return 0.034f * chips(q, 0.190f, 921) + 0.014f * chips(q, 0.065f, 922) + 0.004f * gn(q * 34.0f, 923); });
	WZ.draw([](float x, float z) { const v3 q = V(x, 7.5f, z); return 0.034f * chips(q, 0.190f, 924) + 0.014f * chips(q, 0.065f, 925) + 0.004f * gn(q * 34.0f, 926); });
	TOP.draw(top_of); EDGE.draw(edge_of); SUNK.draw(low_of); MAIN.draw(main_of);
	SLOPE.size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.006f); SLOPE.draw(apron_of); for (int i = 0; i < 2; i++) REST[i] = SLOPE.at(PLATE[i].x, PLATE[i].z); sheet2 rock = SLOPE; rock.draw([](float x, float z) { float y = 0.40f; for (int t = 0; t < 110 && y > -0.32f; t++) { const float d = rocks(V(x, y, z)); if (d < 0.002f) break; y -= std::fmax(0.8f * d, 0.004f); } return y; });
	std::vector<inflow> in; for (const gully& g : CUT) if (g.run > 0.21f) in.push_back({g.x, lip_z(g.x) + 0.04f, 1500.0f * g.run * g.run / 0.09f});          // 只有两道大沟淌得下去
	PEB.clear(); sow(SLOPE, 84, VAR, -5.6f, 1.9f, 0.50f, 1.15f, 0.030f); wash(SLOPE, rock, 45, 0.00020f, 24.0f, 0.075f, VAR, in, [](float x, float z) { return step01(-0.02f, 0.03f, EDGE.at(x, z)); }, 3800.0f); pedestals(SLOPE);
	LUMP.clear(); strew(SPILL, sizeof(SPILL) / sizeof(SPILL[0]), VAR, 0.60f, -0.10f, [](v3 p) { return std::fmin(hard(p), ash_0(p)); }, BOX.lo + V(0.1f, 0, 0.1f), BOX.hi - V(0.1f, 0, 0.1f));
}
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0055f, base, 3.0f);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; }); keep_big(G); redistance(G, 5);
}
static float body(v3 p) { return G.at(p); }
#include "ash_rock.hpp"
static float skin(v3 p) {
	const float d = body(p); if (d > 0.04f || d < -0.04f) return d;
	if (!is_ash(p)) return old_stone_skin(p);
	const float s = EDGE.at(p.x, p.z) < 0.05f && p.y < TOP.at(p.x, p.z) - 0.04f ? snapped(p) : 0.0f; return ash_skin(p, d, body) + (s > 0 ? 0.0030f * s * (fbm(p * V(30.0f, 12.0f, 30.0f), 2, 846) - fbm(p * V(22.0f, 70.0f, 22.0f), 2, 988)) : 0.0f);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (!is_ash(p)) return old_stone_paint(p, n, flow, ao, cave, edge);
	const v3 q = V(p.x, 0.5f, p.z); const float low = step01(0.13f, 0.0f, p.y + 0.05f * gn(q * 3.0f, 948) + 0.025f * gn(q * 11.0f, 949)), wet = 0.55f * low + 0.25f * step01(0.10f, 0.45f, gn(q * 1.5f, 942));
	Paint c = ash_paint(p, n, cave, edge, mix(0.142f, 0.190f, step01(0.95f, 0.80f, n.y)), wet);
	if (EDGE.at(p.x, p.z) < 0.05f && p.y < TOP.at(p.x, p.z) - 0.02f && p.y > SLOPE.at(p.x, p.z) + 0.01f) { float t; bedded(p, bed_of(p.x, p.z) - p.y, 0, &t); c.alb = c.alb * mix(1.0f, t, ash_cut(n)); }          // 断口上一道深一道浅
	return c;          // 坎脚吃饱了水，黑一圈，跟泥地接得上
}
#include "kernels.hpp"

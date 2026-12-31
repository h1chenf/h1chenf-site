// 灰坎：积厚了的灰，让水从右头切掉一截。左头从地里慢慢高起来，一条长长的缓坡，到右头半米高，一下子断下去；断口朝右、朝右前，正好对着光。
// 断口立着，一块一块崩的；最上头那层结了壳，探出来一指宽，底下掏进去。右前头塌下来两整块，斜靠着，跟上头的缺口对得上；坎脚是冲下来的灰，断口里垂着几根死草根。
// 影子：左边一条长尾巴，右边一道陡断口，断口跟前两块歪着的。别做成两头一样、顶上一条平线：涂黑了是一段矮墙；别堆成圆包，像坟。
#include "core.hpp"
static const int VAR = 7;
static const box BOX = {{-2.06f, -0.14f, -1.00f}, {2.06f, 0.62f, 1.42f}};
#include "erode.hpp"
#include "ashen.hpp"
struct flake { int n; float at[7][2]; float x, z, y, yaw, pitch, roll, thick; };                // 塌下来的整块：原来几个角（从后头左角起，往右、往跟前绕）、现在正中在哪、怎么歪、多厚
static const flake PLATE[] = {
	{4, {{0.44f, -0.20f}, {0.98f, -0.52f}, {1.32f, 0.06f}, {0.70f, 0.62f}}, 1.460f, 0.340f, 0.150f, 0.30f, 0.14f, 0.34f, 0.20f},
	{4, {{-0.30f, 0.16f}, {0.26f, 0.00f}, {0.42f, 0.70f}, {-0.24f, 0.86f}}, 0.16f, 0.860f, 0.150f, -0.16f, 0.46f, 0.12f, 0.15f},
};
static const gully CUT[] = {{-0.92f, 0.44f, 0.036f, 0.24f}, {-1.36f, 0.18f, 0.018f, 0.10f}};
static const spill SPILL[] = {{1.30f, 0.86f, 0.30f, 0.12f, 20, 0.016f, 0.085f}, {1.36f, -0.10f, 0.10f, 0.30f, 20, 0.016f, 0.080f}, {0.20f, 1.18f, 0.28f, 0.08f, 12, 0.016f, 0.060f}, {-0.90f, 1.02f, 0.30f, 0.08f, 6, 0.014f, 0.045f}};
struct cobble { v3 at, r; float yaw, pitch, roll; };
static const cobble ROCKS[] = {{{-1.18f, 0.045f, 0.930f}, {0.190f, 0.080f, 0.140f}, 0.5f, 0.1f, 0.18f}, {{0.74f, 0.050f, 1.060f}, {0.120f, 0.070f, 0.100f}, -0.5f, 0.1f, -0.2f}, {{0.98f, 0.170f, -0.340f}, {0.120f, 0.070f, 0.110f}, 0.3f, 0.1f, 0.1f}};
static sheet2 TOP, EDGE, MAIN, WX, WZ, SLOPE;
static std::vector<gully> NICK;
// 断口在平面上怎么走：左边一条长边朝镜头，走到右头往后拐，斜着切进去
static inline float lip_z(float x) { return 0.560f + 0.10f * gn(V(x * 0.85f, 0.5f, 7.0f), 1) + 0.035f * gn(V(x * 2.9f, 0.5f, 7.0f), 2) - 1.15f * sqr(std::fmax(x - 0.10f, 0.0f)) - 0.10f * bell(x + 0.70f, 0.24f); }
static float top_of(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float back = step01(-0.30f, -0.98f, z + 0.10f * gn(q * 1.3f, 5)), rise = std::pow(sat((x + 2.00f + 0.12f * gn(q * 1.2f, 6)) / 2.45f), 0.80f), step_ = 0.050f * step01(-0.015f, 0.015f, x + 0.95f + 0.16f * gn(q * 1.4f, 23) + 0.05f * chips(q, 0.20f, 24));
	float y = 0.440f * rise + 0.030f * gn(q * 0.9f, 3) + 0.012f * gn(q * 2.6f, 4) + 0.004f * gn(q * 7.0f, 7) + (step_ - 0.050f) * step01(0.12f, 0.35f, rise); y -= 0.012f * step01(0.050f, 0.072f, flaked(q, 8));
	const float sag = x + 0.04f * chips(q, 0.16f, 28) + 0.05f * gn(q * 1.5f, 29); y -= 0.090f * step01(-0.215f, -0.185f, sag) * step01(0.375f, 0.345f, sag);          // 当中一段往下坐了一掌：顶上的线断一截，不然涂黑了像条鲸鱼
	return mix(y, -0.05f, back * back);
}
static float gully_d(float x, float z, const gully& g, int s) {
	const float in = lip_z(g.x) + 0.05f - z, t = in / g.run; if (t > 1.0f || std::fabs(x - g.x) > 0.7f) return -0.5f;
	const float xc = g.x + g.lean * std::fmax(in, 0.0f) + 0.10f * g.run * gn(V(z * 1.75f / std::sqrt(g.run + 0.05f), 0.5f, (float)s), 10) + 0.008f * gn(V(z * 26.0f, 0.5f, (float)s), 11), w = g.wide * (0.30f + 0.70f * std::pow(1.0f - std::fmax(t, 0.0f), 0.8f)) * (1.0f + 0.35f * gn(V(z * 17.0f, 3.5f, (float)s), 12));
	return std::fmin(w - std::fabs(x - xc), (1.0f - t) * g.run);
}
static float edge_of(float x, float z) {
	const v3 q = V(x, 0.5f, z); const float right = x - 1.180f - 0.06f * gn(V(0.5f, 0.5f, z * 1.8f), 13); float d = smax((z - lip_z(x)) / std::sqrt(1.0f + sqr(2.30f * std::fmax(x - 0.10f, 0.0f))), right, 0.03f) + 0.036f * chips(q, 0.230f, 14) + 0.016f * chips(q, 0.080f, 15) + 0.004f * gn(q * 32.0f, 16);
	int s = 0; for (const gully& g : NICK) d = std::fmax(d, 0.9f * gully_d(x, z, g, ++s)); return clampf(d, -0.8f, 1.2f);
}
static float outline(const flake& k, float x, float z) { const float wx = x + WX.at(x, z), wz = z + WZ.at(x, z); float d = -9.0f; for (int i = 0; i < k.n; i++) { const float *a = k.at[i], *b = k.at[(i + 1) % k.n], ex = b[0] - a[0], ez = b[1] - a[1], l = std::sqrt(ex * ex + ez * ez); d = std::fmax(d, ((wx - a[0]) * ez - (wz - a[1]) * ex) / l); } return d; }
static inline v3 mid_of(const flake& k) { float x = 0, z = 0; for (int i = 0; i < k.n; i++) { x += k.at[i][0]; z += k.at[i][1]; } return V(x / k.n, 0, z / k.n); }
static float main_of(float x, float z) { float d = EDGE.at(x, z); for (const flake& k : PLATE) d = std::fmax(d, 0.008f - outline(k, x, z)); return d; }
// 断口：最上头一层壳探出来，底下掏进去；再往下一层硬一层软
static inline float face_(v3 p, float down) { return 0.026f * step01(0.040f, 0.062f, down) * step01(0.34f, 0.12f, down) - 0.010f * strata(down + 1.0f, p, 0.120f, 17, 0.75f, 0.10f) + 0.026f * chips(p * V(1, 0.7f, 1), 0.110f, 24) + 0.010f * chips(p, 0.040f, 25) + flutes(p); }
static float mass(v3 p) {
	if (p.y > 0.60f) return p.y - 0.55f;
	const float t = TOP.at(p.x, p.z), E = MAIN.at(p.x, p.z); if (E > 0.12f) return E - 0.06f;
	return smax((p.y - t) * 0.85f, 0.72f * (E + face_(p, t - p.y)), 0.010f);
}
static float chunks_(v3 p) {
	float d = 9.0f; for (const flake& k : PLATE) {
		const v3 m = mid_of(k), e = p - V(k.x, k.y, k.z); const float far = len(e); if (far > 0.75f) { d = std::fmin(d, far - 0.60f); continue; }
		const v3 q = into(e, k.yaw, k.pitch, k.roll) + m; const float t = TOP.at(q.x, q.z) - TOP.at(m.x, m.z), down = t - q.y, o = std::fmax(outline(k, q.x, q.z), EDGE.at(q.x, q.z));
		d = std::fmin(d, smax(0.72f * (o + 0.004f + face_(q, down)), 0.85f * std::fmax(-down, down - k.thick * (1.0f + 0.25f * gn(q * 4.0f, 18))), 0.012f));
	} return d;
}
static float apron_of(float x, float z) {                                                      // 坎脚冲下来的灰：顺着坎的边铺一圈
	const float E = std::fmax(EDGE.at(x, z), 0.0f), hi = 0.440f * std::pow(sat((x + 2.00f) / 2.45f), 0.80f) * (0.56f + 0.32f * gn(V(x * 1.7f, 0.5f, z * 0.8f), 19)), far = 0.62f + 0.14f * gn(V(x * 1.3f, 0.5f, z * 1.3f), 20), u = 1.0f - E / far;
	return (hi + 0.020f) * (u > 0 ? std::pow(u, 1.15f) : 0.5f * u) - 0.020f + 0.012f * gn(V(x * 1.6f, 0.5f, z * 1.6f), 21) + 0.014f * gn(V(x * 4.2f, 0.5f, z * 4.2f), 22) + 0.010f * chips(V(x, 0.5f, z), 0.170f, 27);
}
static float rocks(v3 p) { float d = 9.0f; int i = 0; for (const cobble& c : ROCKS) { i++; const v3 q = p - c.at; if (len(q) > 0.45f) { d = std::fmin(d, len(q) - 0.30f); continue; } d = std::fmin(d, hewn(into(q, c.yaw, c.pitch, c.roll), c.r, hsh(i, 5, VAR, 77))); } if (d < 0.08f) d += 0.012f * facets(p * V(1, 1.2f, 1), 0.105f, 53) + 0.004f * facets(p, 0.040f, 54); return d; }
static float slope_(v3 p) { return (p.y - SLOPE.at(p.x, p.z)) * 0.62f; }
static std::vector<root> ROOT;
static float hard(v3 p) { return std::fmin(rocks(p), boxes(PEB, p)); }
static float roots(v3 p) { return p.y > 0.46f || p.y < 0.02f || p.z < 0.10f || p.z > 0.90f || std::fabs(p.x) > 1.70f ? 0.05f : roots_d(ROOT, p); }
static float ash_0(v3 p) { return std::fmin(std::fmin(std::fmin(mass(p), chunks_(p)), slope_(p)), roots(p)); }
static float ash_d(v3 p) { return std::fmin(ash_0(p), boxes(LUMP, p)); }
static bool is_ash(v3 p) { return ash_d(p) < hard(p) + 0.0015f; }
static float base(v3 p) { return std::fmin(hard(p), ash_d(p)); }
extern "C" void ready() {
	NICK.assign(CUT, CUT + sizeof(CUT) / sizeof(CUT[0]));
	for (float x = -1.70f; x < 1.50f;) { const uint32_t h = hsh((int)(x * 1000 + 5000), 1, VAR, 911); const float run = 0.035f + 0.12f * sqr(rnd(mixh(h + 1))); if (x < -0.34f || x > 1.36f) NICK.push_back({x, run, 0.007f + 0.060f * run + 0.012f * rnd(mixh(h + 2)), 0.9f * (rnd(mixh(h + 3)) - 0.5f)}); x += 0.07f + 0.30f * sqr(rnd(mixh(h + 4))); }
	const size_t n = NICK.size(); for (size_t i = 0; i < n; i++) if (NICK[i].run > 0.22f) for (int j = 0; j < 2; j++) { const gully g = NICK[i]; const uint32_t h = hsh((int)i, j, VAR, 912); const float at = (0.25f + 0.45f * rnd(h)) * g.run; NICK.push_back({g.x + g.lean * at, at + 0.05f + (0.25f + 0.30f * rnd(mixh(h + 1))) * g.run, 0.45f * g.wide, g.lean + (j ? 1.1f : -1.1f) * (0.7f + 0.6f * rnd(mixh(h + 2)))}); }
	for (sheet2* s : {&TOP, &EDGE, &MAIN, &WX, &WZ}) s->size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.005f);
	WX.draw([](float x, float z) { const v3 q = V(x, 0.5f, z); return 0.034f * chips(q, 0.190f, 921) + 0.014f * chips(q, 0.065f, 922) + 0.004f * gn(q * 34.0f, 923); });
	WZ.draw([](float x, float z) { const v3 q = V(x, 7.5f, z); return 0.034f * chips(q, 0.190f, 924) + 0.014f * chips(q, 0.065f, 925) + 0.004f * gn(q * 34.0f, 926); });
	TOP.draw(top_of); EDGE.draw(edge_of); MAIN.draw(main_of);
	SLOPE.size(BOX.lo.x, BOX.lo.z, BOX.hi.x, BOX.hi.z, 0.006f); SLOPE.draw(apron_of); sheet2 rock = SLOPE; rock.draw([](float x, float z) { float y = 0.40f; for (int t = 0; t < 60 && y > -0.13f; t++) { const float d = rocks(V(x, y, z)); if (d < 0.002f) break; y -= std::fmax(0.8f * d, 0.004f); } return y; });
	std::vector<inflow> in; for (const gully& g : CUT) if (g.run > 0.21f) in.push_back({g.x, lip_z(g.x) + 0.04f, 1500.0f * g.run * g.run / 0.09f});          // 只有两道大沟淌得下去
	ROOT.clear(); for (int i = 0; i < 22; i++) { const uint32_t h = hsh(i, 2, VAR, 961); const float x = i < 15 ? 0.40f + 0.62f * rnd(h) : -0.60f + 0.50f * rnd(h); float z = lip_z(x) + 0.05f; for (int t = 0; t < 60 && MAIN.at(x, z) > -0.012f; t++) z -= 0.01f; const float y = TOP.at(x, z) - 0.040f - 0.05f * rnd(mixh(h + 1)); grow_root(ROOT, V(x, y, z + 0.006f), 0.08f + 0.24f * sqr(rnd(mixh(h + 2))), i % 7 == 0 ? 0.0095f : 0.0048f + 0.0026f * rnd(mixh(h + 7)), h); }
	PEB.clear(); sow(SLOPE, 46, VAR, -1.8f, 1.8f, 0.50f, 1.15f, 0.030f); wash(SLOPE, rock, 45, 0.00020f, 24.0f, 0.075f, VAR, in, [](float x, float z) { return step01(-0.02f, 0.03f, EDGE.at(x, z)); }, 3800.0f); pedestals(SLOPE);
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
	return is_ash(p) ? ash_skin(p, d, body) : old_stone_skin(p);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	if (!is_ash(p)) return old_stone_paint(p, n, flow, ao, cave, edge);
	if (roots(p) < 0.004f) { Paint c; c.alb = V(0.050f, 0.046f, 0.040f) * (1.0f + 0.4f * gn(p * 60.0f, 950)); c.rough = 0.9f; c.damp = 0.3f; return c; }
	const v3 q = V(p.x, 0.5f, p.z); const float low = step01(0.13f, 0.0f, p.y + 0.05f * gn(q * 3.0f, 948) + 0.025f * gn(q * 11.0f, 949)), wet = 0.55f * low + 0.25f * step01(0.10f, 0.45f, gn(q * 1.5f, 942)); return ash_paint(p, n, cave, edge, mix(0.142f, 0.190f, step01(0.95f, 0.80f, n.y)), wet);          // 坎脚吃饱了水，黑一圈，跟泥地接得上
}
#include "kernels.hpp"

// 石笋·分了两个头的：一块洞顶上掉下来的岩石斜躺在地上，左边是齐齐断掉的一面，右头埋进地里；后来滴水在它背上结出粗粗的一坨，长到膝盖高分成两个头，
// 大的那头往小的那边歪过去，小的是个秃桩。底下连着，不是两根插着的。壳子顺着斜面往右流，从前沿挂下来几兜。原点在石头底下正中。
#include "core.hpp"
static const box BOX = {{-0.98f, -0.24f, -0.60f}, {0.98f, 1.16f, 0.64f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#define OWN_TURN
#include "cave_scan.hpp"

// 掉下来的那块：岩层跟着它一起歪
static const v3 AT = V(0.0f, 0.16f, 0.0f);
static const float YAW = -0.16f, PITCH = 0.10f, ROLL = -0.30f;
static inline v3 lie(v3 p) { return into(p - AT, YAW, PITCH, ROLL); }
static float bed(v3 p) { return lie(p).y + 0.02f * gn(p * 1.4f, 71); }
static float block(v3 p, float* rim = nullptr) {
	const v3 q = lie(p) + V(gn(p * 2.0f, 1), 0.4f * gn(p * 2.0f, 2), gn(p * 2.0f, 3)) * 0.020f;
	static const v3 CUT = into(norm(V(-0.95f, 0.26f, 0.22f)), YAW, PITCH, ROLL);                 // 左边齐齐断掉的一面，稍往里倒，一直到地
	static const plane P[] = {side(0, 1, 0, 0.170f), side(0, -1, 0, 0.46f), side(CUT.x, CUT.y, CUT.z, 0.50f), side(0.90f, -0.08f, 0.42f, 0.66f), side(0.12f, 0.06f, 1.0f, 0.36f), side(-0.55f, 0.05f, 0.84f, 0.47f), side(0.05f, 0, -1, 0.38f), side(-0.35f, 0.90f, -0.1f, 0.30f), side(0.55f, 0.55f, 0.62f, 0.60f)};
	float push[9] = {}, e;
	const float lay = strata(q.y, q, 0.105f, 21, 0.45f);                       // 断面上一层一层
	for (int i = 2; i < 7; i++) push[i] = 0.034f * lay + 0.030f * facets(q + V(i * 1.3f, 0, 0), 0.24f, 22);
	push[0] = 0.020f * facets(q * V(1, 0.3f, 1), 0.33f, 23) + 0.016f * gn(q * V(3, 1, 3), 24);
	return hewn(q, P, push, 0.012f, rim ? rim : &e);
}
static inline float top_y(float x, float z) {                                    // 石头背上多高（沿 y 走下去碰到的）
	float y = 0.75f; for (int i = 0; i < 24; i++) { float d = block(V(x, y, z)); if (d < 0.0015f) break; y -= d * 0.95f; } return y;
}
// 一根的身子：轴慢慢歪过去，一路收细，不分节；身上是往里凹的竖沟和利脊，旧沿只在一边留着几片
struct bend { float y, r, x, z; };
struct horn { const bend* k; int n, ribs, seed; float foot, blunt; };
static const bend K1[] = {{0.12f, 0.300f, -0.170f, 0.00f}, {0.40f, 0.240f, -0.160f, 0.00f}, {0.60f, 0.186f, -0.135f, 0.01f}, {0.80f, 0.132f, -0.070f, 0.02f}, {0.98f, 0.082f, 0.030f, 0.02f}, {1.10f, 0.042f, 0.105f, 0.02f}, {1.16f, 0.018f, 0.140f, 0.02f}};
static const bend K2[] = {{0.02f, 0.230f, 0.130f, 0.03f}, {0.34f, 0.178f, 0.150f, 0.03f}, {0.52f, 0.142f, 0.182f, 0.03f}, {0.64f, 0.104f, 0.204f, 0.03f}, {0.70f, 0.070f, 0.210f, 0.03f}};
static const horn H[] = {{K1, 7, 10, 47, 0.16f, 0.3f}, {K2, 5, 8, 48, 0.12f, 0.7f}};
static void along(const horn& h, float y, bend& o, bend& s) {
	int i = 0; while (i < h.n - 2 && y > h.k[i + 1].y) i++;
	const bend &a = h.k[i], &b = h.k[i + 1], &p = h.k[std::max(i - 1, 0)], &q = h.k[std::min(i + 2, h.n - 1)];
	const float L = b.y - a.y, t = sat((y - a.y) / L), t2 = t * t, t3 = t2 * t;
	auto go = [&](float bend::*m, float& v, float& w) {
		const float ma = (b.*m - p.*m) / (b.y - p.y) * L, mb = (q.*m - a.*m) / (q.y - a.y) * L;
		v = (2 * t3 - 3 * t2 + 1) * (a.*m) + (t3 - 2 * t2 + t) * ma + (3 * t2 - 2 * t3) * (b.*m) + (t3 - t2) * mb;
		w = ((6 * t2 - 6 * t) * (a.*m) + (3 * t2 - 4 * t + 1) * ma + (6 * t - 6 * t2) * (b.*m) + (3 * t2 - 2 * t) * mb) / L;
	};
	go(&bend::r, o.r, s.r); go(&bend::x, o.x, s.x); go(&bend::z, o.z, s.z); o.y = y;
}
static float horn_d(v3 p, const horn& h, on_mite* at) {
	const float y0 = h.k[0].y, y1 = h.k[h.n - 1].y;
	bend o, s; along(h, clampf(p.y, y0, y1), o, s);
	const float ex = p.x - o.x, ez = p.z - o.z, r = std::hypot(ex, ez), far = std::fmax((r - 1.45f * o.r - h.foot) * 0.75f, p.y - y1);
	if (far > 0.05f) return far;
	const float a = std::atan2(ez, ex), ca = std::cos(a), sa = std::sin(a), w = a * h.ribs / 6.2831853f + 1.0f * gn(V(ca * 1.1f, p.y * 0.9f, sa * 1.1f + h.seed), 811) + 0.22f * gn(V(ca * 2.0f, p.y * 4.0f, sa * 2.0f + h.seed), 812), fl = w - std::floor(w);
	const int rib = ((int)std::floor(w) % h.ribs + h.ribs) % h.ribs;
	const float deep = rnd1(rib, h.seed + 5), bowl = std::pow(4.0f * fl * (1.0f - fl), 0.85f), groove = (deep < 0.30f ? 0.03f : 0.08f + 0.30f * deep) * bowl * step01(y1, y1 - 0.25f, p.y);
	float R = o.r * (1.0f + 0.17f * gn(V(ca * 1.3f, p.y * 3.6f, sa * 1.3f + h.seed), 816) + 0.09f * gn(V(ca * 2.4f, p.y * 9.0f, sa * 2.4f + h.seed), 820)) * (1.0f - groove);
	for (int j = 0; j < 6; j++) {                                                    // 旧沿：上头一刀收进去，底下慢慢回到身上；只占一小边
		const float yj = mix(y0 + 0.22f, y1 - 0.12f, (j + rnd1(j, h.seed + 40)) / 6.0f) + 0.075f * gn(V(ca * 1.9f, j * 1.7f, sa * 1.9f + h.seed), 818), v = yj - p.y, g = 6.2831853f * rnd1(j, h.seed + 41);
		const float on = step01(0.40f, 1.00f, std::cos(a - g) + 0.60f * gn(V(ca * 2.2f, j * 2.3f, sa * 2.2f), 819));
		R += 0.17f * o.r * on * (1.0f - 0.5f * bowl) * (v > 0.0f ? std::exp(-v / 0.055f) : step01(-0.018f, 0.0f, v));
	}
	R += h.foot * std::pow(sat(1.0f - (p.y - y0 - 0.12f) / 0.26f), 2.4f) * (1.0f - 0.6f * bowl * deep);
	const float lean = ca * s.x + sa * s.z + s.r, top = y1 - h.blunt * 0.35f * ex + 0.10f * o.r * gn(V(ex * 9.0f, 0.4f, ez * 9.0f), 815);
	const float e = smax((r - R) * 0.86f / std::sqrt(1.0f + lean * lean), (p.y - top) * 0.90f, 0.35f * h.k[h.n - 1].r);
	if (at) *at = {h.seed, sat((p.y - y0) / (y1 - y0)), r, R, a, o.x, o.z};
	return e;
}
static float shell_(v3 p) {                                                      // 结在石头背上的薄壳：围着石笋脚，顺坡往右淌，沿儿一兜一兜的，走到前沿往下挂
	float b = block(p);
	if (b > 0.09f || b < -0.05f) return 9.0f;
	const float a1 = std::atan2(p.z - 0.03f, p.x + 0.06f), r1 = std::hypot((p.x + 0.06f) * (p.x > -0.06f ? 0.70f : 1.05f), (p.z - 0.03f)), a2 = std::atan2(p.z - 0.04f, p.x - 0.30f), r2 = std::hypot((p.x - 0.30f) * (p.x > 0.30f ? 0.70f : 1.1f), p.z - 0.04f);
	auto lobes = [](float a, float s) { return 0.050f * gn(V(std::cos(a) * 1.9f, s, std::sin(a) * 1.9f), 41) + 0.030f * std::fabs(gn(V(std::cos(a) * 5.0f, s, std::sin(a) * 5.0f), 42)); };
	const float in = std::fmin(r1 - 0.37f - lobes(a1, 0.3f), r2 - 0.15f - lobes(a2, 4.3f)), thick = 0.020f + 0.012f * gn(p * 5.0f, 43);
	return smax(b - thick, in * 0.8f, 0.012f);
}
static float grown(v3 p, on_mite* at = nullptr) {
	float d = 9.0f;
	for (const horn& h : H) { on_mite o{0, 0, 9, 1, 0, 0, 0}; const float e = horn_d(p, h, at ? &o : nullptr); if (at && e < d && o.i) *at = o; d = smin(d, e, 0.060f); }
	return d;
}
static const fallen F[] = {{{0.70f, 0.030f, 0.30f}, {0.090f, 0.055f, 0.070f}, 0.6f, 0.15f, 0.22f, 4, 0.008f}, {{-0.66f, 0.040f, 0.16f}, {0.110f, 0.070f, 0.085f}, -0.4f, 0.10f, -0.20f, 7, 0.007f}, {{-0.48f, 0.02f, 0.37f}, {0.050f, 0.035f, 0.045f}, 1.1f, 0.1f, 0.3f, 9, 0.006f}};
static float rubble(v3 p) {
	if (p.y > 0.22f) return p.y - 0.12f;
	float d = 9.0f;
	for (const fallen& k : F) d = std::fmin(d, fallen_d(p, k));
	return std::fmin(d, scree(p, 0.028f, 47, [](float x, float z) { return 0.6f * step01(0.36f, 0.42f, z) * step01(0.56f, 0.46f, z) * step01(0.85f, 0.6f, std::fabs(x)); }, [](float x, float z) { return 0.0f; }));
}
static float shape(v3 p) { return smin(smin(block(p), shell_(p), 0.006f), grown(p), 0.024f); }
static v3 turned(v3 p, v3& n) {
	if (rubble(p) < 0.01f) return follow(F, p, n);
	if (block(p) < 0.012f) { n = into(n, YAW, PITCH, ROLL); return lie(p); }
	return p;
}
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.05f, 0.0f, 0.5f, 0.6f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.60f, 0.0f, 0.2f, 0.8f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return mix(0.40f, 1.0f, step01(0.012f, 0.03f, std::fmin(grown(p), shell_(p)))); }
extern "C" void prepare() {
	const float c = QUICK ? 0.0075f : 0.0050f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	if (!DRY) knock(G, 70, 0.012f, 0.045f, 5, [](v3 p, v3 n) { return step01(0.02f, 0.05f, std::fmin(grown(p), shell_(p))); });
	keep_big(G, 0.02f, 300);
	field whole = G;
	fill(G, BOX.lo, BOX.hi, c, [&](v3 p) { return std::fmin(whole.at(p), rubble(p)); }, 1.8f);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.40f, 0.3f)), 0.33f, 0.04f, 0.8f, 141}};
static const seam SEAM[] = {{0.04f, 0.020f, 0.022f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.30f + 0.5f * step01(0.04f, 0.01f, std::fmin(grown(p), shell_(p))) + 0.4f * gn(p * V(4.0f, 0.9f, 4.0f), 222)); }
static float polish(v3 p) { return 0.40f * step01(0.03f, 0.01f, std::fmin(grown(p), shell_(p))); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.6f;
static const float PITS = 0.1f;
#define FOOT(p) std::fmax(p.y - 0.01f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

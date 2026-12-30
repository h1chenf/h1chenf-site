// 雾里的峰丛（远景，九十米宽、三十米高、四十米深）：西南那种石灰岩的山，一座挨一座，坡陡、顶圆，中间的垭口里坐着雾。
// 寨门外头和崖边路左边看见的是同一道：最高的偏左，从左往右一座比一座低下去，右头只剩雾里一个小包，再往右是空的（那儿留给塔）。
// 岩层一道硬一道软，硬的立成崖，软的缩成一圈窄坡，长着矮树丛。摆在 z -90 上下，隔着雾只看个影子。原点在底边正中，山脚在 z 0，往后四十米。
#include "core.hpp"
#define FLOOR_Y -1.0f
static const box BOX = {{-47.0f, -1.2f, -41.0f}, {47.0f, 36.0f, 1.0f}};
#include "cliff.hpp"
#include "scan.hpp"

struct peak { float x, t, r, h, fat, lean; };                    // 哪儿、半径、多高、多圆（大 = 顶平坡陡）、往右歪多少
static const peak P_[] = {                                       // 从左往右一座比一座低，最右头只剩雾里一个小包
	{-14.5f, 22.0f, 13.5f, 30.0f, 2.3f, 0.05f}, {-27.5f, 25.5f, 11.5f, 24.0f, 2.1f, -0.04f}, {-36.8f, 28.0f, 8.2f, 20.0f, 2.2f, 0.02f}, {-3.4f, 27.0f, 10.0f, 20.5f, 2.0f, 0.10f}, {-20.5f, 10.5f, 8.0f, 11.0f, 1.9f, 0.00f},
	{5.5f, 32.0f, 8.0f, 11.5f, 1.9f, 0.00f}, {14.8f, 21.5f, 10.5f, 14.5f, 2.1f, 0.07f}, {25.5f, 26.0f, 8.5f, 9.6f, 1.9f, 0.03f}, {8.5f, 11.5f, 6.0f, 5.6f, 1.8f, 0.05f},
	{34.5f, 20.0f, 7.0f, 6.2f, 1.9f, 0.04f}, {42.0f, 25.0f, 5.0f, 3.4f, 1.9f, 0.0f}, {-33.0f, 12.0f, 6.0f, 6.0f, 1.8f, 0.0f}, {24.0f, 9.5f, 5.0f, 3.2f, 1.8f, 0.0f},
};
static float mound(float x, float t) {
	float o = 0.9f + 0.6f * gn(V(x * 0.07f, 0, t * 0.07f), 11);
	for (int i = 0; i < (int)(sizeof(P_) / sizeof(P_[0])); i++) {
		const peak& p = P_[i]; const float a = std::atan2(t - p.t, x - p.x), wob = 1.0f + 0.16f * gn(V(std::cos(a) * 1.6f, i * 7.0f, std::sin(a) * 1.6f), 13) + 0.07f * gn(V(std::cos(a) * 4.0f, i * 7.0f, std::sin(a) * 4.0f), 14);
		const float r = std::hypot(x - p.x, t - p.t) / (p.r * wob); if (r > 1.6f) continue;
		const float h = r < 1 ? p.h * std::pow(1.0f - std::pow(r, p.fat), 0.95f) : 0; o = smax(o, h + 0.10f * p.h * step01(1.55f, 0.6f, r), 1.6f);
	}
	return mix(0.4f, o, step01(-46.3f, -42.5f, x) * step01(46.3f, 43.5f, x));
}
static float seam(float x, float y, float t) { const float s = y + 0.13f * x - 0.05f * t + 0.7f * gn(V(x * 0.05f, y * 0.05f, t * 0.05f), 15); const float u = (s + 40.0f) / 3.1f, k = std::floor(u), f = u - k; return mix(rnd1((int)k, 17), rnd1((int)k + 1, 17), step01(0.80f, 1.0f, f)); }      // 岩层：0 软 1 硬，往左下歪一点
#include "gully.hpp"
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static ground blunt(ground g, int R, float up) {                // 单立着的小尖角削平：四个方向上两边都低下去的才算尖角，山脊、崖沿不动
	const std::vector<float> h = g.h; static const int d[4][2] = {{1, 0}, {0, 1}, {1, 1}, {1, -1}};
	for (int j = R; j < g.nt - R; j++) for (int i = R; i < g.nx - R; i++) { float m = -1e9f; for (const auto& e : d) { const int k = (j * g.nx + i), s = (e[1] * g.nx + e[0]) * (e[0] && e[1] ? (R * 7 + 5) / 10 : R); m = std::fmax(m, std::fmin(h[k + s], h[k - s])); } float& y = g.h[j * g.nx + i]; y = std::fmin(y, m + up); }
	return g;
}
static const ground& LAND() {
	static const ground g = blunt(blunt(blunt(gullied(-47.0f, 47.0f, -1.5f, 42.0f, 0.30f, (int)env("GS", 60), env("GC", 0.010f),
		[](float x, float t) { return mound(x, t) + 0.5f * fbm(V(x * 0.22f, 0, t * 0.22f), 4, 61); },
		[](float x, float y, float t) { const float s = seam(x, y, t); return soilkind{mix(1.1f, 0.5f, s), mix(env("GA", 1.3f), env("GB", 5.5f), step01(0.30f, 0.55f, s)) * (1.0f + 0.4f * gn(V(x * 0.15f, y * 0.15f, t * 0.15f), 69)), 0.03f, env("GN", 0.6f)}; },
		[](float x, float t) { return t < 0.0f; }), 14, 0.7f), 7, 0.4f), 4, 0.3f);
	return g;
}
static float smooth(float x, float t) { const float e = 0.30f; return 0.36f * LAND().at(x, t) + 0.16f * (LAND().at(x + e, t) + LAND().at(x - e, t) + LAND().at(x, t + e) + LAND().at(x, t - e)); }        // 陡壁上格子的横纹抹掉
static float bush(float x, float t) {                           // 矮树林：缓的地方才长，大大小小挤着，有的地方秃着
	const float e = 0.6f, sl = std::hypot(LAND().at(x + e, t) - LAND().at(x - e, t), LAND().at(x, t + e) - LAND().at(x, t - e)) / (2 * e), on = step01(3.0f, 1.2f, sl) * step01(-0.22f, 0.22f, gn(V(x * 0.13f, 2, t * 0.13f), 81) + 0.35f * gn(V(x * 0.4f, 2, t * 0.4f), 82)); if (on < 0.02f) return 0;
	const float wx = x + 0.30f * gn(V(x * 1.3f, 0, t * 1.3f), 86), wt = t + 0.30f * gn(V(x * 1.3f, 5, t * 1.3f), 87); float o = 0;
	static const float C[3][3] = {{2.1f, 1.25f, 0.45f}, {1.2f, 0.85f, 0.75f}, {0.65f, 0.50f, 0.9f}};        // 树多大、多高、几成的格子里有
	for (int k = 0; k < 3; k++) { const cell a = worley(V(wx / C[k][0], 0.5f, wt / C[k][0]), 83 + k, 0.95f); if (rnd(mixh(a.id + 7)) > C[k][2]) continue; const float r = a.f1 / 0.60f; if (r < 1) o = std::fmax(o, C[k][1] * (0.45f + 0.75f * rnd(mixh(a.id + 3))) * std::pow(1.0f - r * r, 0.65f)); }
	return on * o * (1.0f + 0.30f * gn(V(x * 2.6f, 0, t * 2.6f), 88));
}
static float land(float x, float t) { return smooth(x, t) + bush(x, t); }
#define LAND_HALF 46.5f
#define LAND_T0 -0.9f
#define LAND_T1 40.5f
#define LAND_K 5.0f
static float base(v3 p) {
	const float t = -p.z; return smax(smax((p.y - land(p.x, t)) * 0.45f, std::fabs(p.x) - 46.4f, 0.3f), -40.4f - p.z, 0.3f);
}
static float fresh(v3 p) { return 0.0f; }
#define LULL(p) V(0.30f, 0.15f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 24.0f, V(30.0f, 5.0f, 0), V(28.0f, 5.0f, 0), V(32.0f, 5.0f, 0), 6.0f, 14.0f, 2.2f, 0.60f, 0.34f); return c; }
extern "C" void prepare() {
	SHUT = 0.40f; EDGE = 0.0f; SLIM = 0.9f;
	hew(BOX, {0.36f, 0.16f, 2.4f, 12, 0.0032f, 0.9f, 12.0f}, base, [](v3 p, v3 n) { return n.y > -0.25f ? 0.5f : 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 3.0f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.95f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
// 主美定的：山脊只许比山身亮一点点，不然缩小了一看是积雪。照得到光的地方颜色压深，细脊压得最狠，只有最上头三分之一放松些
static float unsnow(v3 p, float top) {
	const float lit = step01(-0.05f, 0.25f, dot(G.up(p, 0.14f), SUN)), broad = step01(0.0f, 0.40f, dot(MID.up(p, 2.2f), SUN)), high = step01(0.52f * top, 0.80f * top, p.y);
	return mix(1.0f, mix(0.12f, mix(0.24f, 0.55f, high), broad), lit);
}
static float tint(v3 p) {                                    // 隔着雾看：崖是浅的，树丛是黑的；朝左深
	const float t = -p.z, b = bush(p.x, t); const v3 n = MID.up(p, 0.9f);
	return unsnow(p, 27.0f) * (1.0f - 0.35f * step01(0.10f, 0.65f, -n.x)) * mix(1.0f, 0.30f, step01(0.05f, 0.35f, b)) * mix(0.55f, 1.0f, step01(-0.5f, 0.3f, jut(G, p, 1.6f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

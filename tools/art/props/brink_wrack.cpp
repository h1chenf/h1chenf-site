// 路沿底下水边上，捌：发大水从上头冲下来的烂枝碎草，水退了搁在路脚，搅成一长溜。一根剥光了皮的大树杈斜着横在当中，别的都是让它拦下来的；大多顺着水躺着，几根别在里头翘起来。缝里塞满了泥和烂叶子。
// 谁做的：水。去年一场，今年又一场，底下的都沤黑了，上头的还是白的。
// 影子：贴着水面一溜乱糟糟的黑，左边一大堆，右边一小堆，当中一根斜线从路根扎进水里；三四根细枝往外支着，长短不齐。
#define VERGE_TOP 0.06f
#define VERGE_LEN 5.4f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.65f}}
static const int VAR = 111;
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
struct heap { float x, z, a, b, top; int n; };                        // 几堆：正中、半长半宽、堆多高、几根
static const heap H[] = {{1.70f, 1.32f, 0.98f, 0.30f, 0.190f, 30}, {3.62f, 1.46f, 0.62f, 0.24f, 0.115f, 16}, {0.60f, 1.66f, 0.32f, 0.16f, 0.050f, 6}, {4.72f, 1.90f, 0.34f, 0.15f, 0.040f, 5}};
static float under(float x, float z) { float m = 0; for (const heap& h : H) m = std::fmax(m, h.top * step01(1.25f, 0.20f, std::hypot((x - h.x) / h.a, (z - h.z + 0.10f) / (h.b + 0.10f)) + 0.22f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 11101))); return m; }          // 枝子底下那坨泥
static float LAND(float x, float z, float y) { return std::fmax(y, mix(-0.365f, -0.62f, step01(1.35f, 2.45f, z + 0.30f * gn(V(x * 0.9f, 0.5f, 0.5f), 11102))) + 0.62f * under(x, z)) + 0.020f * gn(V(x * 2.7f, 0.5f, z * 2.7f), 11103) + 0.008f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 11104); }
static std::vector<v3> STICK[96]; static std::vector<strand> TANGLE;
static bool snarl() {
	int n = 0; const auto put = [&](std::vector<v3> q, float a, float b) { STICK[n] = q; TANGLE.push_back({STICK[n].data(), (int)STICK[n].size(), a, b, 11, 11 + n}); n++; };
	put({V(2.060f, -0.232f, 1.500f), V(2.330f, -0.155f, 1.560f), V(2.540f, -0.080f, 1.680f), V(2.830f, -0.052f, 1.740f)}, 0.038f, 0.012f); put({V(2.360f, -0.145f, 1.575f), V(2.590f, -0.160f, 1.690f), V(2.930f, -0.128f, 1.840f)}, 0.018f, 0.008f);          // 它的岔
	put({V(1.320f, -0.170f, 1.310f), V(1.120f, -0.085f, 1.360f), V(0.840f, -0.062f, 1.470f)}, 0.030f, 0.011f);
	int s = 0;
	for (const heap& h : H) for (int i = 0; i < h.n; i++) {
		s++; const float t = 6.28f * rnd1(s, 11110), r = std::sqrt(rnd1(s, 11111)), x = h.x + h.a * r * std::cos(t), z = std::fmax(h.z + h.b * r * std::sin(t), 1.05f), lift = h.top * (1.0f - 0.75f * r * r) * (0.25f + 0.75f * i / (float)h.n);
		const float l = 0.26f + 0.72f * std::pow(rnd1(s, 11112), 1.5f), yaw = 0.62f * (rnd1(s, 11113) + rnd1(s, 11114) - 1.0f) * 1.3f + (rnd1(s, 11115) < 0.22f ? 1.1f : 0.0f) - 0.18f, tip = 0.26f * (rnd1(s, 11116) - 0.42f) + (rnd1(s, 11117) < 0.10f ? 0.34f : 0.0f), y = -0.300f + lift;
		const v3 d = V(std::cos(yaw) * std::cos(tip), std::sin(tip), std::sin(yaw) * std::cos(tip)) * (rnd1(s, 11118) < 0.5f ? 1.0f : -1.0f), side = V(-std::sin(yaw), 0, std::cos(yaw)); const float b = 0.10f * l * (rnd1(s, 11119) - 0.5f) * 2.0f, c = 0.05f * l * (rnd1(s, 11120) - 0.5f) * 2.0f, r0 = 0.0095f + 0.021f * std::pow(rnd1(s, 11121), 2.0f);
		v3 A = V(x, y, z) - d * (0.5f * l), B = V(x, y + c, z) - d * (0.14f * l) + side * b, C = V(x, y + c, z) + d * (0.20f * l) + side * (0.6f * b), D = V(x, y, z) + d * (0.5f * l); A.z = std::fmax(A.z, 1.03f); D.z = std::fmax(D.z, 1.03f);
		put({A, B, C, D}, r0, 0.0070f + 0.25f * r0);
	}
	string_up(TANGLE.data(), (int)TANGLE.size(), 0.28f); return true;
}
static const bool STRUNG = snarl();
static const float STONE_LIT = 0.62f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return step01(0.34f, 0.12f, std::fabs((z - 1.42f) - 0.28f * (x - 2.1f))); }
static float SPARED(float, float) { return 0.4f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float u = under(x, z); m.sod = -0.5f; m.grit = -0.15f; m.litter = 0.10f + 1.6f * u; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(1.020f, -0.330f, 1.560f), V(0.150f, 0.095f, 0.110f), 0.40f, 0.10f, -0.12f, 11150, 0.80f, 2, 0, 0.78f, 0, 0, 0.0f, 0.0f});          // 当初绊住大树杈的石头
	crumbs(q, 22, 11160, 0.4f, 5.0f, 1.05f, 2.0f, 0.012f, 0.030f, [](float x, float z) { return set_on(x, z) > -0.40f ? 1.0f : 0.0f; });
}
// 三根粗的：拦住大伙儿的那根，两头都是撕断的；右边那堆里一根；当中一截断茬
static const float RINGW = 0.011f, RELIEF = 0.0060f;
static const knot KNOT[] = {{0.86f, 60.0f, 0.030f}, {1.46f, 100.0f, 0.034f}, {2.20f, 80.0f, 0.022f}, {10.70f, 90.0f, 0.020f}};
static const split SPLIT[] = {{82.0f, 0.02f, 1.30f, 0.0085f, 0.045f, 1}, {96.0f, 1.90f, 2.70f, 0.0075f, 0.035f, 2}, {88.0f, 10.02f, 11.00f, 0.0065f, 0.026f, 3}};
#define GIRTH(i, u, q) (1.12f - 0.42f * (u) + 0.08f * gn(V((u) * 3.1f, (i) * 1.7f, 0.5f), 11130) + 0.16f * bell((u) - 0.50f, 0.035f) * ((i) == 0))
#define GIRTH_MOST 1.35f
#include "beams.hpp"
const beam BEAM[] = {
	{V(0.800f, -0.146f, 1.180f), V(3.500f, -0.374f, 1.880f), 0.088f, 0.084f, 0.4f, 11141, 1.0f, 0.030f, 3, 3, 0.150f, 0.120f, 1.00f, 0.12f},
	{V(3.020f, -0.252f, 1.280f), V(4.880f, -0.322f, 1.740f), 0.050f, 0.048f, 1.3f, 11142, 1.0f, -0.022f, 3, 2, 0.090f, 0.050f, 0.80f, 0.22f},
	{V(1.960f, -0.268f, 1.740f), V(2.640f, -0.300f, 1.600f), 0.044f, 0.042f, 2.2f, 11143, 1.0f, 0.0f, 3, 3, 0.080f, 0.070f, 0.62f, 0.34f},
};
const int NBM = sizeof(BEAM) / sizeof(BEAM[0]);
const slot SLOT[] = {{0, 0, 0, 0, 0, 0, 0}};
const int NSL = 0;
static const bool SET = pose();
static float soil_near(v3 p) { return p.y - SEA; }          // 水面上下的地方发黑、烂
static float trodden(v3) { return 0.0f; }
static float extra(v3 p, int* k) { int w; const float b = beams(p, &w), c = cords(p).d; *k = b < c ? 20 + std::max(w, 0) : 11; return std::fmin(b, c); }
static float extra_skin(v3 p, float d, int k) { if (k >= 20) return beam_skin(p, d, k - 20, G.up(p, 0.010f)); on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k >= 20) { LEANING = 0.26f * step01(0.55f, 0.95f, n.y); return beam_paint(p, n, flow, cave, edge, k - 20); }
	on_cord o = cords(p); if (o.which < 0) return {V(0.05f, 0.046f, 0.040f), 0.9f, 0.5f}; Paint c = bark_paint(p, o, cave, edge);
	const float pale = 0.55f + 0.75f * rnd1(o.which, 11170), low = step01(0.10f, 0.0f, p.y - SEA), on = mix(0.55f, 1.0f, BRIGHT(p.x, p.z)); c.alb = c.alb * (pale * on * mix(1.0f, 0.50f, low)); c.rough = std::fmax(c.rough, 0.80f); return c;          // 上头的白，底下的沤黑了
}
#include "verge_skin.hpp"

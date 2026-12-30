// 泥里爬上来的石阶：下半截年年让水泡着，底下几级埋在一舌泥里，只剩石头的棱角露在外头；越往上泥越薄，退到踏步的墙角里去。四米升两米。
// 谁做的：早年摆渡的人，一级两三块条石对着接，头没找齐。怎么坏的：没坏，是给埋了。水退一回留一道印子，一根漂来的木头横着搁在那儿，再没人挪。
// 看点：左下一大片滑溜溜的泥，石头的角一个一个从里头冒出来；往右上越来越干净；石头脸上几道平平的退水印。水面归房间放，离左头的路面高 0.4 到 0.6 米正好。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define ROUND
#include "strand.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 2.44f}};
static const int VAR = 34;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.41f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.56f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 十一级：立面在哪儿、踏面多高、前后两块在哪儿对接、朝镜头的头伸到哪儿
static const int NS = 11;
static const float ST[NS][4] = {{0.395f, 0.172f,  0.12f, 0.985f}, {0.690f, 0.360f, -0.18f, 1.060f}, {0.985f, 0.530f,  0.30f, 0.940f}, {1.290f, 0.722f, -0.05f, 1.080f}, {1.575f, 0.894f,  0.22f, 0.965f}, {1.880f, 1.086f, -0.26f, 1.030f},
	{2.170f, 1.262f,  0.08f, 0.925f}, {2.480f, 1.450f,  0.34f, 1.045f}, {2.765f, 1.622f, -0.14f, 0.960f}, {3.075f, 1.812f,  0.18f, 1.015f}, {3.365f, 1.992f, -0.08f, 0.975f}};
static std::vector<block> make() {
	std::vector<block> q; int id = 300;
	for (int i = 0; i < NS; i++) for (int k = 0; k < 2; k++) {
		const float x0 = ST[i][0] + (k ? 0.012f : 0.0f) * (rnd1(i, 1701) - 0.5f), w = 0.435f + 0.05f * rnd1(i * 2 + k, 1702), z0 = k ? -0.985f + 0.04f * rnd1(i, 1703) : ST[i][2] + 0.006f, z1 = k ? ST[i][2] - 0.006f : ST[i][3], hy = 0.092f + 0.016f * rnd1(i * 2 + k, 1704);
		const float y = ST[i][1] + (k ? -0.012f * rnd1(i, 1705) : 0.0f) - hy;
		q.push_back({V(x0 + 0.5f * w, y, 0.5f * (z0 + z1)), V(0.5f * w, hy, 0.5f * (z1 - z0)), 0.036f * (rnd1(i * 2 + k, 1706) - 0.5f), 0.018f + 0.02f * rnd1(i * 2 + k, 1707), 0.020f * (rnd1(i * 2 + k, 1708) - 0.5f), id++, 0.34f + 0.20f * rnd1(i * 2 + k, 1709), rnd1(i * 2 + k, 1710) < 0.55f ? 1 : 2, 0, 0.86f + 0.30f * rnd1(i * 2 + k, 1711), k ? 0.010f : 0.022f, k ? 0.0f : 0.03f + 0.05f * rnd1(i, 1712), 0.014f, 0});
	}
	// 踏步底下垫着的毛石，往上才看得见
	const float F[9][8] = {{2.340f, 1.010f, 0.740f, 0.235f, 0.130f, 0.210f, 0.18f, 0.22f}, {2.720f, 1.230f, 0.715f, 0.190f, 0.120f, 0.200f, -0.20f, 0.36f}, {3.100f, 1.420f, 0.750f, 0.240f, 0.140f, 0.210f, 0.10f, 0.18f}, {3.480f, 1.640f, 0.730f, 0.180f, 0.120f, 0.190f, -0.12f, 0.30f},
		{2.520f, 0.790f, 0.950f, 0.250f, 0.105f, 0.180f, 0.24f, 0.26f}, {3.020f, 1.150f, 0.930f, 0.280f, 0.115f, 0.190f, -0.10f, 0.40f}, {3.420f, 1.370f, 0.960f, 0.200f, 0.100f, 0.170f, 0.30f, 0.16f}, {1.960f, 0.620f, 0.860f, 0.210f, 0.120f, 0.180f, 0.05f, 0.30f}, {3.300f, 1.060f, 1.240f, 0.110f, 0.065f, 0.085f, 0.70f, 0.20f}};
	for (int i = 0; i < 9; i++) q.push_back({V(F[i][0], F[i][1], F[i][2]), V(F[i][3], F[i][4], F[i][5]), F[i][6], 0.08f * rnd1(i, 1721), F[i][7], id++, 0.90f, 2, 0, 0.46f + 0.12f * rnd1(i, 1722), 0, 0, 0.018f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size(), TREADS = 2 * NS;
static inline float up_to(float x) { return clampf((x - R0) / (R1 - R0), 0.0f, 1.0f) * RISE; }
// 泥面有多高。nose = 踏步的棱连起来那条斜线。踏步上：左边快漫过棱了，往右一点一点退到墙角里；人走的那一道让脚带走一些。前头：一道往镜头淌下去的泥坡
static float silt_top(float x, float z) {
	const float nose = up_to(x) + 0.152f, lump = 0.058f * gn(V(x * 1.7f, 0.5f, z * 1.4f), 1731) + 0.026f * gn(V(x * 4.6f, 0.5f, z * 4.2f), 1732) + 0.007f * gn(V(x * 15.0f, 0.5f, z * 15.0f), 1733), ends = 0.60f * step01(0.62f, 0.16f, x);
	const float on = nose - 0.066f + lump - 0.128f * step01(1.70f, 2.75f, x) - 0.080f * step01(2.50f, 3.00f, x) - 0.045f * bell(z - 0.04f, 0.26f) - ends + 0.03f * step01(-0.5f, -0.9f, z);
	const float t = z - 0.80f - 0.12f * gn(V(x * 1.4f, 0.5f, 2.5f), 1734), out = std::fmax(z - 1.98f - 0.16f * gn(V(x * 1.9f, 0.5f, 6.5f), 1737) + 0.30f * step01(1.9f, 2.9f, x), 0.0f), fall = (t > 0 ? 0.24f * t + 0.16f * t * t : 0.0f) + 2.6f * out + 4.0f * out * out;          // 先缓缓地淌出去，到水底下才陡
	const float gut = 0.030f * step01(0.05f, 0.45f, gn(V(x * 6.5f + 1.2f * gn(V(z * 2.2f, 0.5f, 0.5f), 1736), 0.5f, z * 1.1f), 1735)) * step01(0.95f, 1.20f, z);        // 泥坡上水淌出来的小沟
	const float front = nose - 0.080f + 1.3f * lump - 0.46f * step01(1.75f, 2.95f, x) - 0.42f * step01(2.6f, 3.3f, x) - ends - fall - gut;
	return mix(on, front, step01(0.74f, 0.98f, z));
}
static float silt(v3 p) { return (p.y - silt_top(p.x, p.z)) * 0.72f; }

static const float RINGW = 0.018f, RELIEF = 0.0060f;
static const knot KNOT[] = {{0.62f, 40.0f, 0.034f}, {1.18f, 95.0f, 0.040f}, {1.52f, 15.0f, 0.028f}, {10.42f, 60.0f, 0.016f}};
static const split SPLIT[] = {{ 80.0f, 0.15f, 1.20f, 0.0100f, 0.060f, 1}, {112.0f, 0.75f, 1.65f, 0.0080f, 0.050f, 2}, {20.0f, 0.40f, 1.60f, 0.0070f, 0.050f, 3}};
#include "beams.hpp"
const beam BEAM[] = {
	{V(1.420f, 0.630f, 1.420f), V(3.020f, 1.220f, 1.160f), 0.092f, 0.086f, 0.200f, 41, 1.00f, 0.020f, 2, 3, 0.07f, 0.090f, 1.20f, 0.30f},             // 漂来的一根，左头扎在泥里，右头撕断了
	{V(2.020f, 0.700f, 1.440f), V(2.420f, 1.370f, 1.020f), 0.034f, 0.032f, 0.600f, 42, 1.00f, 0.000f, 3, 2, 0.05f, 0.030f, 1.10f, 0.20f},             // 一根枝子，跟它别着
};
const int NBM = 2;
const slot SLOT[] = {{-1, 0, 0, 0, 0, 0, 0}};
const int NSL = 1;
static const bool SET = pose();
// 卡在踏步墙角里的细枝子
static const v3 T1[] = {V(1.86f, 0.925f, 0.93f), V(1.845f, 0.930f, 0.62f), V(1.862f, 0.922f, 0.30f)}, T2[] = {V(2.13f, 1.110f, 0.98f), V(2.150f, 1.125f, 0.70f), V(2.10f, 1.118f, 0.46f)}, T3[] = {V(1.70f, 0.915f, 0.97f), V(1.80f, 0.940f, 0.80f), V(1.86f, 0.965f, 0.52f)}, T4[] = {V(2.44f, 1.290f, 0.90f), V(2.455f, 1.282f, 0.66f), V(2.43f, 1.290f, 0.50f)};
static const strand STRAND[] = {{T1, 3, 0.0115f, 0.006f, 11, 11}, {T2, 3, 0.0090f, 0.005f, 11, 12}, {T3, 3, 0.0075f, 0.004f, 11, 13}, {T4, 3, 0.0085f, 0.004f, 11, 14}};
static const bool STRUNG = (string_up(STRAND, 4), true);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) {
	int w; float d = beams(p, &w); *k = 20 + std::max(w, 0);
	const on_cord o = cords(p); if (o.d < d) { d = o.d; *k = 10; }
	const float m = silt(p); if (m < d) { d = m; *k = 40; } return d;
}
#define PLUG 0.24f
#define GULLY 0.45f
#include "way.hpp"
static float soil_near(v3 p) { return std::fmin(earth(p), silt(p)); }
static float trodden(v3) { return 0.0f; }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.10f, 0.50f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 2.70f, 0.026f, 1.60f, 1.20f, 1}, {1, 3.30f, 0.020f, 1.96f, 1.62f, 2}};
#define OTHER_SKIN
static float mud_skin_(v3 p, float d) {                                  // 泥是滑的：一层一层漫上来的细棱，零星几个水泡破了的小坑
	const float up = step01(0.95f, 0.70f, p.y);
	d += 0.0016f * std::fabs(gn(V(p.x * 3.0f, p.y * 60.0f, p.z * 3.0f), 1741)) + 0.0022f * gn(p * 34.0f, 1742) * mix(1.0f, 0.5f, up) + 0.0008f * gn(p * 120.0f, 1743);
	const cell c = worley(p * 26.0f, 1744); if (rnd(c.id) < 0.10f) d += 0.0035f * step01(0.26f, 0.14f, c.f1);
	return d;
}
static float extra_skin(v3 p, float d, int k) {
	if (k == 40) return mud_skin_(p, d);
	if (k == 10) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
	return beam_skin(p, d, k - 20, G.up(p, 0.010f));
}
static Paint mud_paint(v3 p, float cave, float edge) {
	const float lv = p.y + 0.10f * gn(V(p.x * 1.6f, 0.5f, p.z * 1.6f), 1751), wet = step01(1.20f, 0.72f, lv) * mix(0.75f, 1.0f, step01(-0.2f, 0.2f, gn(p * 5.0f, 1752)));
	const float t = 0.066f * (1.0f + 0.30f * fbm(p * 5.0f, 3, 1753) + 0.16f * gn(p * 44.0f, 1754) + 0.3f * edge) * mix(1.0f, 0.5f, cave) * mix(1.75f, 1.0f, wet);
	return {V(1.08f, 1.0f, 0.88f) * t, mix(0.88f, 0.46f, wet), mix(0.30f, 0.85f, wet)};
}
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int k) {
	if (k == 40) { LEANING = 0.10f * step01(0.80f, 0.97f, n.y); return mud_paint(p, cave, edge); }          // 泥面留一点天光，不然台阶脚下一团黑，看不出是泥
	if (k == 10) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
	return beam_paint(p, n, flow, cave, edge, k - 20);
}
// 退水的印子：水停过的那几道高低上，石头脸上留着一道细泥，上沿齐，往下化掉；最底下那道以下一直是湿的、黑的
static void lines(v3 p, v3 n, Paint& c);
#define LAST_COAT(p, n, c) lines(p, n, c)
#include "stonework.hpp"
static void lines(v3 p, v3 n, Paint& c) {
	if (AT.kind == 40 || AT.kind == 0) return;
	static const float L[4][3] = {{0.812f, 1.0f, 0.10f}, {0.985f, 0.8f, 0.085f}, {1.172f, 0.6f, 0.07f}, {1.436f, 0.35f, 0.05f}};      // 多高、多重、往下化多宽
	const float y = p.y + 0.010f * gn(V(p.x * 2.0f, 0.5f, p.z * 2.0f), 1761) + 0.004f * gn(p * V(11.0f, 0.0f, 11.0f) + V(0, 0.5f, 0), 1762), side = step01(0.75f, 0.35f, n.y), clean = 1.0f - 0.7f * foot_worn(p) * step01(0.6f, 0.9f, n.y);
	float got = 0.0f;
	for (int i = 0; i < 4; i++) { const float t = L[i][0] - y; if (t > -0.006f) got = std::fmax(got, L[i][1] * step01(-0.006f, 0.002f, t) * std::exp(-std::fmax(t, 0.0f) / L[i][2]) * step01(-0.45f, 0.10f, gn(V(p.x * 1.9f, i * 3.0f, p.z * 1.9f), 1763))); }
	const float film = got * mix(0.45f, 1.0f, side) * clean, soak = step01(0.90f, 0.70f, y) * clean;
	c.alb = mix(c.alb * mix(1.0f, 0.58f, soak), V(0.255f, 0.238f, 0.205f) * (1.0f + 0.25f * gn(p * 50.0f, 1764)), 0.62f * film); c.rough = mix(mix(c.rough, 0.44f, 0.7f * soak), 0.90f, 0.7f * film); c.damp = mix(std::fmax(c.damp, 0.85f * soak), 0.25f, 0.6f * film);
}
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < TREADS ? AT.e.y - BLOCK[AT.id].half.y : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(ramp(p.x) - 0.32f - 0.170f * (p.z + 1.1f), 0.30f) - p.y);
	}
}

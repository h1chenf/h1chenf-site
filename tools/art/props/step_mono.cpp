// 独石梯：崖上掉下来的一整条长石板，斜着搭在坎上，有人就着它的背凿了十一个踏脚的缺口。四米升两米。
// 怎么来的：石板掉下来的时候正砸在一块石头上，从当中折了，下半截陡、上半截缓，折的地方朝天张着一道口子。
// 看点：朝镜头这一面是一整条斜的石板边，上沿是一口一口的缺口，靠里还留着没凿到的原来的板面；板底下是空的，黑，几块石头露个头。
#define TAME
#include "core.hpp"
#include "block.hpp"
#include "strand.hpp"
static const float LEN = 4.0f, RISE = 2.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -0.74f, -1.16f}, {4.04f, 2.34f, 1.74f}};
static const int VAR = 31;
static const float CELL = 0.0064f;
static const slab S[] = {
	{0.02f, 0.40f, -0.12f, 0.99f, 0.150f,  0.004f, 0.012f, -0.008f,  0.00f, 0.03f},
	{3.70f, 3.99f, -0.14f, 1.02f, 0.160f, RISE + 0.002f, 0.012f, 0.008f, 0.02f, 0.00f},
	{0.36f, 0.56f, -1.02f, -0.16f, 0.150f, -0.004f, -0.008f, 0.004f, 0.03f, 0.00f},
	{3.72f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
// 十一级：立面在哪儿、踏面多高。下半截六级陡，上半截五级缓；凿的时候没拿尺子
static const int NS = 11;
static const float SX[NS] = {0.385f, 0.690f, 0.965f, 1.285f, 1.560f, 1.880f, 2.285f, 2.600f, 2.955f, 3.260f, 3.590f};
static const float SY[NS] = {0.160f, 0.372f, 0.566f, 0.778f, 0.972f, 1.186f, 1.372f, 1.545f, 1.735f, 1.878f, 2.000f};
static const v3 KNEE = {2.215f, 1.290f, 0.0f};                             // 折断的地方，板背上
static const float TH[2] = {0.602f, 0.468f}, THICK[2] = {0.335f, 0.305f};  // 两截各斜多少（弧度）、多厚
static inline float line(float x) { return x < KNEE.x ? KNEE.y + (x - KNEE.x) * std::tan(TH[0]) : KNEE.y + (x - KNEE.x) * std::tan(TH[1]); }
static const block BLOCK[] = {
	// 折断了它的那块石头，和板底下露头的几块
	{V(2.190f, 0.700f, 0.560f), V(0.300f, 0.235f, 0.330f), 0.340f, 0.080f, 0.160f, 61, 0.95f, 3, 0, 0.62f, 0, 0, 0.018f, 0},
	{V(1.290f, 0.115f, 0.640f), V(0.190f, 0.135f, 0.230f), -0.300f, 0.120f, 0.420f, 62, 0.90f, 2, 0, 0.52f, 0, 0, 0.016f, 0},
	{V(3.080f, 1.250f, 0.520f), V(0.250f, 0.165f, 0.250f), 0.200f, 0.050f, 0.500f, 63, 0.95f, 2, 0, 0.50f, 0, 0, 0.018f, 0},
	{V(3.560f, 1.560f, 0.660f), V(0.215f, 0.120f, 0.240f), -0.140f, 0.060f, 0.260f, 64, 0.85f, 1, 0, 0.55f, 0, 0, 0.016f, 0},
	{V(3.420f, 1.360f, 0.860f), V(0.270f, 0.105f, 0.200f), 0.120f, 0.100f, 0.340f, 65, 0.90f, 2, 0, 0.48f, 0, 0, 0.016f, 0},
	{V(0.700f, -0.290f, 0.930f), V(0.180f, 0.095f, 0.150f), 0.500f, 0.120f, 0.200f, 66, 0.90f, 2, 0, 0.55f, 0, 0, 0.014f, 0},
	// 掉进折口里卡住的一块，踩的人垫了垫脚
	{V(2.235f, 1.232f, 0.330f), V(0.062f, 0.052f, 0.110f), 0.250f, 0.080f, 0.300f, 67, 0.80f, 1, 0, 0.90f, 0, 0, 0, 0},
	// 坡脚上的碎石
	{V(1.720f, 0.265f, 1.230f), V(0.130f, 0.070f, 0.100f), 0.600f, 0.200f, 0.500f, 68, 0.80f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(2.720f, 0.890f, 1.180f), V(0.100f, 0.062f, 0.085f), -0.500f, 0.150f, 0.400f, 69, 0.85f, 1, 0, 0.66f, 0, 0, 0, 0},
	{V(1.010f, -0.190f, 1.360f), V(0.075f, 0.050f, 0.060f), 0.900f, 0.100f, 0.300f, 70, 0.85f, 1, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static inline float tread_wear(float z) { return bell(z - 0.10f, 0.50f); }
// 缺口：立面往里一凿，踏面放平。朝镜头那头凿通了，靠里留着原来的板面
static float stairs(v3 p, int* on, float* over) {
	float d = 9.0f, wear = tread_wear(p.z);
	for (int i = 0; i < NS; i++) {
		float rude = std::fmax(SX[i] - p.x, p.y - SY[i]);
		if (rude - 0.07f > d || rude > 0.30f) { if (rude - 0.05f < d) { d = rude - 0.05f; if (on) *on = i; if (over) *over = p.y - SY[i]; } continue; }
		float X = SX[i] + 0.030f * gn(V(p.z * 1.6f, i * 3.1f, 0.5f), 1401) + 0.010f * gn(V(p.z * 6.0f, i * 3.1f, p.y * 6.0f), 1402) - (SY[i] - p.y) * (0.16f + 0.10f * rnd1(i, 1406)) + 0.045f * step01(0.45f, 0.98f, p.z) * (rnd1(i, 1405) - 0.3f);
		float Y = SY[i] + 0.010f * gn(V(p.x * 2.0f, i * 1.7f, p.z * 2.2f), 1403) + 0.006f * gn(V(p.x * 7.0f, i * 1.7f, p.z * 7.0f), 1404) - 0.030f * wear * bell(p.x - SX[i] - 0.10f, 0.15f) - 0.016f * step01(0.55f, 1.0f, p.z) - 0.030f * p.z;
		float v = smax(X - p.x, p.y - Y, 0.012f + 0.032f * wear);
		if (v < d) { d = v; if (on) *on = i; if (over) *over = p.y - Y; }
	}
	return d;
}
static inline void lie(v3 p, int h, float* s, float* n) { const float c = std::cos(TH[h]), q = std::sin(TH[h]), x = p.x - KNEE.x, y = p.y - KNEE.y; *s = c * x + q * y; *n = -q * x + c * y; }
// 折口：两边对得上的一道茬，朝天张开
static inline float snap_at(v3 p) { return (p.x - KNEE.x) * 0.92f + (p.y - KNEE.y) * 0.36f + 0.034f * gn(V(0.3f, p.y * 3.2f, p.z * 2.1f), 1411) + 0.016f * chips(V(p.x * 0.3f, p.y, p.z), 0.12f, 1412) + 0.14f * (p.z - 0.4f) * 0.35f; }
static float mono(v3 p, float* bed_n = nullptr) {
	float best = 9.0f; const float j = snap_at(p);
	const v3 w = p + V(gn(p * 1.4f, 1413), gn(p * 1.4f, 1414), gn(p * 1.4f, 1415)) * 0.040f;
	const float top = stairs(p, nullptr, nullptr);
	for (int h = 0; h < 2; h++) {
		float s, n; lie(w, h, &s, &n);
		const float gap = 0.009f + 0.120f * std::fmax(n + THICK[h] - 0.02f, 0.0f) * 0.5f, broke = (h ? -j : j) + gap;
		const float far = h ? s - 1.72f + 0.10f * gn(V(p.z * 1.6f, 0.5f, n * 3.0f), 1416) : -s - 2.42f;
		float rude = std::fmax(std::fmax(broke, far), std::fmax(std::fmax(n - 0.09f, -n - THICK[h] - 0.10f), std::fmax(p.z - 1.10f, -p.z - 1.12f)));
		if (rude > 0.14f) { best = std::fmin(best, rude - 0.06f); continue; }
		float face = w.z - 0.975f - 0.050f * gn(V(s * 1.1f, h * 3.0f, 0.4f), 1417) + 0.030f * step01(-0.05f, -THICK[h], n) * -1.0f;
		face -= 0.036f * strata(n + 0.010f * gn(p * 3.0f, 1418), V(s, 0, p.z), 0.088f, 1419, 0.70f, 0.14f) + 0.010f * strata(n + 0.03f, V(s, 0, p.z), 0.028f, 1420, 0.35f);
		face += 0.034f * facets(V(s, n * 0.8f, p.z), 0.36f, 1421) + 0.010f * facets(p, 0.13f, 1422);
		{ float e = blocks(V(s, n, p.z * 0.3f), V(0.42f, 0.11f, 0.90f), 1423); face += step01(0.80f, 0.81f, e) * (0.05f + 0.10f * (e - 0.80f) / 0.20f); }      // 顺着层掉了几块
		const float under = -n - THICK[h] + 0.040f * gn(V(s * 1.6f, 0.5f, p.z * 1.4f), 1424) + 0.026f * facets(V(s, 0.3f, p.z), 0.26f, 1425) - 0.050f * step01(0.65f, 0.95f, p.z) * step01(-0.2f, 0.3f, gn(V(s * 1.9f, 0.5f, 0.5f), 1426));
		// 靠里没凿到的板背：比缺口高一点，一道斜着的原面
		const float kept = smax(p.z + 0.735f + 0.05f * gn(V(s * 1.7f, h * 2.0f, 0.5f), 1427), n - 0.045f - 0.018f * gn(V(s * 2.0f, 0.5f, p.z * 2.0f), 1428) - 0.012f * chips(p, 0.16f, 1429), 0.020f);
		float d = smax(std::fmin(top, kept), n - 0.055f, 0.010f);
		d = smax(d, std::fmax(face, -p.z - 1.02f), 0.014f);
		d = smax(d, under, 0.030f);
		d = smax(d, std::fmax(broke, far + 0.02f * chips(p, 0.12f, 1430)), 0.006f);
		d += 0.022f * std::fmax(chips(p, 0.105f, 1431), 0.0f) * step01(-0.10f, 0.0f, std::fmin(top, face) + 0.03f);
		if (d < best) { best = d; if (bed_n) *bed_n = n + h * 3.0f; }
	}
	return best;
}
static float dig(v3 p) { const float y = p.y - (p.x - R0) / (R1 - R0) * RISE; return 0.66f * step01(-0.60f, -0.46f, y) + 0.10f * gn(V(p.x * 1.7f, y * 2.0f, 0.5f), 1433) * step01(-0.62f, -0.5f, y); }
static float cut(v3) { return 9.0f; }
static float extra(v3 p, int* k) { *k = 4; return mono(p); }
#define PLUG 0.30f
#define OWN_PREPARE
#include "way.hpp"
static float torn(v3 p) { return step01(0.030f, 0.012f, std::fabs(snap_at(p)) - 0.03f) * step01(0.03f, -0.02f, mono(p)); }
extern "C" void prepare() {
	if (form_only(base)) return;
	auto mid = [](v3 p) { return step01(0.40f, 0.62f, p.x) * step01(3.72f, 3.58f, p.x); };
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 3.0f);
	std::vector<float> was = G.a;
	no_fins(G, 0.009f);
	knock(G, 520, 0.016f, 0.080f, 1431, [&](v3 p, v3 n) { return mid(p) * (n.y > -0.5f ? 1.0f : 0.3f); });
	soften(G, 2, 0.42f, [&](v3 p) { return 1.0f - 0.7f * torn(p); });
	redistance(G, 5);
	// 雨从踏面沿上淌下来，顺着板边往下，冲得浅
	erode(G, 130000, 220, 0.00009f, 0.014f, 0.24f, 0.45f, 1432, [&](v3 p, v3 n) { return mid(p) * step01(0.5f, 0.7f, p.z) * step01(0.0f, -0.06f, p.y - line(p.x)) * step01(-0.4f, 0.0f, n.y) * (1.0f - 0.8f * torn(p)); });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, 360, 0.010f, 0.045f, 1433, [&](v3 p, v3) { return mid(p) * std::fmax(0.35f, torn(p)); }, true);
	#pragma omp parallel for schedule(static)
	for (int k = 0; k < G.nz; k++) for (int j = 0; j < G.ny; j++) for (int i = 0; i < G.nx; i++) {
		float x = G.o.x + i * G.h, w = step01(0.10f, 0.42f, x) * step01(3.94f, 3.70f, x); float& a = G.a[((size_t)k * G.ny + j) * G.nx + i];
		if (w < 1.0f) a = mix(was[((size_t)k * G.ny + j) * G.nx + i], a, w);
	}
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return tread_wear(p.z); }
static float FRESH(v3 p) { return std::fabs(snap_at(p)) > 0.062f ? 0.0f : 0.45f * torn(p); }          // 离折口远的不用问，问一回很贵
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.62f, 0.030f, 0.97f, 0.46f, 1}, {1, 2.90f, 0.038f, 1.70f, 1.20f, 3}, {1, 0.92f, 0.016f, 0.50f, 0.16f, 4}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static float bedding(v3 p) { float n = 0.0f; mono(p, &n); return n; }
#define ROCK_BED(p) bedding(p)
#define ROCK_LIP(p) (-walk(p))
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind == 3) return AT.id == 6 ? AT.e.y - BLOCK[6].half.y : -0.5f;
	if (AT.kind != 4) return p.y - ramp(p.x);
	float o = 0; int i = 0; stairs(p, &i, &o);
	if (p.z > -0.70f) return o;
	return p.y - line(p.x) - 0.05f > -0.02f ? -0.03f : o;
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.30f - 0.170f * (p.z + 1.1f) - p.y);
	}
}

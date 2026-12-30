// 裂成几瓣的大木头：一截两尺见方的大料，日晒雨淋，从芯子往外裂开六道，裂口一头窄一头宽，越往右张得越开。
// 左头烂在土里，还连成一整块；右头翘着，锯过的断面朝着光，一圈一圈的年轮、一道一道的裂口全在那儿。朝镜头底下那瓣已经整个掉下来，滚在跟前，露出里头劈开的面；肚子底下那瓣也塌了，撑着上头的几瓣。
// 裂口别正对着镜头张开，两颗节疤也别并排：上下两片张着、上头一对黑点，是一条鳄鱼。
// 影子：矮墩墩的一截，右头高高低低几截齐头的方茬，当中透两条光。裂口别一样宽，瓣别往四面张得一样开：张匀了是一朵花、一只手。
#include "core.hpp"
static const box BOX = {{-1.02f, -0.12f, -0.62f}, {1.02f, 1.06f, 0.86f}};
#include "erode.hpp"

static const float PITH[2] = {0.030f, -0.026f};
static const float RINGW = 0.0170f, RELIEF = 0.0058f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
static const knot KNOT[] = {{0.62f, 176.0f, 0.034f}, {1.18f, 14.0f, 0.027f}};
static const split SPLIT[] = {{100.0f, 0.20f, 1.30f, 0.0080f, 0.060f, 1}, {68.0f, 0.55f, 1.62f, 0.0065f, 0.045f, 2}, {200.0f, 0.60f, 1.62f, 0.0070f, 0.050f, 3}, {8.0f, 0.10f, 0.95f, 0.0070f, 0.050f, 4}, {24.0f, 0.70f, 1.62f, 0.0060f, 0.040f, 5}};
#define RINGVARY 0.8f
#include "timber.hpp"

// 整根：左头的正中在哪、往哪边去；a 朝上、b 朝镜头
static const v3 ROOT = {-0.800f, 0.120f, -0.130f};
static const float YAW = 0.500f, UP = 0.290f, LEN = 1.640f, HA = 0.265f, HB = 0.285f;
static v3 T_, A_, B_;
// 掉下来的那瓣：自己的正中在哪、往哪边去；原来朝镜头的那面垫在底下，劈开的两面朝上
static const v3 DOWN = {-0.330f, 0.262f, 0.330f};
static v3 Tf, Af, Bf;
extern "C" void ready() {
	{ float ya = 0.170f, up = -0.035f, ro = 0.30f; Tf = V(std::cos(up) * std::cos(ya), std::sin(up), std::cos(up) * std::sin(ya)); v3 s = norm(cross(Tf, V(0, 1, 0))), n = cross(s, Tf); Af = s * std::cos(ro) + n * std::sin(ro); Bf = n * -std::cos(ro) + s * std::sin(ro); }
	T_ = V(std::cos(UP) * std::cos(YAW), std::sin(UP), std::cos(UP) * std::sin(YAW)); v3 s = norm(cross(T_, V(0, 1, 0))), n = cross(s, T_);
	const float roll = -0.10f; A_ = n * std::cos(roll) + s * std::sin(roll); B_ = s * std::cos(roll) - n * std::sin(roll);
}
// 六瓣：两边裂口朝哪个角度（度，0 朝上、90 朝镜头）；裂口在右头张多宽；整瓣往外挪（a、b）、顺着掉多少；右头比别的长短多少
struct petal { float a0, a1, gap, da, db, end; };
static const petal PT[] = {
	{ -38.0f,   22.0f, 0.016f,  0.012f, -0.006f,  0.000f},
	{  22.0f,   76.0f, 0.030f, -0.020f,  0.055f, -0.040f},
	{  76.0f,  148.0f, 0.020f,  0.000f,  0.000f, -0.190f},
	{ 148.0f,  205.0f, 0.030f, -0.235f,  0.050f,  0.060f},
	{ 205.0f,  268.0f, 0.022f, -0.050f, -0.040f,  0.020f},
	{ 268.0f,  322.0f, 0.014f,  0.004f, -0.018f, -0.015f},
};
static const int NP = 6;
struct place { v3 p; tim q; int k; float d; };
static float petal_d(v3 q, int i, tim* at) {                                                 // q：t、a、b
	const petal& k = PT[i];
	float s = sat((q.x - 0.24f) / (LEN - 0.24f)), open = std::pow(s, 1.55f);
	float a = q.y - k.da * open, b = q.z - k.db * open;                                        // 往外歪了多少，先挪回去
	*at = {q.x, a, b};
	float ha = HA * (1.0f + 0.03f * gn(V(q.x * 1.9f, 0.5f, 0.5f), 12)), hb = HB * (1.0f + 0.03f * gn(V(q.x * 1.7f, 3.5f, 0.5f), 13));
	float d = smax(std::fabs(a) - ha, std::fabs(b) - hb, 0.012f);
	d = smax(d, 0.72f * std::fabs(a) + 0.70f * std::fabs(b) - 0.72f * ha - 0.70f * hb + 0.030f + 0.02f * gn(V(q.x * 2.4f, a > 0 ? 1.5f : 5.5f, b > 0 ? 2.5f : 7.5f), 14), 0.010f);      // 四条棱磨秃了，有的地方啃得多
	if (d < 0.10f) {
		d += 0.0060f * chips(V(q.x * 0.45f, a, b), 0.110f, 5) + 0.0090f * gullies({q.x, a, b});
		// 两边的裂口：从芯子往外直着裂，走着走着歪一点，毛的
		float pa = a - PITH[0], pb = b - PITH[1], gap = k.gap * (0.10f + 0.90f * open);
		for (int e = 0; e < 2; e++) {
			float an = (e ? k.a1 : k.a0) * 0.01745329f + 0.10f * gn(V(q.x * 1.3f, (e ? k.a1 : k.a0) * 0.1f, 0.5f), 15), c = std::cos(an), z = std::sin(an);
			float off = (e ? 1.0f : -1.0f) * (pb * c - pa * z);                                  // 离这道裂口多远（正的在外头）
			off += 0.5f * gap + 0.010f * gn(V(q.x * 4.0f, std::sqrt(pa * pa + pb * pb) * 9.0f, an * 5.0f), 16) + 0.0050f * std::fabs(gn(V(q.x * 5.0f, pa * 70.0f, pb * 70.0f), 17));
			d = smax(d, off, 0.004f);
		}
	}
	d = cracks(d, {q.x, a, b});
	// 右头：老锯口，让雨泡得四边酥了，几瓣进进出出
	float over = q.x - LEN - k.end + 0.006f * gn(V(a * 14.0f, b * 14.0f, i + 0.5f), 18) + 0.05f * a + 0.16f * sqr(std::sqrt(a * a + b * b)) + 0.012f * std::fabs(gn(V(a * 60.0f, b * 60.0f, 0.5f), 19));
	d = smax(d, over, 0.005f);
	if (i == 2) d = smax(d, (0.34f - q.x + 0.8f * spikes(a * 1.4f, b, 0.050f, 0.30f, 21) + 0.4f * spikes(a * 1.4f, b, 0.018f, 0.12f, 22)) * 0.34f, 0.003f);      // 掉下来的那瓣，左头是从根上撕下来的
	return smax(d, -q.x - 0.06f, 0.02f);
}
static const place& where(v3 p) {
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9; o.k = 0; tim q; v3 e = p - ROOT, l = V(dot(e, T_), dot(e, A_), dot(e, B_)), g = p - DOWN, f = V(dot(g, Tf), dot(g, Af), dot(g, Bf));
	auto far = [](v3 v) { return std::fmax(std::fmax(std::fabs(v.y) - 0.52f, std::fabs(v.z) - 0.54f), std::fmax(v.x - 1.80f, -v.x - 0.15f)); };
	float fa = far(l), fb = far(f);
	if (fa > 0.05f) { o.d = fa; o.q = {l.x, l.y, l.z}; }
	else for (int i = 0; i < NP; i++) { if (i == 2) continue; float d = petal_d(l, i, &q); if (d < o.d) { o.d = d; o.k = i; o.q = q; } }
	if (fb > 0.05f) o.d = std::fmin(o.d, fb);
	else { float d = petal_d(f, 2, &q); if (d < o.d) { o.d = d; o.k = 2; o.q = q; } }
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 土：左头埋着的那堆，右边塌下来的那瓣压出来的一溜
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { float a = (p.x - x) / rx, b = (p.z - z) / rz; return std::exp(-a * a - b * b); };
	float y = 0.150f * hill(-0.840f, -0.060f, 0.260f, 0.360f) + 0.055f * hill(0.240f, 0.420f, 0.420f, 0.200f) + 0.050f * hill(0.300f, 0.020f, 0.400f, 0.200f);
	y *= 1.0f + 0.50f * gn(p * V(3.2f, 0, 3.2f), 191);
	float r = std::sqrt(sqr((p.x - 0.02f) / 0.96f) + sqr((p.z - 0.12f) / 0.62f)) + 0.10f * gn(p * V(2.6f, 0, 2.6f), 192);
	y += 0.012f * gn(p * V(8.0f, 0, 8.0f), 193) + 0.005f * gn(p * V(21.0f, 0, 21.0f), 194) - 0.010f - 0.10f * step01(0.70f, 0.98f, r);
	return y > 0.006f ? y : 0.006f + 4.0f * (y - 0.006f);
}
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.78f; }
static float base(v3 p) { return std::fmin(where(p).d, mud_d(p)); }
static bool is_mud(v3 p) { return p.y < 0.34f && mud_d(p) < where(p).d; }
static float damp_at(v3 p, const tim& q) { return std::fmax(0.80f * step01(0.20f, 0.0f, p.y - std::fmax(mud_y(p), 0.0f) + 0.05f * gn(p * 5.0f, 81)), 0.88f * step01(0.24f, 0.02f, q.t)); }
static float raw(v3 p, const tim& q) { (void)p; (void)q; return 0.0f; }
static v3 along(v3 p) { return where(p).k == 2 ? Tf : T_; }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 2.5f);
	knock(G, 260, 0.007f, 0.030f, 12, [](v3 p, v3 n) { return is_mud(p) ? 0.0f : step01(-0.04f, 0.06f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f); }, false, 1.0f, along);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G, 0.006f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#define MUD_WET 0.25f
#define MUD_SLICK 0.66f
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_mud(p) ? mud_skin(p, d) : wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"

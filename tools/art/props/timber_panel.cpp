// 一角破板：四块厚板让两条横档连着，是从什么大东西上撕下来的一角。看不出原来是门、是舱盖还是台面。
// 坡上淌下来的泥把它往左推歪了，四块板的脚都埋在泥里，底下那条横档的头也扎进了泥里，斜斜地撑着。
// 板头长短不齐：一块撕成长茬，一块烂成月牙，一块锯平的最长，当中一块只剩半截，露着后头的雾，断下来的那头就趴在跟前。板缝里透光。
#include "core.hpp"
static const box BOX = {{-1.20f, -0.14f, -0.60f}, {1.16f, 1.62f, 0.74f}};
#include "erode.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.017f, RELIEF = 0.0052f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);
// 每块板的 t 从 4*i 数起；第 4 号是掉下来那头，第 5、6 号是横档
static const knot KNOT[] = {{0.86f, 86.0f, 0.024f}, {4.40f, 95.0f, 0.020f}, {8.30f, 82.0f, 0.027f}, {12.92f, 92.0f, 0.021f}, {12.30f, 78.0f, 0.016f}, {20.62f, 90.0f, 0.016f}, {16.40f, 88.0f, 0.019f}};
static const split SPLIT[] = {                                                      // 角度都算过，裂在板面当中，别贴着板边走（会把边啃掉）
	{ -14.0f, 0.30f, 1.22f, 0.0065f, 0.040f, 1}, {150.0f, 3.98f, 4.58f, 0.0075f, 0.042f, 4}, {118.0f, 4.20f, 4.66f, 0.0055f, 0.034f, 3}, {50.0f, 7.90f, 8.90f, 0.0070f, 0.042f, 5},
	{-160.0f, 11.90f, 13.20f, 0.0072f, 0.046f, 6}, {158.0f, 12.50f, 13.46f, 0.0060f, 0.038f, 7}, {-30.0f, 20.00f, 20.62f, 0.0055f, 0.026f, 8}, {150.0f, 16.10f, 16.52f, 0.0065f, 0.040f, 9},
};
#include "timber.hpp"

// 整片的坐标：u 顺着板长（往左上），v 横着跨过几块板（往右上），w 是厚（朝镜头）。整片往左倒了三十四度，顶往后仰
static v3 O_, U_, V_, W_, O2_, U2_, V2_, W2_;
static void lay(float lean, float back, float yaw, v3& u, v3& v, v3& w) {
	u = V(-std::sin(lean), std::cos(lean), 0); v = V(std::cos(lean), std::sin(lean), 0); w = V(0, 0, 1);
	auto tip = [&](v3 a) { float c = std::cos(back), s = std::sin(back); a = V(a.x, c * a.y + s * a.z, -s * a.y + c * a.z); c = std::cos(yaw); s = std::sin(yaw); return V(c * a.x + s * a.z, a.y, -s * a.x + c * a.z); };
	u = tip(u); v = tip(v); w = tip(w);
}
static void setup() {
	lay(0.60f, 0.20f, -0.16f, U_, V_, W_);
	O_ = V(0.170f, 0.000f, 0.02f);
	lay(1.18f, 1.36f, 0.10f, U2_, V2_, W2_);                                          // 掉下来的那头：面朝天趴着，一边压在泥沿上
	O2_ = V(-0.270f, 0.038f, 0.36f);
}
static inline v3 sheet(v3 p) { v3 e = p - O_; return V(dot(e, U_), dot(e, V_), dot(e, W_)); }
static inline v3 loose(v3 p) { v3 e = p - O2_; return V(dot(e, U2_), dot(e, V2_), dot(e, W2_)); }
// 板：横着从哪儿到哪儿、多厚、底下到哪儿、上头到哪儿、顶上什么样（0 锯平，1 撕成长茬，2 烂成月牙，3 齐着折断）、翘不翘
struct plank { float v0, v1, h, u0, u1; int top; float cup, slip; float pa, pb, fan; };       // fan：钉子松了，越往上越往外撇
static const plank PL[] = {
	{-0.500f, -0.292f, 0.0210f, -0.02f, 1.300f, 1,  0.012f,  0.000f,  0.120f, -0.030f, -0.045f},
	{-0.283f, -0.010f, 0.0225f, -0.16f, 0.660f, 3, -0.010f, -0.006f, -0.080f,  0.060f, -0.012f},
	{ 0.004f,  0.222f, 0.0200f, -0.36f, 1.060f, 2,  0.014f,  0.004f,  0.060f,  0.110f, -0.026f},
	{ 0.236f,  0.500f, 0.0220f, -0.54f, 1.440f, 0, -0.008f,  0.000f, -0.140f, -0.020f,  0.010f},
	{-0.137f,  0.137f, 0.0225f,  0.00f, 0.500f, 0, -0.010f, -0.006f, -0.080f,  0.060f, 0.0f},
};
static float plank_d(v3 s, int i, tim* at) {
	const plank& k = PL[i];
	float mid = 0.5f * (k.v0 + k.v1), half = 0.5f * (k.v1 - k.v0), u = s.x, v = s.y - mid - k.fan * u - k.slip * std::sin(u * 2.0f), w = s.z - k.cup * (sqr(v / half) - 0.4f) - 0.010f * std::sin(u * 1.7f + i * 1.3f) * step01(0.2f, 1.2f, u);
	*at = {u + 4.0f * i, w + k.pa, v + k.pb};
	if (std::fabs(v) > half + 0.12f || std::fabs(w) > 0.14f) return 0.10f + 0.5f * std::fmax(std::fabs(v) - half - 0.12f, std::fabs(w) - 0.14f);
	float t = u + 4.0f * i, e = half * (1.0f + 0.02f * gn(V(t * 2.2f, 0.5f, 0.5f), 1)) + 0.005f * gn(V(t * 5.0f, v > 0 ? 3.5f : 7.5f, w * 9.0f), 2), h = k.h * (1.0f + 0.07f * gn(V(t * 2.3f, v * 4.0f, 0.5f), 3));
	float d = smax(std::fabs(v) - e, std::fabs(w) - h, 0.006f);
	d += 0.0050f * chips(V(t * 0.45f, v, w), 0.085f, 4) + 0.0060f * gullies({t, w, v});
	d = cracks(d, {t, w, v});
	float top;
	if (k.top == 0) top = u - k.u1 - 0.05f * v - 0.004f * gn(V(v * 14.0f, w * 14.0f, 0.5f), 5);
	else if (k.top == 1) top = (u - k.u1 + 0.10f + 0.9f * std::fabs(v + 0.05f) - spikes(w * 1.4f, v, 0.062f, 0.30f, 6) - 0.4f * spikes(w * 1.4f, v, 0.022f, 0.10f, 7)) * 0.34f;
	else if (k.top == 2) top = (u - k.u1 + 0.26f * std::sqrt(sat(1.0f - sqr((v - 0.02f) / 0.135f))) + 0.030f * gn(V(v * 16.0f, w * 10.0f, 0.5f), 8) + 0.020f * facets(V(u, w, v), 0.035f, 9)) * 0.55f;
	else top = (u - k.u1 - 0.10f * v + 0.03f - 0.40f * spikes(w * 1.4f, v, 0.034f, 0.17f, 10) - 0.3f * spikes(w * 1.4f, v, 0.012f, 0.08f, 11)) * 0.40f;
	d = smax(d, top, 0.003f);
	return smax(d, i == 4 ? (0.05f - u - 0.40f * spikes(w * 1.4f, v, 0.034f, 0.14f, 18) + 0.10f * v) * 0.40f : k.u0 - u, 0.004f);
}
// 横档：底下那条完整，左头扎在泥里；上头那条断了，只剩左边半截还连着三块板
struct rail { float u, v0, v1, h, wide, tilt; int e1; };
static const rail RL[] = {{0.330f, -0.760f, 0.600f, 0.0260f, 0.050f, 0.050f, 0}, {0.930f, -0.590f, 0.300f, 0.0230f, 0.044f, -0.060f, 1}};
static float rail_d(v3 s, int j, tim* at) {
	const rail& k = RL[j];
	float v = s.y, u = s.x - k.u - k.tilt * v, w = s.z + 0.0215f + k.h;             // 贴在板子背后
	*at = {v + 20.0f + 4.0f * j, w + 0.08f, u - 0.05f};
	if (std::fabs(u) > 0.18f || std::fabs(w) > 0.16f) return 0.10f + 0.5f * std::fmax(std::fabs(u) - 0.18f, std::fabs(w) - 0.16f);
	float t = v + 20.0f + 4.0f * j, d = smax(std::fabs(u) - k.wide * (1.0f + 0.05f * gn(V(t * 3.0f, 0.5f, 0.5f), 12)), std::fabs(w) - k.h, 0.007f);
	d += 0.0045f * chips(V(t * 0.45f, u, w), 0.060f, 13) + 0.0060f * gullies({t, w, u});
	d = cracks(d, {t, w, u});
	d = smax(d, k.v0 - v + 0.05f * u + 0.004f * gn(V(u * 20.0f, w * 20.0f, 0.5f), 14), 0.004f);
	return smax(d, k.e1 ? (v - k.v1 + 0.04f - spikes(u, w, 0.026f, 0.20f, 15) - 0.4f * spikes(u, w, 0.010f, 0.08f, 16)) * 0.34f : v - k.v1 - 0.10f * u, 0.004f);
}
// 木钉：穿过板子钉进横档里，头冒出来一点，有的掉了只剩眼
struct pin { float u, v; int kind; };                                              // 0 还在，1 只剩眼
static const pin PIN[] = {{0.300f, -0.445f, 0}, {0.318f, -0.345f, 0}, {0.316f, -0.215f, 1}, {0.322f, -0.080f, 0}, {0.334f, 0.062f, 0}, {0.340f, 0.175f, 1}, {0.342f, 0.300f, 0}, {0.352f, 0.430f, 0},
	{0.958f, -0.440f, 0}, {0.952f, -0.345f, 1}, {0.926f, 0.060f, 0}, {0.920f, 0.168f, 0}};
struct place { v3 p; tim q; int k; float d; };
static const place& where(v3 p) {                                                  // 0-3 板，4 掉下来的那头，5、6 横档，7 木钉
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9;
	v3 s = sheet(p); tim q;
	for (int i = 0; i < 4; i++) { float d = plank_d(s, i, &q); if (d < o.d) { o.d = d; o.k = i; o.q = q; } }
	{ float d = plank_d(loose(p), 4, &q); if (d < o.d) { o.d = d; o.k = 4; o.q = q; } }
	for (int j = 0; j < 2; j++) { float d = rail_d(s, j, &q); if (d < o.d) { o.d = d; o.k = 5 + j; o.q = q; } }
	for (const pin& k : PIN) {
		float r = std::sqrt(sqr(s.x - k.u) + sqr(s.y - k.v));
		if (r > 0.05f) continue;
		if (k.kind) { float h = 0.0085f - r; if (o.k < 4 && h > o.d) o.d = h; }
		else { float d = smax(r - 0.0105f - 0.002f * gn(V(s.x * 60.0f, s.y * 60.0f, k.v * 9.0f), 17), std::fabs(s.z - 0.004f) - 0.031f, 0.003f); if (d < o.d) { o.d = d; o.k = 7; o.q = {s.z + 30.0f, s.x - k.u, s.y - k.v}; } }
	}
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 脚下的泥：右后头淌下来，贴着板子矮矮地铺开，右边厚左边薄；板子跟前让雨冲出一道缝
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { float a = (p.x - x) / rx, b = (p.z - z) / rz; return std::exp(-a * a - b * b); };
	v3 s = sheet(p);
	float side = step01(0.09f, 0.02f, std::fabs(s.z)) * step01(-0.62f, -0.50f, s.y) * step01(0.62f, 0.50f, s.y);
	float y = 0.150f * hill(0.520f, -0.140f, 0.420f, 0.260f) + 0.100f * hill(0.130f, 0.060f, 0.420f, 0.240f) + 0.075f * hill(-0.420f, -0.040f, 0.300f, 0.200f) + 0.060f * hill(0.720f, 0.220f, 0.260f, 0.200f);
	y *= 1.0f + 0.40f * gn(p * V(2.6f, 0, 2.6f), 191);
	float r = len(V((p.x - 0.12f) * 0.74f, 0, (p.z - 0.05f) * 1.25f)) + 0.12f * gn(p * V(2.2f, 0, 2.2f), 192);
	y += 0.014f * gn(p * V(7.0f, 0, 7.0f), 193) + 0.006f * gn(p * V(19.0f, 0, 19.0f), 194) - 0.018f * side;
	return y - 0.010f - 0.11f * step01(0.50f, 0.78f, r);
}
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.72f; }
static float base(v3 p) { return std::fmin(where(p).d, mud_d(p)); }
static bool is_mud(v3 p) { return p.y < 0.30f && mud_d(p) < where(p).d; }
static float damp_at(v3 p, const tim& q) {
	v3 s = sheet(p); int k = where(p).k;
	float low = step01(0.20f, 0.02f, p.y - std::fmax(mud_y(p), 0.0f) + 0.05f * gn(p * 5.0f, 81));
	float rot = k == 2 ? step01(0.68f, 0.88f, s.x) : 0.0f;
	return std::fmax(0.66f * low, 0.9f * rot);                                        // 脚下只发黑，别烂出一格一格的，像砖
}
static float raw(v3 p, const tim& q) {
	v3 s = sheet(p); int k = where(p).k;
	if (k == 4) return 0.45f * step01(0.12f, 0.03f, loose(p).x);
	return 0.45f * (k == 0 ? step01(0.98f, 1.15f, s.x) : (k == 1 ? step01(0.52f, 0.62f, s.x) : (k == 6 ? step01(0.15f, 0.25f, s.y) : 0.0f)));
}
static v3 along(v3 p) { int k = where(p).k; return k < 4 ? U_ : (k == 4 ? U2_ : V_); }
extern "C" void ready() { setup(); }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0036f, base, 2.5f);
	knock(G, 240, 0.006f, 0.020f, 12, [](v3 p, v3 n) { return is_mud(p) ? 0.0f : step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f); }, false, 1.0f, along);
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	keep_big(G, 0.008f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	return is_mud(p) ? mud_skin(p, d) : wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return is_mud(p) ? mud_paint(p, n, flow, cave, edge) : wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"

// 大水冲来卡住的一堆：一块石头挡在水当中，断木头从右边一根跟一根冲过来，头一根斜着栽在石头脚下、脑袋翘过石头顶，后来的全压在它身上，最粗的那根最后到，横在最前头。
// 是真让水推着撞上去、卡住，水退了再落稳的（pile.py 的 flow），根根都搁在实处。水退下去留了三样东西：细树枝塞在缝里，草和烂泥缠在木头上往下耷拉，石头和木头上一道平平的泥印子（水到过那儿）。
// 影子：左边一根粗的斜着翘出去，右边一道长坡慢慢下来。大水里泡过、撞过的木头，断头都磨圆了，发毛，不是新撕开的尖茬。
#include "core.hpp"
static const box BOX = {{-1.52f, -0.10f, -0.82f}, {1.86f, 1.40f, 0.84f}};
#include "erode.hpp"
struct pose { v3 at, x, y, z; };                                                    // y 是厚的那一向，x 朝右
#include "timber_jam_pose.hpp"

static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.016f, RELIEF = 0.0050f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
static float raw(v3 p, const tim& q);

// 一根一行，跟 POSE 对着。l、h、w 半长、半厚、半宽；round 多圆（0 方料，1 圆棍）；e0 左头、e1 右头：1 折断的，4 撞圆了发毛的，3 顺着纹劈下来的；pa、pb 树芯偏在哪儿；thin 往左头收细几成；bow 弯多少（米）；tear 茬子多长
struct stick { float l, h, w, round; int e0, e1; float pa, pb, thin, bow, tear; };
static const stick ST[] = {
	{1.120f, 0.1350f, 0.1500f, 0.25f, 4, 4,  0.030f, -0.040f, 0.10f,  0.030f, 0.10f},
	{0.860f, 0.0660f, 0.0720f, 0.85f, 3, 4,  0.006f, -0.008f, 0.22f, -0.045f, 0.13f},
	{0.780f, 0.1150f, 0.0900f, 0.60f, 4, 1, -0.020f,  0.020f, 0.08f,  0.020f, 0.14f},
	{0.700f, 0.0520f, 0.0600f, 0.90f, 1, 4,  0.004f,  0.006f, 0.18f,  0.040f, 0.12f},
	{0.920f, 0.1000f, 0.1120f, 0.10f, 4, 4,  0.060f,  0.030f, 0.05f, -0.015f, 0.10f},
	{0.620f, 0.0700f, 0.0580f, 0.80f, 4, 1, -0.006f,  0.004f, 0.10f,  0.025f, 0.10f},
	{0.800f, 0.0210f, 0.0920f, 0.00f, 1, 3, -0.090f,  0.050f, 0.05f,  0.030f, 0.16f},
	{0.571f, 0.0280f, 0.0250f, 0.90f, 1, 4,  0.002f, -0.002f, 0.25f,  0.035f, 0.08f},
	{0.436f, 0.0300f, 0.0330f, 0.30f, 1, 4,  0.020f,  0.014f, 0.10f, -0.012f, 0.09f},
	{0.584f, 0.0200f, 0.0220f, 0.95f, 1, 4,  0.001f,  0.002f, 0.30f,  0.040f, 0.07f},
	{0.800f, 0.0480f, 0.0560f, 0.70f, 3, 4,  0.010f, -0.006f, 0.20f, -0.050f, 0.15f},
	{0.560f, 0.0360f, 0.0330f, 0.95f, 1, 4,  0.003f,  0.002f, 0.24f,  0.030f, 0.12f},
};
static const int NS = sizeof(ST) / sizeof(ST[0]);
// 节疤和干裂按根写：第 i 根的 t 从 4*i 数起（正中是 4*i）
static const knot KNOT[] = {{0.34f, 74.0f, 0.036f}, {-0.62f, 100.0f, 0.027f}, {3.72f, 60.0f, 0.022f}, {4.30f, -120.0f, 0.019f}, {8.22f, 85.0f, 0.026f}, {12.18f, 40.0f, 0.016f}, {24.10f, 88.0f, 0.020f}};
static const split SPLIT[] = {
	{ 62.0f, -1.10f, 0.25f, 0.0110f, 0.070f, 1}, {118.0f, -0.10f, 1.00f, 0.0080f, 0.055f, 2}, {-28.0f, -0.70f, 0.70f, 0.0070f, 0.050f, 3}, {150.0f, 0.30f, 1.10f, 0.0070f, 0.050f, 4},
	{ 48.0f, 3.25f, 4.20f, 0.0060f, 0.034f, 5}, {-60.0f, 3.60f, 4.70f, 0.0055f, 0.030f, 6}, {90.0f, 7.60f, 8.70f, 0.0070f, 0.040f, 7}, {80.0f, 15.40f, 16.80f, 0.0080f, 0.050f, 8}, {30.0f, 11.60f, 12.50f, 0.0050f, 0.026f, 9},
};
#include "timber.hpp"

static inline v3 own(v3 p, int i) { v3 e = p - POSE[i].at; return V(dot(e, POSE[i].x), dot(e, POSE[i].y), dot(e, POSE[i].z)); }
static inline v3 out_(v3 q, int i) { return POSE[i].at + POSE[i].x * q.x + POSE[i].y * q.y + POSE[i].z * q.z; }
static float end_d(float over, float a, float b, int kind, int s, float h, float w, float tear) {      // over：过了头多远
	if (kind == 1) return (over + 0.33f * tear - spikes(a * 1.4f, b, 0.022f + 0.10f * w, tear, s) - 0.40f * spikes(a * 1.4f, b, 0.011f, 0.45f * tear, s + 1) + 0.35f * std::fabs(b - 0.3f * w)) * 0.34f;
	if (kind == 3) return (over + 0.020f + 2.6f * (b + w) * 0.5f + 1.2f * a - 0.6f * spikes(a, b, 0.016f, 0.8f * tear, s)) * 0.30f;
	// 撞圆了的：当中鼓、四边退回去，丝往外翻着，一绺一绺的，深深浅浅
	float k = std::fmin(h, w), r2 = sqr(a / h) + sqr(b / w);
	return (over + 0.55f * k * r2 + 0.10f * k * gn(V(a / k * 1.3f, b / k * 1.3f, (float)s), 21) + 0.020f * std::fabs(gn(V(a * 55.0f, b * 55.0f, (float)s), 22)) + 0.22f * k * facets(V(0.5f * over, a, b), 0.9f * k, s)) * 0.62f;
}
static v3 bent(v3 q, int i) { const stick& s = ST[i]; q.y -= s.bow * (0.4f - sqr(q.x / s.l)); q.z -= 0.35f * s.bow * std::sin(2.3f * q.x / s.l + i); return q; }
static float stick_d(v3 q, int i) {                                                  // q 已经捋直了
	const stick& s = ST[i];
	if (std::fabs(q.x) > s.l + 0.10f || std::fabs(q.y) > s.h + 0.10f || std::fabs(q.z) > s.w + 0.10f) return 0.06f + 0.5f * len(V(std::fmax(std::fabs(q.x) - s.l, 0), std::fmax(std::fabs(q.y) - s.h, 0), std::fmax(std::fabs(q.z) - s.w, 0)));
	float t = q.x + 4.0f * i, k = 1.0f - s.thin * sat(0.5f - 0.5f * q.x / s.l);
	float w = s.w * k * (1.0f + 0.07f * gn(V(t * 2.6f, 0.5f, 0.5f), 1)), h = s.h * k * (1.0f + 0.08f * gn(V(t * 2.9f, q.z * 5.0f, 0.5f), 2)), m = std::fmin(h, w);
	float big = std::fmin(1.0f, m / 0.045f);
	float d = smax(std::fabs(q.z) - w, std::fabs(q.y) - h, mix(0.16f * m, 0.4f * m, s.round));                    // 棱都让水磨圆了
	float e = (std::sqrt(sqr(q.z / w) + sqr(q.y / h)) - 1.0f) * m;
	d = mix(d, e, s.round);
	d += (0.0025f + 0.0050f * big) * chips(V(t * 0.45f, q.y, q.z), 0.050f + 0.06f * big, 5) + (0.0030f + 0.0070f * big) * gullies({t, q.y, q.z}) + 0.030f * m * gn(V(t * 6.0f, q.y / m * 0.8f, q.z / m * 0.8f), 6);
	if (i == 0) {                                                                       // 最粗的那根：朝镜头的上棱撞掉长长一条，断在当中，撕出一道坎；草就是挂在这道坎上的。没这条，它光溜溜一根，像炮筒
		float cut = 0.72f * q.y + 0.69f * q.z - 0.108f + 0.020f * gn(V(q.x * 2.6f, 0.5f, 0.5f), 61) + 0.010f * std::fabs(gn(V(q.x * 3.0f, q.y * 40.0f, q.z * 40.0f), 62));
		float edge = -0.30f + 0.9f * spikes(q.y * 1.4f, q.z, 0.030f, 0.26f, 63) - 0.10f;
		d = smax(d, std::fmin(cut, (edge - q.x) * 0.35f), 0.004f);
		float butt = -0.62f * q.y + 0.78f * q.z - 0.120f + 0.018f * gn(V(q.x * 3.0f, 4.5f, 0.5f), 64);                      // 右头底下那条棱也啃掉一块
		d = smax(d, std::fmin(butt, (q.x - 0.48f + 0.5f * spikes(q.y, q.z * 1.4f, 0.034f, 0.20f, 65)) * 0.35f), 0.004f);
	}
	d = cracks(d, {t, q.y, q.z});
	d = smax(d, end_d(-q.x - s.l, q.y, q.z, s.e0, 31 + i * 7, h, w, s.tear), 0.004f);
	d = smax(d, end_d(q.x - s.l, q.y, q.z, s.e1, 34 + i * 7, h, w, s.tear), 0.004f);
	return d;
}
// ---- 细树枝：塞在缝里的一团，几根从最前头那根的背后戳出来，几根搭在石头顶上 ----
struct twig { v3 a, b, c; float ra, rb; v3 mid; float reach; };                         // 两头、当中那个点、两头多粗
static std::vector<twig> TW;
static void add_twig(v3 a, v3 b, float sag, float ra, float rb, int s) {
	twig t; t.a = a; t.b = b; v3 d = b - a; float l = len(d);
	t.c = (a + b) * 0.5f + V(0.10f * l * (rnd1(1, s) - 0.5f), sag * l, 0.22f * l * (rnd1(2, s) - 0.5f)); t.ra = ra; t.rb = rb;
	t.mid = (a + b) * 0.5f; t.reach = 0.5f * l + std::fabs(sag) * l + 0.14f * l + ra; TW.push_back(t);
}
static float twig_d(v3 p, const twig& t, float* along) {                                   // 两截，中间是圆着拐过去的
	v3 m = t.a * 0.25f + t.c * 0.5f + t.b * 0.25f; float best = 9;
	const v3 q[4] = {t.a, mix(t.a, t.c, 0.5f), mix(t.c, t.b, 0.5f), t.b}; (void)m;
	for (int i = 0; i < 3; i++) {
		v3 e = q[i + 1] - q[i], w = p - q[i]; float u = clampf(dot(w, e) / dot(e, e), 0, 1), k = (i + u) / 3.0f, d = len(w - e * u) - mix(t.ra, t.rb, k);
		if (d < best) { best = d; *along = k; }
	}
	return best;
}
// ---- 挂在木头上的草和烂泥：一团搭在上头，往朝镜头那面溜下来，底下耷拉着一绺一绺的，长短不齐，都往左飘一点（水是往左冲的）。别绕一整圈，绕一圈就成了拿布条绑过的 ----
struct clump { int k; float t, wide, thick; int n; float drop; int seed; };
static const clump CL[] = {{0, -0.26f, 0.210f, 0.028f, 18, 0.260f, 1}, {1, -0.40f, 0.150f, 0.022f, 14, 0.330f, 2}, {10, -0.30f, 0.110f, 0.018f, 9, 0.240f, 3}, {7, -0.10f, 0.080f, 0.014f, 6, 0.170f, 4}};
static std::vector<twig> HANG;
static float felt(v3 p) {
	float r = 9;
	for (const clump& c : CL) {
		v3 q = bent(own(p, c.k), c.k); const stick& s = ST[c.k];
		if (std::fabs(q.x - c.t) > c.wide * 1.7f || std::fabs(q.y) > s.h + 0.10f || std::fabs(q.z) > s.w + 0.10f) continue;
		v3 o = norm(V(0, q.y / s.h, q.z / s.w)), w = POSE[c.k].y * o.y + POSE[c.k].z * o.z;                 // 朝外是哪边（世界里的）
		float up = w.y + 0.35f * w.z, a = std::atan2(q.y, q.z);
		float n = gn(p * 9.0f + V(c.seed * 3.1f, 0, 0), 301), m = gn(p * 26.0f + V(c.seed * 3.1f, 0, 0), 302);
		float rim = c.wide * (step01(-0.35f, 0.75f, up + 0.55f * n) * (1.0f + 0.5f * n) + 0.22f * m) - 0.012f;      // 上头宽，往下收没，边上一豁一豁的
		float th = 0.62f * c.thick * (0.45f + 1.0f * sat(up)) * (0.8f + 0.9f * n) + 0.0045f * gn(V(q.x * 85.0f, a * 1.6f, c.seed), 304) + 0.0030f * gn(V(q.x * 160.0f + a, a * 3.0f, c.seed), 305);
		r = std::fmin(r, smax(stick_d(q, c.k) - th, (std::fabs(q.x - c.t) - rim) * 0.6f, 0.010f));
	}
	return r;
}
static void grow() {
	TW.clear(); HANG.clear();
	auto k = [](int s, int j) { return rnd1(j, s * 29 + 5101); };
	for (int s = 0; s < 40; s++) {                                                          // 缝里那一团：越靠石头堆得越高，多半顺着水
		float x = mix(-0.44f, 0.86f, std::pow(k(s, 1), 1.25f)), top = 0.50f * (1.0f - (x + 0.44f) / 1.45f) + 0.05f;
		v3 at = V(x, mix(0.02f, top, k(s, 2)), mix(-0.16f, 0.40f, k(s, 3)));
		float ya = 0.62f * (k(s, 4) + k(s, 5) - 1.0f) * 1.6f, up = 0.34f + 0.75f * (k(s, 6) - 0.5f), l = mix(0.13f, 0.34f, k(s, 7));
		v3 d = V(-std::cos(up) * std::cos(ya), std::sin(up), std::cos(up) * std::sin(ya)) * l; float r = mix(0.0075f, 0.0135f, sqr(k(s, 8)));
		add_twig(at - d, at + d, 0.12f * (k(s, 9) - 0.5f), r, r * 0.75f, s);
	}
	// 从最前头那根的背后戳出来的：高低、朝向都不一样，三根一伙、两根一伙，别排成一排
	static const float OUTS[][6] = {{0.10f, 0.26f, 0.30f, -0.80f, 0.011f, 0.05f}, {0.17f, 0.24f, 0.19f, -0.35f, 0.008f, -0.06f}, {0.92f, 0.28f, 0.17f, -1.10f, 0.010f, 0.06f}};
	int s = 60;
	for (const float* o : OUTS) {                                                          // x、往前后、露出多高、往左歪多少、粗细、弯
		float y = 0.37f - 0.25f * (o[0] - 0.64f) + 0.08f; v3 a = V(o[0], y - 0.22f, o[1]), b = V(o[0] + o[3] * (o[2] + 0.3f) * 0.8f, y + o[2] * 0.85f, o[1] + 0.05f);
		add_twig(a, b, o[5], o[4], o[4] * 0.6f, s++);
	}
	add_twig(V(-0.30f, 0.50f, 0.06f), V(-1.24f, 0.74f, 0.20f), 0.05f, 0.014f, 0.009f, 70);        // 搭在石头顶上的几根，头伸到石头左边去
	add_twig(V(-0.42f, 0.56f, -0.10f), V(-1.10f, 0.71f, -0.24f), 0.03f, 0.011f, 0.008f, 71);
	add_twig(V(-0.52f, 0.44f, 0.30f), V(-0.98f, 0.79f, 0.10f), 0.06f, 0.009f, 0.007f, 72);
	add_twig(V(1.05f, 0.05f, 0.30f), V(1.66f, 0.33f, 0.16f), -0.07f, 0.012f, 0.008f, 73);          // 右头也支棱着两根
	add_twig(V(0.95f, 0.14f, -0.30f), V(1.50f, 0.46f, -0.36f), 0.05f, 0.010f, 0.007f, 74);
	for (const clump& c : CL) {
		const stick& st = ST[c.k]; const pose& q = POSE[c.k];
		v3 fr = q.z.z > 0 ? q.z : q.z * -1.0f; fr = norm(V(fr.x, 0, fr.z)); v3 up = norm(q.y.y > 0.5f ? q.y : V(0, 1, 0)); float hh = std::fmax(st.h, 0.9f * st.w * std::fabs(q.z.y)), ww = std::fmax(st.w, st.h * std::fabs(q.y.z));
		auto axis = [&](float t) { return q.at + q.x * t + q.y * (st.bow * (0.4f - sqr(t / st.l))); };
		for (int i = 0; i < c.n; i++) {
			int z = c.seed * 60 + i, g4 = i % 4; float mid = c.t + c.wide * 1.5f * (rnd1(g4, c.seed * 7 + 77) - 0.5f), t = mid + 0.42f * c.wide * (k(z, 21) - 0.5f);
			float l = c.drop * (0.30f + 1.0f * sqr(k(z, 23))), r = mix(0.0065f, 0.0120f, k(z, 24));
			// 从木头背后搭过来：背后上头 → 前头上棱 → 垂下来
			v3 a = axis(t + 0.05f) + fr * (-0.55f * ww) + up * (hh * 0.95f + 0.010f), e = axis(t) + fr * (ww * 0.80f + 0.012f) + up * (hh * 0.86f + 0.012f * k(z, 29)), b = axis(t) + fr * (ww * 1.02f + 0.010f + 0.02f * k(z, 26)) + V(-l * (0.10f + 0.34f * k(z, 25)), -0.2f * hh - l, 0);
			twig g; g.a = a; g.b = b; g.c = e * 1.35f - (a + b) * 0.175f; g.ra = r * 1.1f; g.rb = 0.0055f; g.mid = (a + b) * 0.5f; g.reach = 0.5f * len(b - a) + 0.7f * len(e - g.mid) + 0.04f;
			HANG.push_back(g);
		}
		for (int i = 0; i < 3 + c.n / 3; i++) {                                                  // 草窝里别着的碎枝，往四面支棱
			int z = c.seed * 60 + 40 + i; float t = c.t + c.wide * 1.5f * (k(z, 31) - 0.5f);
			v3 at = axis(t) + up * (hh + 0.012f) + fr * (ww * 0.6f * (k(z, 32) - 0.3f)), d = norm(V(k(z, 33) - 0.62f, 0.55f * k(z, 34) - 0.05f, 0.9f * (k(z, 35) - 0.35f))) * mix(0.05f, 0.14f, k(z, 36));
			add_twig(at - d, at + d, 0.10f * (k(z, 37) - 0.5f), 0.0068f, 0.0055f, 200 + z);
		}
	}
}
extern "C" void ready() { grow(); }
// ---- 挡水的石头：水磨的，棱都圆，面上几道浅浅的水痕 ----
static const v3 RC = {-0.860f, 0.180f, -0.060f}, RX = {0.925f, -0.207f, -0.319f}, RY = {0.224f, 0.974f, 0.017f}, RZ = {0.308f, -0.087f, 0.947f};
static inline v3 stone(v3 p) { v3 e = p - RC; return V(dot(e, RX), dot(e, RY), dot(e, RZ)); }
static const plane P[] = {
	side(0.0f, 1.0f, 0.10f, 0.400f), side(1.0f, 0.04f, 0.0f, 0.408f), side(-1.0f, 0.22f, 0.10f, 0.400f), side(0.06f, 0.08f, 1.0f, 0.366f), side(0.0f, 0.0f, -1.0f, 0.360f),
	side(-0.60f, 0.78f, 0.10f, 0.430f), side(-0.70f, 0.10f, 0.72f, 0.440f), side(0.10f, 0.70f, 0.72f, 0.455f), side(0.66f, 0.10f, 0.74f, 0.490f), side(-0.62f, 0.10f, -0.78f, 0.450f)};
static float block(v3 p) {
	v3 q = stone(p);
	if (len(q) > 1.05f) return len(q) - 0.80f;
	v3 w = q + V(gn(q * 2.4f, 41), gn(q * 2.4f, 42), gn(q * 2.4f, 43)) * 0.022f;
	float d = hull(w, P, 10, 0.045f) + 0.022f * facets(q, 0.34f, 44) + 0.007f * facets(q + V(2, 0, 0), 0.12f, 45);
	d -= 0.020f * strata(q.y + 0.08f * q.x + 1.0f, q, 0.150f, 46, 0.45f) * step01(0.34f, 0.24f, q.y);
	// 左沿磕断的两处，前后都断透：不磕，左边就是一条直直的斜线。先前叫水里的木头撞的，茬口也让水磨过了
	float z = p.z + 0.4f * gn(p * 2.0f, 47);
	d = smax(d, 0.150f - len(V(p.x + 1.300f + 0.10f * z, (p.y - 0.500f) * 0.80f, 0)) + 0.060f * facets(p, 0.15f, 48) + 0.012f * facets(p, 0.05f, 49), 0.012f);
	d = smax(d, 0.115f - len(V(p.x + 1.430f - 0.12f * z, (p.y - 0.165f) * 0.90f, 0)) + 0.050f * facets(p, 0.12f, 50) + 0.010f * facets(p, 0.04f, 51), 0.012f);
	return d;
}
struct place { v3 p; tim q; int k; float d; };                                               // k：0 起是木头，100 起是细树枝，200 起是挂着的草，300 是毛毡
static const place& where(v3 p) {
	static thread_local place o{{1e9f, 0, 0}, {0, 0, 0}, 0, 0};
	if (o.p.x == p.x && o.p.y == p.y && o.p.z == p.z) return o;
	o.p = p; o.d = 9; o.k = 0;
	for (int i = 0; i < NS; i++) { v3 q = bent(own(p, i), i); float d = stick_d(q, i); if (d < o.d) { o.d = d; o.k = i; o.q = {q.x + 4.0f * i, q.y + ST[i].pa, q.z + ST[i].pb}; } }
	float f = felt(p); if (f < o.d) { o.d = f; o.k = 300; o.q = {p.y + p.x, 0.02f + 0.3f * p.x, 0.3f * p.z}; }
	for (int g = 0; g < 2; g++) {
		const std::vector<twig>& L = g ? HANG : TW;
		for (int i = 0; i < (int)L.size(); i++) {
			float far = len(p - L[i].mid) - L[i].reach; if (far > o.d) continue;
			float u = 0, d = twig_d(p, L[i], &u);
			if (g) d = o.k >= 200 ? smin(d, o.d, 0.006f) : d;                                       // 草的根都粘在毛毡里
			if (d < o.d) { o.d = d; o.k = (g ? 200 : 100) + i; v3 e = p - mix(L[i].a, L[i].b, u); o.q = {60.0f + i * 2.0f + u * 0.8f, 0.004f + 0.5f * e.y, 0.5f * e.z}; }
		}
	}
	return o;
}
static tim frame(v3 p) { return where(p).q; }
// 水退了留下的泥：石头跟前一滩，缝底下一层，左边背水那头拖一条越来越低的
static float mud_y(v3 p) {
	auto hill = [&](float x, float z, float rx, float rz) { float a = (p.x - x) / rx, b = (p.z - z) / rz; return std::exp(-a * a - b * b); };
	float y = 0.085f * hill(-0.250f, 0.120f, 0.520f, 0.420f) + 0.060f * hill(-1.050f, 0.100f, 0.380f, 0.300f) + 0.060f * hill(0.700f, -0.150f, 0.620f, 0.380f);
	y *= 1.0f + 0.50f * gn(p * V(3.0f, 0, 3.0f), 191);
	float r = len(V((p.x - 0.12f) * 0.62f, 0, (p.z - 0.02f) * 1.15f)) + 0.10f * gn(p * V(2.2f, 0, 2.2f), 192);
	y += 0.012f * gn(p * V(7.0f, 0, 7.0f), 193) + 0.005f * gn(p * V(19.0f, 0, 19.0f), 194);
	y -= 0.012f + 0.10f * step01(0.60f, 0.92f, r);
	return y > 0.006f ? y : 0.006f + 4.0f * (y - 0.006f);                                    // 快到地面了就陡着扎下去：薄薄一层贴着地，会碎成一片一片的
}
static inline float mud_d(v3 p) { return (p.y - mud_y(p)) * 0.78f; }
static float ground_d(v3 p) { return smin(block(p), mud_d(p), 0.014f); }
static float base(v3 p) { return std::fmin(where(p).d, ground_d(p)); }
static bool is_wood(v3 p) { return where(p).d < ground_d(p); }
static bool is_weed(v3 p) { return is_wood(p) && where(p).k >= 200; }
static bool is_mud(v3 p) { return p.y < 0.24f && mud_d(p) < block(p); }
static float damp_at(v3 p, const tim& q) { (void)q; return 0.62f * step01(0.24f, 0.03f, p.y - std::fmax(mud_y(p), 0.0f) + 0.05f * gn(p * 5.0f, 81)); }
static float raw(v3 p, const tim& q) { (void)p; (void)q; return 0.0f; }                        // 都是老茬
static v3 along(v3 p) { int k = where(p).k; return k < NS ? POSE[k].x : V(0, 1, 0); }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0040f, base, 2.5f);
	knock(G, 260, 0.006f, 0.024f, 12, [](v3 p, v3 n) { return is_wood(p) && where(p).k < NS ? step01(-0.06f, 0.05f, p.y) * (n.y > -0.4f ? 1.0f : 0.4f) : 0.0f; }, false, 1.0f, along);
	soften(G, 3, 0.45f, [](v3 p) { return is_wood(p) ? (where(p).k < NS ? 0.6f : 0.0f) : 1.0f; });         // 水磨过的：石头磨得最圆，木头也没了刀口似的棱
	keep_big(G, 0.006f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { v3 q = stone(p); return 1.0f + q.y + 0.08f * q.x; }
static float fresh(v3) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.80f, 0.20f, 0.56f)), -0.560f, 0.050f, 0.5f, 141}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.013f, 171}};
static const float LOW = 0.100f;
#define FOOT(p) ((p).y - mud_y(p))
static const inkline INK[] = {{1, -1.020f, 0.022f, 0.560f, 0.240f, 1}, {1, -0.800f, 0.010f, 0.560f, 0.300f, 2}};
static float crown(v3 p) { return 0.25f * step01(0.10f, 0.24f, stone(p).y); }
static float sore(v3) { return 0.10f; }
static const float FILM = 0.5f;
static const float PITS = 0.25f;
#define DENT 0.35f
#define WETROUGH 0.55f
#define MUD_WET 0.30f
#define MUD_SLICK 0.62f
#define OWN_SKIN
#include "limestone.hpp"
#include "mud.hpp"
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.03f || d < -0.03f) return d;
	if (is_weed(p)) { v3 q = p * V(1.0f, 0.12f, 1.0f); return d + 0.0022f * gn(q * 150.0f, 311) + 0.0014f * gn(q * 330.0f, 312) + 0.0020f * gn(p * 38.0f, 313); }      // 湿草：一根一根顺着往下的丝
	return is_wood(p) ? (where(p).k < NS ? wood_skin(p, d) : d + 0.0012f * gn(p * 60.0f, 314)) : is_mud(p) ? mud_skin(p, d) : rock_skin(p);
}
// 水到过的那道印子：平平的一条，不管石头木头、是横是斜，底下都糊着一层干不透的细泥，上头是洗干净的。石头上最看得清
static float silt(v3 p, v3 n) {
	float line = 0.560f + 0.010f * gn(p * V(3.0f, 0, 3.0f), 321) + 0.004f * gn(p * V(17.0f, 0, 17.0f), 322);
	float on = step01(line + 0.004f, line - 0.010f, p.y) * (0.45f + 0.55f * step01(-0.10f, 0.55f, n.y)) * (0.75f + 0.5f * gn(p * 5.0f, 323));
	for (float k : {0.055f, 0.120f}) on = std::fmax(on, 0.0f) + 0.16f * bell(p.y - line + k, 0.006f);         // 水一截一截退下去，又留了两道浅的
	return sat(on);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c;
	if (is_weed(p)) {
		float f = gn(p * V(1.0f, 0.12f, 1.0f) * 150.0f, 311);
		c.alb = V(0.105f, 0.092f, 0.066f) * (1.0f + 0.55f * f + 0.35f * gn(p * 9.0f, 315)) * mix(1.0f, 0.45f, cave); c.rough = 0.74f; c.damp = 0.55f;
		return c;
	}
	bool wood = is_wood(p);
	c = wood ? wood_paint(p, n, flow, cave, edge) : is_mud(p) ? mud_paint(p, n, flow, cave, edge) : rock_paint(p, n, flow, ao, cave, edge);
	if (!wood && is_mud(p)) return c;
	if (!wood) c.alb = c.alb * 0.70f;                                                     // 石头压暗半格，别抢木头
	float s = silt(p, n) * (wood ? 0.70f : 0.48f);
	c.alb = mix(c.alb, V(0.185f, 0.168f, 0.138f) * (wood ? 1.0f : 0.80f) * (1.0f + 0.25f * gn(p * 30.0f, 324)) * mix(1.0f, 0.55f, cave), s); c.rough = mix(c.rough, 0.90f, s);
	return c;
}
#include "kernels.hpp"

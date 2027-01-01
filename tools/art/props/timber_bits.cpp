// 木碴八片，摆成一排一起做，写文件时拆开：一头锯平一头削尖的长签、带年轮的断头、掀起来的薄板片、带树皮棱的边料、劈开没断的两股、朽成豆腐块的一坨、掉出来的节疤、断过一层的粗劈。
// 给三处用，大的小的差七倍：断墙脚下横着粗劈、长签、断头（0.78、0.58、0.20 米），塌石脚下压着边料、薄板片、朽坨（0.49、0.31、0.13），石阶缝里卡着两股的、节疤（0.29、0.10）。
// 底是封上的，能翻着摆。
#include "core.hpp"
static const box BOX = {{-1.80f, -0.03f, -0.24f}, {1.80f, 0.24f, 0.24f}};
#include "erode.hpp"
static const float PITH[2] = {0.0f, 0.0f};
static const float RINGW = 0.0085f, RELIEF = 0.0015f;
static tim frame(v3 p);
static tim grain(v3 p) { return frame(p); }
static float damp_at(v3 p, const tim& q);
#define RAW
#define RINGVARY 0.95f
static float raw(v3 p, const tim& q);

static const int NB = 8;
static const float CUT[] = {-1.130f, -0.830f, -0.450f, 0.110f, 0.470f, 0.710f, 0.900f};
// 正中在哪、怎么躺；半长、半厚、半宽；放大几倍（形照小的写，纹路还是真的粗细）；树芯偏在哪儿（定纹路）
struct bit { v3 at; float yaw, pitch, roll, l, h, w, s, pa, pb; };
static const bit B[] = {
	{{-1.450f, 0.0200f, 0.000f},  0.12f, 0.10f,  0.022f, 0.240f, 0.0120f, 0.0200f, 1.20f,  0.060f,  0.030f},
	{{-0.980f, 0.0775f, 0.000f}, -0.80f, 0.05f, -0.070f, 0.080f, 0.0580f, 0.0640f, 1.25f,  0.018f, -0.022f},
	{{-0.640f, 0.0260f, 0.000f}, -0.16f, 0.16f,  0.050f, 0.155f, 0.0100f, 0.0620f, 1.00f, -0.090f,  0.020f},
	{{-0.170f, 0.0420f, 0.000f},  0.20f, 0.20f, -0.030f, 0.175f, 0.0190f, 0.0420f, 1.40f,  0.052f,  0.010f},
	{{ 0.290f, 0.0270f, 0.000f}, -0.10f, 0.12f,  0.075f, 0.180f, 0.0200f, 0.0240f, 0.80f, -0.050f,  0.050f},
	{{ 0.590f, 0.0380f, 0.000f},  0.40f, 0.10f,  0.120f, 0.072f, 0.0440f, 0.0560f, 0.90f,  0.090f,  0.030f},
	{{ 0.805f, 0.0270f, 0.000f},  0.75f, 0.30f,  0.420f, 0.062f, 0.0300f, 0.0300f, 0.80f,  0.000f,  0.000f},
	{{ 1.330f, 0.0620f, 0.000f},  0.10f, 0.42f, -0.060f, 0.230f, 0.0330f, 0.0360f, 1.70f,  0.020f, -0.110f},
};
static const knot KNOT[] = {{8.05f, 166.0f, 0.013f}, {11.92f, 12.0f, 0.013f}, {28.02f, 297.0f, 0.014f}};                  // 粗劈就是从节疤那儿断掉一层的。别放在撕开的那头，一个圆疤挨着一排尖茬，像张嘴的兽头
static const split SPLIT[] = {{12.0f, 3.90f, 4.10f, 0.0045f, 0.030f, 1}, {131.0f, 3.90f, 4.04f, 0.0030f, 0.020f, 5}, {180.0f, 7.90f, 8.16f, 0.0030f, 0.014f, 2}, {14.0f, 11.78f, 12.06f, 0.0036f, 0.017f, 4}, {343.0f, 27.70f, 28.08f, 0.0052f, 0.022f, 3}};
#include "timber.hpp"

static int who(v3 p) { int k = 0; while (k < NB - 1 && p.x > CUT[k]) k++; return k; }
static inline v3 own(v3 p, int i) { return into(p - B[i].at, B[i].yaw, B[i].pitch, B[i].roll) * (1.0f / B[i].s); }
static float bit_d(v3 q, int i) {
	const bit& k = B[i];
	float t = q.x + 4.0f * i, x = q.x, y = q.y, z = q.z, d;
	auto torn = [&](float over, float tear, int s) { return (over + 0.33f * tear - spikes(y * 1.6f, z, 0.014f + 0.26f * k.w, tear, s) - 0.3f * spikes(y * 1.6f, z, 0.009f, 0.40f * tear, s + 1)) * 0.36f; };
	switch (i) {
	case 0: {                                                                           // 长签：往右越来越细，走着走着歪一点
		float s = sat((x + 0.10f) / 0.34f), g = 1.0f - 0.93f * s * (0.55f + 0.45f * s);
		y -= 0.012f * s * s; z -= 0.016f * s * s;
		d = smax(std::fabs(y) * 1.0f + 0.32f * z - k.h * g, std::fabs(z) - k.w * g, 0.002f);
		return smax(d, -x - k.l + 0.10f * z, 0.0015f); }
	case 1: {                                                                           // 断头：左边锯平，看得见一圈圈年轮；右边撕开；上头顺着纹劈掉一角
		d = smax(std::fabs(y) - k.h, std::fabs(z) - k.w, 0.004f);
		d = smax(d, 0.70f * y + 0.62f * z - 0.052f + 0.05f * x, 0.002f);
		d = smax(d, -x - k.l + 0.05f * y, 0.002f);
		return smax(d, torn(x - k.l, 0.045f, 31), 0.003f); }
	case 2: {                                                                           // 薄板片：横着翘，两头都是茬
		y -= 0.35f * (z * z) / k.w * 0.55f - 0.004f + 0.9f * sqr(std::fmax(0.0f, x)) * 0.9f;
		float w = k.w * (1.0f - 0.24f * sat((x + 0.02f) / 0.17f)) + 0.004f * gn(V(t * 9.0f, 0.5f, 0.5f), 41);
		d = smax(std::fabs(y) - k.h * (1.0f - 0.3f * sat(x / 0.15f)), std::fabs(z + 0.012f * sat(x / 0.15f)) - w, 0.0025f);
		d = smax(d, torn(-x - k.l, 0.060f, 33), 0.002f); d = smax(d, torn(x - k.l, 0.095f, 35), 0.002f);
		return smax(d, 0.0036f - len(V(x + 0.052f, 0, z - 0.022f)), 0.001f); }              // 钉子眼
	case 3: {                                                                           // 边料：一面是树皮底下的圆棱，弯的
		y += 0.55f * x * x - 0.005f;
		d = smax(-y - k.h, std::fabs(z) - k.w, 0.003f);
		d = smax(d, std::sqrt(sqr(y + 0.045f) + sqr(z * 0.92f)) - 0.063f + 0.004f * gn(V(t * 8.0f, y * 20.0f, z * 20.0f), 43), 0.004f);
		d = smax(d, -x - k.l - 0.3f * z, 0.002f);
		return smax(d, (x - k.l + 0.05f + 1.4f * (y + k.h) - 0.6f * spikes(y, z, 0.012f, 0.07f, 45)) * 0.45f, 0.002f); }
	case 4: {                                                                           // 劈开没断的两股：左头还连着，右头张着口
		float s = sat((x + 0.045f) / 0.23f), up = 0.055f * s * s, o = 9;
		for (int m = 0; m < 2; m++) {
			float c = m ? up + 0.010f : -0.010f - 0.004f * s, hh = 0.0105f * (1.0f - 0.35f * s), yy = y - c, zz = z - (m ? 0.018f : -0.010f) * s * s;
			float e = smax(std::fabs(yy) - hh, std::fabs(zz) - k.w * (1.0f - 0.25f * s), 0.002f), ll = m ? 0.140f : k.l;
			e = smax(e, (x - ll + 0.025f - spikes(yy * 1.6f, zz, 0.012f, 0.060f, 47 + m * 4)) * 0.40f, 0.002f);
			o = std::fmin(o, e);
		}
		return smax(o, (-x - k.l + 0.02f - 0.5f * spikes(y * 1.4f, z, 0.012f, 0.05f, 49)) * 0.45f, 0.002f); }
	case 5: {                                                                           // 朽透了的一坨：裂成一格一格的豆腐块，角都塌圆了
		d = smax(smax(std::fabs(y) - k.h, std::fabs(z) - k.w, 0.012f), std::fabs(x) - k.l, 0.012f);
		return d + 0.012f * gn(q * 14.0f, 51) + 0.014f * facets(q, 0.045f, 52); }
	case 6: {                                                                           // 节疤：一头粗一头细的锥子，身上一圈圈的
		float s = sat((x + k.l) / (2.0f * k.l)), r = mix(0.032f, 0.010f, s) + 0.0016f * std::sin(x * 210.0f) + 0.004f * gn(V(t * 20.0f, y * 30.0f, z * 30.0f), 53);
		d = std::sqrt(sqr(y) + sqr(z * 0.90f)) - r;
		d = smin(d, smax(std::sqrt(y * y + z * z) - 0.041f - 0.006f * gn(V(0.5f, y * 40.0f, z * 40.0f), 54), std::fabs(x + 0.044f) - 0.006f, 0.003f), 0.004f);      // 根上带着一圈旁边的木头
		return smax(d, std::fabs(x) - k.l + 0.05f * y, 0.003f); }
	default: {                                                                          // 粗劈：三棱的一大条，左头撕得短，右头一路收成尖；上头那层走到当中断了，留一级茬
		float a = sat((-x - 0.12f) / 0.13f), b = sat((x + 0.01f) / 0.26f), g = (1.0f - 0.45f * a * a) * (1.0f - 0.92f * std::pow(b, 1.35f));
		y -= 0.050f * x * std::fabs(x) - 0.004f; z -= 0.10f * x * x;
		d = smax(smax(-y - k.h * 0.80f * g, 0.86f * z + 0.50f * y - k.w * 0.74f * g, 0.003f), -0.80f * z + 0.60f * y - k.w * 0.72f * g, 0.003f);
		float tooth = spikes(z * 1.4f, y * 0.6f, 0.011f, 0.075f, 58);
		d = smax(d, -std::fmax((0.30f + 0.0f * y) * (x - 0.030f + tooth) * -1.0f, 0.004f + 0.05f * z + 0.12f * (x - 0.03f) - y), 0.0015f);          // 上头那层没了
		d = smax(d, (x - k.l + 0.012f - 0.5f * spikes(y, z, 0.010f, 0.05f, 56)) * 0.45f, 0.002f);
		return smax(d, (-x - k.l + 0.030f - spikes(y * 1.3f, z, 0.016f, 0.060f, 55)) * 0.36f, 0.002f); }
	}
}
static float base(v3 p) {
	int i = who(p); v3 q = own(p, i); float s = B[i].s;
	float far = s * std::fmax(std::fabs(q.x) - B[i].l, std::fmax(std::fabs(q.y) - B[i].h, std::fabs(q.z) - B[i].w));
	if (far > 0.09f) return 0.05f;
	float d = bit_d(q, i) * s, small = std::fmin(1.0f, std::fmin(B[i].h, B[i].w) * s / 0.045f);
	tim g = {q.x * s + 4.0f * i, q.y * s, q.z * s};
	d += (0.0008f + 0.0036f * small) * chips(V(g.t * 0.45f, g.a, g.b), 0.026f + 0.034f * small, 5) + (0.0005f + 0.0018f * small) * gullies(g);
	return cracks(d, {g.t, g.a + B[i].pa, g.b + B[i].pb});
}
static tim frame(v3 p) { int i = who(p); v3 q = own(p, i) * B[i].s; return {q.x + 4.0f * i, q.y + B[i].pa, q.z + B[i].pb}; }
static float damp_at(v3 p, const tim& q) {
	int i = who(p);
	return i == 5 ? 1.0f : std::fmax(0.50f * step01(0.030f, 0.004f, p.y + 0.012f * gn(p * 14.0f, 81)), 0.0f);
}
static float raw(v3 p, const tim& q) {                                                  // 新劈开的面还是黄白的：长签、断头的茬、粗劈；别的都灰了
	int i = who(p); float x = (q.t - 4.0f * i) / B[i].s;
	if (i == 0) return 0.45f * step01(-0.05f, 0.05f, x);
	if (i == 1) return 0.40f * step01(0.00f, 0.03f, x);
	if (i == 7) return 0.42f * step01(0.02f, 0.06f, x);
	return i == 5 ? 0.0f : 0.15f;
}
static v3 along(v3 p) { int i = who(p); v3 a = own(p + V(1, 0, 0), i) - own(p, i), b = own(p + V(0, 1, 0), i) - own(p, i), c = own(p + V(0, 0, 1), i) - own(p, i); return V(a.x, b.x, c.x); }
extern "C" void prepare() {
	WHOLE = true;
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, 0.0022f, base, 2.5f);
	knock(G, 120, 0.003f, 0.009f, 12, [](v3 p, v3 n) { return who(p) == 0 ? 0.2f : 1.0f; }, false, 1.0f, along);
	soften(G, 1, 0.30f, [](v3) { return 1.0f; });
	keep_big(G, 0.002f);
	redistance(G, 6);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float skin(v3 p) {
	float d = body(p);
	if (d > 0.02f || d < -0.02f) return d;
	return wood_skin(p, d);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) { (void)ao; return wood_paint(p, n, flow, cave, edge); }
#include "kernels.hpp"

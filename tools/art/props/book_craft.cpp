// 手艺本：摊开的厚本子，没有一个字。每页缝着样子，黑线怎么走一看就懂。左边一页翻到一半，自己拱着；右边那页上缝着一对脚底，
// 上头那只只走了个边，底下那只拿线填黑，是影子，脚跟对着脚跟，当中只剩一根线连着。
// 「拿针脚当字」是做的时候想的，剧情定了要画别的，改 sample() 就行。
#include "core.hpp"
static const float S = 0.70f;                                            // 头一版摊开 0.43 米宽，像账簿；主美说改成 0.3 米。底下的数都还是头一版的，整本一起缩
static const box BOX{V(-0.175f, -0.0084f, -0.130f), V(0.175f, 0.105f, 0.151f)};
static const float CELL = 0.0012f, LOW = 0.001f;
#define OWNED
#include "goods.hpp"
#include "wisp.hpp"

static const float W = 0.203f, D = 0.142f, BD = 0.0050f;                 // 半边页子多宽、半个本子多高、封皮多厚
static float top_of(float x, float z) {                                 // 摊开以后页面走多高：当中凹下去，往外鼓起来再塌
	float u = std::fabs(x) / W, T = x > 0 ? 0.0400f : 0.0230f;
	return BD + T * (1.0f - std::exp(-std::fabs(x) / 0.0150f)) * (1.0f - 0.28f * u * u) + 0.0016f * gn(V(x * 13.0f, 0.5f, z * 9.0f), 731) + 0.0030f * u * u * gn(V(x * 4.0f, 3.5f, z * 13.0f), 732) + 0.011f * sqr(step01(0.115f, 0.200f, 0.72f * std::fabs(x) + 0.48f * z)) * (x > 0 ? 1.0f : 0.4f);      // 右下角让人翻得卷起来了
}
static inline hit paper(float d, float t, float a, float b, int id, float tone = 1.0f) { hit h; h.mat = OWN; h.d = d; h.t = t; h.a = a; h.b = b; h.id = id; h.tone = tone; return h; }
// 翻到一半的那页：在前后看过去是一条弯线
static const strand LEAF = lay({V(-0.002f, 0.016f, 0), V(-0.004f, 0.046f, 0), V(-0.022f, 0.080f, 0), V(-0.058f, 0.103f, 0), V(-0.100f, 0.106f, 0), V(-0.138f, 0.090f, 0), V(-0.160f, 0.066f, 0)}, 0.0016f, 3);
static hit leaf(v3 p) {
	hit h = paper(9.0f, 0, 0, 0, 3); float far = std::fmax(std::sqrt(off_box(V(p.x, p.y, 0), LEAF.lo, LEAF.hi)), std::fabs(p.z) - D); if (far > 0.03f) { h.d = far - 0.01f; return h; }
	float sway = 0.030f * step01(0.02f, 0.10f, p.y) * (p.z / D) * -0.35f, best = 1e9f, tt = 0; int at = 0; v3 q = V(p.x + sway, p.y - 0.006f * sqr(p.z / D) * step01(0.03f, 0.10f, p.y) + 0.003f * gn(V(p.x * 12.0f, 0.5f, p.z * 14.0f), 733) * step01(0.03f, 0.10f, p.y), 0);
	for (size_t i = 0; i + 1 < LEAF.q.size(); i++) { v3 ba = LEAF.q[i + 1] - LEAF.q[i], pa = q - LEAF.q[i]; float t = sat(dot(pa, ba) / dot(ba, ba)); v3 g = pa - ba * t; float d = dot(g, g); if (d < best) { best = d; at = (int)i; tt = t; } }
	v3 dir = norm(LEAF.q[at + 1] - LEAF.q[at]), e = q - mix(LEAF.q[at], LEAF.q[at + 1], tt); h.t = mix(LEAF.s[at], LEAF.s[at + 1], tt); h.a = p.z; h.b = dir.x * e.y - dir.y * e.x;
	float edge = std::fabs(p.z) - D + 0.004f + 0.0016f * gn(V(h.t * 30.0f, p.z > 0 ? 1.5f : 4.5f, 0), 734);
	h.d = smax(std::sqrt(best) - 0.0021f, edge, 0.0008f) * 0.92f; return h;
}
static const v3 HEEL = V(0.112f, 0.0f, 0.006f);                          // 两只脚跟当中
static float sole(float x, float z, float* along = nullptr) {          // 一只脚底：脚跟在原点，脚尖朝 -z；小于 0 在里头。along 是绕着边走到哪儿
	float bent = x - 0.0060f * step01(-0.030f, -0.095f, z) + 0.0075f * bell(z + 0.048f, 0.020f) * (x < 0 ? 1.0f : 0.15f), u = sat((-z - 0.016f) / 0.076f);      // 脚心往里收
	float w = mix(0.0158f, 0.0232f, u * u * (3.0f - 2.0f * u)) - 0.0022f * bell(u - 0.36f, 0.20f), d;
	if (z > -0.016f) { d = std::sqrt(sqr(bent) + sqr(z + 0.016f)) - w; if (along) *along = w * std::atan2(bent, z + 0.016f); }
	else if (z < -0.092f) { float k = std::sqrt(sqr(bent) + sqr((z + 0.092f) * 0.88f)); d = k - w; if (along) *along = 0.5f + w * std::atan2(bent, -z - 0.092f); }
	else { d = (std::fabs(bent) - w) * 0.96f; if (along) *along = (bent > 0 ? 1.0f : 2.0f) + z; }
	return d;
}
// 从脚跟引出来的那根线：贴着页面走到页边，耷拉到桌上，头上还穿着针
static v3 lie(float x, float z, float up) { return V(x, top_of(x, z) + up, z); }
static const strand THREAD = lay({lie(0.1370f, 0.0060f, 0.0002f), lie(0.1500f, 0.0190f, 0.0020f), lie(0.1560f, 0.0480f, 0.0016f), lie(0.1430f, 0.0800f, 0.0016f), lie(0.1500f, 0.1080f, 0.0018f), lie(0.1560f, 0.1260f, 0.0022f), lie(0.1590f, 0.1390f, 0.0030f), V(0.1610f, 0.0360f, 0.1475f), V(0.1640f, 0.0170f, 0.1540f), V(0.1560f, 0.0030f, 0.1680f), V(0.1280f, 0.0024f, 0.1760f), V(0.0930f, 0.0024f, 0.1720f)}, 0.0015f, 7, 1.0f);
static const v3 N0 = V(0.0925f, 0.0030f, 0.1715f), N1 = V(0.0300f, 0.0024f, 0.1850f);
// 线和针比格子还细，走格子会断，单独扫出来（wisp.hpp）
static const bool SWEPT = [] { wisp w = thread(THREAD, 0.0012f, 5); for (v3& q : w.p) q = q * S; for (float& r : w.r) r *= S; THIN.push_back(w); wisp n; n.sides = 6; n.cutoff = false; for (float t : {0.0f, 0.10f, 0.55f, 1.0f}) { n.p.push_back(mix(N0, N1, t) * S); n.r.push_back(mix(0.0021f, 0.0007f, t) * S); } THIN.push_back(n); return true; }();
static void whole(v3 p, hit& h) {
	// 封皮：两块硬板包着旧皮，角磨圆了，稍微翘
	for (float g : {-1.0f, 1.0f}) {
		v3 q = V(p.x * g - 0.110f, p.y - 0.5f * BD - 0.0025f * sqr(p.x / W) * step01(-0.2f, 0.16f, p.z * g), p.z); float d = brick(q, V(0.1035f, 0.5f * BD, D + 0.0065f), 0.0018f), cr = std::fmax(std::fabs(q.x - 0.0f) - 0.1035f, 0.0f); (void)cr;
		float ax = q.x - 0.1035f + 0.012f, az = std::fabs(q.z) - D - 0.0065f + 0.012f; if (ax > 0 && az > 0) d = smax(d, std::sqrt(ax * ax + az * az) - 0.012f, 0.001f);
		put(h, paper(d, p.x, p.z, p.y, 1, 0.34f));
	}
	put(h, paper(smax(std::sqrt(sqr(p.x) + sqr((p.y - 0.001f) * 1.6f)) - 0.0110f, std::fmax(std::fabs(p.z) - D - 0.004f, -p.y), 0.0015f), p.x, p.z, p.y, 1, 0.30f));                // 书脊
	// 两叠页子
	if (std::fabs(p.z) < D + 0.03f && std::fabs(p.x) < W + 0.03f && p.y < 0.08f) {
		float top = top_of(p.x, p.z), under = std::fmax(top - p.y, 0.0f), g = p.x > 0 ? 1.0f : -1.0f, sheet_ = std::floor(p.y / 0.0021f);
		float loose = 0.0022f * (rnd1((int)sheet_ + (g > 0 ? 100 : 0), 735) - 0.5f) + 0.0016f * gn(V(p.z * 22.0f, sheet_ * 7.7f, g), 736), ex = std::fabs(p.x) - (W - 0.0040f + 0.16f * under * (g > 0 ? 1.0f : 0.4f) - 0.004f * step01(0.02f, 0.0f, under)) - loose, ez = std::fabs(p.z) - (D - 0.0020f) - 0.0016f * gn(V(p.x * 22.0f, sheet_ * 7.7f, p.z > 0 ? 1.0f : 4.0f), 737) - 0.6f * loose;
		float d = smax((p.y - top) * 0.80f, std::fmax(ex, ez), 0.0010f); d = std::fmax(d, BD * 0.6f - p.y); put(h, paper(d, p.x, p.z, p.y, 2));
	}
	put(h, leaf(p));
	if (NO_THIN) return;
	{ hit t = rope(p, THREAD); t.mat = OWN; t.id = 7; put(h, t); }
	{ float s; float d = seg(p, N0, N1, 0.0021f, 0.0008f, &s); v3 u = norm(N1 - N0), e = p - N0 - u * 0.006f; float eye_ = std::sqrt(sqr(dot(e, u) * 0.45f) + sqr(dot(e, V(0, 1, 0)))) - 0.0010f; d = smax(d, -eye_, 0.0004f); put(h, iron(d, p, 81, 0.9f)); }                      // 针
}
static void build(v3 p, hit& h) { hit g; g.d = 9.0f; whole(p * (1.0f / S), g); g.d *= S; put(h, g); }
extern "C" void prepare() { cast_thin(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float dash(float off, float along, float len_ = 0.0085f, float gap = 0.0045f, float w = 0.0011f) { float f = along / (len_ + gap); f = (f - std::floor(f)) * (len_ + gap); return step01(w + 0.0005f, w - 0.0002f, std::fabs(off)) * step01(-0.0002f, 0.0006f, f) * step01(len_ + 0.0004f, len_ - 0.0004f, f); }
static float bar(float px, float pz, float ax, float az, float bx, float bz, float w) { float ex = bx - ax, ez = bz - az, t = sat(((px - ax) * ex + (pz - az) * ez) / (ex * ex + ez * ez)); return step01(w + 0.0005f, w - 0.0002f, std::sqrt(sqr(px - ax - ex * t) + sqr(pz - az - ez * t))); }
// 页子上缝的样子：1 是线
static float sample(const hit& q) {
	float x = q.t, z = q.a, m = 0;
	if (q.id == 2 && q.b > 0.02f && x > 0.02f) {                         // 右页：脚跟对脚跟的两只脚底
		float hx = x - HEEL.x + 0.0010f * gn(V(z * 60.0f, 0.5f, 0), 741), al, up = sole(hx, z - HEEL.z + 0.0060f, &al), dn = sole(-hx, -(z - HEEL.z) + 0.0060f);
		if (z < HEEL.z) m = std::fmax(m, dash(up, al, 0.0062f, 0.0034f, 0.0012f));
		else if (dn < 0.0012f) { float r = (z * 0.94f + hx * 0.34f) / 0.0030f, f = std::fabs(r - std::floor(r) - 0.5f) * 0.0030f; m = std::fmax(m, step01(0.0013f, 0.0008f, f) * step01(0.0012f, 0.0f, dn + 0.0012f * gn(V(std::floor(r) * 3.7f, hx > 0 ? 1.5f : 5.5f, 0), 742))); }
		m = std::fmax(m, bar(x, z, HEEL.x, HEEL.z - 0.0085f, HEEL.x + 0.0010f, HEEL.z + 0.0085f, 0.0011f)); m = std::fmax(m, bar(x, z, HEEL.x + 0.001f, HEEL.z, HEEL.x + 0.0250f, HEEL.z, 0.0010f));
	}
	if (q.id == 3 && q.b < 0.0f) {                                        // 拱着的那页外头：一行一行的针法
		float s = x, row; row = z + 0.092f; if (s > 0.045f && s < 0.205f) {
			m = std::fmax(m, dash(row, s)); row = z + 0.050f; float k = (s - 0.045f) / 0.0130f; k = (k - std::floor(k)) * 0.0130f; m = std::fmax(m, std::fmax(bar(k, row, 0.0015f, -0.0055f, 0.0115f, 0.0055f, 0.0010f), bar(k, row, 0.0115f, -0.0055f, 0.0015f, 0.0055f, 0.0010f)));
			row = z + 0.004f; k = (s - 0.045f) / 0.0088f; k = (k - std::floor(k)) * 0.0088f; m = std::fmax(m, bar(k, row, 0.0022f, -0.0070f, 0.0062f, 0.0070f, 0.0011f)); m = std::fmax(m, dash(row, s, 0.02f, 0.0f, 0.0005f) * 0.6f);
			row = z - 0.044f; k = (s - 0.045f) / 0.0160f; k = (k - std::floor(k)) * 0.0160f; m = std::fmax(m, std::fmax(bar(k, row, 0.0f, 0.0060f, 0.0080f, -0.0060f, 0.0010f), bar(k, row, 0.0080f, -0.0060f, 0.0160f, 0.0060f, 0.0010f)));
			row = z - 0.092f; if (s < 0.142f) m = std::fmax(m, dash(row - 0.0030f, s, 0.0060f, 0.0060f)), m = std::fmax(m, dash(row + 0.0030f, s + 0.006f, 0.0060f, 0.0060f)); } }
	return m;
}
static float blot(v3 p, const hit& q) { float e = q.id == 3 ? 0.03f : std::fmin(W - std::fabs(q.t), D - std::fabs(q.a)); return step01(0.030f, 0.004f, e + 0.018f * gn(V(q.t * 18.0f, q.a * 18.0f, q.id), 743)) ; }
static float carve(v3 p, const hit& q) {
	v3 g = V(q.t, q.a, q.b);
	if (q.id == 1) { cell w = worley(g * V(230, 230, 60), 751); return 0.00022f * step01(0.16f, 0.02f, w.f2 - w.f1) + 0.0010f * step01(0.05f, 0.0f, std::fabs(gn(g * V(13, 13, 5), 752))) * step01(0.0f, 0.3f, gn(g * 6.0f, 753)) + 0.0008f * gn(g * 40.0f, 754); }
	if (q.id == 7) return -0.0003f * std::sin(q.t * 3000.0f + q.a * 2.0f);
	float d = 0.00035f * gn(V(q.t * 90.0f, q.a * 90.0f, 0.5f), 755) + 0.0010f * gn(V(q.t * 24.0f, q.a * 24.0f, q.id), 756), m = sample(q);
	// 页边一张一张
	if (q.id == 2 && q.b > 0.001f) { float side = step01(0.0035f, 0.0010f, top_of(q.t, q.a) - q.b) ; float f = q.b / 0.0021f + 0.5f * gn(V(q.t * 9.0f, q.a * 9.0f, 0.5f), 757); f = std::fabs(f - std::floor(f) - 0.5f); d += (1.0f - side) * (0.0012f * step01(0.30f, 0.48f, f)); }
	return d - 0.0009f * m + 0.0005f * bell(m - 0.35f, 0.2f);
}
static float own_in(v3 p, const hit& q) { return S * carve(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	v3 g = V(q.t, q.a, q.b); damp = 0.05f;
	if (q.id == 7) { a = V(0.030f, 0.030f, 0.031f) * (1.0f + 0.8f * edge); rough = 0.80f; return; }
	if (q.id == 1) { float sc = step01(0.05f, 0.35f, gn(g * V(16, 16, 16), 761) + 0.4f * edge); a = V(1.14f, 1.0f, 0.82f) * (0.115f * (1.0f + 0.3f * fbm(g * 9.0f, 3, 762)) * (1.0f + 1.3f * edge + 0.5f * sc) * mix(1.0f, 0.4f, cave)); rough = mix(0.62f, 0.84f, sc); return; }
	float t = 0.42f * q.tone * (1.0f + 0.10f * fbm(V(q.t * 9.0f, q.a * 9.0f, q.id), 3, 763) + 0.07f * gn(V(q.t * 120.0f, q.a * 120.0f, 0.5f), 764)), b = blot(p, q);
	a = mix(V(1.05f, 1.0f, 0.86f), V(1.16f, 0.98f, 0.72f), b) * (t * mix(1.0f, 0.62f, b) * mix(1.0f, 0.42f, step01(0.15f, 0.8f, cave)));
	float ring = std::fabs(len(V(q.t - 0.075f, (q.a + 0.110f), 0)) - 0.052f + 0.006f * gn(V(q.t * 20.0f, q.a * 20.0f, 0), 765)); if (q.id == 2 && q.t > 0) a = a * (1.0f - 0.30f * bell(ring, 0.0022f));             // 水渍
	a = a * (1.0f - 0.22f * step01(0.25f, 0.55f, gn(V(q.t * 14.0f, q.a * 22.0f, q.id + 3.0f), 766))); a = mix(a, V(0.030f, 0.030f, 0.031f), sample(q)); rough = 0.93f;
}
static float soak(v3) { return 0.0f; }
static void stain(v3, v3, const hit&, Paint&) {}
#include "goods_end.hpp"

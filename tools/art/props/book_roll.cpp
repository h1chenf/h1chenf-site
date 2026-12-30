// 名册：一本长条的厚本子，一张软皮从背后兜过来包住，尖头那片搭在面上，细绳绕三圈勒死，当中勒瘪了一道。绳底下别着一截炭条。封皮上没有字。
// 页边让手指头翻得发黑，受过潮，两头张着。
#include "core.hpp"
static const box BOX{V(-0.185f, -0.010f, -0.105f), V(0.185f, 0.092f, 0.112f)};
static const float CELL = 0.0019f, LOW = 0.001f;
#define OWNED
#include "goods.hpp"

static const float HX = 0.146f, HZ = 0.068f, TIE = 0.018f;
static float thick(float x) { return 0.0530f - 0.0085f * bell(x - TIE, 0.044f) + 0.0060f * sqr(x / HX) + 0.0012f * gn(V(x * 22.0f, 0.5f, 0), 731); }
static inline hit part(float d, float t, float a, float b, int id, float tone = 1.0f) { hit h; h.mat = OWN; h.d = d; h.t = t; h.a = a; h.b = b; h.id = id; h.tone = tone; return h; }
// 从背面兜过前沿、搭到面上的那片皮：在 z-y 面里是一条折线
static float flap(v3 p, float* s_) {
	float T = thick(p.x); const v3 k[] = {V(0.030f, 0.0020f, 0), V(0.0720f, 0.0022f, 0), V(0.0795f, 0.0080f, 0), V(0.0810f, 0.5f * T, 0), V(0.0790f, T - 0.004f, 0), V(0.0700f, T + 0.0042f, 0), V(0.0300f, T + 0.0044f, 0), V(-0.0240f, T + 0.0042f, 0), V(-0.0400f, T + 0.0062f, 0)};
	float best = 1e9f, s = 0; v3 q = V(p.z, p.y, 0); *s_ = 0;
	for (int i = 0; i + 1 < (int)(sizeof k / sizeof k[0]); i++) { v3 ba = k[i + 1] - k[i], pa = q - k[i]; float l = len(ba), t = sat(dot(pa, ba) / (l * l)), d = len(pa - ba * t); if (d < best) { best = d; *s_ = s + t * l; } s += l; }
	return best;
}
static const float FLAP = 0.193f;                                       // 那片皮一共多长
static const float LIFT = -0.0215f;                                       // 炭条从绳底下横穿过去的地方：绳在这儿拱起来
static strand loop(float x, int id, float lean) {
	std::vector<v3> k; float T = thick(x), r = 0.0030f; for (v3 q : {V(-0.0830f, 0.0040f, 0), V(-0.0880f, 0.5f * T, 0), V(-0.0780f, T + r, 0), V(-0.0480f, T + 0.0075f, 0), V(LIFT, T + 0.0205f, 0), V(0.0020f, T + 0.0098f, 0), V(0.0300f, T + 0.0088f, 0), V(0.0720f, T + 0.0080f, 0), V(0.0850f, T - 0.004f, 0), V(0.0868f, 0.5f * T, 0), V(0.0850f, 0.0060f, 0), V(0.0760f, -0.0010f, 0), V(-0.0700f, -0.0010f, 0)}) k.push_back(V(x + lean * q.x * 0.10f, q.y, q.x));
	return route(k, 0.0070f, r, id, true, 0.0010f, 0.75f);
}
static const strand L0 = loop(TIE - 0.0100f, 41, 0.35f), L1 = loop(TIE - 0.0005f, 42, -0.30f), L2 = loop(TIE + 0.0095f, 43, 0.20f);
static const v3 KN = V(TIE + 0.002f, thick(TIE) + 0.0150f, 0.036f);
static const strand KT = trefoil(KN, V(0.1f, 1.0f, 0.25f), V(0, 0, -1), 0.0100f, 0.0030f, 44, 0.75f, 0.55f, 0.4f);
static const strand E1 = lay({KN + V(0.004f, 0.000f, 0.004f), KN + V(0.018f, 0.000f, 0.014f), KN + V(0.034f, -0.0010f, 0.024f), KN + V(0.044f, -0.0030f, 0.040f), KN + V(0.047f, -0.022f, 0.054f), KN + V(0.046f, -0.044f, 0.058f)}, 0.0028f, 45, 0.72f, 0.5f), E2 = lay({KN + V(-0.004f, 0.000f, 0.004f), KN + V(-0.016f, 0.000f, 0.018f), KN + V(-0.030f, -0.0008f, 0.022f), KN + V(-0.044f, 0.0004f, 0.014f)}, 0.0028f, 46, 0.72f, 0.5f);
static const v3 C0 = V(-0.040f, thick(-0.040f) + 0.0088f, -0.0150f), C1 = V(0.088f, thick(0.080f) + 0.0066f, -0.0295f);
static void build(v3 p, hit& h) {
	float T = thick(p.x);
	// 页子
	if (p.y < T + 0.01f) {
		float s = std::floor(p.y / 0.0019f), g = p.x > 0 ? 1.0f : -1.0f, loose = 0.0030f * (rnd1((int)s, 735) - 0.5f), wavy = 0.0024f * gn(V(p.z * 16.0f, s * 0.31f, g), 736), ex = std::fabs(p.x) - HX + 0.004f - loose - wavy - 0.002f * gn(V(p.z * 5.0f, p.y * 40.0f, g * 3.0f), 738), ez = p.z - HZ - 0.8f * loose - 0.0020f * gn(V(p.x * 18.0f, s * 0.31f, 5.5f), 737);
		put(h, part(smax(std::fmax(ex, std::fmax(ez, -p.z - 0.070f)), std::fmax(0.0038f - p.y, p.y - T + 0.0038f), 0.0010f), p.x, p.z, p.y, 2));
	}
	// 封皮：上下两片软皮，背上兜成圆的；角往上翻
	float curl = 0.0100f * sqr(step01(0.105f, 0.175f, 0.75f * p.x + 0.75f * p.z)) + 0.0050f * sqr(step01(0.110f, 0.175f, -0.80f * p.x + 0.70f * p.z)), out = std::fmax(std::fabs(p.x) - HX - 0.0060f - 0.0020f * gn(V(p.z * 14.0f, 0.5f, p.y * 9.0f), 739), p.z - 0.0735f - 0.0018f * gn(V(p.x * 11.0f, 0.5f, 0), 740));
	put(h, part(smax(smax(std::fabs(p.y - T + 0.0008f - curl) - 0.0021f, out, 0.0012f), -p.z - 0.070f, 0.001f), p.x, p.z, p.y, 1)); put(h, part(smax(smax(std::fabs(p.y - 0.0021f) - 0.0021f, out, 0.0012f), -p.z - 0.070f, 0.001f), p.x, p.z, p.y, 1));
	{ float c = p.y - 0.5f * T, r = std::sqrt(sqr((p.z + 0.069f) * 1.9f) + sqr(c)) - 0.5f * T - 0.0006f; put(h, part(smax(std::fmax(r * 0.62f, p.z + 0.066f), std::fabs(p.x) - HX - 0.0055f, 0.0015f), p.x, p.y, p.z, 1)); }
	{ float s, d = flap(p, &s), u = sat((s - 0.095f) / (FLAP - 0.095f)), w = mix(0.0900f, 0.0100f, u * u * 0.35f + u * 0.65f) + 0.0016f * gn(V(s * 60.0f, p.x > TIE ? 1.5f : 5.5f, 0), 741); put(h, part(smax(d - 0.0019f - 0.0f, std::fmax(std::fabs(p.x - TIE) - w, s - FLAP + 0.0015f), 0.0012f) * 0.9f, p.x, s, p.y, 3, 1.15f)); }
	for (const strand* k : {&L0, &L1, &L2, &KT, &E1, &E2}) put(h, rope(p, *k));
	{ float s, d = seg(p, C0, C1, 0.0052f, 0.0046f, &s); v3 u = norm(C1 - C0), e = p - C0; float t = dot(e, u); d += 0.0006f * gn(p * 160.0f, 742); d = smax(d, t - len(C1 - C0) + 0.35f * dot(e, V(0, 1, 0)) - 0.001f, 0.0006f); put(h, part(d, t, p.y, p.z, 5)); }      // 炭条，一头磨斜了
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float hide_in(v3 g, int id) {
	cell w = worley(g * V(250, 250, 120) + V(id, 0, 0), 751); float cr = std::fabs(gn(V(g.x * 5.0f + 0.6f * gn(g * 11.0f, 752), g.y * 46.0f, id), 753));
	return 0.00022f * step01(0.16f, 0.02f, w.f2 - w.f1) + 0.0007f * step01(0.07f, 0.0f, cr) * step01(0.05f, 0.35f, gn(g * 13.0f + V(id, 3, 0), 754)) + 0.0010f * gn(g * 30.0f + V(0, 0, id), 755);
}
static float own_in(v3 p, const hit& q) {
	v3 g = V(q.t, q.a, q.b); if (q.id == 1 || q.id == 3) { float d = hide_in(g, q.id); if (q.id == 1) d += 0.0030f * bell(p.x - TIE, 0.0130f) * 0.0f; return d; }
	if (q.id == 5) return 0.0008f * gn(V(g.x * 60.0f, g.y * 260.0f, g.z * 260.0f), 756) + 0.0006f * gn(p * 300.0f, 757);
	float f = q.b / 0.0019f + 0.6f * gn(V(q.t * 7.0f, q.a * 7.0f, 0.5f), 758); f = std::fabs(f - std::floor(f) - 0.5f); return 0.0011f * step01(0.28f, 0.48f, f) + 0.0004f * gn(p * 120.0f, 759);
}
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) {
	v3 g = V(q.t, q.a, q.b); damp = 0.05f;
	if (q.id == 5) { a = V(0.034f, 0.034f, 0.035f) * (1.0f + 0.9f * edge); rough = 0.70f; return; }
	if (q.id == 2) {                                                     // 页边：手指头翻的地方黑，两头受潮的一道一道
		float thumb = bell(p.x + 0.075f, 0.030f) + 0.8f * bell(p.x - 0.100f, 0.022f), dirt = sat(0.75f * thumb * (0.7f + 0.6f * gn(p * 60.0f, 761)) + 0.45f * step01(0.0f, 0.4f, gn(V(p.x * 9.0f, p.y * 30.0f, p.z * 9.0f), 762)));
		a = V(1.08f, 1.0f, 0.82f) * (0.40f * (1.0f + 0.16f * gn(V(p.x * 14.0f, p.y * 520.0f, p.z * 14.0f), 763)) * mix(1.0f, 0.30f, dirt) * mix(1.0f, 0.38f, step01(0.10f, 0.7f, cave))); rough = 0.93f; return; }
	float sc = step01(0.05f, 0.35f, gn(g * V(14, 14, 14) + V(q.id, 0, 0), 764) + 0.45f * edge), rub = bell(p.x - TIE, 0.045f) * step01(0.5f, 0.9f, n.y);
	a = V(1.12f, 1.0f, 0.84f) * (0.135f * q.tone * (1.0f + 0.30f * fbm(g * 9.0f + V(q.id, 0, 0), 3, 765)) * (1.0f + 1.4f * edge + 0.55f * sc) * mix(1.0f, 0.35f, cave)); rough = mix(0.60f, 0.84f, sc) - 0.10f * rub;
}
static float soak(v3) { return 0.0f; }
static void stain(v3, v3, const hit&, Paint&) {}
#include "goods_end.hpp"

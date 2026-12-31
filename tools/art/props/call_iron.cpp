// 沉坊渡口叫船的铁：一根让船拽歪了的桩，桩头砍了个豁口，挂着一片磕掉一角的旧犁铧，离桩不到一掌；桩腰拴一根绳，吊着一块石头。对岸的船听见响就过来。
// 只是一件东西，敲不敲得响归关卡策划。
#include "core.hpp"
static const box BOX{V(-0.76f, -0.10f, -0.42f), V(0.66f, 1.94f, 0.46f)};
static const float CELL = 0.0060f, LOW = 0.30f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

// 桩子：往右歪，水边泡久了，脚上细一圈
static const limb POST = grow({V(-0.430f, -0.30f, 0.0f), V(-0.345f, 0.02f, 0.0f), V(-0.215f, 0.46f, -0.004f), V(-0.030f, 0.96f, -0.006f), V(0.170f, 1.42f, -0.004f), V(0.342f, 1.72f, 0.0f), V(0.434f, 1.88f, 0.0f)}, {0.100f, 0.094f, 0.083f, 0.082f, 0.076f, 0.072f, 0.071f}, 5, 0.85f, 10);
static const spine SP = {&POST};
static const v3 HANG = V(0.364f, 1.735f, 0.0f);                       // 豁口的底
static hit post(v3 p) {
	hit h = branch(p, POST, 1.2f); if (h.d > 0.05f) return h; h.deep = 1.1f; h.W = 0.080f; float t = h.t + h.L, L = 2.0f * h.L;
	float f1 = gn(V(h.a * 40.0f, h.b * 40.0f, 0.5f), 861); h.d = smax(h.d, (t - (L - 0.095f + 0.20f * h.a + 0.010f * f1)) * 0.8f, 0.012f);             // 桩头锯过一刀，磨圆了
	v3 q = p - HANG; float up = q.x * 0.460f + q.y * 0.888f, g = std::fabs(q.x * 0.888f - q.y * 0.460f) - 0.014f - 0.27f * std::fmax(up, 0.0f); h.d = smax(h.d, -std::fmax(g, -up - 0.006f) * 0.85f, 0.006f);            // 斧子砍出来的豁口，前后通着
	for (int i = 0; i < 3; i++) h.d += 0.0085f * bell(t - 0.80f - 0.052f * i - 0.02f * std::sin(std::atan2(h.b, h.a)), 0.017f);                                  // 拴船磨出来的三道槽
	hewn(h, SP, 0.95f, 2.05f, 0.80f, 5); return h;
}
// 半片旧犁铧：舌头样的铁板，当中一道脊，上头是空的銎口；挨着桩的左半边断掉一大块，跟桩子之间透得出一道天光。x 横、y 竖，从穿绳的眼量起
static const v3 EYE = V(0.392f, 1.372f, 0.108f);
static const v3 PN = norm(V(-0.16f, 0.05f, 1.0f)), PU = norm(V(0.10f, 1, 0) - PN * dot(V(0.10f, 1, 0), PN)), PX = cross(PU, PN);
static const outline SHARE = [] { outline o; o.q = {V(-0.090f, 0.058f, 0), V(-0.052f, 0.041f, 0), V(0.000f, 0.036f, 0), V(0.090f, 0.050f, 0), V(0.154f, 0.082f, 0), V(0.174f, 0.010f, 0), V(0.160f, -0.112f, 0), V(0.132f, -0.215f, 0), V(0.086f, -0.316f, 0), V(0.036f, -0.396f, 0), V(0.000f, -0.422f, 0), V(-0.034f, -0.386f, 0), V(-0.062f, -0.322f, 0), V(-0.050f, -0.262f, 0), V(-0.104f, -0.216f, 0), V(-0.086f, -0.150f, 0), V(-0.122f, -0.104f, 0), V(-0.104f, -0.020f, 0)}; return o; }();
static hit share(v3 p) {
	v3 e = p - EYE; float far = len(e + PU * 0.17f); if (far > 0.38f) return iron(far - 0.34f, p, 21); float x = dot(e, PX), y = dot(e, PU), z = dot(e, PN);
	float ridge = 0.030f * bell(x + 0.004f, 0.056f) * step01(-0.42f, -0.06f, y), mid = -0.55f * x * x + ridge + 0.10f * sqr(std::fmin(y + 0.10f, 0.0f)), th = 0.0058f + 0.0030f * step01(-0.20f, 0.05f, y);                    // 两边往后弯，当中鼓一道脊
	float d = smax(std::fabs(z - mid) - th, SHARE.at(x, y) + 0.0025f * gn(V(x * 40.0f, y * 40.0f, 0.5f), 966), 0.0035f); d = smax(d, 0.0130f - std::sqrt(x * x + y * y), 0.003f); return iron(d * 0.82f, V(x, y, z), 21, 0.75f * bell(std::sqrt(sqr(x + 0.030f) + sqr(y + 0.190f)), 0.044f));                              // 敲得最多的那一块磨亮了
}
static const v3 STONE_ = V(0.112f, 0.640f, 0.060f);
static float walk(float y) { for (size_t i = 1; i < POST.k.q.size(); i++) if (POST.k.q[i].y >= y) return POST.k.s[i]; return 0; }
static std::vector<strand> ropes() {
	std::vector<strand> k; v3 a = EYE, top = HANG + V(0.010f, 0.014f, 0.062f);
	k.push_back(lay({a + PN * 0.030f + V(0, -0.006f, 0), a + PN * 0.034f + V(0.004f, 0.050f, 0), mix(a, top, 0.55f) + V(0.004f, 0, 0.030f), top + V(0.004f, -0.020f, 0.026f), top, HANG + V(0.002f, 0.014f, -0.050f), HANG + V(-0.024f, -0.040f, -0.092f), HANG + V(-0.062f, -0.110f, -0.090f)}, 0.0104f, 61, 1.1f));
	k.push_back(lay({a + PN * 0.030f + V(0, -0.006f, 0), a - PN * 0.004f + V(0, -0.004f, 0), a - PN * 0.026f + V(0, 0.030f, 0), mix(a, top, 0.55f) + V(-0.012f, 0, -0.006f), top + V(-0.012f, -0.030f, 0.004f), top + V(-0.012f, 0.002f, -0.012f), HANG + V(-0.016f, 0.014f, -0.050f)}, 0.0104f, 62, 1.1f));       // 从眼里穿过去，两股搭在豁口里，绕到桩后头
	k.push_back(coil(SP, walk(1.60f), 2.6f, 0.0104f, 63, 1.9f, 0.0230f, 1.1f, {V(-0.018f, -0.030f, 0.012f), V(-0.050f, -0.100f, 0.016f), V(-0.074f, -0.190f, 0.010f)}, 1.0f));
	k.push_back(coil(SP, walk(1.05f), 2.3f, 0.0092f, 64, 1.2f, 0.0200f, 1.1f, {}, 0.0f));
	v3 t = V(0.098f, 1.020f, 0.052f); k.push_back(lay({t + V(-0.060f, 0.040f, 0.030f), t + V(-0.016f, 0.018f, 0.018f), t, t + V(0.008f, -0.080f, 0.004f), STONE_ + V(0, 0.170f, 0), STONE_ + V(0, 0.082f, 0)}, 0.0092f, 67, 1.1f));
	for (int j = 0; j < 2; j++) { std::vector<v3> q; for (int i = 0; i < 12; i++) { float w = i * 0.5235988f, r = 1.10f; q.push_back(STONE_ + V(j ? 0.066f * r * std::cos(w) : 0.012f * std::sin(w), 0.084f * std::sin(w) * r, j ? 0.010f : 0.056f * r * std::cos(w))); } k.push_back(lay(q, 0.0080f, 65 + j, 1.1f, 0.0f, true, 4)); }                                   // 十字捆住的石头
	return k;
}
static const std::vector<strand> TIE = ropes();
static const rock_ KNOCK = {STONE_, V(0.072f, 0.092f, 0.062f), 0.3f, 0.2f, 41};
static const rock_ FOOT[] = {{V(-0.580f, 0.020f, 0.050f), V(0.110f, 0.080f, 0.100f), 0.4f, 0.10f, 11}, {V(-0.110f, 0.035f, 0.080f), V(0.150f, 0.095f, 0.110f), -0.3f, -0.12f, 12}, {V(-0.330f, 0.030f, -0.205f), V(0.150f, 0.090f, 0.100f), 0.9f, 0.05f, 14}};
static void build(v3 p, hit& h) {
	put(h, post(p)); if (p.y > 0.90f) put(h, share(p)); if (p.y > 0.46f) { put(h, stone(p, KNOCK)); for (const strand& k : TIE) put(h, rope(p, k)); }
	if (p.y < 0.30f) footing(p, h, FOOT, 0.022f, 0.060f, 95);
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.id == 21) {                                                        // 犁铧：厚厚一层锈，翻过土的那半边还光，敲得最多的一块磨亮了，四周一圈小坑
		const float x = q.t, y = q.a, hit_ = std::sqrt(sqr(x + 0.030f) + sqr(y + 0.190f)); float worn = step01(0.02f, 0.50f, -y * 1.6f + 0.35f * gn(V(x * 14.0f, y * 5.0f, 0.5f), 971) - 0.30f); c.alb = mix(c.alb, V(0.135f, 0.120f, 0.105f) * (1.0f + 0.35f * gn(V(x * 180.0f, y * 14.0f, 1.5f), 972)), 0.45f * worn); c.rough = mix(c.rough, 0.55f, 0.6f * worn);
		float b = bell(hit_, 0.034f), ring = step01(0.085f, 0.030f, hit_) * step01(0.32f, 0.22f, worley(V(x * 85.0f, y * 85.0f, 0.5f), 973).f1); c.alb = mix(c.alb, V(0.40f, 0.39f, 0.37f), std::fmin(0.85f * b + 0.55f * ring, 0.9f)); c.rough = mix(c.rough, 0.30f, std::fmax(b, 0.7f * ring));
	}
	if (q.id == KNOCK.id) { v3 u = norm(EYE + PU * -0.19f - STONE_); float f = step01(0.55f, 0.90f, dot(norm(p - STONE_), u)); c.alb = mix(c.alb, V(0.50f, 0.49f, 0.46f) * (1.0f + 0.3f * gn(p * 150.0f, 974)), 0.60f * f); }             // 石头老拿这一头敲，敲白了
	if (q.mat == WOOD && q.id == POST.k.id) {
		float t = q.t + q.L, g = 0; for (int i = 0; i < 3; i++) g = std::fmax(g, bell(t - 0.80f - 0.052f * i - 0.02f * std::sin(std::atan2(q.b, q.a)), 0.016f)); c.alb = mix(c.alb, c.alb * 0.62f, g); c.rough = mix(c.rough, 0.34f, 0.8f * g);                                       // 缆绳磨出来的槽，又黑又滑
		float s = step01(1.42f, 1.30f, p.y) * step01(0.62f, 1.10f, p.y) * step01(0.05f, 0.55f, n.z) * step01(0.05f, 0.5f, gn(V(p.x * 60.0f - p.y * 26.0f, p.y * 2.0f, 0.5f), 975) + 0.25f); c.alb = mix(c.alb, V(0.088f, 0.050f, 0.031f), 0.55f * s);                             // 犁铧上淌下来的锈水
		for (int i = 0; i < 3; i++) { float l = 0.150f + 0.062f * i + 0.010f * gn(V(p.x * 6.0f, i, p.z * 6.0f), 976); c.alb = mix(c.alb, V(0.300f, 0.290f, 0.260f), 0.30f * bell(p.y - l, 0.0055f)); } float low = step01(0.200f, 0.100f, p.y + 0.015f * gn(p * 20.0f, 977)); c.alb = mix(c.alb, V(0.050f, 0.054f, 0.044f), 0.75f * low); c.rough = mix(c.rough, 0.40f, low);      // 水落一回留一道印，脚下常泡着的发黑发滑
	}
	splash(p, n, c, 0.12f, 0.5f);
}
#include "goods_end.hpp"

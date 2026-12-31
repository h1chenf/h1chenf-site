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
// 一片旧犁铧：肩膀圆、两边鼓着收成一个磨钝的尖，当中一道脊，上头一截銎口的铁箍，绳子从箍上的眼里穿过去；挨着桩的左肩膀磕掉了一角，跟桩子之间透得出一道天光。上头要是一道往下凹的弧、两角翘起来，就像斧子。x 横、y 竖，从穿绳的眼量起
static const v3 EYE = V(0.392f, 1.396f, 0.108f);
static const v3 PN = norm(V(-0.16f, 0.05f, 1.0f)), PU = norm(V(0.10f, 1, 0) - PN * dot(V(0.10f, 1, 0), PN)), PX = cross(PU, PN);
static const outline SHARE = [] { outline o; o.q = {V(-0.052f, 0.046f, 0), V(-0.014f, 0.040f, 0), V(0.018f, 0.050f, 0), V(0.051f, 0.043f, 0), V(0.058f, -0.026f, 0), V(0.094f, -0.040f, 0), V(0.131f, -0.063f, 0), V(0.154f, -0.100f, 0), V(0.157f, -0.150f, 0), V(0.142f, -0.216f, 0), V(0.113f, -0.292f, 0), V(0.074f, -0.368f, 0), V(0.032f, -0.436f, 0), V(0.010f, -0.468f, 0), V(-0.014f, -0.472f, 0), V(-0.036f, -0.448f, 0), V(-0.075f, -0.384f, 0), V(-0.112f, -0.308f, 0), V(-0.138f, -0.236f, 0), V(-0.150f, -0.186f, 0), V(-0.126f, -0.170f, 0), V(-0.104f, -0.144f, 0), V(-0.092f, -0.110f, 0), V(-0.086f, -0.074f, 0), V(-0.058f, -0.052f, 0), V(-0.057f, -0.026f, 0)}; return o; }();
struct dent { float x, y, r, flat, turn, fresh; float at(float u, float v) const { float c = std::cos(turn), n = std::sin(turn), a = c * (u - x) + n * (v - y), b = (-n * (u - x) + c * (v - y)) / flat; return std::sqrt(a * a + b * b) / r; } };      // at：离坑心几个半径
static const std::vector<dent> DENTS = [] { std::vector<dent> o; for (int i = 0; i < 64; i++) { bool now = i < 44; float a = 6.2831853f * rnd1(i, 961), q = (now ? 0.026f : 0.060f) * std::sqrt(-std::log(1.0f - 0.95f * rnd1(i, 962))); o.push_back({-0.004f + q * std::cos(a), -0.186f + 1.30f * q * std::sin(a), 0.0032f + 0.0050f * sqr(rnd1(i, 963)), 0.45f + 0.55f * rnd1(i, 966), 3.14159f * rnd1(i, 967), now ? 0.35f + 0.65f * rnd1(i, 965) : 0.0f}); } return o; }();      // 新的挤成一片，往外越来越稀，长的扁的都有；早先的散得更开
static hit share(v3 p) {
	v3 e = p - EYE; float far = len(e + PU * 0.17f); if (far > 0.38f) return iron(far - 0.34f, p, 21); float x = dot(e, PX), y = dot(e, PU), z = dot(e, PN);
	float ridge = 0.030f * bell(x + 0.004f, 0.056f) * step01(-0.42f, -0.06f, y), mid = -(0.55f + 7.0f * step01(-0.085f, -0.030f, y)) * x * x + ridge + 0.10f * sqr(std::fmin(y + 0.10f, 0.0f)), th = 0.0058f + 0.0030f * step01(-0.20f, 0.05f, y);                    // 两边往后弯，当中鼓一道脊
	float d = smax(std::fabs(z - mid) - th, SHARE.at(x, y) + 0.0025f * gn(V(x * 40.0f, y * 40.0f, 0.5f), 966), 0.0035f); d = smax(d, 0.0210f - std::sqrt(x * x + y * y), 0.003f);
	if (z > mid && d < 0.01f) { float in = 0, up = 0; for (const dent& k : DENTS) { float r = k.at(x, y); if (r > 2.2f) continue; in = std::fmax(in, k.r * 0.26f * step01(1.05f, 0.15f, r)); up = std::fmax(up, k.r * 0.07f * bell(r - 1.22f, 0.20f)); } d += in - up * step01(0.0004f, 0.0f, in); }
	return iron(d * 0.82f, V(x, y, z), 21, 0.0f);                              // 敲得最多的那一块磨亮了
}
static const v3 STONE_ = V(0.112f, 0.640f, 0.060f);
static const rock_ KNOCK = {STONE_, V(0.072f, 0.092f, 0.062f), 0.3f, 0.2f, 41};
static v3 hug(v3 u) { float r = 0.160f; for (int i = 0; i < 40; i++) { float d = stone(STONE_ + u * r, KNOCK).d; if (d < 0.0070f) break; r -= std::fmax(d - 0.0066f, 0.0008f) * 0.8f; } return STONE_ + u * r; }      // 从外头往里走，挨着石头面停下
static float walk(float y) { for (size_t i = 1; i < POST.k.q.size(); i++) if (POST.k.q[i].y >= y) return POST.k.s[i]; return 0; }
static std::vector<strand> ropes() {
	std::vector<strand> k; v3 a = EYE, top = HANG + V(0.010f, 0.014f, 0.062f);
	k.push_back(lay({a + PN * 0.026f + V(0, 0.010f, 0), a + PN * 0.032f + V(0.004f, 0.056f, 0), mix(a, top, 0.55f) + V(0.004f, 0, 0.030f), top + V(0.004f, -0.020f, 0.026f), top, HANG + V(0.002f, 0.014f, -0.050f), HANG + V(-0.024f, -0.040f, -0.092f), HANG + V(-0.062f, -0.110f, -0.090f)}, 0.0104f, 61, 1.1f));
	k.push_back(lay({a + PN * 0.026f + V(0, 0.010f, 0), a + V(0, 0.0085f, 0), a - PN * 0.024f + V(0, 0.030f, 0), mix(a, top, 0.55f) + V(-0.012f, 0, -0.006f), top + V(-0.012f, -0.030f, 0.004f), top + V(-0.012f, 0.002f, -0.012f), HANG + V(-0.016f, 0.014f, -0.050f)}, 0.0104f, 62, 1.1f));       // 从眼里穿过去，吃着眼的上沿，底下空出一弯天；两股搭在豁口里，绕到桩后头
	k.push_back(coil(SP, walk(1.60f), 2.6f, 0.0104f, 63, 1.9f, 0.0230f, 1.1f, {V(-0.018f, -0.030f, 0.012f), V(-0.050f, -0.100f, 0.016f), V(-0.074f, -0.190f, 0.010f)}, 1.0f));
	k.push_back(coil(SP, walk(1.05f), 2.3f, 0.0092f, 64, 1.2f, 0.0200f, 1.1f, {}, 0.0f));
	v3 t = V(0.098f, 1.020f, 0.052f); k.push_back(lay({t + V(-0.060f, 0.040f, 0.030f), t + V(-0.016f, 0.018f, 0.018f), t, t + V(0.008f, -0.080f, 0.004f), STONE_ + V(0, 0.170f, 0), STONE_ + V(0, 0.082f, 0)}, 0.0092f, 67, 1.1f));
	for (int j = 0; j < 2; j++) {                                        // 十字捆住的石头：一圈绳子贴着石头面走，石头凹下去的地方绷直
		std::vector<v3> q; for (int i = 0; i < 16; i++) { float w = i * 0.3926991f; v3 u = j ? V(std::cos(w), std::sin(w), 0.10f) : V(0.16f * std::sin(w), std::sin(w), std::cos(w)); q.push_back(hug(norm(u))); }
		k.push_back(lay(q, 0.0080f, 65 + j, 1.1f, 0.0f, true, 3));
	}
	return k;
}
static const std::vector<strand> TIE = ropes();
static const rock_ FOOT[] = {{V(-0.580f, 0.020f, 0.050f), V(0.110f, 0.080f, 0.100f), 0.4f, 0.10f, 11}, {V(-0.110f, 0.035f, 0.080f), V(0.150f, 0.095f, 0.110f), -0.3f, -0.12f, 12}, {V(-0.330f, 0.030f, -0.205f), V(0.150f, 0.090f, 0.100f), 0.9f, 0.05f, 14}};
static void build(v3 p, hit& h) {
	put(h, post(p)); if (p.y > 0.84f) put(h, share(p)); if (p.y > 0.46f) { put(h, stone(p, KNOCK)); for (const strand& k : TIE) put(h, rope(p, k)); }
	if (p.y < 0.30f) footing(p, h, FOOT, 0.022f, 0.060f, 95);
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.id == 21) {                                                        // 犁铧：厚厚一层锈，翻过土的那半边还光，敲得最多的一块磨亮了，四周一圈小坑
		const float x = q.t, y = q.a; float tip = step01(-0.230f, -0.440f, y + 0.050f * gn(V(x * 14.0f, y * 5.0f, 0.5f), 971)), grain = gn(V(x * 170.0f + y * 40.0f, y * 13.0f, 1.5f), 972);
		float flake = step01(0.02f, 0.16f, gn(V(x * 26.0f, y * 26.0f, 0.5f), 979) + 0.5f * gn(V(x * 70.0f, y * 70.0f, 0.5f), 980)) * (1.0f - 0.8f * tip); c.alb = mix(c.alb, V(0.112f, 0.074f, 0.050f) * (1.0f + 0.3f * gn(p * 260.0f, 981)), 0.70f * flake); c.rough = mix(c.rough, 0.92f, flake);           // 起了皮的锈
		c.alb = mix(c.alb, V(0.200f, 0.190f, 0.176f) * (1.0f + 0.30f * grain), 0.72f * tip * step01(-0.35f, 0.15f, grain + 0.3f)); c.rough = mix(c.rough, 0.44f, 0.75f * tip);                                                                 // 尖上是土磨光的
		float rim = SHARE.at(x, y), bare = std::fmax(step01(-0.014f, -0.003f, rim + 0.004f * gn(V(x * 60.0f, y * 60.0f, 0.5f), 982)) * step01(-0.02f, 0.10f, x + 0.4f * std::fmax(-y - 0.22f, 0.0f)), 0.8f * bell(x + 0.004f + 0.004f * gn(V(0.5f, y * 30.0f, 0.5f), 983), 0.0090f) * step01(-0.045f, -0.090f, y)); c.alb = mix(c.alb, V(0.165f, 0.150f, 0.136f) * (1.0f + 0.25f * grain), 0.70f * bare); c.rough = mix(c.rough, 0.46f, 0.7f * bare);       // 边上和脊上蹭得露了铁
		float fresh = 0, old = 0; for (const dent& k : DENTS) { float r = k.at(x, y); if (r > 1.8f) continue; float b = step01(1.12f, 0.92f, r + 0.22f * gn(V(x * 420.0f, y * 420.0f, 0.5f), 978)); if (k.fresh > 0.0f) fresh = std::fmax(fresh, b * k.fresh * (0.72f + 0.28f * step01(0.2f, 0.95f, r))); else old = std::fmax(old, b); }
		if (q.b > -0.02f && n.z > 0.0f) { c.alb = mix(c.alb, V(0.052f, 0.038f, 0.030f), 0.6f * old); c.alb = mix(c.alb, V(0.44f, 0.43f, 0.41f), 0.88f * fresh); c.rough = mix(c.rough, 0.28f, fresh); }                                 // 新敲的坑是白铁，早先的又锈上了
	}
	if (q.id == KNOCK.id) { v3 u = norm(EYE + PU * -0.17f - STONE_); float f = step01(0.55f, 0.90f, dot(norm(p - STONE_), u)); c.alb = mix(c.alb, V(0.50f, 0.49f, 0.46f) * (1.0f + 0.3f * gn(p * 150.0f, 974)), 0.60f * f); }             // 石头老拿这一头敲，敲白了
	if (q.mat == WOOD && q.id == POST.k.id) {
		float t = q.t + q.L, g = 0; for (int i = 0; i < 3; i++) g = std::fmax(g, bell(t - 0.80f - 0.052f * i - 0.02f * std::sin(std::atan2(q.b, q.a)), 0.016f)); c.alb = mix(c.alb, c.alb * 0.62f, g); c.rough = mix(c.rough, 0.34f, 0.8f * g);                                       // 缆绳磨出来的槽，又黑又滑
		float s = step01(1.42f, 1.30f, p.y) * step01(0.62f, 1.10f, p.y) * step01(0.05f, 0.55f, n.z) * step01(0.05f, 0.5f, gn(V(p.x * 60.0f - p.y * 26.0f, p.y * 2.0f, 0.5f), 975) + 0.25f); c.alb = mix(c.alb, V(0.088f, 0.050f, 0.031f), 0.55f * s);                             // 犁铧上淌下来的锈水
		for (int i = 0; i < 3; i++) { float l = 0.150f + 0.062f * i + 0.010f * gn(V(p.x * 6.0f, i, p.z * 6.0f), 976); c.alb = mix(c.alb, V(0.300f, 0.290f, 0.260f), 0.30f * bell(p.y - l, 0.0055f)); } float low = step01(0.200f, 0.100f, p.y + 0.015f * gn(p * 20.0f, 977)); c.alb = mix(c.alb, V(0.050f, 0.054f, 0.044f), 0.75f * low); c.rough = mix(c.rough, 0.40f, low);      // 水落一回留一道印，脚下常泡着的发黑发滑
	}
	splash(p, n, c, 0.12f, 0.5f);
}
#include "goods_end.hpp"

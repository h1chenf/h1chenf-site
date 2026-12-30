// 断针砧：半截断了的大铁针，尖朝下楔在木墩里当铁砧，断口让锤子砸平、砸翻了边。针眼正好拿来弯铁：里头穿着一根弯到一半的铁条，两头都耷拉下来，像穿着一根线。
// 木墩是连着根挖出来的，右边一条大根拖出去老远，左边的根锯短了：两边一样往外撇，涂黑了像口钟。
#include "core.hpp"
static const box BOX{V(-0.62f, -0.05f, -0.36f), V(0.62f, 0.94f, 0.44f)};
static const float CELL = 0.0044f, LOW = 0.16f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
static const float TOP = 0.470f;                                            // 木墩多高
static const v3 N0 = V(-0.004f, 0.10f, 0.0f), N1 = V(0.022f, 0.865f, 0.012f);        // 针：从木头里头到顶
static inline v3 needle(v3 p, float* s_) { v3 u = norm(N1 - N0); float s = dot(p - N0, u); v3 o = p - N0 - u * s; *s_ = s; return V(o.x, s, o.z); }
static const float LONG = len(N1 - N0), EYE = 0.600f;                      // 针眼正中离木头里那头多远
static const std::vector<v3> RODP = {V(-0.560f, 0.026f, 0.130f), V(-0.500f, 0.050f, 0.100f), V(-0.405f, 0.230f, 0.030f), V(-0.285f, 0.480f, -0.050f), V(-0.160f, 0.640f, -0.095f), V(-0.050f, 0.698f, -0.080f), V(0.014f, 0.703f, 0.000f), V(0.064f, 0.700f, 0.082f), V(0.150f, 0.672f, 0.124f), V(0.232f, 0.590f, 0.134f), V(0.276f, 0.455f, 0.130f), V(0.288f, 0.330f, 0.122f), V(0.276f, 0.262f, 0.116f)};
static const limb ROOT[] = {grow({V(0.060f, 0.130f, 0.030f), V(0.180f, 0.134f, 0.056f), V(0.290f, 0.104f, 0.086f), V(0.375f, 0.070f, 0.120f), V(0.455f, 0.036f, 0.128f), V(0.540f, -0.040f, 0.116f)}, {0.100f, 0.078f, 0.058f, 0.048f, 0.037f, 0.022f}, 6, 1.0f, 6),
	grow({V(0.200f, 0.110f, -0.020f), V(0.290f, 0.066f, -0.060f), V(0.350f, 0.020f, -0.086f), V(0.390f, -0.040f, -0.100f)}, {0.060f, 0.043f, 0.030f, 0.020f}, 7, 1.0f, 6), grow({V(-0.050f, 0.120f, 0.120f), V(-0.085f, 0.075f, 0.200f), V(-0.110f, 0.030f, 0.262f), V(-0.120f, -0.040f, 0.310f)}, {0.075f, 0.056f, 0.040f, 0.024f}, 8, 1.0f, 6)};
static const strand BENT = lay(RODP, 0.0088f, 31, 0.8f, 0.0f, false, 5);
static void build(v3 p, hit& h) {
	{   // 木墩：一截树根桩，裂了几道，箍着铁
		v3 q = p; float th = std::atan2(q.z, q.x), rho = std::sqrt(q.x * q.x + q.z * q.z), low = step01(0.30f, -0.02f, q.y), R = 0.203f - 0.022f * low * bell(wrapped(th - 3.0f), 0.9f) + 0.012f * low + 0.026f * gn(V(std::cos(th) * 1.6f, q.y * 1.5f, std::sin(th) * 1.6f), 762) + 0.010f * gn(V(std::cos(th) * 5.0f, q.y * 2.5f, std::sin(th) * 5.0f), 766) - 0.012f * step01(0.30f, 0.50f, q.y);
		hit k; k.id = 1; k.t = q.y - 0.23f; k.a = th * R; k.b = rho - R; k.L = 0.24f; k.W = 0.3f; k.deep = 1.2f; float cr = 9.0f; for (int i = 0; i < 4; i++) { float a = 0.4f + 1.62f * i + 0.10f * gn(V(q.y * 7.0f, i, 0), 763); cr = std::fmin(cr, std::fabs(wrapped(th - a)) * rho - 0.0055f * step01(0.03f, 0.18f, rho) * step01(-0.05f, 0.45f, q.y)); }
		float tilt = q.y - TOP - 0.030f * q.x + 0.010f * step01(0.12f, 0.02f, rho) + 0.070f * step01(0.10f, 0.22f, q.x + 0.4f * q.z) * step01(0.05f, 0.16f, q.x); k.d = smax(smax(rho - R, tilt, 0.012f), -cr, 0.004f) * 0.85f; for (const limb& m : ROOT) { hit t = branch(p, m, 0.6f); t.deep = 1.2f; float d = smin(k.d, t.d, 0.040f); if (t.d < k.d) { t.id = m.k.id; k = t; } k.d = d; } put(h, k);
		put(h, iron(smax(std::fabs(rho - R - 0.0040f) - 0.0042f, std::fabs(q.y - 0.370f - 0.020f * q.x) - 0.0170f, 0.002f), V(th * R, q.y, rho), 2, 0.15f));
	}
	{   // 针
		float s; v3 q = needle(p, &s); float u = s / LONG, rad = mix(0.026f, 0.047f, std::pow(sat(u), 0.8f)), rho = std::sqrt(q.x * q.x + q.z * q.z);
		float flat = bell(s - EYE, 0.105f); float d = std::sqrt(sqr(q.x / (1.0f + 0.32f * flat)) + sqr(q.z * (1.0f + 0.45f * flat))) - rad;                          // 针眼那儿压扁了
		d = smin(d, smax(rho - rad * 1.42f, std::fabs(s - LONG + 0.016f) - 0.017f, 0.010f), 0.012f);                                                                // 顶上砸翻了边
		d = smax(d, s - LONG - 0.004f * gn(V(q.x * 18.0f, 0.5f, q.z * 18.0f), 764) + 0.10f * q.x, 0.004f); d = smax(d, 0.05f - s, 0.003f);
		float e = std::sqrt(sqr(q.x) + sqr(std::fmax(std::fabs(s - EYE) - 0.052f, 0.0f))) - 0.0185f; d = smax(d, -e, 0.005f); hit k = iron(d, V(q.x, s, q.z), 11, 0.0f); k.worn = std::fmax(step01(LONG - 0.05f, LONG - 0.004f, s), 0.40f * step01(TOP + 0.02f, TOP + 0.12f, p.y)); put(h, k);      // 天天有人在上头打铁，擦来擦去，针身也不全黑
	}
	{ hit k = rope(p, BENT); k.mat = IRON; k.d += 0.0008f * gn(p * 60.0f, 765); put(h, k); }
	if (p.y < 0.14f) { float th = std::atan2(p.z, p.x), o = std::sqrt(p.x * p.x + p.z * p.z) - 0.200f - 0.02f * gn(V(std::cos(th) * 2.0f, 0.5f, std::sin(th) * 2.0f), 761); o = std::fmin(o, std::fmin(len(V(p.x - 0.490f, 0, p.z - 0.122f)) - 0.040f, len(V(p.x + 0.116f, 0, p.z - 0.282f)) - 0.036f)); if (o < 0.12f) put(h, silt(p, std::fmax(o, -0.03f), 0.030f, 0.080f, 91)); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	splash(p, n, c, 0.13f, 0.7f); float rho = std::sqrt(p.x * p.x + p.z * p.z), th = std::atan2(p.z, p.x);
	if (q.mat == WOOD) {                                                      // 墩子顶上叫烧红的铁烫的：一道一道黑印，针跟前最密；铁箍底下淌锈
		float up = step01(0.35f, 0.8f, n.y), b = 0.0f; for (int i = 0; i < 9; i++) { float a = 6.2831853f * rnd1(i, 821), r = 0.05f + 0.13f * rnd1(i, 822), t = 3.1f * rnd1(i, 823), x = p.x - r * std::cos(a), z = p.z - r * std::sin(a), u = x * std::cos(t) + z * std::sin(t), v = -x * std::sin(t) + z * std::cos(t); b = std::fmax(b, step01(0.0085f, 0.0030f, std::fabs(v) + 0.0016f * gn(p * 90.0f, 824)) * step01(0.055f + 0.03f * rnd1(i, 825), 0.035f, std::fabs(u))); }
		b = std::fmax(b * up, up * step01(0.090f, 0.045f, rho + 0.020f * gn(p * 30.0f, 826))); c.alb = mix(c.alb, V(0.022f, 0.021f, 0.020f), 0.88f * b); c.rough = mix(c.rough, 0.95f, b);
		float low = 0.353f - 0.020f * -p.x - p.y; if (low > 0.0f && low < 0.24f) { float run = step01(0.02f, 0.48f, gn(V(th * 9.0f, p.y * 1.4f, 0.5f), 827) + 0.4f * gn(V(th * 26.0f, p.y * 3.0f, 1.5f), 828)) * step01(0.24f, 0.0f, low); c.alb = mix(c.alb, V(0.085f, 0.048f, 0.030f), 0.60f * run); }
	}
	if (q.id == 11) {                                                         // 针：黑铁皮；顶上叫锤子砸得发亮，针眼里头叫铁条蹭亮，插进木头那一圈锈透
		float s = q.a, eye_ = bell(s - EYE, 0.075f) * step01(0.030f, 0.021f, std::fabs(q.t)), foot = step01(TOP + 0.050f, TOP - 0.03f, p.y + 0.012f * gn(p * 40.0f, 829)); c.alb = mix(c.alb, V(0.20f, 0.20f, 0.205f), 0.65f * eye_); c.rough = mix(c.rough, 0.34f, eye_); c.alb = mix(c.alb, V(0.098f, 0.055f, 0.032f) * (1.0f + 0.5f * gn(p * 90.0f, 830)), 0.8f * foot); c.rough = mix(c.rough, 0.9f, foot);
	}
	if (q.id == 31) { float hot = bell(p.x - 0.02f, 0.11f); c.alb = mix(c.alb, V(0.030f, 0.030f, 0.032f), 0.7f * hot); c.rough = mix(c.rough, 0.55f, hot); }
}
#include "goods_end.hpp"

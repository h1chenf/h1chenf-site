// 石轮的架子：前后各两根木头交叉着架住轴，后头有一根一直长上去、弯过来，梢上吊一只锥了眼的铁罐往石头上滴水；底下拿一只破缸的底当水槽。
#include "core.hpp"
static const box BOX{V(-0.80f, -0.06f, -0.62f), V(0.86f, 1.88f, 0.74f)};
static const float CELL = 0.0064f, LOW = 0.18f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"

// 前后各两根木头交叉着，轴就搁在交叉的丫口里；底下叉开，透得见亮
static const limb POST[] = {
	grow({V(-0.545f, -0.16f, 0.300f), V(-0.470f, 0.02f, 0.306f), V(-0.260f, 0.38f, 0.330f), V(-0.030f, 0.700f, 0.352f), V(0.075f, 0.880f, 0.360f)}, {0.036f, 0.036f, 0.034f, 0.031f, 0.025f}, 1, 0.95f, 6),
	grow({V(0.500f, -0.16f, 0.372f), V(0.430f, 0.02f, 0.374f), V(0.236f, 0.36f, 0.390f), V(0.028f, 0.690f, 0.408f), V(-0.090f, 0.900f, 0.414f)}, {0.037f, 0.036f, 0.034f, 0.030f, 0.024f}, 2, 0.95f, 6),
	grow({V(-0.470f, -0.16f, -0.372f), V(-0.410f, 0.02f, -0.376f), V(-0.230f, 0.36f, -0.392f), V(-0.026f, 0.692f, -0.408f), V(0.092f, 0.905f, -0.414f)}, {0.037f, 0.036f, 0.034f, 0.030f, 0.024f}, 3, 0.95f, 6),
	grow({V(0.590f, -0.16f, -0.290f), V(0.520f, 0.02f, -0.296f), V(0.270f, 0.40f, -0.326f), V(0.024f, 0.705f, -0.352f), V(-0.220f, 0.980f, -0.350f), V(-0.420f, 1.250f, -0.300f), V(-0.440f, 1.520f, -0.200f), V(-0.300f, 1.730f, -0.090f), V(-0.070f, 1.800f, 0.000f), V(0.090f, 1.760f, 0.020f)}, {0.044f, 0.043f, 0.039f, 0.036f, 0.033f, 0.029f, 0.025f, 0.020f, 0.014f, 0.010f}, 4, 0.95f, 7)};
static const spine P1{&POST[0]}, P3{&POST[2]}, P4{&POST[3]};
static const strand LASH[] = {coil(P1, 0.945f, 4.2f, 0.0080f, 43, 0.4f, 0.017f, 1.15f, {V(0.02f, -0.05f, 0.02f), V(0.03f, -0.16f, 0.02f)}, 0.8f, 0.055f), coil(P3, 0.930f, 4.2f, 0.0080f, 44, 1.4f, 0.017f, 1.15f, {V(0.02f, -0.05f, -0.02f), V(0.03f, -0.12f, -0.02f)}, 0.8f, 0.050f)};
// 水槽：一只破缸剩下的底，矮矮一圈，石轮的下沿正好泡在里头
static const v3 JC = V(0.010f, -0.020f, 0.0f); static const float WATERY = 0.412f;
static float jar_r(float y) { return 0.175f + 0.110f * std::sin(clampf(y / 0.60f, 0.0f, 1.0f) * 1.7f); }
static float rim_at(float th) { return 0.455f + 0.030f * gn(V(std::cos(th) * 1.7f, 0.5f, std::sin(th) * 1.7f), 761) + 0.016f * gn(V(std::cos(th) * 5.0f, 1.5f, std::sin(th) * 5.0f), 762) + 0.050f * bell(wrapped(th - 2.7f), 0.55f); }
static void jar(v3 p, hit& h) {
	v3 q = p - JC; float rho = std::sqrt(q.x * q.x + q.z * q.z); if (rho > 0.40f || q.y > 0.62f) { h.d = std::fmin(h.d, std::fmax(rho - 0.32f, q.y - 0.56f)); return; }
	float th = std::atan2(q.z, q.x), R = jar_r(q.y) + 0.006f * gn(V(std::cos(th) * 1.3f, q.y * 3.0f, std::sin(th) * 1.3f), 763); hit k; k.mat = CLAY; k.id = 21; k.t = th * R; k.a = q.y; k.b = rho - R; k.L = 0.3f;
	k.d = smax(std::fabs(rho - R) - 0.0115f, q.y - rim_at(th), 0.004f); k.d = smin(k.d, smax(std::fabs(q.y - 0.045f) - 0.016f, rho - R, 0.004f), 0.02f) * 0.8f; put(h, k);
	hit w; w.mat = WATER; w.id = 22; w.t = q.x; w.a = q.y; w.b = q.z; w.d = std::fmax(p.y - WATERY, rho - R + 0.004f); w.d = std::fmax(w.d, 0.05f - q.y); put(h, w);
}
// 滴水的铁罐：一只锥了眼的小铁罐，铁丝吊着
static const v3 CAN = V(0.000f, 1.530f, 0.012f);
static void can(v3 p, hit& h) {
	v3 q = into(p - CAN, 0.4f, 0.0f, 0.10f); float rho = std::sqrt(q.x * q.x + q.z * q.z), far = std::fmax(rho - 0.08f, std::fabs(q.y) - 0.11f); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	float R = 0.056f + 0.0035f * bell(std::fabs(q.y) - 0.062f, 0.006f) - 0.006f * std::exp(-sqr((q.x - 0.05f) / 0.03f) - sqr((q.y + 0.01f) / 0.03f)); hit k = iron(smax(smax(std::fabs(rho - R) - 0.0044f, std::fabs(q.y) - 0.074f, 0.0015f), -9.0f, 0.001f), q, 25, 0.1f);
	k.d = std::fmin(k.d, smax(std::fabs(q.y + 0.030f) - 0.0440f, rho - R, 0.0015f)); put(h, k);
}
static const strand WIRE[] = {lay({CAN + V(-0.056f, 0.055f, 0.0f), CAN + V(-0.050f, 0.110f, 0.0f), CAN + V(-0.006f, 0.205f, 0.0f), V(0.000f, 1.800f, 0.012f)}, 0.0042f, 31, 0.6f), lay({CAN + V(0.056f, 0.060f, 0.0f), CAN + V(0.050f, 0.115f, 0.0f), CAN + V(0.010f, 0.205f, 0.0f), V(0.006f, 1.800f, 0.012f)}, 0.0042f, 32, 0.6f)};
// 搁刀的横木：右边两根矮桩顶着，叫刀背压出一道道槽
static const v3 R0 = V(0.560f, 0.900f, -0.235f), R1 = V(0.552f, 0.892f, 0.250f);
static const limb STAKE[] = {grow({V(0.700f, -0.20f, 0.215f), V(0.676f, 0.05f, 0.212f), V(0.604f, 0.50f, 0.206f), V(0.540f, 0.935f, 0.198f)}, {0.030f, 0.029f, 0.026f, 0.024f}, 7, 0.95f, 5), grow({V(0.730f, -0.20f, -0.200f), V(0.700f, 0.05f, -0.196f), V(0.624f, 0.50f, -0.192f), V(0.552f, 0.955f, -0.186f)}, {0.030f, 0.028f, 0.026f, 0.023f}, 8, 0.95f, 5)};
static const spine S7{&STAKE[0]}, S8{&STAKE[1]};
static const strand TIE[] = {coil(S7, 1.080f, 3.4f, 0.0070f, 41, 0.4f, 0.016f, 1.15f, {V(0.02f, -0.05f, 0.02f), V(0.03f, -0.15f, 0.02f)}), coil(S8, 1.090f, 3.4f, 0.0070f, 42, 1.4f, 0.016f, 1.15f, {V(0.02f, -0.05f, -0.02f), V(0.03f, -0.12f, -0.02f)})};
static const rock_ ROCKS[] = {{V(-0.640f, 0.030f, 0.580f), V(0.110f, 0.070f, 0.090f), 0.4f, 0.0f, 81}, {V(0.500f, 0.010f, 0.420f), V(0.090f, 0.070f, 0.080f), 1.0f, 0.1f, 82}, {V(-0.500f, 0.014f, -0.400f), V(0.110f, 0.080f, 0.090f), 0.2f, -0.1f, 83}};
static void build(v3 p, hit& h) {
	for (const limb& m : POST) { hit t = branch(p, m, 0.8f); t.deep = 0.7f; t.d = smax(t.d, t.t + t.L - m.k.s.back() + 0.012f, 0.003f); put(h, t); }
	for (const limb& m : STAKE) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; t.d = smax(t.d, t.t + t.L - m.k.s.back() + 0.012f, 0.004f); put(h, t); }
	put(h, stick(p, R0, R1, 0.0235f, 0.0215f, 9, 1.0f, 0.004f, 0.004f));
	for (const strand& k : TIE) put(h, rope(p, k));
	for (const strand& k : LASH) put(h, rope(p, k));
	for (const strand& k : WIRE) { hit w = rope(p, k); w.mat = IRON; put(h, w); }
	jar(p, h); can(p, h);
	for (const rock_& k : ROCKS) put(h, stone(p, k));
	if (p.y < 0.14f) {
		float o = std::sqrt(sqr(p.x - JC.x) + sqr(p.z)) - 0.190f; for (const rock_& k : ROCKS) o = std::fmin(o, std::sqrt(sqr(p.x - k.c.x) + sqr(p.z - k.c.z)) - 0.8f * k.r.x); for (const limb& m : POST) o = std::fmin(o, len(V(p.x - m.k.q[6].x, 0, p.z - m.k.q[6].z)) - 0.040f);
		o = std::fmin(o, std::fmin(len(V(p.x - 0.680f, 0, p.z - 0.212f)), len(V(p.x - 0.706f, 0, p.z + 0.197f))) - 0.03f); if (o < 0.16f) put(h, silt(p, std::fmax(o, -0.03f), 0.036f, 0.12f, 91));
	}
}
extern "C" void prepare() { cast(1.7f, false); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"

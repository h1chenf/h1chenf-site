// 歇着的背架：两根边框往前佝着，近处那根的梢弯下来，倒扣着一口小锅；搁东西的两根杈往前伸，底下拿一根带杈的棍子撑住。架子上什么也没有。
// 外头蒙的布是另一件，会动（resting.py、stage/rest.gd）：蒙上了，锅顶成低着的头，横木顶成肩，两根杈顶成膝盖；布底下露着两条木腿。
#include "core.hpp"
static const box BOX{V(-0.50f, -0.06f, -0.36f), V(0.50f, 1.24f, 0.36f)};
static const float CELL = 0.0046f, LOW = 0.13f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "pack.hpp"

static const strand LASH[] = {
	coil(spine{&RAIL[0]}, 1.075f, 3.2f, 0.0062f, 41, 0.4f, 0.0135f, 1.10f, {V(0.02f, -0.04f, 0.02f), V(0.026f, -0.11f, 0.024f)}, 0.8f, 0.018f), coil(spine{&RAIL[1]}, 1.030f, 3.2f, 0.0062f, 42, 1.0f, 0.0135f, 1.10f, {V(0.02f, -0.04f, -0.02f), V(0.024f, -0.10f, -0.02f)}, 0.8f, 0.018f),
	coil(spine{&RAIL[0]}, 0.700f, 3.6f, 0.0062f, 43, 2.0f, 0.0135f, 1.05f, {V(0.02f, -0.03f, 0.02f), V(0.03f, -0.12f, 0.02f)}, 0.8f, 0.018f), coil(spine{&RAIL[1]}, 0.690f, 3.6f, 0.0062f, 44, 0.0f, 0.0135f, 1.05f, {V(0.02f, -0.03f, -0.02f), V(0.02f, -0.09f, -0.02f)}, 0.8f, 0.018f),
	coil(spine{&RAIL[0]}, 0.455f, 3.0f, 0.0062f, 45, 1.0f, 0.0135f, 1.05f, {V(0.02f, -0.04f, 0.01f), V(0.02f, -0.08f, 0.012f)}, 0.8f, 0.016f), coil(spine{&RAIL[1]}, 0.450f, 3.0f, 0.0062f, 46, 0.5f, 0.0135f, 1.05f, {}, 0.8f, 0.016f)};
static const strand BIND = lay({FORK + V(0.030f, 0.030f, -0.030f), FORK + V(-0.034f, 0.020f, -0.012f), FORK + V(-0.030f, 0.044f, 0.030f), FORK + V(0.034f, 0.040f, 0.024f), FORK + V(0.030f, 0.012f, -0.020f), FORK + V(-0.032f, 0.006f, 0.004f), FORK + V(-0.010f, -0.020f, 0.034f), FORK + V(0.004f, -0.080f, 0.036f), FORK + V(-0.004f, -0.140f, 0.030f)}, 0.0060f, 47, 1.1f, 0.8f);
static hit pot(v3 p) {                                                        // 倒扣的深铁锅：圆底朝上，口沿翻出来一圈，两边各一只小耳朵
	v3 q = p - POT; float y = dot(q, POTUP); v3 o = q - POTUP * y, X = V(POTUP.y, -POTUP.x, 0); float rho = len(o), R = POTR, th = std::atan2(o.z, dot(o, X)), wide = R + 0.006f * step01(0.0f, -POTD, y);
	float ball = std::sqrt(sqr(rho) + sqr(std::fmax(y, 0.0f) * 1.06f)) - wide - 0.0016f * gn(V(std::cos(th) * 2.0f, std::sin(th) * 2.0f, y * 12.0f), 761), d = smax(std::fabs(ball) - 0.0036f, -y - POTD, 0.002f); d = smin(d, len(V(rho - wide - 0.004f, y + POTD - 0.003f, 0)) - 0.0062f, 0.004f);
	for (float g : {1.0f, -1.0f}) { v3 e = V(dot(o, X), y + POTD - 0.034f, o.z * g - wide - 0.010f); d = std::fmin(d, len(V(std::sqrt(sqr(e.x) + sqr(e.y)) - 0.016f, e.z, 0)) - 0.0050f); }
	hit h = iron(d, V(th * R, y, ball), 8, 0.1f); return h;
}
static void build(v3 p, hit& h) {
	for (const limb& m : RAIL) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; t.worn = 0.55f * step01(0.70f, 0.86f, p.y) * step01(1.02f, 0.94f, p.y); put(h, t); }
	for (const limb& m : PRONG) { hit t = branch(p, m, 0.5f); t.deep = 0.5f; t.worn = 0.35f; put(h, t); }
	{ hit t = branch(p, PROP, 0.9f); t.deep = 0.5f; t.worn = 0.5f * bell(p.y - 0.46f, 0.10f); put(h, t); for (const limb& m : TINE) { hit k = branch(p, m, 0.0f); k.deep = 0.4f; k.d = smin(h.d, k.d, 0.008f); if (k.d < h.d) h = k; } }
	for (const bar_& b : BARS) { hit t = stick(p, b.a, b.b, b.r, b.r * 0.92f, b.id, 0.95f, 0.004f, 0.004f); t.worn = b.id == 11 ? 0.7f * bell(p.z, 0.16f) : 0.15f; put(h, t); }
	for (const strand& k : LASH) put(h, rope(p, k));
	put(h, rope(p, BIND)); for (const strand& k : STRAP) { hit t = rope(p, k); t.tone = 0.7f; put(h, t); }
	put(h, pot(p));
	if (p.y < 0.12f) { float o = 9; for (const v3& f : FEET) o = std::fmin(o, len(V(p.x - f.x, 0, p.z - f.z)) - 0.018f); if (o < 0.14f) put(h, silt(p, std::fmax(o, -0.03f), 0.026f, 0.085f, 91)); }
}
extern "C" void prepare() { cast(1.7f, false); }
extern "C" int posts_(float* o) {                                              // 布碰得着的木头，一截一截（两头、粗细），给 resting.py
	int n = 0; auto one = [&](v3 a, float ra, v3 b, float rb) { float k[8] = {a.x, a.y, a.z, ra, b.x, b.y, b.z, rb}; for (float v : k) o[n++] = v; };
	auto line = [&](const std::vector<v3>& q, const std::vector<float>* r, float R, int step) { for (int i = 0; i + 1 < (int)q.size(); i += step) { int j = std::min(i + step, (int)q.size() - 1); one(q[i], r ? (*r)[i] : R, q[j], r ? (*r)[j] : R); } };
	for (const limb& m : RAIL) { line(m.k.q, &m.r, 0, 6); }
	for (const limb& m : PRONG) { line(m.k.q, &m.r, 0, 6); v3 e = m.k.q.back(); one(e, 0.030f, e + V(0.001f, 0, 0), 0.030f); }                   // 梢上当成圆疙瘩，布才不从尖上穿过去
	line(PROP.k.q, &PROP.r, 0, 7); for (const limb& m : TINE) { line(m.k.q, &m.r, 0, 5); }
	for (const bar_& b : BARS) { one(b.a, b.r, b.b, b.r); one(b.a, 0.022f, b.a + V(0, 0, 0.001f), 0.022f); one(b.b, 0.022f, b.b + V(0, 0, -0.001f), 0.022f); }
	for (const strand& k : STRAP) { line(k.q, nullptr, k.r, 6); }
	one(POT - POTUP * (POTD - 0.01f), POTR + 0.010f, POT, POTR + 0.005f); return n / 8;
}
extern "C" void neck_(float* o) { const v3 k[] = {NECK, NAX, POT + POTUP * (POTR + 0.012f)}; for (int i = 0; i < 3; i++) { o[i * 3] = k[i].x; o[i * 3 + 1] = k[i].y; o[i * 3 + 2] = k[i].z; } }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	splash(p, n, c, 0.24f, 0.8f);
	if (q.id == 8) { float soot = step01(-0.03f, 0.05f, dot(p - POT, POTUP) + 0.02f * gn(p * 24.0f, 771)); c.alb = mix(c.alb, V(0.020f, 0.020f, 0.021f), 0.8f * soot); c.rough = mix(c.rough, 0.9f, soot); }                  // 锅底一层烟灰
}
#include "goods_end.hpp"

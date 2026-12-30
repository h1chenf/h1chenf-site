// 歇着的背架：两根边框当腰背，近处那根的梢弯过来，倒扣着一口小锅；搁东西的两根杈往前伸、往一块儿靠，各拿一条带杈的粗腿撑住，两条腿一前一后离一掌。架子上什么也没有。
// 外头蒙的布是另一件，会动（resting.py、stage/rest.gd）：蒙上了，锅顶成低着的头，横木顶成肩，两根杈顶成平平的膝盖；布从背后一直拖到地，拿一块石头压着，底下只露前头两条腿，像个人坐着。
#include "core.hpp"
static const box BOX{V(-0.56f, -0.06f, -0.38f), V(0.68f, 1.24f, 0.38f)};
static const float CELL = 0.0048f, LOW = 0.13f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "pack.hpp"

// 丁字口的绑法：绕到边框背后，斜着过来压住杈根的上头，再绕一圈兜住底下，两边正好打成叉。c 口子正中，u 边框往哪儿走，f 杈往哪儿伸，a、b 两根各多粗
static strand cross_(v3 c, v3 u, v3 f, float a, float b, float r, int loops, int id, float tone, std::vector<v3> tail) {
	v3 s = norm(cross(f, u)); if (s.z < 0) s = -s; std::vector<v3> q;
	for (int k = 0; k < loops; k++) { float g = k & 1 ? -1.0f : 1.0f, o = (k / 2) * r * 1.9f, w = 0.0015f * std::sin(k * 2.3f + id); q.push_back(c - f * (a + r) - u * (g * (0.024f + o) + w)); q.push_back(c + s * (a + r * (1.0f + 0.7f * (k & 1))) + f * (0.010f + o) + u * w); q.push_back(c + f * (0.036f + o) + u * (g * (b + r * 0.9f))); q.push_back(c - s * (a + r * (1.0f + 0.7f * (k & 1))) + f * (0.010f + o) - u * w); }
	q.push_back(c - f * (a + r) + u * 0.004f); v3 e = q.back(); for (v3 t : tail) q.push_back(e + t); return lay(q, r, id, tone, 0.8f, false, 6);
}
static const strand LASH[] = {
	coil(spine{&RAIL[0]}, 1.047f, 3.2f, 0.0062f, 41, 3.5f, 0.0135f, 1.10f, {V(0.02f, -0.04f, 0.02f), V(0.026f, -0.11f, 0.024f)}, 0.8f, 0.030f), coil(spine{&RAIL[1]}, 1.048f, 3.2f, 0.0062f, 42, 2.8f, 0.0135f, 1.10f, {V(0.02f, -0.04f, -0.02f), V(0.024f, -0.10f, -0.02f)}, 0.8f, 0.030f),
	coil(spine{&RAIL[0]}, 0.713f, 3.6f, 0.0062f, 43, 3.3f, 0.0135f, 1.05f, {V(0.02f, -0.03f, 0.02f), V(0.03f, -0.12f, 0.02f)}, 0.8f, 0.028f), coil(spine{&RAIL[1]}, 0.708f, 3.6f, 0.0062f, 44, 3.0f, 0.0135f, 1.05f, {V(0.02f, -0.03f, -0.02f), V(0.02f, -0.09f, -0.02f)}, 0.8f, 0.028f),
	coil(spine{&RAIL[0]}, 0.414f, 3.0f, 0.0062f, 45, 3.4f, 0.0135f, 1.05f, {V(0.02f, -0.04f, 0.01f), V(0.02f, -0.08f, 0.012f)}, 0.8f, 0.027f), coil(spine{&RAIL[1]}, 0.408f, 3.0f, 0.0062f, 46, 2.9f, 0.0135f, 1.05f, {}, 0.8f, 0.027f),
	cross_(V(0.290f, 0.450f, 0.188f), norm(V(-0.036f, 0.290f, -0.018f)), norm(V(-1.0f, 0.02f, -0.03f)), 0.0215f, 0.0205f, 0.0064f, 6, 53, 1.08f, {V(0.010f, -0.040f, 0.012f), V(0.014f, -0.105f, 0.014f)}), cross_(V(0.279f, 0.457f, -0.188f), norm(V(-0.036f, 0.300f, 0.016f)), norm(V(-1.0f, 0.02f, 0.04f)), 0.0210f, 0.0205f, 0.0064f, 6, 54, 1.03f, {V(0.010f, -0.040f, -0.012f)})};      // 最后两道是杈根绑在边框上的
// 膝盖那两处：绳子绕着腿上头的杈和横木来回捆，近处那条绳头耷拉着
static strand knee(v3 c, float g, int id, float tone, std::vector<v3> tail) {
	std::vector<v3> q = {c + V(0.036f, -0.022f, 0.012f * g), c + V(0.004f, -0.030f, 0.036f * g), c + V(-0.034f, -0.018f, 0.020f * g), c + V(-0.034f, 0.014f, -0.018f * g), c + V(0.000f, 0.036f, -0.034f * g), c + V(0.036f, 0.030f, -0.010f * g), c + V(0.037f, -0.004f, 0.022f * g), c + V(0.004f, -0.044f, 0.037f * g), c + V(-0.034f, -0.036f, 0.014f * g), c + V(-0.030f, -0.030f, -0.022f * g), c + V(0.006f, -0.042f, -0.034f * g), c + V(0.034f, -0.040f, -0.006f * g), c + V(0.020f, -0.052f, 0.032f * g)};
	v3 e = q.back(); for (v3 t : tail) q.push_back(e + t); return lay(q, 0.0062f, id, tone, 0.8f);
}
static const strand BIND[2] = {knee(V(-0.411f, 0.480f, 0.087f), 1.0f, 47, 1.10f, {V(0.006f, -0.050f, 0.010f), V(0.000f, -0.115f, 0.006f)}), knee(V(-0.334f, 0.478f, -0.073f), -1.0f, 48, 1.05f, {V(0.008f, -0.036f, 0.006f)})};
// 下巴底下收住毯子的那截绳：从两边穿进去，拴在里头的木头上，当前绕两道，朝着人这边打个结，两截绳头耷拉着
static v3 collar(float deg, float r, float y) { float a = deg * 0.0174533f; return NECK + V(-r * std::cos(a), y, r * std::sin(a)); }
static bool NO_CORD = false; extern "C" void bare_(int on) { NO_CORD = on; }      // 毯子避开木头的时候不算这截绳：绳子勒在布外头（resting_look.py）
static const v3 TK = collar(55.0f, 0.0995f, -0.037f);
static const strand CORD[] = {          // 半径照毯子在下巴底下最外头那一层量的（没风的时候），绳子压进布里一半；两头从布里穿进去
	lay({collar(128, 0.052f, -0.006f), collar(108, 0.078f, -0.016f), collar(94, 0.1080f, -0.023f), collar(84, 0.1185f, -0.027f), collar(72, 0.0955f, -0.029f), collar(60, 0.0875f, -0.030f), collar(48, 0.0835f, -0.030f), collar(36, 0.0780f, -0.029f), collar(24, 0.0745f, -0.028f), collar(12, 0.0705f, -0.028f), collar(0, 0.0655f, -0.029f), collar(-12, 0.0625f, -0.030f), collar(-24, 0.0595f, -0.030f), collar(-36, 0.0595f, -0.029f), collar(-48, 0.0625f, -0.028f), collar(-60, 0.0680f, -0.026f), collar(-72, 0.0760f, -0.023f), collar(-86, 0.0850f, -0.017f), collar(-114, 0.052f, -0.004f)}, 0.0056f, 61, 1.15f),
	lay({collar(126, 0.056f, -0.018f), collar(106, 0.086f, -0.029f), collar(92, 0.1180f, -0.037f), collar(82, 0.1245f, -0.041f), collar(70, 0.1005f, -0.043f), collar(60, 0.0945f, -0.044f), collar(48, 0.0905f, -0.043f), collar(36, 0.0850f, -0.042f), collar(24, 0.0815f, -0.042f), collar(12, 0.0795f, -0.043f), collar(0, 0.0745f, -0.043f), collar(-12, 0.0715f, -0.043f), collar(-24, 0.0705f, -0.042f), collar(-38, 0.0690f, -0.041f), collar(-52, 0.0700f, -0.039f), collar(-66, 0.0745f, -0.036f), collar(-80, 0.0825f, -0.031f), collar(-114, 0.054f, -0.016f)}, 0.0056f, 62, 1.15f),
	trefoil(TK, norm(V(-0.55f, 0.1f, 1.0f)), V(0.15f, 1, 0), 0.0165f, 0.0056f, 63, 1.15f, 0.6f, 0.3f),
	lay({TK + V(-0.004f, -0.008f, 0.006f), TK + V(-0.009f, -0.032f, 0.018f), TK + V(-0.016f, -0.078f, 0.030f), TK + V(-0.016f, -0.130f, 0.038f)}, 0.0052f, 64, 1.12f, 1.1f),
	lay({TK + V(0.005f, -0.006f, 0.006f), TK + V(0.013f, -0.028f, 0.020f), TK + V(0.018f, -0.058f, 0.034f), TK + V(0.016f, -0.092f, 0.042f)}, 0.0052f, 65, 1.12f, 1.1f)};
// 压着毯子的那块石头：薄的一头搭在布上，厚的一头落地。背后那截布是靠它留在地上的
static const rock_ HEAVY = {WEIGHT + V(0.056f, 0.034f, 0.014f), V(0.092f, 0.058f, 0.098f), 0.42f, 0.10f, 71};
static hit weight(v3 p) {
	hit h = stone(p, HEAVY); v3 q = p - WEIGHT; if (h.d > 0.05f) return h; float under = mix(0.0135f, -0.030f, step01(0.040f, 0.095f, q.x)) + 0.0015f * gn(p * 30.0f, 791);
	h.tone = 0.52f; h.d = smax(h.d, dot(q - V(0.012f, 0.040f, 0), norm(V(-0.62f, 0.78f, 0.05f))) + 0.0030f * gn(p * 17.0f, 792), 0.008f); h.d = smax(h.d, under - p.y, 0.005f); return h;
}
static hit pot(v3 p) {                                                        // 倒扣的深铁锅：圆底朝上，口沿翻出来一圈，两边各一只小耳朵
	v3 q = p - POT; float y = dot(q, POTUP); v3 o = q - POTUP * y, X = V(POTUP.y, -POTUP.x, 0); float rho = len(o), R = POTR, th = std::atan2(o.z, dot(o, X)), wide = R + 0.006f * step01(0.0f, -POTD, y);
	float ball = std::sqrt(sqr(rho) + sqr(std::fmax(y, 0.0f) * 1.06f)) - wide - 0.0016f * gn(V(std::cos(th) * 2.0f, std::sin(th) * 2.0f, y * 12.0f), 761), d = smax(std::fabs(ball) - 0.0036f, -y - POTD, 0.002f); d = smin(d, len(V(rho - wide - 0.004f, y + POTD - 0.003f, 0)) - 0.0062f, 0.004f);
	for (float g : {1.0f, -1.0f}) { v3 e = V(dot(o, X), y + POTD - 0.034f, o.z * g - wide - 0.010f); d = std::fmin(d, len(V(std::sqrt(sqr(e.x) + sqr(e.y)) - 0.016f, e.z, 0)) - 0.0050f); }
	hit h = iron(d, V(th * R, y, ball), 8, 0.1f); return h;
}
static void build(v3 p, hit& h) {
	for (const limb& m : RAIL) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; t.worn = 0.55f * step01(0.70f, 0.86f, p.y) * step01(1.02f, 0.94f, p.y); put(h, t); }
	for (const limb& m : PRONG) { hit t = branch(p, m, 0.5f); t.deep = 0.5f; t.worn = 0.35f; put(h, t); }
	for (int i = 0; i < 2; i++) { hit t = branch(p, SHIN[i], 0.9f); t.deep = 0.55f; t.worn = 0.45f * bell(p.y - 0.36f, 0.09f); for (int j = 0; j < 2; j++) { hit k = branch(p, TINE[i * 2 + j], 0.0f); k.deep = 0.4f; float d = smin(t.d, k.d, 0.012f); if (k.d < t.d) t = k; t.d = d; } put(h, t); }
	for (const bar_& b : BARS) { hit t = stick(p, b.a, b.b, b.r, b.r * 0.92f, b.id, 0.95f, 0.004f, 0.004f); t.worn = b.id == 11 ? 0.7f * bell(p.z, 0.16f) : b.id == 16 ? 0.45f : 0.15f; put(h, t); }
	for (const strand& k : LASH) put(h, rope(p, k));
	if (!NO_CORD) for (const strand& k : CORD) put(h, rope(p, k));
	for (const strand& k : BIND) put(h, rope(p, k)); for (const strand& k : STRAP) { hit t = rope(p, k); t.tone = 0.7f; put(h, t); }
	put(h, pot(p)); put(h, weight(p));
	if (p.y < 0.12f) { float o = 9; for (const v3& f : FEET) o = std::fmin(o, len(V(p.x - f.x, 0, p.z - f.z)) - 0.018f); if (o < 0.14f) put(h, silt(p, std::fmax(o, -0.03f), 0.026f, 0.085f, 91)); }
}
extern "C" void prepare() { WHOLE = false; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 1.7f); keep_big(G, 0.001f, 300); }      // 下巴底下那圈绳谁也不挨着，别当渣子扔了
extern "C" int posts_(float* o) {                                              // 布碰得着的木头，一截一截（两头、粗细），给 resting.py
	int n = 0; auto one = [&](v3 a, float ra, v3 b, float rb) { float k[8] = {a.x, a.y, a.z, ra, b.x, b.y, b.z, rb}; for (float v : k) o[n++] = v; };
	auto line = [&](const std::vector<v3>& q, const std::vector<float>* r, float R, int step) { for (int i = 0; i + 1 < (int)q.size(); i += step) { int j = std::min(i + step, (int)q.size() - 1); one(q[i], r ? (*r)[i] : R, q[j], r ? (*r)[j] : R); } };
	for (const limb& m : RAIL) { line(m.k.q, &m.r, 0, 6); }
	for (const limb& m : PRONG) { line(m.k.q, &m.r, 0, 6); v3 e = m.k.q.back(); one(e, 0.030f, e + V(0.001f, 0, 0), 0.030f); }                   // 梢上当成圆疙瘩，布才不从尖上穿过去
	for (const limb& m : SHIN) { line(m.k.q, &m.r, 0, 7); } for (const limb& m : TINE) { line(m.k.q, &m.r, 0, 5); }
	for (const bar_& b : BARS) { float e = b.id == 11 ? 0.034f : 0.022f; one(b.a, b.r, b.b, b.r); one(b.a + V(0, 0, 0.010f), e, b.a + V(0, 0, 0.011f), e); one(b.b - V(0, 0, 0.010f), e, b.b - V(0, 0, 0.011f), e); }       // 横木两头当成圆疙瘩，肩上的最大：细了布会让它戳穿
	for (const strand& k : STRAP) { line(k.q, nullptr, k.r, 6); }
	one(POT - POTUP * (POTD - 0.01f), POTR + 0.010f, POT, POTR + 0.005f); return n / 8;
}
extern "C" void neck_(float* o) { const v3 k[] = {NECK, NAX, POT + POTUP * (POTR + 0.012f), WEIGHT}; for (int i = 0; i < 4; i++) { o[i * 3] = k[i].x; o[i * 3 + 1] = k[i].y; o[i * 3 + 2] = k[i].z; } }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	splash(p, n, c, 0.24f, 0.8f);
	if (q.mat == IRON && q.id == 8) { float soot = step01(-0.03f, 0.05f, dot(p - POT, POTUP) + 0.02f * gn(p * 24.0f, 771)); c.alb = mix(c.alb, V(0.020f, 0.020f, 0.021f), 0.8f * soot); c.rough = mix(c.rough, 0.9f, soot); }                  // 锅底一层烟灰
}
#include "goods_end.hpp"

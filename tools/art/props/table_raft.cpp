// 翻过来当船使的桌子：桌面朝下漂着，四条腿朝天，连着脚的那圈横木还在，正好当扶手；右后头那条腿断成两截，上半截吊在横木上。两边绑着封了口的罐子和空桶当浮子，当中捆着一只箱子。
// y = 0 是水面。人站的那半边空着。
#include "core.hpp"
static const box BOX{V(-1.02f, -0.30f, -0.86f), V(1.06f, 0.92f, 0.88f)};
static const float CELL = 0.0056f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const seat ON = {V(0.0f, 0.085f, 0.0f), 0.30f, 0.030f, -0.050f};             // 右边压着箱子，沉一点
static const float LX = 0.590f, LZ = 0.300f, TALL = 0.700f;                 // 腿在哪、多高
static void leg(v3 q, hit& h, float x, float z, float lo, float hi, int id, v3 lean = V(0, 0, 0)) {          // lo、hi：从多高到多高；断的那头是劈开的茬
	v3 l = q - V(x, 0, z); l.x -= lean.x * (l.y - 0.56f); l.z -= lean.z * (l.y - 0.56f); float t = sat(l.y / TALL), w = mix(0.0310f, 0.0200f, t) + 0.0095f * step01(TALL - 0.075f, TALL - 0.045f, l.y), far = std::fmax(std::fmax(std::fabs(l.x), std::fabs(l.z)) - 0.04f, std::fmax(lo - 0.03f - l.y, l.y - hi - 0.03f)); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	l.x += 0.010f * (x > 0 ? -1 : 1) * t; float rag = 0.045f * gn(V(l.x * 70.0f, 0.5f, l.z * 70.0f), 795) + 0.022f * gn(V(l.x * 190.0f, 0.5f, l.z * 190.0f), 796) + 0.9f * l.x, up = l.y - hi + (hi < TALL ? rag : 0.0f), dn = lo - l.y - (lo > 0 ? rag : 0.0f); bool broke = hi < TALL || lo > 0;
	hit k; k.id = id; k.t = l.y - 0.35f; k.a = l.x; k.b = l.z; k.L = 0.35f; k.W = w; k.deep = 0.5f; k.d = smax(smax(std::fabs(l.x) - w, std::fabs(l.z) - w, 0.006f), std::fmax(up, dn), broke ? 0.0012f : 0.005f) * (broke ? 0.6f : 0.85f); put(h, k);
}
static void gusset(v3 q, hit& h, v3 at, float gx, bool side, int id) {                                       // 腿根上的角撑：弯的三角木
	v3 l = q - at; if (side) l = V(l.z, l.y, l.x); l.x *= gx; float far = std::fmax(std::fmax(-l.x, l.x - 0.15f), std::fmax(l.y - 0.15f, -l.y)); if (far > 0.05f || std::fabs(l.z) > 0.08f) return;
	hit k; k.id = id; k.t = 0.7071f * (l.x - l.y); k.a = 0.7071f * (l.x + l.y); k.b = l.z; k.L = 0.1f; k.W = 0.05f; k.deep = 0.4f; float arc = 0.135f - std::sqrt(sqr(l.x - 0.150f) + sqr(l.y - 0.150f)); k.d = smax(smax(arc, std::fmax(l.x - 0.128f, l.y - 0.140f), 0.003f), std::fabs(l.z) - 0.0100f, 0.003f) * 0.9f; k.d = std::fmax(k.d, std::fmax(-l.x, -l.y)); put(h, k);
}
static const jug JUG[] = {{{V(-0.500f, -0.066f, 0.520f), 3.20f, 0.0f, 0.10f}, 0.480f, 0.158f, 0.058f, 101}, {{V(0.560f, -0.056f, -0.530f), -0.06f, 0.0f, 0.10f}, 0.430f, 0.140f, 0.050f, 111}};
static const cask KEG[] = {{{V(0.170f, -0.055f, 0.505f), 0.06f, 0.0f, -Q}, 0.104f, 0.104f, 0.022f, 0.390f, 0.0090f, 13, 120, false, {0.030f, 0.115f, 0.275f, 0.360f}, {}}, {{V(-0.620f, -0.055f, -0.500f), -0.05f, 0.0f, -Q}, 0.092f, 0.092f, 0.020f, 0.360f, 0.0090f, 12, 150, false, {0.028f, 0.105f, 0.255f, 0.332f}, {}}};
static const seat BOXAT = {V(0.265f, 0.142f, -0.040f), 0.14f, 0.0f, 0.0f}; static const crate BOXED = {V(0.235f, 0.122f, 0.165f), 0.0100f, 2, 2, 2, false, false, false, 200, 0.5f, 0.95f};
static std::vector<strand> ropes() {
	std::vector<strand> k; int n = 301; auto loop = [&](float x, float zc, float R, float in, float tilt) { float g = zc > 0 ? 1.0f : -1.0f; k.push_back(route({V(x, -0.060f - R, zc), V(x + tilt * 0.5f, -0.055f, zc + g * R), V(x + tilt, -0.055f + R, zc + g * 0.02f), V(x + tilt, 0.118f, g * (in - 0.025f)), V(x + tilt * 0.6f, 0.012f, g * (in - 0.035f)), V(x, -0.050f, g * in)}, 0.035f, 0.0088f, n++, true, 0.002f, 1.1f)); };
	loop(-0.600f, 0.520f, 0.150f, 0.330f, 0.02f); loop(-0.330f, 0.520f, 0.170f, 0.330f, 0.05f); loop(0.250f, 0.505f, 0.142f, 0.330f, -0.03f); loop(0.480f, 0.505f, 0.140f, 0.330f, 0.02f);
	loop(0.360f, -0.530f, 0.155f, 0.330f, 0.02f); loop(0.600f, -0.530f, 0.140f, 0.330f, 0.02f); loop(-0.540f, -0.500f, 0.128f, 0.330f, 0.02f); loop(-0.340f, -0.500f, 0.128f, 0.330f, -0.02f);
	// 栏杆：一根绳从左边那条腿拉到右边那条，松了，往下坠着
	auto wrap = [&](std::vector<v3>& q, float x, float z, float y, float w, int m, float dir) { for (int i = 0; i <= m; i++) { float a = dir * i * 1.5707963f + 0.785f, r = w * 1.52f; q.push_back(V(x + r * std::cos(a), y + 0.0045f * i, z + r * std::sin(a))); } };
	std::vector<v3> a; wrap(a, -LX + 0.006f, LZ, 0.330f, 0.0265f, 9, 1.0f); a.push_back(V(-0.40f, 0.300f, LZ + 0.032f)); a.push_back(V(-0.10f, 0.226f, LZ + 0.030f)); a.push_back(V(0.20f, 0.222f, LZ + 0.022f)); a.push_back(V(0.44f, 0.280f, LZ + 0.032f)); wrap(a, LX - 0.006f, LZ, 0.330f, 0.0245f, 9, -1.0f); k.push_back(lay(a, 0.0085f, n++, 1.1f, 0.9f, false, 4));
	// 捆箱子的：横着两道，一直绕到桌面底下
	auto at = [&](float x, float y, float z) { return out_(V(x, y, z), BOXAT); }; float Y = BOXED.r.y + 0.024f, Z = BOXED.r.z, w = 0.010f;
	for (float x : {-0.120f, 0.110f}) k.push_back(route({at(x, Y + w, 0.05f), at(x + 0.004f, Y + w, Z + w + 0.010f), at(x + 0.010f, -0.140f, Z + 0.075f), at(x + 0.010f, -0.185f, -Z - 0.060f), at(x, Y + w, -Z - w - 0.010f)}, 0.022f, 0.0088f, n++, true, 0.002f, 1.15f));
	k.push_back(trefoil(at(-0.118f, 0.060f, Z + 0.034f), V(0, 0.2f, 1), V(0, 1, 0), 0.027f, 0.0088f, n++, 1.15f, 0.6f, 0.4f));
	return k;
}
static const std::vector<strand> TIE = ropes();
static void build(v3 p, hit& h) {
	v3 q = in_(p, ON); const float W[5] = {0.076f, 0.086f, 0.070f, 0.084f, 0.078f}; float z = -0.394f;
	for (int i = 0; i < 5; i++) { float c = z + W[i]; z += 2 * W[i]; put(h, board(q, {V(0.006f * (i % 3 - 1), -0.0140f, c), V(0.690f + 0.004f * (i % 2), 0.0140f, W[i] - 0.0016f), 0, 0, 0, 1 + i, true, 0.006f, 0.0f, 0.002f})); }
	for (float x : {-0.330f, 0.020f, 0.440f}) put(h, board(q, {V(x, 0.0130f, 0.0f), V(0.290f, 0.0130f, 0.030f), Q, 0, 0, 11 + (int)(x * 10), true, 0.005f}));      // 桌面背后的穿带
	for (float g : {1.0f, -1.0f}) { put(h, board(q, {V(0.0f, 0.054f, g * (LZ + 0.008f)), V(LX - 0.020f, 0.054f, 0.0115f), 0, 0, 0.0f, g > 0 ? 21 : 22, false, 0.005f})); put(h, board(q, {V(g * (LX + 0.008f), 0.054f, 0.0f), V(LZ - 0.020f, 0.054f, 0.0115f), Q, 0, 0.0f, g > 0 ? 23 : 24, false, 0.005f})); }
	leg(q, h, -LX, LZ, 0.0f, TALL, 31); leg(q, h, -LX, -LZ, 0.0f, TALL, 32); leg(q, h, LX, LZ, 0.0f, TALL, 33); leg(q, h, LX, -LZ, 0.0f, 0.270f, 34); leg(q, h, LX + 0.012f, -LZ - 0.010f, 0.385f, TALL + 0.004f, 35, V(-0.16f, 0, 0.10f));
	for (float g : {1.0f, -1.0f}) for (float e : {1.0f, -1.0f}) { gusset(q, h, V(g * (LX - 0.026f), 0.100f, e * (LZ + 0.004f)), -g, false, 51 + (g > 0) + 2 * (e > 0)); gusset(q, h, V(g * (LX + 0.004f), 0.100f, e * (LZ - 0.026f)), -e, true, 55 + (g > 0) + 2 * (e > 0)); }
	for (float g : {-1.0f, 1.0f}) put(h, stick(q, V(g * (LX - 0.008f), 0.556f, -LZ - 0.034f), V(g * (LX - 0.008f), 0.560f, LZ + 0.036f), 0.0155f, 0.0155f, g > 0 ? 42 : 41, 0.95f, 0.003f, 0.003f));           // 连着脚的那圈横木
	put(h, stick(q, V(-LX - 0.026f, 0.560f, 0.010f), V(LX + 0.026f, 0.556f, -0.006f), 0.0165f, 0.0160f, 43, 0.95f, 0.003f, 0.003f));
	for (const jug& j : JUG) jugged(q, h, j);
	for (const cask& c : KEG) casked(q, h, c);
	{ v3 b = in_(q, BOXAT); float far = brick(b, BOXED.r + V(0.03f, 0.05f, 0.03f), 0.0f); if (far > 0.05f) h.d = std::fmin(h.d, far); else { crated(h, b, BOXED); put(h, board(b, {V(0.004f, BOXED.r.y + 0.0115f, 0.0f), V(BOXED.r.x + 0.016f, 0.0115f, BOXED.r.z + 0.014f), 0, 0, 0.0f, 245, true, 0.005f, 0.0f, 0.004f})); } }
	for (const strand& k : TIE) put(h, rope(q, k));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"

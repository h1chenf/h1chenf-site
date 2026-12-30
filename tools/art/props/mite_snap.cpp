// 石笋·摔断的：半截桩子还立着，断口斜着朝右上；断下来的那截摔成两段，长的一段一头还搁在桩子脚边，断口朝着人这边，看得见一圈一圈的纹；短的那段带着尖，滚开了半步。
// 三块本来是同一根，断口对得上。原点在桩子和断块的正中，脚底。
#include "core.hpp"
static const box BOX = {{-1.12f, -0.22f, -0.56f}, {1.20f, 0.98f, 0.66f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#define OWN_TURN
#include "cave_scan.hpp"

static const node K[] = {                                                          // 没断的时候整根是这样，一米七高
	{0.22f, 0.300f, 0.00f,  0.00f, 0.98f, 0.10f},
	{0.40f, 0.265f, 0.03f,  0.01f, 0.97f, 0.26f},
	{0.86f, 0.215f, 0.02f,  0.00f, 1.05f, 0.18f},
	{0.98f, 0.205f, 0.06f,  0.02f, 0.94f, 0.30f},
	{1.33f, 0.165f, 0.08f,  0.00f, 1.06f, 0.22f},
	{1.44f, 0.140f, 0.05f,  0.00f, 0.98f, 0.30f},
	{1.82f, 0.040f, 0.07f,  0.00f, 2.40f, 0.00f},
};
static const mite WHOLE_ONE = {K, 7, -0.05f, 0.31f, 0.0f, 0.0f, 0.12f, 10, 23, 0.0f};
static const float X0 = -0.60f;                                                    // 桩子立在哪
static const v3 N1 = norm(V(0.60f, 0.78f, 0.18f)), A1 = V(0.02f, 0.60f, 0.0f), N2 = norm(V(-0.30f, 0.94f, 0.12f)), A2 = V(0.07f, 1.26f, 0.0f);
static float cut1(v3 q) { const v3 w = V(q.x, q.y, 0.24f * q.z); return dot(q - A1, N1) + 0.030f * facets(w, 0.14f, 51) + 0.012f * facets(w, 0.055f, 52) + 0.04f * gn(w * 3.0f, 53); }          // 桩子的断口是斜着瞟过去的，崩口前后拉长
static float cut2(v3 q) { return dot(q - A2, N2) + 0.022f * facets(q, 0.13f, 54) + 0.010f * facets(q, 0.05f, 55) + 0.03f * gn(q * 3.6f, 56); }
// 三段各自的坐标：桩子是正的，另两段躺着。返回在整根石笋里的哪一点
struct lying { v3 at, mid; float yaw, pitch, roll; };                              // 摔在哪、这一段的正中本来在哪、怎么躺着
static const lying L1 = {V(0.13f, 0.205f, 0.07f), V(0.04f, 0.93f, 0.0f), 0.30f, 0.55f, -1.73f}, L2 = {V(0.86f, 0.108f, 0.20f), V(0.06f, 1.50f, 0.0f), 0.62f, 0.40f, 1.70f};
static inline v3 back(v3 p, const lying& l) { return into(p - l.at, l.yaw, l.pitch, l.roll) + l.mid; }
struct part { int i; v3 q; float d; };
static part which(v3 p, on_mite* at = nullptr) {                                   // 这一点挨着哪一段最近
	part b{0, V(p.x - X0, p.y, p.z), 9.0f};
	on_mite o{0, 0, 9, 1, 0, 0, 0};
	b.d = smax(mite_d(b.q, WHOLE_ONE, at ? &o : nullptr), cut1(b.q), 0.005f);
	if (at) *at = o;
	if (len(p - L1.at) < 0.75f) { on_mite u{0, 0, 9, 1, 0, 0, 0}; v3 q = back(p, L1); float e = smax(smax(mite_d(q, WHOLE_ONE, at ? &u : nullptr), -cut1(q), 0.005f), cut2(q), 0.005f); if (e < b.d) { b = {1, q, e}; if (at) *at = u; } }
	if (len(p - L2.at) < 0.55f) { on_mite u{0, 0, 9, 1, 0, 0, 0}; v3 q = back(p, L2); float e = smax(mite_d(q, WHOLE_ONE, at ? &u : nullptr), -cut2(q), 0.005f); if (e < b.d) { b = {2, q, e}; if (at) *at = u; } }
	return b;
}
static float grown(v3 p, on_mite* at = nullptr) { return which(p, at).d; }
static float bed(v3 p) { return p.y + 0.05f * gn(p * 0.8f, 71); }
static float crust_y(float x, float z) {                                           // 脚下的结壳，只在桩子这边
	x -= X0;
	const float a = std::atan2(z, x), r = std::sqrt(x * x + z * z * 1.4f), w = 0.12f * gn(V(std::cos(a) * 1.4f, 0.3f, std::sin(a) * 1.4f), 61) + 0.05f * gn(V(std::cos(a) * 4.0f, 0.3f, std::sin(a) * 4.0f), 62) + 0.03f * facets(V(x, 0, z), 0.16f, 63);
	return -0.028f + 0.030f * step01(0.47f + w, 0.445f + w, r) + 0.012f * gn(V(x * 3.0f, 0.2f, z * 3.0f), 64) - 0.20f * step01(0.62f, 0.76f, r) * step01(1.75f, 2.0f, x + 0.9f) - 0.10f * step01(0.60f, 0.90f, std::fabs(z) * 1.2f + 0.25f * r);
}
static const fallen F[] = {{{-0.02f, 0.03f, 0.46f}, {0.085f, 0.055f, 0.065f}, 0.6f, 0.15f, 0.22f, 4, 0.008f}, {{0.52f, 0.02f, 0.38f}, {0.060f, 0.045f, 0.050f}, -0.4f, 0.10f, -0.20f, 7, 0.007f}, {{0.44f, 0.03f, -0.12f}, {0.10f, 0.06f, 0.07f}, 1.1f, 0.1f, 0.3f, 9, 0.008f}};
static float rubble(v3 p) {
	float d = 9.0f;
	if (p.y > 0.22f) return p.y - 0.12f;
	for (const fallen& k : F) d = std::fmin(d, fallen_d(p, k));
	return std::fmin(d, scree(p, 0.030f, 43, [](float x, float z) { return 0.55f * bell(x - 0.38f, 0.42f) * step01(0.52f, 0.38f, std::fabs(z - 0.08f)); }, [](float x, float z) { return 0.0f; }));
}
static float shape(v3 p) { return smin(grown(p), (p.y - crust_y(p.x, p.z)) * 0.8f, p.x < X0 + 0.45f ? 0.028f : 0.008f); }
// 躺着的那两段，纹也跟着躺
static inline v3 dir_back(v3 n, const lying& l) { return into(n, l.yaw, l.pitch, l.roll); }
static v3 upright(v3 p, v3& n) {
	const part b = which(p);
	if (b.i == 1) n = dir_back(n, L1);
	if (b.i == 2) n = dir_back(n, L2);
	return b.q;
}
#define LAID
static float snapped(v3 p);
static v3 turned(v3 p, v3& n) {
	if (rubble(p) < 0.01f) return follow(F, p, n);
	if (snapped(p) < 0.3f) return upright(p, n);
	n = V(0, 0, 1);                                                                 // 断口的石纹一律从镜头这边贴：从上往下贴，斜着瞟过去全挤成条，像劈开的木头
	return p + V(1.9f, 0.7f, 0.0f);
}
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.05f, 0.0f, 0.1f, 0.9f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.60f, 0.0f, 0.7f, 0.1f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 0.40f; }
extern "C" void prepare() {
	const float c = QUICK ? 0.008f : 0.0052f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	keep_big(G, 0.02f, 300);                                                       // 断口上飘着的碎渣先扔掉，再撒脚下的小石子
	field whole = G;
	fill(G, BOX.lo, BOX.hi, c, [&](v3 p) { return std::fmin(whole.at(p), rubble(p)); }, 1.8f);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) {
	const part b = which(p);
	return step01(0.014f, 0.004f, std::fmin(b.i < 2 ? std::fabs(cut1(b.q)) : 9.0f, b.i > 0 ? std::fabs(cut2(b.q)) : 9.0f));
}
#define SNAPPED
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.30f + 0.4f * sat(flow) + 0.5f * gn(p * V(4.0f, 0.9f, 4.0f), 222)); }
static float polish(v3 p) { return 0.40f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.6f;
static const float PITS = 0.1f;
#define FOOT(p) std::fmax(p.y - 0.01f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"

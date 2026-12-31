// 路沿底下水边上，拾：路脚的一溜淤泥，八米长。水慢的地方泥就落下来，几片泥舌头一片搭着一片，伸出来的有长有短；水面涨涨落落，在泥上一道一道留了印子。两处泥断了，水直接舔到路根。
// 谁做的：水。怎么坏的：不算坏，年年来年年走，今年的压着去年的。半截陷在泥里的是路上掉下来的一块石头。
// 影子：贴着路脚一条弯弯曲曲的低边，软的，没有一处直；它不抢眼，专门把路沿那条直黑线化开。
#define NO_EXTRA
#define VERGE_TOP 0.02f
#define VERGE_LEN 8.0f
#define VERGE_BOX {{-0.05f, -0.72f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 2.45f}}
static const int VAR = 134;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
// 泥舌头：正中在哪、往外伸多远、半宽、顶多高、往哪边歪
struct tongue { float x, out, wide, top, skew; int seed; };
static const tongue T[] = {{0.95f, 0.62f, 0.82f, -0.205f, 0.30f, 1}, {2.05f, 0.34f, 0.60f, -0.232f, -0.25f, 2}, {3.80f, 0.98f, 1.02f, -0.176f, 0.38f, 3}, {4.90f, 0.50f, 0.74f, -0.222f, 0.20f, 4}, {6.85f, 0.78f, 0.90f, -0.194f, -0.42f, 5}};
static inline float mud_(float x, float z) {
	const float ux = x + 0.16f * gn(V(x * 1.3f, 0.5f, z * 1.5f), 13401), vz = z - 0.98f + 0.10f * gn(V(x * 1.6f, 4.5f, z * 1.6f), 13403), u0 = ux + 0.05f * gn(V(x * 4.1f, 0.5f, z * 4.1f), 13402), v = vz + 0.035f * gn(V(x * 5.0f, 4.5f, z * 5.0f), 13404); float h = -0.66f;
	for (const tongue& t : T) {
		const float u = u0 - t.x - t.skew * std::fmax(v, 0.0f), r = std::hypot(u / t.wide, std::fmax(v, 0.0f) / t.out), rs = std::hypot((ux - t.x - t.skew * std::fmax(vz, 0.0f)) / t.wide, std::fmax(vz, 0.0f) / t.out);
		h = smax(h, t.top - 0.115f * std::pow(std::fmin(r, 1.1f), 1.7f) - 0.30f * step01(0.94f, 1.75f, rs), 0.030f);          // 坡脚那一截照着顺的边走：照毛边走，陡坡上会起一道一道竖棱，水低的地方看着像爪子
	}
	return h;
}
static float LAND(float x, float z, float y) {
	float h = std::fmax(mud_(x, z), apron(x, z, std::hypot(std::fmax(std::fabs(x - 4.0f) - 2.9f, 0.0f) / 1.15f, (z - 0.92f) / 1.60f), 13430));
	const float g = h / 0.026f + 0.5f * gn(V(x * 0.9f, 0.5f, z * 0.9f), 13405), f = g - std::floor(g); h += 0.0085f * (step01(0.62f, 0.98f, f) - f) * step01(-0.44f, -0.36f, h);          // 水退一回留一道印
	return std::fmax(y, h) + 0.014f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 13406) + 0.005f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 13407);
}
static const float STONE_LIT = 0.64f;
#define STONE_DIM 0.44f
#define STONE_LEAN 0.10f
static float BRIGHT(float x, float z) { return 0.85f * step01(0.50f, 0.18f, std::fabs((z - 1.42f) - 0.20f * (x - 4.0f) + 0.10f * gn(V(x * 1.1f, 0.5f, 0.5f), 13408))); }
static float SPARED(float, float) { return 0.55f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.10f + 0.36f * step01(0.075f, 0.115f, y); m.grit = -0.20f; m.litter = 0.26f * bell(y - 0.030f, 0.018f) - 0.12f; m.bar = 0.55f * step01(0.085f, 0.030f, y); return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(2.920f, -0.385f, 1.300f), V(0.215f, 0.120f, 0.130f), 0.38f, 0.16f, -0.16f, 13410, 0.74f, 3, 0, 0.86f, 0, 0, 0.012f, 0.0f});
	q.push_back({V(5.950f, -0.370f, 1.240f), V(0.150f, 0.100f, 0.105f), -0.62f, 0.12f, 0.14f, 13411, 0.80f, 2, 0, 0.80f, 0, 0, 0.0f, 0.0f});
	q.push_back({V(4.380f, -0.262f, 1.640f), V(0.120f, 0.060f, 0.085f), 0.90f, 0.10f, 0.12f, 13412, 0.82f, 3, 0, 0.84f, 0, 0, 0.0f, 0.0f});
	crumbs(q, 40, 13420, 0.3f, 7.7f, 1.02f, 1.9f, 0.014f, 0.040f, [](float x, float z) { return set_on(x, z) > -0.40f ? 1.0f : 0.0f; });
}
#include "verge_skin.hpp"

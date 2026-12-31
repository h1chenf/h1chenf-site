// 路前头的地，第二十三件：旧石堰。路底下出来的一股水，让人拿河里撬来的大石头斜着拦了一道，抬高了好引去浇地；如今堰当中冲掉一块，水从豁口里挤下去，堰后头还汪着半池子。
// 谁做的：种地的人。怎么坏的：有一年发大水，当中那块翻下去了，就躺在豁口底下。
// 影子：右后头一片平平的亮，叫一道黑石头齐着切断；黑线当中一个豁口，亮从那儿挤出来，往左前头散成一条。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 126;
#define VERGE_TOP -0.22f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail R = {{6.55f, 0, 1.35f}, {6.20f, 0, 2.30f}, {5.20f, 0, 3.40f}, {4.25f, 0, 4.60f}, {3.95f, 0, 5.80f}, {3.70f, 0, 7.10f}, {3.10f, 0, 8.70f}, {2.70f, 0, 10.80f}};
static const float POOL = -0.778f, CO = 0.978f, SI = 0.208f, CUT = 0.30f, DX = 4.25f, DZ = 4.75f;                   // 堰后头的水面；堰斜着的方向；豁口在堰上哪儿；堰的正中
struct dam { float e, f, a, s; };                                                          // e 顺着堰（右前头是正的），f 过了堰多远（下游是正的），a 离水道当中多远，s 顺着水走了多远
static dam at_dam(float x, float z) { float s; const float a = R.at(x, z, &s), dx = x - DX, dz = z - DZ, e = dx * CO + dz * SI; return {e, -dx * SI + dz * CO + 0.10f - 0.045f * e * e, a, s}; }
static inline float low_(float z) { return -0.938f - 0.012f * (z - 5.6f); }
static inline float half_(float s) { return mix(0.40f, 1.55f, step01(0.7f, 3.4f, s)); }
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const dam q = at_dam(x, z); const float edge = std::fabs(q.a) + 0.16f * gn(V(x * 1.5f, 0.5f, z * 1.5f), 13001) + 0.07f * gn(V(x * 4.6f, 0.5f, z * 4.6f), 13002);
	const float up = step01(0.16f, -0.02f, q.f), down = 1.0f - up, w = up > 0.5f ? half_(q.s) : mix(1.55f, 0.80f, step01(0.5f, 2.6f, q.f)) + 0.10f * gn(V(q.s * 1.4f, q.a > 0 ? 0.5f : 3.5f, 0.5f), 13003), ledge = 0.40f + 0.25f * gn(V(q.s * 1.1f, q.a > 0 ? 2.5f : 6.5f, 0.5f), 13011), in = ledge * step01(w + 0.34f, w + 0.16f, edge) + (1.0f - ledge) * step01(w + 0.06f, w - 0.14f, edge);
	const float near = step01(2.6f, 1.2f, std::fabs(q.a)) * step01(-1.2f, 0.2f, q.f);                          // 靠人这边别挡着水
	y += far * swell(x, z, 13004) * (1.0f - in) + far * 0.090f * tuft(x, z, 13010) * (1.0f - in) * step01(w + 0.25f, w + 0.75f, edge) * (1.0f - 0.8f * near) - far * 0.045f * near * (1.0f - in);
	y = mix(y, std::fmin(y, POOL - 0.075f + 0.025f * gn(V(x * 2.2f, 0.5f, z * 2.2f), 13006)), in * up * step01(1.3f, 1.9f, z));
	y = mix(y, std::fmin(y, low_(z) - 0.055f + 0.040f * step01(0.1f, 0.4f, gn(V(x * 2.6f, 0.5f, z * 2.0f), 13007)) + 0.016f * gn(V(x * 7.0f, 0.5f, z * 7.0f), 13008)), in * down);
	y = std::fmax(y, mix(-9.0f, POOL + 0.050f + 0.020f * gn(V(x * 3.0f, 0.5f, z * 3.0f), 13009), step01(2.05f, 1.75f, std::fabs(q.e)) * step01(0.95f, 1.35f, std::fabs(q.e)) * step01(0.42f, 0.18f, std::fabs(q.f)) > 0.5f ? 1.0f : 0.0f));          // 堰两头接进坡里的土
	y += far * (0.130f * mound(x, z, 0.95f, 6.90f, 0.75f, 1.5f, 13020) + 0.110f * mound(x, z, 6.85f, 7.90f, 0.80f, 1.4f, 13021));
	return y;
}
static float WATER(float x, float z) {
	const dam q = at_dam(x, z); if (z < 1.7f) return -9.0f;
	if (q.f < -0.02f) return std::fabs(q.a) < half_(q.s) + 0.4f ? POOL + 0.004f : -9.0f;
	if (q.f < 0.62f && std::fabs(q.e - CUT) < 0.30f) {          // 从豁口里挤下去的：顺着流一绺一绺，落到底下翻起来一点
		const float fall = step01(-0.02f, 0.46f, q.f), b = q.e - CUT + 0.05f * gn(V(q.f * 3.0f, 1.5f, 0.5f), 13012);
		return mix(POOL, low_(z), fall) - 0.022f * sqr(b / 0.3f) + step01(0.0f, 0.12f, q.f) * step01(0.62f, 0.44f, q.f) * (0.011f * gn(V(b * 13.0f, 0.5f, q.f * 1.6f), 13013) + 0.005f * gn(V(b * 34.0f, 0.5f, q.f * 3.0f), 13014)) + 0.012f * bell(q.f - 0.47f, 0.10f) * (0.4f + gn(V(b * 9.0f, 3.5f, q.f * 9.0f), 13015));
	}
	return q.f > 0.16f && std::fabs(q.a) < 2.1f ? low_(z) + 0.004f : -9.0f;
}
static const float STONE_LIT = 0.78f;
static float BRIGHT(float x, float z) { const dam q = at_dam(x, z); return std::fmax(step01(half_(q.s) + 0.15f, half_(q.s) - 0.1f, std::fabs(q.a)) * step01(0.05f, -0.05f, q.f), step01(0.25f, -0.15f, std::fabs(q.a) - mix(1.45f, 0.90f, step01(0.5f, 2.6f, q.f))) * step01(-0.05f, 0.05f, q.f)) * step01(1.6f, 2.4f, z); }
static float SPARED(float x, float z) { const dam q = at_dam(x, z); return mix(0.6f, 0.2f, tuft(x, z, 13010)) * step01(0.35f, 1.3f, std::fabs(q.a) - (q.f < 0 ? half_(q.s) : 0.7f)); }
static mixes TILT(float x, float z) {
	const dam q = at_dam(x, z); const float w = q.f < 0 ? half_(q.s) : 0.85f, in = step01(w + 0.35f, w, std::fabs(q.a)); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.34f * (1.0f - in) - 1.0f * in - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.55f * in * step01(0.0f, 0.3f, q.f) - 0.12f; m.litter = 0.14f * in * step01(0.0f, -0.5f, q.f) - 0.03f; m.bar = 0.4f * in * step01(0.0f, -0.4f, q.f);
	return m;
}
static void STONES(std::vector<block>& q) {
	auto on = [](float e, float f) { const float g = f - 0.10f + 0.045f * e * e; return V(DX + e * CO - g * SI, 0, DZ + e * SI + g * CO); };
	struct one { float e, hl, hy, hz, top, yaw, pitch, roll; };
	static const one S[] = {{-1.62f, 0.270f, 0.135f, 0.190f, 0.056f, 0.10f, 0.05f, -0.05f}, {-1.05f, 0.280f, 0.150f, 0.210f, 0.018f, -0.07f, 0.10f, 0.03f}, {-0.47f, 0.310f, 0.160f, 0.190f, 0.044f, 0.05f, 0.03f, -0.04f}, {0.98f, 0.270f, 0.150f, 0.215f, 0.030f, -0.09f, 0.12f, 0.06f}, {1.52f, 0.290f, 0.135f, 0.175f, 0.060f, 0.08f, 0.02f, -0.03f}};
	int id = 13030; for (const one& k : S) { const v3 c = on(k.e, 0.02f); q.push_back({V(c.x, POOL + k.top - k.hy, c.z), V(k.hl, k.hy, k.hz), 0.210f + k.yaw, k.pitch, k.roll, id++, 0.80f, 3, 0, 0.84f, 0, 0, 0.018f, 0}); }
	{ const v3 c = on(CUT + 0.02f, 0.02f); q.push_back({V(c.x, POOL - 0.150f, c.z), V(0.300f, 0.080f, 0.200f), 0.22f, 0.06f, 0.05f, id++, 0.76f, 2, 0, 0.80f, 0, 0, 0.014f, 0}); }          // 豁口底下还压着的一层
	{ const v3 c = on(CUT - 0.10f, 0.92f); q.push_back({V(c.x, low_(c.z) - 0.005f, c.z), V(0.300f, 0.125f, 0.190f), 0.75f, 0.20f, -0.32f, id++, 0.80f, 3, 0, 0.88f, 0, 0, 0.018f, 0}); }          // 冲下来的那块
	static const float T[][4] = {{-1.20f, 0.42f, 0.120f, 0.4f}, {-0.70f, 0.52f, 0.150f, 1.1f}, {-0.36f, 0.86f, 0.095f, 0.2f}, {0.86f, 0.55f, 0.135f, 2.0f}, {1.22f, 0.40f, 0.100f, 0.7f}, {0.62f, 1.36f, 0.110f, 1.6f}, {-0.10f, 1.72f, 0.140f, 2.4f}, {0.30f, 2.30f, 0.090f, 0.9f}, {-0.52f, 2.62f, 0.115f, 1.9f}};
	for (const auto& t : T) { const v3 c = on(t[0], t[1]); q.push_back({V(c.x, low_(c.z) + 0.010f - 0.25f * t[2], c.z), V(t[2] * 1.25f, t[2] * 0.72f, t[2]), t[3], 0.14f * (rnd1(id, 13040) - 0.5f), 0.26f * (rnd1(id, 13041) - 0.5f), id, 0.88f, 1 + id % 3, 0, 0.72f + 0.2f * rnd1(id, 13042), 0, 0, 0.014f, 0}); id++; }
	scatter(q, 46, 13060, [](float x, float z) { const dam d = at_dam(x, z); if (d.f < 0.1f && std::fabs(d.a) < half_(d.s) + 0.1f) return 0.0f; return std::fabs(d.a) < 1.1f && d.f > 0.2f ? 1.35f : 0.95f; });
}
#include "verge_skin.hpp"

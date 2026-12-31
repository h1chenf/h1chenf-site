// 路前头的地，第二十四件：旧屋的墙脚。屋子早没了，只剩底下一圈石头：靠里一道、左手边一道，拐角上还压着两层；当中一个门口，门槛石踩得凹下去一截。屋里头的泥地低一点，汪着水，靠门口还剩几块铺地的石板。
// 谁做的：早年住在路边的人家。怎么坏的：木头和好石头都让人搬走了，剩这些太沉的。
// 影子：一道断断续续的石头从右后头过来，到左边拐个弯，朝人这边一直走下来；弯里头一片碎碎的亮。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 127;
#define VERGE_TOP -0.20f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const v3 P0 = {7.10f, 0, 2.15f}, P1 = {2.60f, 0, 3.55f}, P2 = {1.75f, 0, 9.10f};
struct room { float a, b, la, lb; };                                                       // 离靠里那道墙多远（正的 = 屋里头）、顺着走多远；离左手那道多远（正的 = 屋里头）、顺着走多远
static room in_room(float x, float z) {
	const float ux = P1.x - P0.x, uz = P1.z - P0.z, l = std::hypot(ux, uz), vx = P2.x - P1.x, vz = P2.z - P1.z, m = std::hypot(vx, vz), dx = x - P0.x, dz = z - P0.z, ex = x - P1.x, ez = z - P1.z;
	return {(-dx * uz + dz * ux) / -l, (ex * vz - ez * vx) / m, (dx * ux + dz * uz) / l, (ex * vx + ez * vz) / m};
}
static inline float floor_(float z) { return lie(z) - 0.030f - 0.030f * step01(3.2f, 5.0f, z); }
static float inside(const room& q) { return step01(-0.05f, 0.20f, q.a) * step01(-0.05f, 0.20f, q.b) * step01(7.0f, 5.6f, q.lb); }
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const room q = in_room(x, z); const float in = inside(q);
	y += far * swell(x, z, 13104) * (1.0f - 0.8f * in) + far * 0.095f * tuft(x, z, 13110) * (1.0f - in) * step01(-0.10f, -0.45f, std::fmin(q.a, q.b));
	const float dent = gn(V(x * 0.75f, 0.5f, z * 0.70f), 13105) + 0.40f * gn(V(x * 2.1f, 0.5f, z * 1.9f), 13106);
	y = mix(y, floor_(z) - 0.060f * step01(-0.10f, 0.28f, dent) + 0.012f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 13107), far * in);
	y += far * 0.050f * (bell(q.a + 0.20f, 0.20f) * step01(-0.2f, 0.4f, q.la) + bell(q.b + 0.20f, 0.20f) * step01(-0.2f, 0.4f, q.lb));          // 墙根外头淤起来的土
	y += far * (mound(x, z, 6.75f, 7.70f, 0.95f, 0.70f, 13120) * (0.018f + 0.120f * tuft(x, z, 13122)) + mound(x, z, 5.70f, 8.75f, 1.35f, 0.55f, 13123) * (0.012f + 0.105f * tuft(x, z, 13122)) + 0.060f * mound(x, z, 0.85f, 5.4f, 0.55f, 1.2f, 13121));          // 塌进屋里的一摊土，长了草，一墩一墩的；别堆成一个圆包，跟前又是空墙圈，像坟
	return y;
}
static float WATER(float x, float z) { const room q = in_room(x, z); return inside(q) > 0.6f && z > 2.6f ? floor_(z) - 0.032f : -9.0f; }
static const float STONE_LIT = 0.80f;
#define STONE_DIM 0.66f
static float BRIGHT(float x, float z) { const room q = in_room(x, z); return std::fmax(inside(q) * step01(8.4f, 7.2f, z), 0.75f * std::fmax(bell(q.a, 0.24f), bell(q.b, 0.24f) * step01(5.8f, 5.0f, q.lb))); }
static float SPARED(float x, float z) { const room q = in_room(x, z); return mix(0.6f, 0.2f, tuft(x, z, 13110)) * (1.0f - inside(q)) * mix(1.0f, 0.25f, step01(-1.2f, -0.2f, std::fmin(q.a, q.b))); }
static mixes TILT(float x, float z) {
	const room q = in_room(x, z); const float in = inside(q); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.32f * (1.0f - in) - 0.75f * in - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.10f * in - 0.10f; m.litter = 0.16f * in - 0.03f; m.bar = 0.25f * in;
	return m;
}
static void STONES(std::vector<block>& q) {
	int id = 13130; const float YA = std::atan2(P1.z - P0.z, P1.x - P0.x), YB = std::atan2(P2.z - P1.z, P2.x - P1.x);
	auto wall = [&](v3 a, float yaw, float t, float off, float L, float h, float d, float top, float j) { const float c = std::cos(yaw), s = std::sin(yaw); const float x = a.x + t * c + off * s, z = a.z + t * s - off * c; q.push_back({V(x, lie(z) + top - h, z), V(L, h, d), yaw + 0.10f * j, 0.05f * (rnd1(id, 13131) - 0.5f) + 0.02f, 0.07f * (rnd1(id, 13132) - 0.5f), id, 0.56f + 0.2f * rnd1(id, 13133), rnd1(id, 13134) < 0.5f ? 2 : 1, 0, 0.76f + 0.2f * rnd1(id, 13135), 0, 0, rnd1(id, 13136) < 0.6f ? 0.014f : 0.0f, 0}); id++; };
	// 靠里那道：从右头排过来，当中让出门口
	float t = 0.55f; for (int i = 0; i < 16 && t < 4.45f; i++) { const float L = 0.17f + 0.15f * rnd1(i, 13140); t += L; if (t > 2.05f && t < 3.02f) { t = 3.05f; continue; } if (rnd1(i, 13141) > 0.12f) wall(P0, YA, t, 0.03f * (rnd1(i, 13142) - 0.5f), L * 0.97f, 0.105f, 0.150f + 0.03f * rnd1(i, 13143), 0.075f + 0.035f * rnd1(i, 13144), rnd1(i, 13145) - 0.5f); t += L; }
	{ const float c = std::cos(YA), s = std::sin(YA); const float x = P0.x + 2.54f * c, z = P0.z + 2.54f * s; q.push_back({V(x, lie(z) + 0.052f - 0.085f, z), V(0.455f, 0.085f, 0.170f), YA, 0.020f, 0.012f, id++, 0.40f, 1, 0, 0.94f, 0.030f, 0, 0.0f, 0}); }          // 门槛：踩凹了的一长条
	// 左手那道：朝人走，越走越缺
	t = 0.05f; for (int i = 0; i < 18 && t < 5.2f; i++) { const float L = 0.16f + 0.15f * rnd1(i, 13150); t += L; if (rnd1(i, 13151) > 0.10f + 0.085f * t) wall(P1, YB, t, 0.04f * (rnd1(i, 13152) - 0.5f), L * 0.97f, 0.105f, 0.150f + 0.03f * rnd1(i, 13153), 0.085f + 0.030f * rnd1(i, 13154) - 0.008f * t, 1.4f * (rnd1(i, 13155) - 0.5f)); t += L; }
	// 拐角上还压着的第二层
	wall(P1, YA, -0.36f, 0.01f, 0.300f, 0.080f, 0.145f, 0.245f, 0.10f); wall(P1, YB, 0.30f, -0.01f, 0.230f, 0.074f, 0.140f, 0.232f, -0.2f); wall(P1, YA, -0.92f, 0.03f, 0.210f, 0.066f, 0.130f, 0.216f, -0.3f);
	// 门里头剩的几块铺地板
	static const float F[][6] = {{5.10f, 3.22f, 0.30f, 0.22f, -0.28f, 0.0f}, {4.52f, 3.52f, 0.25f, 0.24f, -0.34f, 0.02f}, {5.06f, 3.78f, 0.33f, 0.23f, -0.22f, -0.02f}, {4.30f, 4.18f, 0.27f, 0.20f, 0.10f, 0.05f}, {5.62f, 4.42f, 0.24f, 0.26f, 0.60f, -0.04f}};
	for (const auto& f : F) q.push_back({V(f[0], floor_(f[1]) - 0.022f, f[1]), V(f[2], 0.040f, f[3]), f[4], 0.030f + f[5], 0.5f * f[5], id++, 0.44f, 2, 0, 0.86f, 0.004f, rnd1(id, 13160) < 0.4f ? 0.030f : 0.0f, 0.010f, 0});
	// 塌下来的，墙里墙外都有
	for (int i = 0; i < 16; i++) { const bool k = i % 2; const v3 a = k ? P0 : P1; const float yw = k ? YA : YB, c = std::cos(yw), s = std::sin(yw), u = (k ? 0.7f + 3.8f * rnd1(i, 13170) : 0.4f + 4.8f * rnd1(i, 13170)), o = (rnd1(i, 13171) < 0.6f ? -1 : 1) * (0.30f + 0.5f * rnd1(i, 13172)), r = 0.07f + 0.07f * rnd1(i, 13173), x = a.x + u * c + o * s, z = a.z + u * s - o * c; if (x < 0.5f || x > 7.4f || z < 1.8f) continue; drop_stone(q, x, z, V(r * (1.2f + 0.6f * rnd1(i, 13174)), r * 0.70f, r), 6.28f * rnd1(i, 13175), 0.4f * (rnd1(i, 13176) - 0.5f), 0.5f * (rnd1(i, 13177) - 0.5f), 13180 + i, 0.32f, 0.72f + 0.2f * rnd1(i, 13178), 0.8f, 2, 0.014f); }
	scatter(q, 36, 13200, [](float x, float z) { const room d = in_room(x, z); return inside(d) > 0.5f ? 0.75f : 1.0f; });
}
#include "verge_skin.hpp"

// 路前头的地，第十九件：塌了一半的晒坝。原先平平展展铺着大石板晒谷子，斜着一大片；如今前头那一半顺着坡掉下去了，断口上探着几块板子，掉下去的横七竖八压在一起；没掉的里头也撬走了好些，露着泥，积着水。
// 谁做的：这一片地的人家，一人铺一条，所以板子一条宽一条窄。怎么坏的：底下填的土让水泡软了，往前头滑；后来的人又撬了些好的去补路。
// 影子：右边一大片一格一格的灰，格子有大有小、缺着口子；一条折来折去的断边从左后头斜到右前头，边上探着板子头；断边底下一堆乱板子，汪着水。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 117;
#define VERGE_TOP -0.18f
#include "verge.hpp"
static const float YAW = 0.42f, ORG_X = 7.35f, ORG_Z = 1.55f;                             // 晒坝的边斜着放：横着的缝顺着人走的路就成了一条条直线
struct yard { float u, v; };                                                              // u 顺着一条一条的板子，v 隔着一条一条
static inline yard in_yard(float x, float z) { const float c = std::cos(YAW), s = std::sin(YAW), a = x - ORG_X, b = z - ORG_Z; return {-(a * c - b * s), a * s + b * c}; }
static inline v3 out_yard(float u, float v) { const float c = std::cos(YAW), s = std::sin(YAW); return V(ORG_X - u * c + v * s, 0, ORG_Z + u * s + v * c); }
static inline float top_(float z) { return lie(z) + 0.045f; }                                // 晒坝的面：跟地差不多平，高出来就成了一道堤
static inline float floor_(float z) { return lie(z) - 0.165f; }                             // 塌下去的那半底下
// 断边：离断边多远，正的 = 还在的那一半
static float kept(float u, float v) { return 5.60f - 0.55f * v + 0.42f * gn(V(v * 0.9f, 0.5f, u * 0.3f), 12401) + 0.20f * gn(V(v * 2.6f, 0.5f, u * 0.7f), 12402) - u; }
static inline float tufts(float x, float z) {
	const float u = x + 0.24f * gn(V(x * 1.4f, 3.5f, z * 1.4f), 12408), v = z + 0.24f * gn(V(x * 1.4f, 6.5f, z * 1.4f), 12408);
	const float n = gn(V(u * 1.20f, 0.5f, v * 1.00f), 12409) + 0.45f * gn(V(u * 2.9f, 0.5f, v * 2.6f), 12418) + 0.18f * gn(V(u * 8.0f, 0.5f, v * 7.0f), 12419);
	return step01(0.03f, 0.23f, n) * (0.48f + 0.9f * sat(n));
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.2f, z); const yard q = in_yard(x, z); const float k = kept(q.u, q.v), in = step01(-0.10f, 0.10f, k) * step01(-0.15f, 0.15f, q.u) * step01(-0.15f, 0.15f, q.v);
	y += far * (0.045f * gn(V(x * 0.60f, 0.5f, z * 0.46f), 12403) + 0.022f * gn(V(x * 1.7f, 0.5f, z * 1.3f), 12404)) + far * 0.095f * tufts(x, z) * (1.0f - in) * (k > 0 ? 1.0f : step01(-1.6f, -2.6f, k));
	const float bed = top_(z) - 0.066f + 0.012f * gn(V(x * 2.1f, 0.5f, z * 2.1f), 12405) + 0.008f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 12406);          // 板子底下的泥
	y = mix(y, bed, far * in);
	// 断边底下：先一道陡坎，坎脚堆着塌下来的土，再平下去
	const float down = -k; if (down > -0.2f) y = mix(y, std::fmin(y, floor_(z) + 0.075f * bell(down - 0.42f, 0.34f) + 0.045f * gn(V(x * 1.8f, 0.5f, z * 1.8f), 12407) + 0.030f * facets(V(x, 0.5f, z), 0.17f, 12410)), far * step01(-0.02f, 0.16f, down) * step01(3.4f, 1.2f, down) * step01(-0.3f, 0.1f, q.u) * step01(-0.3f, 0.1f, q.v));
	y += 0.150f * bell(std::hypot((x - 1.35f) / 1.05f, (z - 4.20f) / 1.25f) + 0.22f * gn(V(x * 1.2f, 0.5f, z * 1.2f), 12411), 0.82f);
	return y;
}
static float WATER(float x, float z) { const yard q = in_yard(x, z); const float k = kept(q.u, q.v); return k < -0.20f && k > -2.3f && z > 3.6f ? -0.893f : -9.0f; }          // 断边底下汪着一溜水
static const float STONE_LIT = 0.80f;
#define STONE_DIM 0.62f
static float BRIGHT(float x, float z) { const yard q = in_yard(x, z); const float k = kept(q.u, q.v); return bell(k + 1.0f, 0.75f) * step01(0.2f, 0.8f, q.v); }
static float SPARED(float x, float z) { const yard q = in_yard(x, z); const float k = kept(q.u, q.v); return mix(0.6f, 0.2f, tufts(x, z)) * step01(-0.1f, -0.6f, k) * (1.0f - 0.85f * bell(k + 2.2f, 1.1f)); }
static mixes TILT(float x, float z) {
	const yard q = in_yard(x, z); const float k = kept(q.u, q.v), in = step01(-0.10f, 0.10f, k) * step01(-0.15f, 0.15f, q.u) * step01(-0.15f, 0.15f, q.v); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.32f * step01(-0.8f, -1.6f, k) - 0.8f * in - 0.6f * bell(k + 0.6f, 0.6f) - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.35f * bell(k + 0.45f, 0.5f) + 0.20f * in - 0.14f; m.litter = 0.10f * in - 0.03f;
	return m;
}
// 一条一条铺：每条宽窄不一样，条里头板子长短不一样
static const float ROW[] = {0.02f, 0.66f, 1.42f, 1.96f, 2.78f, 3.40f, 4.24f, 4.80f, 5.62f, 6.30f, 7.10f, 7.70f};
static const int ROWS = sizeof(ROW) / sizeof(ROW[0]) - 1;
static void STONES(std::vector<block>& q) {
	int id = 0;
	for (int r = 0; r < ROWS; r++) {
		const float v0 = ROW[r], v1 = ROW[r + 1], vm = 0.5f * (v0 + v1); float u = -0.10f + 0.30f * rnd1(r, 12420);
		for (int n = 0; n < 12; n++, id++) {
			const float L = 0.52f + 0.72f * rnd1(id, 12421) * (0.7f + 0.6f * rnd1(r, 12422)), u0 = u, um = u + 0.5f * L; u += L; const float k = kept(um, vm); if (k < -0.15f) break;
			const v3 c = out_yard(um, vm); if (c.x < 0.30f || c.x > 7.72f || c.z < 1.75f || c.z > 10.0f) continue;
			const float gone = gn(V(um * 0.62f, 0.5f, vm * 0.62f), 12423) + 0.35f * (rnd1(id, 12424) - 0.5f); if (gone > 0.21f) continue;                   // 撬走了的，一片一片地缺
			const float sag = std::fmax(-gone - 0.15f, 0.0f), edge = step01(0.62f, 0.10f, k);          // 有的沉下去了；挨着断边的往下栽
			const float th = 0.036f + 0.022f * rnd1(id, 12425), y = top_(c.z) - th + 0.010f * (rnd1(id, 12426) - 0.5f) - 0.06f * sag - 0.030f * edge;
			q.push_back({V(c.x, y, c.z), V(0.5f * L - 0.010f - 0.014f * rnd1(id, 12427), th, 0.5f * (v1 - v0) - 0.010f - 0.014f * rnd1(id, 12428)), -YAW + 0.030f * (rnd1(id, 12429) - 0.5f), 0.028f + 0.060f * (rnd1(id, 12430) - 0.5f) + 0.05f * edge, 0.060f * (rnd1(id, 12431) - 0.5f) + 0.13f * edge * rnd1(id, 12432), 12500 + id, 0.34f + 0.2f * rnd1(id, 12433), rnd1(id, 12434) < 0.4f ? 2 : 1, 0, 0.74f + 0.24f * rnd1(id, 12435), 0.004f, rnd1(id, 12436) < 0.16f ? 0.035f : 0.0f, 0.010f, rnd1(id, 12437) < 0.2f ? 0.9f * rnd1(id, 12438) - 0.44f : 0.0f});
			(void)u0;
		}
	}
	// 掉下去的：顺着断边一路压过来，有立着的、有趴着的
	for (int i = 0; i < 17; i++) {
		const float v = 0.3f + 5.6f * (i + 0.7f * rnd1(i, 12440)) / 17.0f; float u = 5.60f - 0.55f * v; for (int n = 0; n < 6; n++) u += kept(u, v); u += 0.30f + 0.75f * rnd1(i, 12441); const v3 c = out_yard(u, v); if (c.x < 0.4f || c.x > 7.6f || c.z < 1.9f || c.z > 10.0f) continue;
		const float L = 0.18f + 0.26f * rnd1(i, 12442), W = 0.16f + 0.18f * rnd1(i, 12443), th = 0.034f + 0.022f * rnd1(i, 12444), lean = 0.50f * std::pow(rnd1(i, 12445), 2.6f); const int up = rnd1(i, 12446) < 0.35f;
		q.push_back({V(c.x, floor_(c.z) + 0.030f + 0.07f * rnd1(i, 12447) + 0.55f * L * std::sin(lean) + 0.02f * up, c.z), V(L, th, W), 6.28f * rnd1(i, 12448), 0.30f * (rnd1(i, 12449) - 0.35f), (rnd1(i, 12450) < 0.5f ? -1 : 1) * (0.07f + lean), 12700 + i, 0.55f, rnd1(i, 12451) < 0.5f ? 3 : 2, 0, 0.80f + 0.2f * rnd1(i, 12452), 0.003f, rnd1(i, 12453) < 0.4f ? 0.045f : 0.0f, 0.016f, rnd1(i, 12454) < 0.3f ? 0.9f * rnd1(i, 12455) - 0.44f : 0.0f});
	}
	for (int i = 0; i < 40; i++) {
		const float x = 0.35f + 7.3f * rnd1(i, 12460), z = 1.75f + 8.1f * rnd1(i, 12461); const yard y = in_yard(x, z); const float k = kept(y.u, y.v); if (k > -0.12f && y.u > 0 && y.v > 0) continue; const float r = (0.026f + 0.080f * std::pow(rnd1(i, 12462), 2.2f)) * (k > -1.4f ? 1.2f : 0.9f);
		drop_stone(q, x, z, V(r * (1.0f + 0.6f * rnd1(i, 12463)), r * (0.40f + 0.4f * rnd1(i, 12464)), r), 6.28f * rnd1(i, 12465), 0.4f * (rnd1(i, 12466) - 0.5f), 0.4f * (rnd1(i, 12467) - 0.5f), 12740 + i, 0.30f + 0.2f * rnd1(i, 12468), 0.65f + 0.3f * rnd1(i, 12469), 0.95f, 2, 0.0f);
	}
}
static float extra(v3, int*) { return 9.0f; }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "verge_skin.hpp"

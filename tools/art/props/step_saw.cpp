// 走车马的齿坡：不是台阶，是一溜大石板斜铺着，面上一道一道凿成锯齿，牲口蹄子蹬得住。当中让蹄子和车轮磨平了两溜；有一块缺了，后来的人随手塞了两块野石头。四米下去一米。
// 谁做的：从前运料上山修的路，石板是一块一块现凿的。怎么坏的：磨的，还有车压的；前沿崩了几个角，第三块往下沉了一指。
// 影子：一条缓缓的斜坡，边上一溜细细的齿，靠右缺了一口；底下两层粗粗的大方料。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define FLOOR_Y -1.60f
#define PLUG 0.10f
#define GULLY 0.6f
#define NICKS 90
static const float LEN = 4.0f, RISE = -1.0f, R0 = 0.35f, R1 = 3.65f;
static const box BOX = {{-0.44f, -1.80f, -1.16f}, {4.04f, 0.15f, 1.72f}};
static const int VAR = 57;
static const float CELL = 0.0060f;
static const slab S[] = {
	{0.02f, 0.42f, -0.12f, 0.99f, 0.155f,  0.003f, 0.010f, -0.010f,  0.00f,  0.04f},
	{3.72f, 3.99f, -0.13f, 1.01f, 0.160f, RISE + 0.003f, -0.010f, 0.010f, 0.03f, 0.00f},
	{0.34f, 0.52f, -1.02f, -0.16f, 0.150f, -0.005f, -0.010f, 0.004f, 0.02f, 0.00f},
	{3.66f, 4.32f, -1.00f, -0.18f, 0.150f, RISE - 0.006f, 0.006f, -0.004f, 0.00f, 0.03f},
};
static const int N = 4, FRONT = 2;
static const float SLOPE = 0.2943f, SN = 0.2901f, CS = 0.9570f, TG = 0.3031f;
static inline float plane_(float x) { return -TG * (x - 0.405f); }                           // 坡面
static const int PAVE = 11;                                                                 // 头 11 块是凿了齿的
static std::vector<block> make() {
	std::vector<block> q; int id = 6300;
	// 三排，错着缝：里头、当中、外头。左右从哪到哪、前后从哪到哪、沉多少、歪多少
	static const float T[PAVE][7] = {
		{0.420f, 1.340f, -1.020f, -0.360f, 0.000f, 0.000f, 0.000f}, {1.350f, 2.480f, -1.020f, -0.350f, 0.004f, 0.004f, 0.002f}, {2.490f, 3.710f, -1.030f, -0.340f, 0.000f, -0.004f, 0.000f},
		{0.420f, 0.980f, -0.350f, 0.330f, 0.002f, 0.006f, 0.000f}, {0.990f, 1.920f, -0.345f, 0.340f, 0.000f, -0.004f, 0.004f}, {1.930f, 2.900f, -0.340f, 0.330f, 0.010f, 0.012f, -0.004f}, {2.910f, 3.710f, -0.335f, 0.340f, 0.000f, 0.000f, 0.000f},
		{0.420f, 1.260f, 0.340f, 0.985f, 0.000f, 0.004f, 0.006f}, {1.270f, 2.300f, 0.350f, 1.010f, 0.020f, 0.022f, 0.014f}, {2.980f, 3.710f, 0.345f, 0.990f, 0.006f, -0.010f, 0.010f}, {2.320f, 2.460f, 0.350f, 0.900f, 0.050f, 0.060f, 0.080f}};
	for (int k = 0; k < PAVE; k++) {
		const float* t = T[k]; const float x = 0.5f * (t[0] + t[1]), h = 0.110f + 0.012f * rnd1(k, 6301), y = plane_(x) + 0.034f - t[4];
		q.push_back({V(x - SN * h, y - CS * h, 0.5f * (t[2] + t[3])), V(0.5f * (t[1] - t[0]) / CS - 0.003f, h, 0.5f * (t[3] - t[2]) - 0.003f), 0.010f * (rnd1(k, 6302) - 0.5f), 0.006f + t[6], -SLOPE + t[5], id++, 0.32f + 0.12f * rnd1(k, 6303), k == 8 ? 3 : k == 10 ? 4 : 1, 0, 0.92f + 0.12f * rnd1(k, 6304), 0, k == 10 ? 0.06f : 0.0f, 0.006f, k == 5 ? -0.24f : k == 1 ? 0.30f : 0.0f});
	}
	// 缺了的那一块里塞的野石头
	q.push_back({V(2.660f, plane_(2.660f) - 0.062f, 0.690f), V(0.150f, 0.080f, 0.230f), 0.22f, 0.05f, -0.20f, id++, 0.74f, 3, 0, 0.74f, 0, 0, 0.012f, 0});
	q.push_back({V(2.860f, plane_(2.860f) - 0.080f, 0.560f), V(0.090f, 0.070f, 0.150f), -0.30f, 0.02f, -0.34f, id++, 0.80f, 2, 0, 0.66f, 0, 0, 0.012f, 0});
	q.push_back({V(2.830f, plane_(2.830f) - 0.105f, 0.850f), V(0.085f, 0.060f, 0.090f), 0.60f, 0.10f, -0.40f, id++, 0.85f, 2, 0, 0.62f, 0, 0, 0.010f, 0});
	// 底下的粗方料：两层，大块，平着码；坡往右下切，右头的越来越短
	float y = -0.235f;
	static const float H[] = {0.118f, 0.104f, 0.122f, 0.100f, 0.112f};
	for (int row = 0; row < 5; row++) {
		const float hr = H[row], cy = y - hr; y -= 2.0f * hr + 0.006f; float x = 0.405f + (-0.225f - cy + hr * 0.55f) / TG; if (x > 3.68f) x = 3.68f;
		for (int k = 0; k < 9; k++) {
			const int g = row * 20 + k; const float w = 0.34f + 0.40f * rnd1(g, 6311), cx = x - 0.5f * w; x -= w + 0.007f; if (cx < 0.40f) break;
			const float deep = plane_(cx) - cy; if (deep > 0.66f + 0.10f * gn(V(cx * 1.4f, 0.5f, 0.5f), 6312) || rnd1(g, 6313) < 0.05f) continue;
			q.push_back({V(cx, cy, 0.735f + 0.050f * (rnd1(g, 6314) - 0.5f) + 0.05f * step01(0.3f, 0.7f, deep)), V(0.5f * w - 0.003f, hr - 0.003f, 0.190f), 0.05f * (rnd1(g, 6315) - 0.5f), 0.04f * (rnd1(g, 6316) - 0.5f), 0.018f * (rnd1(g, 6317) - 0.5f), id++, 0.46f + 0.22f * rnd1(g, 6318), 2, 0, 0.66f + 0.24f * rnd1(g, 6319), 0, 0, 0.012f, rnd1(g, 6320) < 0.25f ? 0.30f : 0.0f});
		}
	}
	static const float F[][7] = {{2.560f, -1.340f, 1.200f, 0.130f, 0.070f, 0.110f, 0.50f}, {2.240f, -1.260f, 1.130f, 0.080f, 0.050f, 0.070f, -0.40f}, {2.780f, -1.450f, 1.380f, 0.070f, 0.045f, 0.060f, 1.10f}};
	for (int k = 0; k < 3; k++) q.push_back({V(F[k][0], F[k][1], F[k][2]), V(F[k][3], F[k][4], F[k][5]), F[k][6], 0.20f * (rnd1(k, 6331) - 0.3f), 0.40f * (rnd1(k, 6332) - 0.6f), id++, 0.72f, 3, 0, 0.66f + 0.2f * rnd1(k, 6333), 0, 0, 0.010f, 0});
	return q;
}
static const std::vector<block> LIST = make();
static const block* const BLOCK = LIST.data();
static const int NB = (int)LIST.size();
// 齿：一齿十三厘米半，踩的那面平、背后一道坎；蹄子走的那溜磨秃了，车轮压出来两道浅槽；有的齿崩掉了
static const float PITCH = 0.1350f;
static float teeth(v3 p) {                                                      // 离凿出来的齿面多高（上头是正的）
	const float s = (p.x - 0.405f) + 0.010f * gn(V(p.z * 3.0f, std::floor((p.z + 1.03f) / 0.68f) * 3.3f, 0.5f), 6341), u = s / PITCH; const int i = (int)std::floor(u); const float f = u - i;
	const float wear = 0.72f * bell(p.z + 0.02f + 0.05f * gn(V(p.x * 1.4f, 0.5f, 0.5f), 6342), 0.21f) + 0.42f * bell(p.z - 0.62f, 0.09f) + 0.42f * bell(p.z + 0.68f, 0.09f), lost = step01(0.26f, 0.44f, gn(V(i * 1.7f, 0.5f, p.z * 2.4f), 6343) + 0.25f * gn(p * 13.0f, 6344));
	const float full = PITCH * TG, amp = full * (1.0f - 0.80f * std::fmax(sat(wear), lost)), rise_ = f * TG * PITCH;                          // 平着走，坡面往下掉，掉够一齿就一道坎
	const float over = step01(0.90f, 1.0f, f);
	return p.y - (plane_(p.x) + 0.012f - 0.5f * full + (rise_ - 0.5f * full) * (amp / full) + 0.5f * full * 1.0f - over * amp * 0.5f - 0.020f * sat(wear) - 0.012f * lost);
}
static float saw(v3 p, float d) {
	if (d > 0.03f || p.x < 0.44f || p.x > 3.70f || p.y > plane_(p.x) + 0.10f || p.y < plane_(p.x) - 0.12f) return d;
	if (p.z > 0.32f && p.x > 2.31f && p.x < 2.97f) return d;                     // 野石头上没有齿
	return smax(d, teeth(p) * 0.90f, 0.006f);
}
#define CARVE(p, d) saw(p, d)
static float dig(v3 p) { const float y = p.y - plane_(p.x); return 0.02f + 0.24f * step01(-0.94f, -0.50f, y) + 0.05f * gn(p * 2.2f, 6351); }
static float cut(v3 p) {
	const float over = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(plane_(p.x) - 0.130f - 0.05f * bell(p.x - 2.72f, 0.22f) * step01(0.30f, 0.40f, p.z) - p.y, 0.44f - p.x), p.x - 3.72f) : 9.0f;
	const float face = p.x > 0.40f && p.x < 3.74f ? std::fmax(std::fmax(plane_(p.x) - 0.62f + 0.05f * gn(V(p.x * 2.0f, 0.5f, 0.5f), 6352) - p.y, 0.74f - p.z), std::fmax(0.50f - p.x, p.x - 3.66f)) : 9.0f;
	return std::fmin(over, face);
}
static float extra(v3, int* k) { *k = 10; return 9.0f; }
#include "way.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return std::fmax(bell(p.z + 0.02f, 0.22f), 0.8f * std::fmax(bell(p.z - 0.62f, 0.09f), bell(p.z + 0.68f, 0.09f))); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y - ramp((p).x) + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{1, 1.27f, 0.030f, -0.55f, -0.85f, 1}, {1, 2.32f, 0.036f, -0.85f, -1.20f, 2}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? (AT.id < PAVE + 3 ? p.y - plane_(p.x) + 0.02f : -0.5f) : p.y - ramp(p.x); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), ramp(p.x) - 0.36f - 0.154f * (p.z + 1.1f) - p.y);
	}
}

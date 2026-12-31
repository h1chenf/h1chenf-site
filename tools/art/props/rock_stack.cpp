// 推散了的薄石层：山上剥下来的一摞薄石片，整摞往右下滑，一层比一层滑得远，像一叠没码齐的瓦片；顶上那片压断了，断下来的半截斜插在右头。
// 影子是一道往右斜的台阶，每一级都有一条探出来的薄沿，底下是黑缝。
#include "core.hpp"
static const box BOX = {{-1.02f, -0.12f, -0.72f}, {1.24f, 0.92f, 0.74f}};
#include "erode.hpp"

// 一片石板：正中在哪、多厚、半长半宽、转多少、前后仰、左右歪；几个角各削掉多少；第几号
struct leaf { v3 at; float t, a, b, yaw, pitch, roll, c0, c1, c2, c3; int id; };
static const leaf P[] = {
	{{-0.150f, 0.060f,  0.000f}, 0.150f, 0.700f, 0.540f,  0.06f,  0.03f, -0.060f, 0.18f, 0.10f, 0.22f, 0.14f, 1},
	{{-0.110f, 0.170f, -0.020f}, 0.070f, 0.660f, 0.500f, -0.10f,  0.02f, -0.075f, 0.10f, 0.24f, 0.12f, 0.20f, 2},
	{{-0.020f, 0.262f,  0.020f}, 0.105f, 0.620f, 0.520f,  0.12f,  0.05f, -0.090f, 0.22f, 0.12f, 0.16f, 0.08f, 3},
	{{ 0.060f, 0.338f,  0.010f}, 0.045f, 0.600f, 0.450f, -0.05f,  0.05f, -0.105f, 0.12f, 0.16f, 0.24f, 0.18f, 4},
	{{ 0.110f, 0.402f, -0.030f}, 0.080f, 0.520f, 0.470f,  0.20f,  0.04f, -0.125f, 0.20f, 0.10f, 0.12f, 0.22f, 5},
	{{ 0.210f, 0.462f,  0.020f}, 0.036f, 0.500f, 0.400f, -0.16f,  0.06f, -0.150f, 0.10f, 0.22f, 0.16f, 0.12f, 6},
	{{ 0.150f, 0.532f, -0.010f}, 0.085f, 0.400f, 0.380f,  0.05f,  0.07f, -0.165f, 0.14f, 0.18f, 0.10f, 0.16f, 7},
	{{ 0.880f, 0.200f,  0.060f}, 0.080f, 0.340f, 0.370f,  0.18f,  0.10f, -0.640f, 0.10f, 0.16f, 0.14f, 0.10f, 8},          // 断下来的半截，一头插在泥里
	{{ 0.860f, 0.030f,  0.440f}, 0.045f, 0.200f, 0.150f,  0.55f,  0.08f, -0.080f, 0.06f, 0.08f, 0.05f, 0.07f, 9},
	{{-0.720f, 0.020f,  0.420f}, 0.060f, 0.190f, 0.140f, -0.30f,  0.12f,  0.120f, 0.06f, 0.05f, 0.08f, 0.04f, 10},
};
static const int NP = sizeof(P) / sizeof(P[0]);
static inline v3 own(v3 p, const leaf& s) { return into(p - s.at, s.yaw, s.pitch, s.roll); }
// 边是断开的，不是切的：顺着两组节理一截一截折着走，边上又掉了几口
static float leaf_d(v3 q, const leaf& s) {
	if (std::fabs(q.x) > s.a + 0.12f || std::fabs(q.y) > s.t + 0.10f || std::fabs(q.z) > s.b + 0.12f) return len(V(std::fmax(std::fabs(q.x) - s.a, 0), std::fmax(std::fabs(q.y) - 0.5f * s.t, 0), std::fmax(std::fabs(q.z) - s.b, 0))) - 0.02f;
	float o = s.id * 7.3f;
	float wx = 0.050f * gn(V(q.z * 2.6f, o, 0.5f), 31) + 0.030f * facets(V(q.x * 0.3f, o, q.z), 0.20f, 32), wz = 0.050f * gn(V(q.x * 2.6f, o, 1.5f), 33) + 0.030f * facets(V(q.x, o, q.z * 0.3f), 0.20f, 34);
	float e = std::fmax(std::fabs(q.x + 0.12f * q.z) - s.a + wx, std::fabs(q.z - 0.08f * q.x) - s.b + wz);
	auto cut = [&](float sx, float sz, float c) { e = std::fmax(e, 0.80f * sx * q.x / 1.0f + 0.60f * sz * q.z - (0.80f * s.a + 0.60f * s.b - c) + 0.4f * wx); };
	cut(1, 1, s.c0); cut(-1, 1, s.c1); cut(-1, -1, s.c2); cut(1, -1, s.c3);
	if (s.id == 7) e = std::fmax(e, 0.94f * q.x - 0.34f * q.z - 0.255f + 0.5f * wz);                                 // 顶上那片断口：断下来的半截就是插在右头那片
	if (s.id == 5) e = std::fmax(e, -0.62f * q.x + 0.78f * q.z - 0.400f + 0.4f * wx);
	if (s.id == 3) e = std::fmax(e, 0.50f * q.x + 0.87f * q.z - 0.520f + 0.4f * wx);
	if (s.id == 8) e = std::fmax(e, -0.94f * q.x + 0.34f * q.z - 0.300f + 0.5f * wz);
	e += 0.018f * facets(q + V(o, 0, 0), 0.085f, 35);
	// 厚薄不匀，面上剥了一层
	float half = 0.5f * s.t * (1.0f + 0.16f * gn(V(q.x * 1.8f, o, q.z * 1.8f), 36));
	float top = q.y - half + 0.010f * step01(-0.004f, 0.004f, gn(V(q.x * 2.3f, o + 3, q.z * 2.3f), 37) - 0.05f) + 0.0022f * facets(V(q.x, o, q.z), 0.30f, 38);
	float bot = -q.y - half + 0.004f * facets(V(q.x, o + 9, q.z), 0.24f, 39);
	// 侧面看得出两三道更薄的层
	e -= 0.010f * strata(q.y + o, q, 0.030f, 40, 0.30f);
	return smax(e * 0.9f, std::fmax(top, bot), 0.006f);
}
static float base(v3 p) {
	float d = 9.0f;
	for (const leaf& s : P) d = std::fmin(d, leaf_d(own(p, s), s));
	float ring = len(V((p.x - 0.04f) * 0.74f, 0, p.z * 1.00f)) - 0.70f + 0.08f * gn(p * V(2.2f, 0, 2.2f), 66);
	float soil = std::fmax(ring, p.y + 0.024f - 0.028f * gn(p * 4.0f, 67) - 0.040f * step01(0.0f, -0.30f, ring));
	return smin(d, soil, 0.022f);
}
static int whose(v3 p) {                                 // 归哪一片
	static thread_local v3 at{1e9f, 0, 0}; static thread_local int k = 0;
	if (at.x == p.x && at.y == p.y && at.z == p.z) return k;
	float best = 9.0f; at = p; k = 0;
	for (int i = 0; i < NP; i++) { float e = leaf_d(own(p, P[i]), P[i]); if (e < best) { best = e; k = i; } }
	return k;
}
static float lie(v3 p) { int k = whose(p); return own(p, P[k]).y + 0.31f * k + 0.5f; }
// 新断的：顶上那片的断口，和断下来那半截对着的一头
static float torn(v3 p) {
	int k = whose(p); v3 q = own(p, P[k]);
	if (k == 6) return step01(0.040f, 0.015f, std::fabs(0.94f * q.x - 0.34f * q.z - 0.255f));
	if (k == 7) return step01(0.040f, 0.015f, std::fabs(-0.94f * q.x + 0.34f * q.z - 0.300f));
	return 0.0f;
}
static float gutter(v3 p) { return 0.0f; }
extern "C" void prepare() {
	if (form_only(base)) return;
	wear w;
	w.cell = 0.0050f; w.fine = 0.0042f;
	w.seed = 7; w.fin = 0.0075f; w.old = 300; w.old_lo = 0.012f; w.old_hi = 0.045f;
	w.leaf = 0.0030f; w.leaf_thick = 0.020f; w.soft = 2;
	w.chips = 520; w.chip_hi = 0.030f; w.chip_any = 0.35f;
	w.foot = 0.05f; w.share = 0.01f;
	weather(base, lie, torn, gutter, w);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float bed(v3 p) { return lie(p); }
static float fresh(v3 p) { return p.y > 0.04f ? 0.85f * torn(p) : 0.0f; }
static const crack CRACK[] = {
	{norm(V(0.94f, 0.10f, 0.30f)), -0.28f, 0.024f, 0.8f, 141},
	{norm(V(0.72f, 0.05f, -0.69f)), 0.22f, 0.022f, 0.8f, 151},
};
static const seam SEAM[] = {{0.500f, 0.009f, 0.012f, 171}, {1.120f, 0.008f, 0.011f, 177}};
static const float LOW = 0.13f;
static const inkline INK[] = {
	{ 1, -0.360f, 0.034f, 0.340f, 0.090f, 1},
	{ 1,  0.240f, 0.022f, 0.420f, 0.200f, 2},
};
static float crown(v3 p) { return step01(0.30f, 0.52f, p.y) * (whose(p) == 7 ? 0.3f : 1.0f) * (1.0f - torn(p)); }        // 上头几片淋得黑，断下来那片是新翻过来的，浅
static float sore(v3 p) { return 0.25f; }
static const float FILM = 0.8f;
static const float PITS = 0.45f;
#define DENT 0.5f
// 斜靠着的那片整面迎着光，压三成
#define DRYCUT 1.0f
#define SUNLIT(p, n) (1.0f - 0.43f * step01(0.55f, 0.66f, (p).x) * step01(0.25f, 0.45f, dot(n, V(0.45f, 0.55f, -0.70f))))
#include "limestone.hpp"
#include "kernels.hpp"

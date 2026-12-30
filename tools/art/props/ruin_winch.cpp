// 拖石头的绞盘：一根粗圆木竖在木架当中，头上插着推杆，几个人推着转，把石头橇一点一点拽上坡。现在绳子断了，绞盘让最后那一下带歪了。
// 影子靠三样：矮矮的人字架，歪着的滚筒从架顶冒出来，头上两根推杆交叉着穿过去——长的那根撒手以后滑下来半截，那一头杵在左边地上，另一根只剩半截断茬。
// 别让哪根杆子平平地横在半空：底下三条腿一撑，涂黑了就是一门炮。滚筒腰上的绳子缠了三层，比柱子粗，一看就是往上卷东西的；断头拖在左边地上。右头底木上压着石头，原来怕它翻。
#include "core.hpp"
static const box BOX = {{-1.95f, -0.14f, -1.10f}, {1.86f, 1.78f, 1.26f}};
#ifndef CELL
#define CELL 0.0064f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#ifndef WASH
#define WASH 0.20f
#endif
#define NICKS 40
#include "rubble.hpp"

static void lay() {
	// 压在右头底木上的石头，有两块滚下来了
	falling(V(0.86f, 0.62f, 0.02f), V(0.260f, 0.165f, 0.210f), 9501, 15.0f); falling(V(1.12f, 0.95f, -0.16f), V(0.200f, 0.130f, 0.165f), 9502, 80.0f); falling(V(0.92f, 1.10f, 0.10f), V(0.175f, 0.110f, 0.140f), 9503, 40.0f);
	falling(V(1.42f, 0.35f, 0.62f), V(0.170f, 0.115f, 0.140f), 9504, 120.0f); falling(V(0.62f, 0.30f, 0.86f), V(0.120f, 0.080f, 0.100f), 9505, 70.0f); falling(V(-0.95f, 0.25f, -0.62f), V(0.130f, 0.085f, 0.105f), 9506, 10.0f);
	for (int i = 0; i < 7; i++) { const float r = 0.030f + 0.034f * rnd1(i, 9511); falling(V(-0.8f + 2.2f * rnd1(i, 9512), 0.16f + 0.05f * i, 0.66f + 0.40f * rnd1(i, 9513)), V(r * 1.5f, r * 0.7f, r), 9520 + i, 360.0f * rnd1(i, 9514)); }
	guard(V(-1.20f, -0.1f, 0.26f), V(1.22f, 0.14f, 0.50f)); guard(V(-1.15f, -0.1f, -0.50f), V(1.20f, 0.14f, -0.30f)); guard(V(-0.24f, -0.1f, -0.24f), V(0.24f, 1.0f, 0.24f)); guard(V(-0.72f, -0.1f, -0.62f), V(-0.52f, 0.23f, 0.64f)); guard(V(0.56f, -0.1f, -0.62f), V(0.76f, 0.23f, 0.64f));
#ifndef UNSETTLED
	#include "settled/ruin_winch.inc"
#endif
}
static float soil(v3 p) {
	if (p.y > 0.6f) return 9.0f;
	static const float M[][5] = {{0.00f, 0.00f, 1.25f, 0.72f, 0.060f}, {0.95f, 0.05f, 0.65f, 0.70f, 0.085f}, {-0.95f, 0.35f, 0.65f, 0.55f, 0.055f}};
	return mound(p, M);
}

// ---------------- 木头 ----------------
static const float PITH[2] = {0.013f, -0.011f};
static const float RINGW = 0.016f, RELIEF = 0.0050f;
static const knot KNOT[] = {{0.62f, 85.0f, 0.024f}, {3.70f, 95.0f, 0.022f}, {9.45f, 80.0f, 0.020f}, {12.52f, 100.0f, 0.020f}, {21.25f, 60.0f, 0.020f}, {24.90f, 200.0f, 0.018f}, {30.98f, 75.0f, 0.036f}};
static const split SPLIT[] = {{88.0f, 0.10f, 1.60f, 0.0100f, 0.055f, 1}, {92.0f, 3.60f, 5.00f, 0.0095f, 0.050f, 2}, {80.0f, 30.0f, 30.9f, 0.0140f, 0.090f, 3}, {250.0f, 30.4f, 31.5f, 0.0110f, 0.080f, 4}, {90.0f, 21.4f, 22.7f, 0.0060f, 0.026f, 5}, {70.0f, 9.10f, 9.90f, 0.0070f, 0.032f, 6}};
#include "ropes.hpp"
static const v3 FOOT = {0.090f, 0.060f, 0.0f}, HEAD = {-0.110f, 1.470f, 0.030f};                          // 滚筒：往左歪八度
static const v3 LONG[2] = {{0.285f, 1.555f, -0.150f}, {-1.780f, -0.030f, 0.820f}}, STUB[2] = {{-0.262f, 1.112f, -0.170f}, {0.440f, 1.236f, 0.500f}};      // 两根推杆：从上头往下看岔开七十度
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		auto beam = [&](v3 a, v3 b, float w, float h, float t0, int torn, int seed, float roll = 0.0f) { o.push_back({a, b, w, h, roll, t0, torn, seed, false, V(0, 0, 0), V(0, 0, 0), 0.010f}); };
		beam(V(-1.18f, 0.030f, 0.40f), V(1.20f, 0.075f, 0.36f), 0.088f, 0.078f, 0.0f, 0, 161); beam(V(-1.10f, 0.050f, -0.42f), V(1.16f, 0.045f, -0.38f), 0.085f, 0.075f, 3.0f, 2, 162);          // 两根底木，半陷在泥里
		beam(V(-0.62f, 0.165f, -0.60f), V(-0.60f, 0.155f, 0.62f), 0.074f, 0.052f, 6.0f, 0, 163); beam(V(0.66f, 0.160f, -0.58f), V(0.65f, 0.175f, 0.60f), 0.072f, 0.052f, 7.5f, 0, 164);          // 两根横档
		beam(V(-0.88f, 0.08f, 0.33f), V(-0.150f, 1.045f, 0.165f), 0.046f, 0.050f, 9.0f, 0, 165); beam(V(0.90f, 0.10f, 0.31f), V(0.085f, 1.060f, 0.165f), 0.048f, 0.050f, 10.5f, 0, 166);           // 人字撑，前后各一副，夹着滚筒的脖子
		beam(V(-0.86f, 0.08f, -0.35f), V(-0.150f, 1.045f, -0.150f), 0.046f, 0.048f, 12.0f, 0, 167); beam(V(0.90f, 0.10f, -0.33f), V(0.090f, 1.055f, -0.150f), 0.046f, 0.048f, 13.5f, 1, 168);
		beam(V(-0.34f, 0.915f, 0.232f), V(0.30f, 0.945f, 0.232f), 0.052f, 0.036f, 15.0f, 0, 169, 90.0f); beam(V(-0.32f, 0.910f, -0.215f), V(0.32f, 0.930f, -0.215f), 0.052f, 0.036f, 16.0f, 0, 170, 90.0f);      // 架顶两块短夹板
		o.push_back({LONG[0], LONG[1], 0.036f, 0.045f, 0.0f, 24.0f, 0, 172, true, V(0, 0, 0), V(0, 0, 0), 0.022f});      // 长推杆：滑出来半截，那一头杵在地上。比人字撑躺得平，影子里两条线才分得开
		o.push_back({STUB[0], STUB[1], 0.041f, 0.039f, 0.0f, 21.0f, 1, 171, true, V(0, 0, 0), V(0, 0, 0), 0.008f});      // 另一个孔里的：断了，只剩半截茬
		o.push_back({V(1.24f, -0.12f, 0.42f), V(1.33f, 0.40f, 0.46f), 0.050f, 0.046f, 0.0f, 27.0f, 1, 173, true, V(0, 0, 0), V(0, 0, 0), 0.0f}); o.push_back({V(1.20f, -0.12f, -0.42f), V(1.27f, 0.36f, -0.40f), 0.048f, 0.044f, 0.0f, 28.0f, 0, 174, true, V(0, 0, 0), V(0.3f, 1.0f, 0.2f), 0.0f});      // 顶着底木的两根短桩
		return o;
	}();
	return P;
}
// 滚筒：腰细两头粗，脖子卡在夹板里，头上两个对穿的方眼
static float barrel(v3 p, tim* q) {
	const v3 ba = HEAD - FOOT; const float l = len(ba); const v3 t = ba * (1.0f / l), x = norm(cross(V(0, 0, 1), t)), y = cross(t, x), e = p - FOOT;
	const float z = dot(e, t), u = dot(e, x) + 0.008f * gn(V(z * 1.4f, 0.5f, 3.0f), 71), v = dot(e, y) + 0.008f * gn(V(z * 1.4f, 4.5f, 3.0f), 72), r = std::hypot(u, v), an = std::atan2(v, u);
	if (std::fmax(r - 0.20f, std::fmax(-z, z - l) - 0.05f) > 0.10f) return std::fmax(r - 0.20f, std::fmax(-z, z - l) - 0.05f);
	static const float PR[][2] = {{0.0f, 0.150f}, {0.24f, 0.158f}, {0.32f, 0.118f}, {0.70f, 0.112f}, {0.78f, 0.150f}, {0.84f, 0.152f}, {0.885f, 0.118f}, {0.985f, 0.116f}, {1.03f, 0.172f}, {1.40f, 0.166f}, {1.60f, 0.160f}};
	float R = PR[0][1]; for (int i = 0; i + 1 < 11; i++) if (z >= PR[i][0]) R = mix(PR[i][1], PR[i + 1][1], step01(PR[i][0], PR[i + 1][0], z));
	if (q) *q = {30.0f + z, u, v};
	float d = (r - R * (1.0f + 0.05f * gn(V(z * 2.5f, std::cos(an), std::sin(an)), 73) + 0.03f * std::cos(2.0f * an))) * 0.86f + 0.0035f * chips(V(z * 0.6f, u, v), 0.065f, 74);
	// 插推杆的眼：长的那根是硬撬下来的，左边眼口底下、右边眼口上头都豁开了
	auto bore = [&](const v3* L, float room, float torn) { const v3 w = norm(L[1] - L[0]), o = p - L[0]; const float at = dot(o, w); const v3 off = o - w * at; const float away = std::fabs(at - dot(HEAD - t * 0.18f - L[0], w)); return len(off) - room - torn * step01(0.06f, 0.17f, away) - 0.004f * chips(p, 0.030f, 78); };
	d = smax(d, -bore(LONG, 0.049f, 0.016f), 0.005f); d = smax(d, -bore(STUB, 0.047f, 0.006f), 0.005f);
	d = smax(d, z - l + 0.05f * u + 0.0025f * chips(V(z, u, v), 0.03f, 77), 0.006f);
	return smax(d, -z, 0.006f);
}
static float extra(v3 p, float d, tim* q) {
	auto take = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	{ tim t{}; const float r = barrel(p, &t); take(r, t); }
	static const v3 AXD = norm(HEAD - FOOT), MIDD = FOOT + AXD * 0.505f, FR = norm(V(0, 0, 1) - AXD * AXD.z);
	static const float WIND[3][3] = {{0.132f, 9.0f, 0.000f}, {0.166f, 8.0f, 0.004f}, {0.199f, 5.0f, -0.014f}};      // 绳子缠了三层：离轴心多远、几道、往上挪多少
	for (int i = 0; i < 3; i++) { tim t{}; const float r = coil(p, MIDD + AXD * WIND[i][2], AXD * (i & 1 ? -1.0f : 1.0f), FR, WIND[i][0], WIND[i][1], 0.0185f, 40.0f + 9.0f * i, &t); take(r, t); }
	if (p.x < 0.05f && p.z > -0.10f && p.y < 0.80f) {                                                       // 断了的那头：从滚筒左边绷出来，耷拉到地上，断头散着
		static const std::vector<v3> C = []() {
			std::vector<v3> k = {MIDD + V(-0.03f, -0.035f, 0.200f), MIDD + V(-0.175f, -0.060f, 0.110f), V(-0.44f, 0.34f, 0.170f), V(-0.70f, 0.215f, 0.230f)};
			static const float G[][2] = {{-0.98f, 0.30f}, {-1.20f, 0.46f}, {-1.40f, 0.52f}, {-1.62f, 0.42f}, {-1.76f, 0.50f}};
			for (const auto& g : G) { float y = 0.5f; for (int i = 0; i < 60; i++) { const float h = std::fmin(soil(V(g[0], y, g[1])), y); if (h < 0.001f) break; y -= h * 0.8f; } k.push_back(V(g[0], y + 0.012f, g[1])); }
			return smooth(k);
		}();
		tim t{}; const float r = cord(C, p, 0.0185f, 0.15f, 72.0f, &t); take(r, t);
	}
	return d;
}
static float damp_at(v3 p, const tim&) { return clampf(step01(0.36f, 0.03f, p.y + 0.07f * gn(p * 3.5f, 41)), 0.34f, 0.63f); }      // 封顶六成多：烂成小块的只留几片，铺满了像砖缝
#include "timber.hpp"
static float woodwork(v3 p) {
	tim q; float d; which(p, &q, &d);
	if (d > 0.05f || q.t > 39.0f) return d;
	return cracks(d + 0.0052f * gullies({q.t + 5.0f, q.a * 1.6f, q.b * 1.6f}), q);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 0.46f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{0.62f, 0.012f, 0.014f, 371}, {0.95f, 0.010f, 0.012f, 377}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
// 绳子是浅色麻绳：黑线只留给主角手上那一根
static float hemp(v3 p) { return frame(p).t > 39.0f ? 1.60f : 0.56f; }
#define WOODTONE hemp(p)
#define OWN_PAINT
#include "masonry_skin.hpp"
static void own_paint(const touch& t, v3, v3, float, float, Paint& c) {      // 压着架子的那几块石头：湿亮的面过了八格，压下来（跟 ruin_retone.py 里的 winch() 是一回事）
	if (STONES[t.i].seed >= 9501 && STONES[t.i].seed <= 9505) { c.alb = c.alb * 0.72f; c.rough = mix(c.rough, std::fmax(c.rough, 0.92f), 0.75f); c.damp *= 0.36f; }
}

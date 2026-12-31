// 箍锈断了的大木桶：从前作坊里泡东西的大桶，一人多高。中间那道铁箍先锈断，桶板没了箍，从右边一片片往外倒，倒成一把散开的扇子；
// 桶里沉了多少年的泥还站着，还是桶的样子：外皮上一道一道，都是桶板缝印出来的。左边的桶板靠着泥还立着，口沿还是齐的一圈。
// 最上头那道箍整个掉下来，斜套在倒了的桶板上；断了的那道，两头翘在半空。
// 影子靠三样：左边半只桶还齐齐整整；右边散开的板子像张开的手，别散得匀；空中一根弯铁条。
#include "core.hpp"
static const box BOX = {{-1.75f, -0.14f, -1.55f}, {2.75f, 2.42f, 1.80f}};
#ifndef CELL
#define CELL 0.0080f
#endif
#include "erode.hpp"
#define WOODY
#define EXTRA
#define NICKS 20
#include "rubble.hpp"

static const v3 MID = {-0.20f, 0.0f, 0.0f};
static const float RB = 1.13f, RT = 1.02f, TALL = 2.10f, TILT = 4.0f;                                  // 底半径、口半径、桶板多长；整个往右歪几度
static float wall(float y) { return mix(RB, RT, sat(y / TALL)); }                                      // 桶板外皮在多远
static v3 leaned(v3 p) { const float r = TILT * 0.01745329f, c = std::cos(r), s = std::sin(r), x = p.x - MID.x, y = p.y; return V(c * x - s * y, s * x + c * y, p.z - MID.z); }      // 转回桶自己直立的样子
static v3 back_out(v3 q) { const float r = -TILT * 0.01745329f, c = std::cos(r), s = std::sin(r); return V(MID.x + c * q.x - s * q.y, s * q.x + c * q.y, MID.z + q.z); }
static void lay() {
	// 垫着桶的石头，左边两块陷下去了
	flag(V(-0.95f, 0.030f, 0.42f), 0.30f, 0.24f, 0.080f, 9601, 12.0f, 0.0f, -3.0f); flag(V(0.42f, 0.020f, 0.78f), 0.28f, 0.22f, 0.075f, 9602, -20.0f, 2.0f, -4.0f);
	flag(V(0.60f, 0.020f, -0.70f), 0.27f, 0.24f, 0.080f, 9603, 30.0f, 0.0f, -4.0f); flag(V(-0.80f, 0.030f, -0.74f), 0.28f, 0.22f, 0.080f, 9604, 70.0f, 0.0f, 0.0f);
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); freed(crag(V(mix(x0, x1, rnd1(i, seed + 1)), 0.20f + 0.06f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.25f + 0.4f * rnd1(i, seed + 3)), r * (0.62f + 0.25f * rnd1(i, seed + 4)), r), {{V(0.1f, 1, 0), r * 0.6f}, {V(0, -1, 0.1f), r * 0.6f}}, seed + 10 + i, 360.0f * rnd1(i, seed + 5))); } };
	drop(5, -1.60f, -1.20f, 0.30f, 0.80f, 0.110f, 9620);
#ifndef UNSETTLED
	#include "settled/ruin_vat.inc"
#endif
}
static const int MANY = 26;
static float joint(float a) { const float f = a / 6.2831853f * MANY; return std::fabs(f - std::floor(f + 0.5f)); }      // 离最近的板缝几成
static float soil(v3 p) {
	const float w = 0.030f * gn(p * 2.6f, 66) + 0.012f * gn(p * V(8.0f, 5.0f, 8.0f), 67);
	static const float M[][5] = {{-0.10f, 0.00f, 1.45f, 1.35f, 0.060f}, {1.15f, 0.25f, 1.05f, 0.95f, 0.260f}, {-1.30f, 0.35f, 0.60f, 0.60f, 0.050f}};
	float d = p.y < 0.6f ? mound(p, M) : 9.0f;
	const v3 q = leaned(p); const float k = std::hypot(q.x, q.z), a = std::atan2(q.z, q.x);
	// 桶里沉的泥：外皮上有桶板缝挤出来的竖棱、箍勒出来的横印；顶上右边塌下去一块，淌到外头
	const float open = std::cos(a), top = 1.50f - 0.34f * step01(-0.1f, 0.95f, q.x) - 0.46f * std::exp(-(sqr(q.x - 1.05f) + sqr(0.7f * (q.z - 0.30f))) / 0.22f) + 0.05f * gn(V(q.x * 2.4f, 0.3f, q.z * 2.4f), 12);
	const float ribs = 0.020f * step01(0.16f, 0.03f, joint(a)) * step01(0.05f, 0.2f, q.y), hoops = 0.014f * std::exp(-sqr((q.y - 1.02f) / 0.05f)) + 0.014f * std::exp(-sqr((q.y - 0.24f) / 0.05f));
	const float gone = 0.10f * step01(0.35f, 0.95f, open) * step01(1.25f, 0.35f, q.y) * (0.6f + 1.6f * gn(p * V(2.2f, 1.4f, 2.2f), 68));      // 露在外头淋雨的那面，底下掏进去一点
	float b = k - (wall(q.y) - 0.055f + ribs - hoops - std::fmax(gone, 0.0f)) + 0.5f * w * step01(-0.2f, 0.6f, open);
	b = smax(b, q.y - top - 0.6f * w, 0.035f);
	return smin(d, b * 0.80f, 0.07f);
}
// ---------------- 木头：桶板 ----------------
static const float PITH[2] = {0.030f, -0.140f};
static const float RINGW = 0.0125f, RELIEF = 0.0040f;
static const knot KNOT[] = {{0.62f, 70.0f, 0.020f}, {1.35f, 110.0f, 0.024f}, {3.10f, 85.0f, 0.022f}, {4.70f, 95.0f, 0.020f}, {7.30f, 100.0f, 0.024f}};
static const split SPLIT[] = {{88.0f, 1.00f, 1.95f, 0.0060f, 0.050f, 1}, {92.0f, 4.30f, 5.10f, 0.0050f, 0.050f, 2}, {86.0f, 9.00f, 9.90f, 0.0060f, 0.050f, 3}};
#include "poles.hpp"
#include "ropes.hpp"
// 每片桶板往外倒多少度（从正右边数起，顺着 0 右、90 朝镜头转）、多长。倒到 80 往上的就趴在地上
struct leaf { float out, tall, twist; };
static bool broken(int i) { return i == 8 || i == 12; }                                                          // 口沿是齐的，才看得出是只桶；断头的多了，一缺一缺像城垛子
static leaf leaf_of(int i) {
	const float a = (i + 0.5f) * 360.0f / MANY, r = rnd1(i, 9651), e = rnd1(i, 9652);
	static const float RIGHT[][3] = {{66, 1.98f, 4}, {83, 2.06f, -7}, {38, 1.55f, 6}, {79, 1.90f, 9}, {24, 2.02f, -4}, {9, 1.36f, 2}};            // 右前头六片：0 到 83 度那一段
	static const float BACK[][3] = {{52, 2.04f, -5}, {74, 1.96f, 6}, {30, 1.92f, 3}, {13, 2.08f, -2}};                                              // 右后头四片
	if (i < 6) return {RIGHT[i][0], RIGHT[i][1], RIGHT[i][2]};
	if (i >= MANY - 4) { const float* b = BACK[MANY - 1 - i]; return {b[0], b[1], b[2]}; }
	(void)a; return {-1.0f + 3.0f * r, broken(i) ? 1.58f + 0.34f * e : 2.085f + 0.030f * e, 0.0f};
}
static const std::vector<pole>& poles() {
	static const std::vector<pole> P = []() {
		std::vector<pole> o;
		for (int i = 0; i < MANY; i++) {
			if (i == 7) continue;                                                                       // 前头少一片，看得见里头的泥
			const leaf L = leaf_of(i); const float a = (i + 0.5f) * 6.2831853f / MANY, s = L.out * 0.01745329f;
			const v3 rad = V(std::cos(a), 0, std::sin(a)), foot = rad * (RB - 0.022f) + V(0, L.out > 60 ? 0.050f : 0.020f, 0), in = rad * (-(RB - RT) / TALL), up = norm(V(0, 1, 0) + in);
			const v3 dir = norm(up * std::cos(s) + rad * std::sin(s) + V(-std::sin(a), 0, std::cos(a)) * (0.017f * L.twist)); const v3 A = back_out(foot); v3 B = back_out(foot + dir * L.tall);
			if (B.y < 0.10f) B.y = 0.10f + 0.05f * rnd1(i, 9653);
			const v3 t = norm(B - A), x = norm(cross(std::fabs(t.y) < 0.9f ? V(0, 1, 0) : V(1, 0, 0), t)), y = cross(t, x), W = V(-std::sin(a), 0, std::cos(a));
			const float roll = std::atan2(dot(W, y), dot(W, x)) * 57.29578f, half = 3.1415927f * (RB - 0.02f) / MANY - 0.004f;
			o.push_back({A, B, half, 0.021f, roll + 5.0f * (rnd1(i, 9654) - 0.5f), 1.3f * i, broken(i) || i == 2 || i == 5 ? 1 : 0, 9660 + i, false, V(0, 0, 0), V(0, 0, 0), 0.010f + 0.03f * (L.out > 20 ? rnd1(i, 9655) : 0.0f)});
		}
		// 桶底下垫的两根方木头
		o.push_back({back_out(V(-1.22f, -0.030f, 0.50f)), back_out(V(1.24f, -0.010f, 0.58f)), 0.085f, 0.075f, 2.0f, 40.0f, 0, 9691, false, V(0, 0, 0), V(0, 0, 0), 0.006f});
		o.push_back({back_out(V(-1.22f, -0.030f, -0.56f)), back_out(V(1.20f, -0.010f, -0.50f)), 0.085f, 0.075f, -2.0f, 43.0f, 0, 9692, false, V(0, 0, 0), V(0, 0, 0), 0.006f});
		return o;
	}();
	return P;
}
// 铁箍：扁的，五公分宽
static float strap(float across, float up) { return smax(std::fabs(across) - 0.0080f, std::fabs(up) - 0.026f, 0.003f); }
static float extra(v3 p, float d, tim* q) {
	auto take = [&](float r, const tim& t) { if (r < d) { d = r; if (q) *q = t; } };
	const v3 e = leaned(p); const float k = std::hypot(e.x, e.z), a = std::atan2(e.z, e.x), rust = 0.0015f * chips(p, 0.025f, 781);
	take(strap(k - wall(0.24f) - 0.010f, e.y - 0.24f + 0.010f * std::sin(a + 0.6f)) + rust, tim{60.0f + a * 1.1f, k - 1.1f, e.y});      // 底下那道还箍着
	{	// 当中那道：右边锈断了，两头弹开，前头那截朝右上翘着，后头那截耷拉下去
		const float at = a < -1.9f ? a + 6.2831853f : a, mid = 3.45f, half = 2.45f, s = at - mid;                       // 从 1.0（前头偏右）绕过左边到 5.9（后头偏右）
		const float f = std::fmax(1.62f - at, 0.0f), b = std::fmax(at - 5.05f, 0.0f), r = wall(1.02f) + 0.010f + 0.95f * f * f + 0.45f * b * b, y = 1.02f + 0.012f * std::sin(at * 2.0f) + 0.62f * f * f - 0.55f * b * b;
		take(smax(strap((k - r) * 0.85f, e.y - y), (std::fabs(s) - half) * k, 0.004f) + rust, tim{68.0f + at * 1.1f, k - r, e.y - y});
	}
	{	// 最上头那道：整个掉下来，斜套在右边倒了的桶板上
		static const v3 C = V(1.32f, 0.60f, 0.42f), N = norm(V(-0.52f, 0.80f, 0.30f)), X = norm(V(1, 0, 0) - N * N.x), Y = cross(N, X);
		const v3 o = p - C; const float u = dot(o, X), v = dot(o, Y), h = dot(o, N), r = std::hypot(u, v), b = std::atan2(v, u);
		take(strap(r - 1.03f * (1.0f + 0.035f * std::cos(2.0f * b + 0.7f)), h + 0.03f * std::sin(b * 2.0f)) + rust, tim{78.0f + b, r - 1.03f, h});
	}
	return d;
}
static float damp_at(v3 p, const tim& q) { return q.t > 55.0f ? 0.40f : clampf(step01(0.55f, 0.04f, p.y + 0.07f * gn(p * 3.5f, 41)), 0.36f, 0.62f); }
#include "timber.hpp"
static float woodwork(v3 p) { tim q; float d; which(p, &q, &d); if (d > 0.05f || q.t > 55.0f) return d; return cracks(d + 0.0040f * gullies({q.t, q.a * 1.6f, q.b * 1.6f}), q); }
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.42f, 0.10f, 0.90f)), 9.0f, 0.030f, 0.9f, 341}};
static const seam SEAM[] = {{9.0f, 0.012f, 0.014f, 371}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float tone(v3 p) { return frame(p).t > 55.0f ? 0.30f : 0.56f; }
#define WOODTONE tone(p)
#define WOODRUNS 0.35f
#include "masonry_skin.hpp"

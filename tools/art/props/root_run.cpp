// 横过小路的根：一条粗的从左后头的土里钻出来，斜着爬过路面，拱起来两回，把一块十来公分厚的灰岩石板顶得裂成两半、一边一半歪着；
// 前头一条岔根从石板跟前过，后头一条贴着地，左边一条细的从粗根背上翻过去，右头分成几股又扎回土里。
// 走的人多，拱起来的地方脚踩平了，皮磨光了，露出滑溜的木头。摆在路面上，四头都埋在地里，哪种地面都接得上；最高的地方 0.30 米。
#include "quick.hpp"
static const box BOX = {{-1.98f, -0.05f, -0.92f}, {2.02f, 0.52f, 0.98f}};
#include "grow.hpp"
static int LAST_BIG = 0;
static int plant(int sd) {
	bend r{0.022f, 0.24f, false, 0.0f, 0.5f, 1, 1.0f};
	int a = thread({{-1.80f, -0.13f, -0.55f, 0.118f}, {-1.46f, 0.03f, -0.42f, 0.115f}, {-1.10f, 0.125f, -0.22f, 0.110f}, {-0.74f, 0.075f, -0.03f, 0.104f}, {-0.36f, 0.055f, 0.08f, 0.098f}, {0.00f, 0.150f, 0.13f, 0.094f}, {0.24f, 0.195f, 0.12f, 0.089f}, {0.52f, 0.145f, 0.06f, 0.082f}, {0.86f, 0.045f, 0.08f, 0.076f}, {1.22f, 0.040f, 0.22f, 0.068f}, {1.52f, -0.02f, 0.36f, 0.058f}, {1.78f, -0.13f, 0.42f, 0.050f}}, 801, r);
	int b = thread({{-0.86f, 0.080f, -0.08f, 0.074f}, {-0.62f, 0.095f, 0.18f, 0.069f}, {-0.36f, 0.035f, 0.40f, 0.063f}, {-0.04f, 0.065f, 0.55f, 0.058f}, {0.26f, 0.020f, 0.60f, 0.052f}, {0.58f, 0.050f, 0.56f, 0.046f}, {0.86f, -0.01f, 0.62f, 0.039f}, {1.08f, -0.10f, 0.70f, 0.034f}}, 802, r);
	int c = thread({{-0.04f, 0.120f, 0.10f, 0.062f}, {0.22f, 0.060f, -0.20f, 0.060f}, {0.54f, 0.085f, -0.40f, 0.055f}, {0.88f, 0.030f, -0.46f, 0.049f}, {1.20f, 0.055f, -0.58f, 0.042f}, {1.50f, -0.08f, -0.66f, 0.036f}}, 803, r);
	int e = thread({{0.92f, 0.030f, 0.08f, 0.056f}, {1.16f, 0.075f, -0.06f, 0.052f}, {1.40f, 0.155f, -0.14f, 0.047f}, {1.62f, 0.085f, -0.16f, 0.042f}, {1.76f, -0.05f, -0.20f, 0.038f}, {1.80f, -0.16f, -0.20f, 0.036f}}, 804, r);      // 右头拱起来的一个小弯，底下透得出光
	int f = thread({{-1.44f, -0.12f, -0.72f, 0.038f}, {-1.36f, 0.060f, -0.56f, 0.038f}, {-1.25f, 0.235f, -0.34f, 0.037f}, {-1.16f, 0.245f, -0.14f, 0.036f}, {-1.10f, 0.120f, 0.05f, 0.035f}, {-1.00f, 0.030f, 0.22f, 0.033f}, {-0.86f, -0.08f, 0.36f, 0.031f}}, 805, r);      // 从粗根背上翻过去的
	int g = thread({{-1.72f, -0.12f, 0.22f, 0.044f}, {-1.60f, 0.070f, 0.28f, 0.043f}, {-1.42f, 0.135f, 0.30f, 0.041f}, {-1.24f, 0.060f, 0.34f, 0.039f}, {-1.12f, -0.08f, 0.36f, 0.037f}}, 806, r);
	LAST_BIG = (int)T.size() - 1;
	habit h; h.seed = sd; h.role = 1; h.pull = V(0.15f, -1.0f, 0); h.drag = 0.42f; h.longy = 0.80f; h.ang0 = 24; h.ang1 = 60; h.side = 0.30f; h.snap = 0.16f; h.lost = 0.05f; h.stub = 0.16f; h.kink = 0.40f; h.flat = 1.6f; h.room = 0.050f; h.wig = 0.16f; h.gap = 0.10f; h.tip = 0.0070f;
	h.in = [](v3 p) { return p.y > -0.045f && p.y < 0.20f && std::fabs(p.x) < 1.80f && p.z > -0.80f && p.z < 0.84f ? 1.0f : 0.0f; };
	grower q(h); q.dress(a, 0.10f, 0.92f, 0.22f, 0.16f, 0.34f); q.dress(b, 0.14f, 0.92f, 0.22f, 0.24f, 0.46f); q.dress(c, 0.20f, 0.92f, 0.26f, 0.24f, 0.44f); q.dress(e, 0.10f, 0.90f, 0.22f, 0.26f, 0.48f); q.dress(f, 0.50f, 0.95f, 0.22f, 0.32f, 0.54f); q.dress(g, 0.20f, 0.90f, 0.26f, 0.30f, 0.50f); q.run();
	return (int)T.size();
}
static const int PLANTED = plant(2);
// 脚踩得着的地方：朝上、高出地面、在路当中
static float trodden(v3 p, float up, float r) { return step01(0.045f, 0.075f, r) * step01(0.115f, 0.20f, p.y + 0.03f * gn(p * 5.0f, 851)) * step01(0.30f, 0.80f, up) * step01(1.25f, 0.95f, std::fabs(p.x + 0.1f)) * step01(0.62f, 0.45f, std::fabs(p.z)); }
#define EXTRA
#define STONE_TONE (p.x > 0.30f ? 0.040f : 0.062f)                                                  // 路面那种灰岩：踩了多年、湿着，朝光的面也只有两三格；右边那半正朝着光，再暗一点
#define STONE_RUN 0.85f
#define STONE_PIT 0.9f
#define STONE_SPECK 0.75f
#define STONE_DEEP 0.35f
#define STONE_FINE 0.5f
#define STONE_CUT(p) hairline(p)
#define STONE_WET (p.x > 0.30f ? 0.0f : 0.25f)
#define MOSS(p, up) (0.42f * (up) + 0.35f * step01(0.20f, 0.0f, (p).y) - 0.70f)
#define TINT(p, n, h, o) polish(p, n, h, o)
#include "core.hpp"
struct spot; static Paint polish(v3 p, v3 n, const spot& h, Paint o); static float hairline(v3 p);
#include "deadwood.hpp"
#include "flags.hpp"
static Paint polish(v3 p, v3 n, const spot& h, Paint o) {
	if (h.mat || h.t < 0) return o;
	const float w = trodden(p, n.y, h.r); o.rough = mix(o.rough, 0.46f, w); o.alb = o.alb * mix(1.0f, 0.86f, w); return o;
}
const hide HIDE = {0.042f, 0.18f, 0.014f, 0.008f, 0.5f, 0.7f};
// 顶裂的石板：两半，中间那条断口照着岩层一层层错开，外头的边年头久了磨圆了
static const paver FLAGS[] = {{V(-0.262f, 0.146f, 0.12f), norm(V(0.945f, 0.325f, 0.02f)), V(-0.32f, 0.94f, 0.07f), 0.66f, 0.60f, 0.104f, 1, 2.0f}, {V(0.560f, 0.156f, 0.08f), norm(V(0.93f, -0.36f, 0.02f)), V(0.36f, 0.93f, -0.05f), 0.43f, 0.57f, 0.104f, 2, -2.0f}};
// 边上磕掉的几处，照石板自己的方向写：哪块、顺着长、朝上、朝镜头、多大、三个方向各多扁。上下都咬穿（只咬掉上半截，坑底一亮就像只眼睛）；头一个特别大的是整个角斜着崩掉
struct chip { int f; float x, y, z, r, sx, sy, sz; int seed; };
static const chip CHIPS[] = {{0, 0.640f, 0.0f, 0.590f, 0.500f, 1.0f, 0.30f, 1.0f, 71}, {0, -0.060f, 0.0f, 0.360f, 0.090f, 0.8f, 0.30f, 1.0f, 72}, {0, -0.215f, 0.0f, 0.340f, 0.062f, 0.7f, 0.30f, 1.0f, 73}, {0, 0.110f, 0.0f, 0.352f, 0.068f, 1.0f, 0.30f, 1.0f, 74}, {0, 0.150f, 0.0f, -0.340f, 0.092f, 0.8f, 0.30f, 1.0f, 75}, {0, -0.110f, 0.0f, -0.330f, 0.058f, 0.7f, 0.30f, 1.0f, 76},
	{1, -0.500f, 0.0f, -0.560f, 0.480f, 1.0f, 0.30f, 1.0f, 81}, {1, 0.060f, 0.0f, -0.322f, 0.072f, 0.8f, 0.30f, 1.0f, 82}, {1, -0.050f, 0.0f, 0.330f, 0.080f, 0.8f, 0.30f, 1.0f, 83}, {1, 0.180f, 0.0f, 0.330f, 0.090f, 0.9f, 0.30f, 1.0f, 84}};
static float slabs(v3 p) {
	float e = 0.12f; int who = -1; for (int i = 0; i < 2; i++) { const float x = flag(p, FLAGS[i]); if (x < e) { e = x; who = i; } }
	if (who < 0 || e > 0.03f || e < -0.06f) return e;
	const paver& s = FLAGS[who]; const v3 q = p - s.c, n = norm(s.n - s.u * dot(s.n, s.u)), w = cross(s.u, n); const v3 l = V(dot(q, s.u), dot(q, n), dot(q, w));
	for (const chip& c : CHIPS) { if (c.f != who) continue; const v3 o = (l - V(c.x, c.y, c.z)) * V(c.sx, c.sy, c.sz); const float m = len(o); if (m < c.r * 1.6f) e = smax(e, (c.r + std::min(c.r, 0.10f) * (0.24f * gn(l * 13.0f, c.seed) + 0.10f * gn(l * V(12.0f, 55.0f, 12.0f), c.seed + 9)) - m) * 0.75f, 0.003f); }
	return e;
}
// 左边那半当中还有一道没断透的裂缝，从后边斜着裂到前边
static float hairline(v3 p) {
	const paver& s = FLAGS[0]; const v3 q = p - s.c, n = norm(s.n - s.u * dot(s.n, s.u)), w = cross(s.u, n); const float x = dot(q, s.u), z = dot(q, w), y = dot(q, n);
	if (std::fabs(x) > 0.30f || std::fabs(z) > 0.33f || std::fabs(y) > 0.075f) return 0.0f;
	const float at = 0.100f + 0.22f * z + 0.030f * gn(V(z * 6.0f, 1.0f, 2.0f), 871) + 0.008f * gn(V(z * 24.0f, 1.0f, 2.0f), 872) + 0.10f * (y < 0 ? y : 0.0f); return 0.0075f * step01(0.0050f, 0.0012f, std::fabs(x - at));
}
static const rock STONES[] = {{V(0.19f, 0.085f, 0.36f), 0.060f, 0.9f, 1.2f, 1.0f, 51}, {V(0.80f, 0.020f, 0.34f), 0.052f, 0.9f, 1.3f, 1.0f, 52}, {V(-0.72f, 0.018f, 0.50f), 0.046f, 0.8f, 1.2f, 1.0f, 53}, {V(0.98f, 0.012f, -0.20f), 0.060f, 0.8f, 1.2f, 1.0f, 54}};
static float extra(v3 p, float d, spot* h, bool) {
	if (h->t >= 0 && h->t <= LAST_BIG && d < 0.06f) { const float up = h->a * h->N.y + h->b * h->B.y, w = trodden(p, sat(up / h->r + 0.2f), h->r); if (w > 0) d = smax(d, up - h->r * mix(1.5f, 0.70f, w), 0.30f * h->r); }      // 踩平了
	float e = slabs(p);
	for (const rock& q : STONES) { if (dot(p - q.c, p - q.c) > sqr(q.r * 2.4f)) continue; e = smin(e, boulder(p, q), 0.004f); }
	if (e < d) h->mat = 2;
	return smin(d, e, 0.004f);
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.mat || T[h.t].role == 3) return -1.0f;
	const float up = (h.a * h.N.y + h.b * h.B.y) / (std::sqrt(h.a * h.a + h.b * h.b) + 1e-6f);
	return 0.36f + 0.62f * gn(q * V(3.4f, 3.0f, 3.4f), 721) + 0.2f * gn(q * 12.0f, 722) - (h.r < 0.020f ? 0.4f : 0.0f) - 1.6f * trodden(q, up, h.r);
}
static const bool HASHED = (SOIL = {{-1.24f, -0.26f, 0.40f, 0.30f, 0.080f}, {-0.70f, 0.06f, 0.34f, 0.30f, 0.050f}, {0.18f, 0.12f, 0.34f, 0.34f, 0.095f}, {1.00f, 0.14f, 0.40f, 0.26f, 0.050f}, {-1.46f, 0.30f, 0.30f, 0.16f, 0.045f}, {0.62f, -0.40f, 0.42f, 0.18f, 0.040f}, {0.30f, 0.58f, 0.50f, 0.14f, 0.035f}, {1.50f, -0.14f, 0.24f, 0.16f, 0.040f}}, hash_all(BOX), true);

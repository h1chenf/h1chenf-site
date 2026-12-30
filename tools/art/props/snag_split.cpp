// 让雷劈成两半的树：从梢头一直劈到齐腰高，树干当中裂开一道口子，看得见后头的天。左边一半往外倒，顶上还带着几根枝；
// 右边一半歪着，半腰断了，只剩一把长长的尖茬。口子里底下烧成了炭，往上是撕开的白木头；一条没皮的窄道从上头拧到根。
#include "quick.hpp"
static const box BOX = {{-2.85f, -0.20f, -1.10f}, {2.48f, 5.80f, 1.10f}};
#include "grow.hpp"
static int plant(int sd) {
	thread({{0.06f, -0.20f, 0.00f, 0.430f}, {0.04f, 0.12f, 0.00f, 0.385f}, {0.00f, 0.50f, 0.00f, 0.345f}, {0.00f, 0.95f, 0.00f, 0.325f}, {0.01f, 1.25f, 0.00f, 0.290f}}, 81, {0.022f, 0.2f, false, 0.0f, 0.55f});
	int a = thread({{-0.05f, 0.80f, 0.00f, 0.290f}, {-0.14f, 1.25f, 0.00f, 0.285f}, {-0.36f, 1.80f, -0.01f, 0.255f}, {-0.64f, 2.36f, 0.00f, 0.220f}, {-0.92f, 2.86f, 0.04f, 0.182f}, {-1.08f, 3.34f, 0.04f, 0.146f}, {-1.20f, 3.80f, 0.00f, 0.114f}, {-1.46f, 4.24f, -0.05f, 0.084f}, {-1.50f, 4.66f, -0.06f, 0.056f}, {-1.72f, 5.02f, -0.04f, 0.032f}}, 82, {0.028f, 0.45f});
	int b = thread({{0.06f, 0.80f, 0.00f, 0.280f}, {0.16f, 1.25f, -0.02f, 0.272f}, {0.34f, 1.80f, -0.05f, 0.242f}, {0.52f, 2.34f, -0.06f, 0.204f}, {0.70f, 2.84f, -0.04f, 0.168f}, {0.80f, 3.26f, -0.02f, 0.140f}}, 83, {0.024f, 0.40f, true});
	T[b].tear = 2.5f;
	int c = thread({{-0.76f, 2.58f, 0.03f, 0.108f}, {-1.12f, 2.80f, 0.12f, 0.094f}, {-1.48f, 2.86f, 0.20f, 0.076f}, {-1.80f, 3.12f, 0.24f, 0.058f}, {-2.14f, 3.18f, 0.22f, 0.040f}, {-2.36f, 3.36f, 0.20f, 0.026f}}, 84, {0.022f, 0.55f});
	int e = thread({{-1.12f, 3.46f, 0.02f, 0.090f}, {-0.90f, 3.84f, -0.08f, 0.078f}, {-0.58f, 4.08f, -0.14f, 0.062f}, {-0.48f, 4.46f, -0.16f, 0.046f}, {-0.20f, 4.72f, -0.14f, 0.030f}}, 85, {0.020f, 0.55f});
	int f = thread({{0.60f, 2.56f, -0.05f, 0.086f}, {0.92f, 2.74f, 0.06f, 0.074f}, {1.26f, 2.70f, 0.14f, 0.058f}, {1.52f, 2.94f, 0.16f, 0.040f}, {1.72f, 2.98f, 0.14f, 0.028f}}, 86, {0.020f, 0.55f});
	peg(a, 0.34f, 164, 0.35f, 0.38f, 0.070f, 0.050f, 87); peg(b, 0.44f, 32, 0.45f, 0.27f, 0.050f, 0.036f, 88);
	int n0 = (int)T.size(); fray(b, 14, 2.6f, 89);
	for (int i = (int)T.size(); i-- > n0;) { float r; v3 c = along(T[b], 0.96f, &r); if (T[i].p[0].x < c.x - 0.10f * r) T.erase(T.begin() + i); }      // 左边那片已经劈掉了，上头不长刺
	bend r{0.030f, 0.2f, false, 0.0f, 0.5f, 1, 1.0f};
	thread({{0.12f, 0.48f, 0.06f, 0.150f}, {0.38f, 0.20f, 0.12f, 0.145f}, {0.70f, 0.05f, 0.18f, 0.100f}, {1.02f, -0.01f, 0.14f, 0.066f}, {1.30f, -0.14f, 0.20f, 0.042f}}, 91, r);
	thread({{-0.12f, 0.46f, 0.08f, 0.145f}, {-0.36f, 0.18f, 0.20f, 0.135f}, {-0.66f, 0.04f, 0.26f, 0.092f}, {-0.94f, -0.12f, 0.38f, 0.054f}}, 92, r);
	thread({{0.02f, 0.42f, 0.16f, 0.125f}, {0.12f, 0.14f, 0.42f, 0.115f}, {0.06f, 0.00f, 0.70f, 0.074f}, {0.16f, -0.14f, 0.92f, 0.046f}}, 93, r);
	thread({{0.10f, 0.42f, -0.12f, 0.130f}, {0.34f, 0.12f, -0.34f, 0.115f}, {0.58f, -0.04f, -0.60f, 0.072f}}, 94, r);
	thread({{-0.12f, 0.42f, -0.10f, 0.130f}, {-0.40f, 0.12f, -0.26f, 0.115f}, {-0.72f, -0.06f, -0.40f, 0.070f}}, 95, r);
	habit h; h.seed = sd; h.pull = V(-0.55f, 0.45f, 0); h.drag = 0.26f; h.longy = 1.05f; h.ang0 = 26; h.ang1 = 58; h.side = 0.58f; h.snap = 0.38f; h.lost = 0.16f; h.room = 0.105f; h.kink = 0.36f;
	h.in = [](v3 p) { return p.y > 2.30f && p.y < 5.42f && p.x > -2.55f && p.x < 1.88f && std::fabs(p.z) < 0.85f && !(p.x > -0.62f && p.x < 0.55f && p.y < 3.7f) ? 1.0f : 0.0f; };      // 口子里、口子上头那片天空着
	grower g(h); g.dress(a, 0.60f, 0.98f, 0.34f, 0.36f, 0.60f, 0.3f); g.dress(c, 0.30f, 0.98f, 0.30f, 0.38f, 0.62f, 0.7f); g.dress(e, 0.35f, 0.98f, 0.30f, 0.38f, 0.62f, 0.6f); g.dress(f, 0.30f, 0.98f, 0.28f, 0.38f, 0.62f, 0.7f);
	g.lead(a); g.lead(c); g.lead(e); g.lead(f); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(14);
#define EXTRA
#define MOSS(p, up) (0.50f * (up) + 0.95f * step01(0.55f, 0.0f, (p).y) + 0.25f * step01(0.2f, -0.5f, (p).x) - 0.92f)
#include "deadwood.hpp"
const hide HIDE = {0.050f, 0.20f, 0.021f, 0.013f, 0.40f, 0.9f};
// 劈开的口子：左右两面墙各在哪（越高越开，朝镜头这边也敞着一点），墙上是一层一层撕开的
static float torn_face(float y, float z, int s) {
	float a = gn(V(z * 6.5f, y * 0.75f, 0.3f), s), b = gn(V(z * 17.0f, y * 1.5f, 2.7f), s + 1);
	return 0.034f * step01(0.02f, 0.07f, a + 0.25f * b) + 0.022f * step01(0.24f, 0.29f, a + 0.30f * b) + 0.020f * a + 0.010f * b;
}
#define HL T[1]                                                    // 两半各自的芯子
#define HR T[2]
static float axis_x(const strand& q, float y, float& r) { size_t i = 1; while (i + 1 < q.p.size() && q.p[i].y < y) i++; float t = sat((y - q.p[i - 1].y) / std::max(q.p[i].y - q.p[i - 1].y, 1e-4f)); r = mix(q.r[i - 1], q.r[i], t); return mix(q.p[i - 1].x, q.p[i].x, t); }
static float cleft(v3 p, float& deep) {                            // 正的 = 在口子里；deep = 离墙多远。每半边都只剩大半个圆，平的那面冲着口子，也朝镜头敞着一点
	float y = p.y, x0 = 0.015f + 0.040f * gn(V(1.3f, y * 1.5f, 0.2f), 931) + 0.014f * gn(V(4.3f, y * 6.0f, 0.7f), 932), L, R, front = 9.0f;
	if (y < 1.0f) {                                                 // 齐腰往下只剩前头一道裂缝
		float w = 0.026f * step01(0.30f, 0.98f, y); if (w <= 0) return -9;
		L = x0 - w; R = x0 + w; front = (p.z - 0.10f) * 0.7f;
	} else {
		float rl, rr, xl = axis_x(HL, y, rl), xr = axis_x(HR, y, rr), up = step01(2.75f, 3.45f, y), o = step01(1.0f, 1.25f, y);
		front = (p.z - mix(0.10f, -0.60f, sat((y - 1.0f) / 0.62f)) + 0.05f * gn(V(p.x * 9.0f, y * 4.0f, 1.0f), 943)) * 0.6f;      // 杈口的底是往后头高上去的一片斜坡
		L = std::fmin(xl + rl * mix(0.26f, 1.5f, up), x0 - 0.024f) - o * (p.z * 0.58f + torn_face(y, p.z, 933)); R = std::fmax(xr - rr * 0.28f, x0 + 0.024f) + o * (p.z * 0.42f + torn_face(y, p.z, 937));
	}
	deep = std::fmin(p.x - L, R - p.x);
	return std::fmin(deep * 0.75f, front);
}
static float extra(v3 p, float d, spot* h, bool) {
	if (p.y < 0.28f || p.y > 3.6f || d > 0.35f) return d;
	float deep = -9, c = cleft(p, deep);
	if (c < -0.12f) return d;
	float side = c > d ? 1.0f : 0.0f; d = smax(d, c, 0.014f);
	float in = step01(-0.055f, -0.004f, c), low = step01(1.75f, 1.15f, p.y + 0.42f * gn(p * V(3.0f, 1.2f, 3.0f), 941) - (p.x > 0.01f ? 0.25f : 0.0f));
	h->burn = in * low; h->raw = in > 0.5f || side > 0;
	return d;
}
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || h.raw || T[h.t].role == 3) return -1.0f;
	if (T[h.t].role == 1) return 0.35f + 0.7f * gn(q * V(3.4f, 3.0f, 3.4f), 721);
	float th = std::atan2(q.z, q.x - (q.y > 1.0f ? (h.t == 1 ? -0.42f * (q.y - 1.0f) : 0.30f * (q.y - 1.0f)) : 0.0f)) * 57.29578f, strip = std::remainder(th - (118.0f - 44.0f * (q.y - 0.4f)), 360.0f);      // 雷顺着走下来的那一道：皮炸飞了
	float bald = 1.7f * bell(strip, 17.0f) * step01(0.10f, 0.35f, q.y) + 1.6f * h.burn + (h.end < 9.0f ? 1.4f * step01(0.55f, 0.10f, h.end) : 0.0f);
	return 0.46f - bald + 0.60f * gn(q * V(2.8f, 1.5f, 2.8f), 721) + 0.22f * gn(q * 9.0f, 722) - 0.34f * step01(2.4f, 4.2f, q.y) - (h.r < 0.045f ? 0.35f : 0.0f);
}
static const bool HASHED = (SOIL = {{0.05f, 0.05f, 0.85f, 0.66f, 0.10f}, {0.80f, 0.16f, 0.45f, 0.30f, 0.05f}, {-0.70f, 0.26f, 0.42f, 0.30f, 0.05f}}, hash_all(BOX), true);

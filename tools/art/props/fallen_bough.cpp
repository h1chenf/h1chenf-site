// 从大树上撕下来的一根大枝，平躺在地上：粗的那头在右，茬口带着一条从树干上扯下来的长舌头，朝右翘着；
// 往左分成两叉，一叉贴着地，一叉翘起来；朝上的那一侧留着枝，朝下的都压断了；一根细一点的朝镜头趴着。
#include "quick.hpp"
static const box BOX = {{-2.85f, -0.20f, -0.95f}, {2.45f, 1.95f, 1.15f}};
#include "grow.hpp"
#include "rend.hpp"
static int BUTT;
static int plant(int sd) {
	BUTT = thread({{-0.55f, 0.255f, 0.00f, 0.088f}, {-0.05f, 0.215f, 0.02f, 0.104f}, {0.42f, 0.200f, 0.05f, 0.118f}, {0.88f, 0.150f, 0.06f, 0.132f}, {1.30f, 0.130f, 0.04f, 0.148f}, {1.70f, 0.185f, 0.01f, 0.160f}, {2.20f, 0.330f, -0.03f, 0.166f}}, 501, {0.022f, 0.30f, false, 0.0f, 0.9f, 0, 1.1f});
	bend o{0.022f, 0.42f, false, 0.030f, 0.8f}, x = o; x.torn = true;
	int u = thread({{-0.06f, 0.225f, 0.02f, 0.082f}, {-0.50f, 0.34f, -0.04f, 0.076f}, {-0.84f, 0.60f, -0.10f, 0.063f}, {-1.28f, 0.72f, -0.16f, 0.050f}, {-1.50f, 1.02f, -0.18f, 0.036f}, {-1.88f, 1.18f, -0.20f, 0.024f}}, 502, o);
	int w = thread({{-0.10f, 0.22f, 0.04f, 0.074f}, {-0.60f, 0.12f, 0.16f, 0.066f}, {-1.10f, 0.10f, 0.22f, 0.052f}, {-1.56f, 0.04f, 0.32f, 0.040f}, {-1.98f, 0.06f, 0.36f, 0.027f}, {-2.24f, 0.13f, 0.40f, 0.018f}}, 503, o);
	int v = thread({{0.62f, 0.20f, 0.04f, 0.064f}, {0.50f, 0.48f, -0.02f, 0.056f}, {0.18f, 0.72f, -0.08f, 0.046f}, {0.10f, 1.00f, -0.12f, 0.037f}, {-0.16f, 1.22f, -0.14f, 0.026f}}, 506, o);
	int g = thread({{0.36f, 0.19f, 0.08f, 0.054f}, {0.18f, 0.12f, 0.34f, 0.046f}, {-0.12f, 0.045f, 0.54f, 0.036f}, {-0.46f, 0.035f, 0.66f, 0.026f}, {-0.78f, 0.05f, 0.76f, 0.017f}}, 504, o);
	int y = thread({{1.12f, 0.16f, 0.04f, 0.050f}, {1.10f, 0.36f, -0.02f, 0.045f}, {1.00f, 0.52f, -0.05f, 0.040f}}, 505, x); T[y].tear = 1.6f; fray(y, 3, 2.0f, 515);
	peg(BUTT, 0.50f, 64, 0.55f, 0.10f, 0.040f, 0.034f, 507); peg(u, 0.36f, -78, 0.30f, 0.09f, 0.034f, 0.028f, 508);
	SCAR.push_back({{0.98f, 0.17f, 0.18f}, {0.0f, 0.25f, 1}, {1, -0.1f, 0}, 0.036f, 1.5f, 0.012f, 0.028f});
	habit h; h.seed = sd; h.pull = V(-0.30f, 0.45f, 0); h.drag = 0.30f; h.longy = 1.05f; h.ang0 = 24; h.ang1 = 56; h.side = 0.62f; h.snap = 0.38f; h.lost = 0.14f; h.stub = 0.24f; h.room = 0.080f; h.kink = 0.38f;
	h.in = [](v3 p) { return p.y > 0.05f && p.y < 1.72f && p.x > -2.45f && p.x < 1.20f && std::fabs(p.z) < 0.85f ? 1.0f : 0.0f; };
	grower q(h); q.dress(u, 0.30f, 0.97f, 0.24f, 0.34f, 0.56f, 0.7f); q.dress(w, 0.30f, 0.97f, 0.24f, 0.38f, 0.62f, 1.0f); q.dress(v, 0.36f, 0.97f, 0.22f, 0.36f, 0.60f, 0.4f); q.dress(g, 0.40f, 0.95f, 0.26f, 0.36f, 0.60f, 1.0f); q.lead(u); q.lead(w); q.lead(v); q.lead(g); q.run();
	return (int)T.size();
}
// 根上的茬：0 朝下、180 朝上。底下那条是从树干上带下来的长舌头，上头断得齐
static const rend HEEL = {{{4, 24, 2.78f, 0.25f}, {50, 20, 2.34f, 0.5f}, {-42, 20, 2.46f, -0.5f}, {92, 20, 2.16f, -0.2f}, {-82, 19, 2.10f, 0.4f}, {132, 20, 2.02f, 0.3f}, {-124, 20, 2.13f, -0.4f}, {178, 22, 1.96f, 0.1f}}, 1.80f, 7, 0.30f, 0.62f};
#define REND(t, s, a, b, r, d, end) ((t) == BUTT ? tear_off(HEEL, s, a, b, r, d, end) : (d))
static const int PLANTED = plant(12);
#define MOSS(p, up) (0.50f * (up) + 0.85f * step01(0.40f, 0.02f, (p).y) - 0.95f)
#include "deadwood.hpp"
const hide HIDE = {0.046f, 0.15f, 0.015f, 0.010f, 0.5f, 0.8f};
static float cover(v3 q, const spot& h) {
	if (h.t < 0 || T[h.t].role == 3 || h.raw || T[h.t].flat > 0) return -1.0f;
	float torn = h.t == BUTT && h.end < 9.0f ? 1.6f * (h.end - 0.10f) : 0.5f;
	return std::fmin(0.34f, torn) + 0.70f * gn(q * V(2.8f, 3.2f, 2.8f), 721) + 0.22f * gn(q * 11.0f, 722) - 0.60f * bell(q.x + 0.75f, 0.42f) * step01(0.36f, 0.60f, q.y);
}
static const bool HASHED = (SOIL = {{1.18f, 0.08f, 0.62f, 0.34f, 0.07f}, {-1.45f, 0.30f, 0.62f, 0.26f, 0.06f}, {-0.30f, 0.58f, 0.36f, 0.20f, 0.045f}}, hash_all(BOX), true);

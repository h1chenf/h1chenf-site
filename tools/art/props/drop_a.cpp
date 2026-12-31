// 往下走的石阶底下的崖身之一：石层往左栽，路往右下走，把每一层都切断了。五层厚薄差得远，断头一级一级往右下退，每一级朝右的断面都露在外头。
// 当中最厚的一层底下淘空了一道，斜着的黑口子；断头上掉下来的一大块竖着卡在下一级上。
#include "core.hpp"
#define RISE -0.5f
#define FLOOR_Y -14.60f
static const box BOX = {{-4.62f, -14.60f, -1.80f}, {4.62f, -0.05f, 3.30f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "rise.hpp"
static const v3 LAY = norm(V(-0.17f, 1.0f, -0.08f));
static const int SEED = 5;
#define TURN_ 12
static float lay(v3 p) { return p.y - 0.17f * p.x - 0.08f * p.z + 0.08f * gn(p * V(0.40f, 0.40f, 0.40f), 71); }       // 第几层：左头路面在 0.55 上下，右头在 -4.8
struct sheet { float s0, s1, z, tilt, end, lean, skew; };      // 底、顶在第几层，前脸，前脸往下探多少，右头断在哪儿，断面每高一米往左多少、每往前一米往左多少
static const sheet L_[] = {
	{-0.95f, 1.80f, 1.38f, 0.05f, -2.35f, 0.10f, 0.42f}, {-1.55f, -1.02f, 1.72f, 0.0f, -0.95f, 0.35f, 0.30f}, {-4.10f, -1.62f, 1.50f, 0.06f, 1.55f, 0.06f, 0.50f},
	{-4.75f, -4.25f, 1.12f, 0.0f, 2.30f, 0.20f, 0.20f}, {-11.40f, -4.80f, 2.06f, 0.060f, 9.0f, 0.10f, 0.30f}, {-22.0f, -11.46f, 2.66f, 0.0f, 9.0f, 0.10f, 0.30f} };      // 上头四层碎，底下一整块六米多厚，让眼睛歇一歇
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.58f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.60f, -5.0f, 1.90f));
static const plane CAVE[] = { thru(V(-0.10f, 1.0f, 0.42f), V(0.2f, -3.18f, 1.6f)), thru(V(-0.96f, 0.25f, 0.10f), V(-1.85f, -3.7f, 1.5f)), thru(V(0.05f, 0.05f, -1.0f), V(0.0f, -3.8f, 0.55f)), thru(V(0.13f, -1.0f, 0.10f), V(0.2f, -4.28f, 1.6f)) };       // 厚层底下淘空的一道：顺着层走，往右敞着
static float form(v3 z) {
	const float s = lay(z); float d = z.z - 0.62f;
	for (int i = 0; i < 6; i++) {
		const sheet& b = L_[i]; const float thick = std::fmin(b.s1 - b.s0, 3.0f), m = (s - 0.5f * (b.s0 + b.s1)) / (0.5f * (b.s1 - b.s0));
		const float zf = b.z + 0.10f * gn(V(z.x * 0.30f, i * 7.0f, 0), 73) + b.tilt * std::fmin(b.s1 - s, 3.0f) + 0.16f * (notches(z.x + 0.3f * z.y + 20.0f + i * 3.7f, 2.6f, 231 + i) - 0.5f);
		const float r = (z.x + b.lean * (z.y + 0.5f * z.x) + b.skew * (z.z - 1.3f) - b.end + 0.22f * (notches(z.y + 20.0f + i, 0.95f, 241 + i) - 0.5f)) / std::sqrt(1 + b.lean * b.lean + b.skew * b.skew);
		float f = smax(smax(z.z - zf + 0.05f * m * m, r, 0.05f), smax((s - b.s1) / 1.02f, (b.s0 - s) / 1.02f, 0.05f), thick > 0.8f ? 0.06f : 0.03f);
		d = std::fmin(d, f);
	}
	d = carve(d, inside(z, CAVE, 4, 0.06f) + 0.14f * gn(z * V(0.9f, 1.6f, 0.9f), 263), 0.03f);
	return smax(d, ends(z, LEFT, RIGHT, 85), 0.03f);
}
static float broken(v3 p) {
	const float s = lay(p); float g = std::fabs(ends(p, LEFT, RIGHT, 85)) + 0.15f;
	for (const sheet& b : L_) if (b.end < 5 && s > b.s0 - 0.2f && s < b.s1 + 0.2f) g = std::fmin(g, std::fabs(p.x + b.lean * (p.y + 0.5f * p.x) + b.skew * (p.z - 1.3f) - b.end) + 0.05f);
	g = std::fmin(g, std::fabs(inside(p, CAVE, 4)) + 0.10f);
	return sat(step01(0.55f, 0.08f, g) + 0.20f * step01(0.22f, 0.42f, gn(p * V(0.5f, 0.7f, 0.5f) + V(4, 0, 9), 95))) * step01(0.55f, 1.05f, std::hypot(p.x + 3.30f, (p.y + 2.95f) * 0.8f));      // 左头那一处不许碎：掉出来一小块，影子像个站着的人
}
static const lumpq FALLEN = knock({{2.10f, -3.98f, 1.62f}, {0.40f, 0.86f, 0.42f}, 0.35f, 0.10f, 0.30f, 67});
static const lumpq SMALL[] = { knock({{2.72f, -4.42f, 1.90f}, {0.30f, 0.22f, 0.26f}, 0.6f, 0.1f, 0.3f, 71}), knock({{-0.35f, -1.72f, 1.62f}, {0.26f, 0.17f, 0.22f}, -0.5f, 0.2f, 0.2f, 73}) };
static float rubble(v3 p, v3 w) { float d = lump_d(w, FALLEN, 0.02f) + 0.03f * chips(p, 0.45f, 41); for (const lumpq& q : SMALL) d = std::fmin(d, lump_d(p, q) + 0.02f * chips(p, 0.25f, 43)); return smax(d, (p.y - deck(p) - 0.02f) / 1.118f, 0.04f); }
#define MORE rubble
#define CHOP {V(6.4f, 4.6f, 1.7f), V(0.38f, 0.26f, 0.28f), 0.042f, 9.0f, 0.12f, 0.20f}
static float calm(v3 p) { const float s = lay(p) + 0.5f * gn(V(p.x * 0.45f, p.y * 0.45f, 3.0f), 87); return (1.0f - 0.85f * step01(0.62f, 0.30f, std::hypot((p.x + 3.45f) * 1.3f, p.y + 2.55f))) * mix(0.50f, 1.0f, std::fmax(step01(-5.7f, -4.9f, s), step01(2.3f, 3.3f, p.x + 0.4f * (p.y + 9.0f)) * 0.8f)); }      // 底下那一整块：薄层的横纹压到三成，不然一道一道匀着排，像搓衣板；右边留一点。左上那个小坑竖着，像个窗洞，抹掉
#define LULL(p) V(1, tops(p), calm(p))
#include "rise_mid.hpp"
static const crag& MAIN() { static const crag c("mountainside", -7.3f, V(4.6f, 4.7f, 0), V(4.6f, 5.8f, 0), V(4.6f, 3.6f, 0), 5.2f, 132.0f, 1.60f, 0.32f, 0.26f); return c; }      // 一片一片的薄层，倒过来贴，跟这件的石层一个走向。往上爬那件（rise_a）用的也是这张，那边正着、放得大些
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 15.0f, 0, 0, 0.8f, 0.3f); return c; }
#include "rise_end.hpp"

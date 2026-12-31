// 石阶底下的崖身之一：石层跟着路一起往上翘。三大层，一层比一层往前探；层和层当中两道黑缝，细的那道只在右半边，宽的那道当中断开；当中一层掉了一大块，留下一个斜的黑窝，掉下来的那块顺着层滑到底下，还贴在石头上。
// 底下一层叫一道缝切断，右半截掉下去一尺。从左下到右上全是斜线，人往上走，石头也往上走。
#include "core.hpp"
#define FLOOR_Y -10.60f
static const box BOX = {{-4.62f, -10.60f, -1.80f}, {4.62f, 3.95f, 3.30f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "rise.hpp"
static const v3 LAY = norm(V(-0.46f, 1.0f, -0.10f));
static const int SEED = 23;
#define TURN_ -9
static float lay(v3 p) { return p.y - 0.46f * p.x - 0.10f * p.z + 0.10f * gn(p * V(0.35f, 0.35f, 0.35f), 71); }       // 第几层：顺着层走不变。路面在 1.45 上下
struct sheet { float s0, s1, z, tilt; };                    // 底、顶在第几层，前脸在哪儿，前脸往下探多少
static const sheet L_[] = { {0.62f, 1.60f, 1.30f, 0.05f}, {0.36f, 0.56f, 1.02f, 0.0f}, {-2.98f, 0.30f, 1.62f, 0.06f}, {-3.62f, -3.04f, 1.12f, 0.0f}, {-9.60f, -3.68f, 2.16f, 0.045f}, {-20.0f, -9.66f, 2.66f, 0.0f} };      // 一米、三米三、再是到底的一整块。黑缝只有两道：上头一道细的，只在右半边；下头一道宽的，当中断开
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.58f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.60f, 1.0f, 1.90f));
// 当中那层掉了的一大块：两头是垂直着层理的断口，后头齐着节理
static const plane LOST[] = { thru(V(-0.90f, -0.44f, 0.05f), V(-0.75f, -1.7f, 1.6f)), thru(V(0.93f, 0.30f, 0.10f), V(1.95f, -0.6f, 1.6f)), thru(V(0.06f, 0.05f, -1.0f), V(0.6f, -1.2f, 0.72f)), thru(V(0.42f, -0.90f, 0.05f), V(0.6f, -1.30f, 1.5f)) };      // 顶上还留着半层，不一刀切到头
static float form(v3 z) {
	const float s = lay(z); float d = z.z - 0.55f;            // 层后头垫实
	const float drop = step01(0.9f, 0.96f, z.x + 0.30f * z.y + 0.05f * gn(z * 1.2f, 77)) * 0.34f;                         // 最底下一层：右半截掉下去一尺
	for (int i = 0; i < 6; i++) {
		const sheet& b = L_[i]; const float q = i >= 4 ? s + drop : s, thick = b.s1 - b.s0, m = (q - 0.5f * (b.s0 + b.s1)) / (0.5f * thick);
		const float zf = b.z + 0.10f * gn(V(z.x * 0.30f, i * 7.0f, 0), 73) + b.tilt * std::fmin(b.s1 - q, 5.0f) + 0.14f * (notches(z.x + 0.4f * z.y + 20.0f + i * 3.7f, 2.4f, 201 + i) - 0.5f);       // 前脸自己也一段一段进进出出
		float f = smax(z.z - zf + 0.05f * m * m, smax((q - b.s1) / 1.11f, (b.s0 - q) / 1.11f, 0.05f), thick > 0.8f ? 0.07f : 0.03f);
		if (i == 1) f = std::fmin(f, smax(z.z - 1.52f, smax((q - 0.62f) / 1.11f, (0.30f - q) / 1.11f, 0.03f), 0.05f) + 0.55f * sat((z.x + 1.7f) / 1.1f));      // 上头那道细的只在右半边
		if (i == 3) f = std::fmin(f, smax(z.z - 1.90f, smax((q + 2.98f) / 1.11f, (-4.06f - q) / 1.11f, 0.03f), 0.06f) + 0.9f * sat((std::fabs(z.x + 0.62f + 0.35f * (z.y + 3.6f)) - 0.42f) / 0.34f));      // 下头那道宽的当中断开：两层在这儿还连着
		if (i == 2) f = carve(f, inside(z, LOST, 4, 0.03f), 0.03f);
		d = std::fmin(d, f);
	}
	return smax(d, ends(z, LEFT, RIGHT, 45), 0.03f);
}
static float broken(v3 p) {
	const float s = lay(p); float g = std::fabs(ends(p, LEFT, RIGHT, 45)) + 0.15f;
	if (s > -2.6f && s < 0.4f) g = std::fmin(g, std::fabs(inside(p, LOST, 4)));
	g = std::fmin(g, std::fabs(p.y - deck(p)) + 0.25f);
	return sat(step01(0.60f, 0.08f, g) + 0.20f * step01(0.22f, 0.42f, gn(p * V(0.5f, 0.7f, 0.5f) + V(4, 0, 9), 95)));
}
static const lumpq FALLEN = knock({{-1.75f, -4.02f, 2.36f}, {1.02f, 0.46f, 0.40f}, 0.12f, 0.06f, 0.44f, 57});
static float rubble(v3 p, v3 w) { return lump_d(w, FALLEN, 0.02f) + 0.03f * chips(p, 0.45f, 41); }
#define MORE rubble
#define CHOP {V(4.4f, 1.8f, 1.6f), V(0.42f, 0.26f, 0.28f), 0.045f, 4.0f, 0.14f, 0.12f}
#include "rise_mid.hpp"
static const crag& MAIN() { static const crag c("mountainside", -3.5f, V(5.8f, 5.2f, 0), V(5.8f, 6.4f, 0), V(5.8f, 4.0f, 0), 4.05f, -63.0f, 1.75f, 0.30f, 0.26f); return c; }      // 只取 1.75 到 9.85 米那一段：再往左是扫描没扫到的空白
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, -25.0f, 0, 0, 0.8f, 0.3f); return c; }
#define FRESH(p) (step01(0.16f, 0.02f, inside(p, LOST, 4)) * step01(-0.55f, 0.05f, gn(p * 0.9f, 91)))
#include "rise_end.hpp"

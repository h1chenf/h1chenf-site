// 石层肚子后头的崖（栈道底下，十六米一段，一段管 e 加 f 两件）：石层就是从这面崖上挑出来的。它从石层肚子里接下来，一直到路面往下六米六（看景那么远、镜头跟着往下走几级，都看不见脚），比石层往里退半米到一米。
// 五根竖的石骨，中间四道沟，歪得各不一样；画面里只看得见底下那一米半：挨着石层的地方黑，越往下雾越厚，沟里的雾更厚，靠它分出一道一道。两件石层中间的豁口也由它堵上。
// 原点在栈道正中、桥板面上，左右各伸出 8 米；e 的正中在 -4，f 的正中在 4。两头各压着半根石骨，接着再摆一段对得上。
#include "core.hpp"
#define FLOOR_Y -6.60f
static const box BOX = {{-8.42f, -6.60f, -3.60f}, {8.42f, -0.16f, -0.85f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.145f, 1.0f, -0.06f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
struct bone { float x, w, lean, z, yaw; };                    // 正中在哪儿（y = -2 那儿）、半宽、每高一米往右几米、前脸 z、脸往哪边转
static const bone B_[] = { {-8.05f, 1.15f, -0.05f, -1.98f, 0.06f}, {-5.15f, 1.30f, 0.12f, -1.86f, -0.10f}, {-2.30f, 0.95f, -0.10f, -2.06f, 0.14f}, {0.55f, 1.35f, 0.15f, -1.84f, 0.05f}, {4.10f, 1.55f, 0.04f, -1.92f, -0.08f}, {7.95f, 1.15f, -0.05f, -1.98f, 0.06f} };
static float one(v3 p, const bone& b) {
	const float x = p.x - b.x - b.lean * (p.y + 2.0f), f = (p.z - b.z + b.yaw * x + 0.13f * (p.y + 2.0f)) * 0.985f;                          // 越往下越往外放
	const float w = b.w - 0.34f * (notches(p.y + 7.0f + 0.35f * x, 0.95f, (int)(b.x * 10) + (x > 0 ? 300 : 500)) - 0.4f);                    // 两边一截一截进出，不然一道道笔直的像帘子
	return smax(smax(f, 0.78f * (std::fabs(x) - w) + 0.62f * (p.z - b.z + 0.30f), 0.08f), std::fabs(x) - w - 0.42f, 0.08f);
}
static float mass(v3 z) {
	float d = z.z + 2.95f + 0.13f * (z.y + 2.0f);
	for (const bone& b : B_) d = smin(d, one(z, b), 0.06f);
	return d;
}
static const shards S = shatter(V(0, -3.4f, -2.4f), V(9.0f, 3.8f, 1.8f), LAY, 4, {V(3.6f, 2.6f, 1.3f), V(0.8f, 0.6f, 0.4f), 0.045f, 4.0f, 0.12f, 0.16f}, 73, [](v3 p) { return 0.4f * step01(0.20f, 0.42f, gn(p * 0.5f + V(3, 0, 7), 95)); });
static float base(v3 p) {
	v3 w = warped(p, 1.8f, 0.10f, 1);
	const float d = cracked(w, S, mass) + 0.09f * chips(p * V(1.0f, 0.55f, 1.0f), 1.10f, 21) + 0.05f * fbm(p * 0.6f, 2, 77);
	return smax(d, p.y + 0.27f - 0.24f * (p.z + 1.6f), 0.04f);                                                      // 顶上往后低下去：高了会从桥板后头露出一条笔直的黑边
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.7f, p.y * 0.09f, p.z * 0.4f + 5.0f), 87)); }

#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -2.4f, V(36.2f, 4.4f, 0), V(35.0f, 5.0f, 0), V(36.0f, 3.0f, 0), 4.6f, 5.0f, 1.90f, 0.80f, 0.26f); return c; }
extern "C" void prepare() {
	SHUT = 0.14f; EDGE = 0.7f; SLIM = 0.10f;
	hew(BOX, {0.034f, 0.0150f, 1.8f, 260, 0.0011f, 0.110f, 1.6f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 1.0f, 15.0f, 0.4f, 0.1f, 0.8f, 0.3f); return c; }
static const float TONE = 0.70f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.7f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"

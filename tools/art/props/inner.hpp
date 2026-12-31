// 路里头那半边（zc_inner_）：石板路、泥路只铺到路中线往里一米一，再往里这两米七归这几件，一直铺到后头的地底下。
// 一块左右 8 米，坐标跟路一样：y = 0 是走的面，左头 x = 0；z 从 -1.06 往里到 -3.80。前沿接在路的后沿上，后沿薄薄地散开，好埋进后头的地里。
// 镜头差不多平着看，两米七压成二十八个像素高：平面上的花样全看不见，看得见的只有高低、水、冲着人的那道棱。头一米人可能站着，要平；高的东西只放最里头一米，不过小腿。
// 石板越往里越稀、越沉，让泥和草吃掉。两头：靠路的头一排正好断在接缝上，往里几排在接缝那儿空着一截土，所以哪块挨哪块都不会切断一块石头。
// 用它的 .cpp 按这个顺序写：
//   VAR；#include "inner.hpp"；LAND、SPARED、TILT、BRIGHT；STONES（先放路面石板 flag，放完写 PAVED = q.size()，再放别的石头）；GRASS（草茬，没有就空着）；
//   #include "inner_skin.hpp"
#pragma once
#ifndef VERGE_TOP
#define VERGE_TOP 0.40f
#endif
#define VERGE_LEN 8.0f
// 后沿外头就是房间的水（路面往下 0.31 到 0.46）的那几件，先 #define INNER_SEA：底子放深，水底下不让雨冲，挨着水的一圈压黑
#ifndef INNER_LOW
#ifdef INNER_SEA
#define INNER_LOW -0.60f
#else
#define INNER_LOW -0.30f
#endif
#endif
#define VERGE_BOX {{-0.05f, INNER_LOW, -3.92f}, {VERGE_LEN + 0.05f, VERGE_TOP, -0.98f}}
#define FLOOR_Y INNER_LOW
#ifndef CELL
#define CELL 0.0078f
#endif
#ifndef VERGE_DROPS
#define VERGE_DROPS 45000
#endif
#define LIE(x, z) seat(x, z)
#define PLAN_Z(k) (-3.85f + (k) * 2.80f)
static float seat(float x, float z);
#ifndef INNER_MUD
#define INNER_MUD(x) 0.0f                                              // 接的是石板路（0）还是泥路（1）：石板路的后沿露着缝里的土，低三厘米；泥路的后沿高四厘米半
#endif
#ifdef INNER_SEA
#include <cstdlib>
static const float SEA = -0.31f;
static float form_sea() { static const float s = std::getenv("FORM_SEA") ? (float)std::atof(std::getenv("FORM_SEA")) : SEA; return s; }
#define FORM_SEA form_sea()
#endif
#include "verge.hpp"
#ifdef INNER_SEA
static inline void tide(v3 p, v3, Paint& c) {                          // 挨着水的一圈：刚让水打湿的是黑的，边上毛毛糙糙；湿归湿，不许亮成一条白边（同 brink.hpp）
	const float up = p.y - SEA + 0.010f * gn(V(p.x * 5.0f, 0.5f, p.z * 5.0f), 2901) + 0.005f * gn(V(p.x * 19.0f, 0.5f, p.z * 19.0f), 2902), wet = step01(0.060f, 0.018f, up);
	c.alb = c.alb * mix(1.0f, 0.42f, wet); c.rough = mix(c.rough, std::fmax(c.rough, 0.80f), wet); c.damp *= mix(1.0f, 0.25f, wet);
}
#define TIDE(p, n, c) tide(p, n, c)
#endif
static inline float knots(const float (*K)[2], int n, float z) { int i = 0; while (i < n - 2 && z > K[i + 1][0]) i++; return mix(K[i][1], K[i + 1][1], step01(K[i][0], K[i + 1][0], z)); }
// 两头的断面：往里先平着走，到最里头鼓起一道矮矮的土棱，过了棱薄下去
static float seat(float x, float z) {
	static const float A[][2] = {{-4.00f, -0.180f}, {-3.60f, -0.095f}, {-3.25f, -0.020f}, {-2.95f, 0.016f}, {-2.60f, -0.002f}, {-2.25f, -0.022f}, {-1.80f, -0.030f}, {-0.95f, -0.032f}};
	static const float B[][2] = {{-4.00f, -0.170f}, {-3.60f, -0.060f}, {-3.25f, 0.028f}, {-2.90f, 0.062f}, {-2.50f, 0.044f}, {-1.90f, 0.030f}, {-1.40f, 0.038f}, {-0.95f, 0.046f}};
	const float m = INNER_MUD(x); return mix(knots(A, 8, z), knots(B, 8, z), m) + 0.010f * gn(V(0.3f, 0.5f, z * 1.3f), 2003) * step01(-1.3f, -2.4f, z);
}
// 一块路面石板：左右从哪到哪，前后从哪（往里）到哪（往外），面比走的面高多少，右头翘多少，往镜头低多少
static inline void flag(std::vector<block>& q, float x0, float x1, float z0, float z1, float up, float roll, float pitch, float yaw, int seed, int broken = 1, float tone = 1.0f, float dish = 0.0f, float split = 0.0f) {
	const float hy = 0.062f; q.push_back({V(0.5f * (x0 + x1), up - hy, 0.5f * (z0 + z1)), V(0.5f * (x1 - x0), hy, 0.5f * (z1 - z0)), yaw, pitch, roll, seed, 0.30f, broken, 0.0f, tone, dish, 0.0f, 0.006f, split});
}
static int PAVED = 0;                                                  // 前头几块是路面石板
struct tuft { v3 at; float r, tall, lean, dir; int seed; };           // 一丛枯草茬：一把多粗、多高、往外歪多少、往哪边歪
static void GRASS(std::vector<tuft>& q);
static inline void tuft_at(std::vector<tuft>& q, float x, float z, float r, float tall, float lean, float dir, int seed) { q.push_back({V(x, set_on(x, z) - 0.025f, z), r, tall, lean, dir, seed}); }
// 一墩一墩的土：正中、左右半宽、前后半宽、多高
static inline float hump(float x, float z, float cx, float cz, float rx, float rz, float h) { return h * step01(1.0f, 0.10f, std::hypot((x - cx) / rx, (z - cz) / rz)); }
// 坑：里头 1，外头 0，边子不齐
static inline float pit(float x, float z, float cx, float cz, float rx, float rz, float soft, int seed) {
	const float e = std::hypot((x - cx) / rx, (z - cz) / rz) + 0.17f * gn(V(x * 1.7f, 0.5f, z * 2.1f), seed) + 0.08f * gn(V(x * 5.0f, 0.5f, z * 6.0f), seed + 1); return step01(1.0f, 1.0f - soft, e);
}

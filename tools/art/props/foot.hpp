// 路脚坡：旱地那头，路沿底下一条六十多厘米厚的黑，一口气几十米长，把画面横着切成两半。拿这几件让地爬上来，接住路沿。
// 三到五米宽，单独一块，左右不用接；坐标跟路一样：y = 0 是走的面，z = 1 是路沿，往镜头是正的，左头 x = 0。直接叠在 zc_verge_* 上头，坡脚埋进旱地里（旱地离路面 0.60 到 0.80）。
// 坡要缓：往外两米落六十厘米。太阳在后头，高三十八度，陡过它的坡照不到光，还是一条黑。两边的坡也一样，别切成直上直下的墙。
// 用它的 .cpp 先写 VAR、VERGE_TOP、VERGE_LEN、VERGE_BOX，再包进来；别的照 verge.hpp 写。
#pragma once
#define VERGE_ALONE -1.02f
#define FLOOR_Y -1.06f
#define SEA -9.0f                                                      // 没有水，整片都让雨冲
static float form_dry() { static const float s = std::getenv("FORM_DRY") ? (float)std::atof(std::getenv("FORM_DRY")) : -0.70f; return s; }          // 看形的时候把旱地也画上，看得出哪一截露在外头
#define FORM_SEA form_dry()
#ifndef VERGE_DROPS
#define VERGE_DROPS 34000
#endif
#ifndef CELL
#define CELL 0.0070f
#endif
#include "verge.hpp"
static float WATER(float, float) { return -9.0f; }
// 一面坡：从路沿（z = 1）往外，两米落六十厘米；再往外接着落，埋进旱地里
static inline float ramp(float z) { const float v = z - 1.0f; return -0.030f - 0.300f * std::fmax(v, 0.0f) - 0.100f * std::fmax(-v, 0.0f) - 0.10f * sqr(std::fmax(v - 1.9f, 0.0f)); }
// 两边的坡：离开坡顶那一截以后往下落。l、r 坡顶左右两头，sl、sr 两边一米落几米
static inline float flanks(float x, float l, float r, float sl, float sr) { return -sl * smax(l - x, 0.0f, 0.10f) - sr * smax(x - r, 0.0f, 0.10f); }
// 草：一丛一行，跟路里头那半边一个写法（straw.py，种子写成负的是弯的细草叶）
struct tuft { v3 at; float r, tall, lean, dir; int seed; };
static inline void tuft_at(std::vector<tuft>& q, float x, float z, float r, float tall, float lean, float dir, int seed) { q.push_back({V(x, set_on(x, z) - 0.025f, z), r, tall, lean, dir, seed}); }
static inline int hand_over(const std::vector<tuft>& T, float* out, int cap) {
	for (int i = 0; i < (int)T.size() && i < cap; i++) { const tuft& b = T[i]; const float r[8] = {b.at.x, b.at.y, b.at.z, b.r, b.tall, b.lean * 0.5f, b.dir, -(float)b.seed}; for (int k = 0; k < 8; k++) out[8 * i + k] = r[k]; }
	return (int)T.size();
}

// 崖脚后一间的水边，右边一件（十五米长，x 1.0 到 16.6）：一整块劈开了的平石坎、一小口泥坡、右头低进水里的石坎。怎么摆见 bank.hpp，跟左边那件（shore_d）放在同一个点上，不转不缩。
#include "core.hpp"
#define FLOOR_Y -0.54f
static const box BOX = {{0.45f, -0.54f, 0.80f}, {16.70f, 0.14f, 4.40f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "bank.hpp"
static const int SEED = 9;
static float CUT_(v3 p) { return std::fmax(seam(p) + 0.025f - p.x, p.x - 16.5f + 0.3f * (p.z - 2.5f) + 0.2f * (notches(p.z + 20.0f, 0.5f, 205) - 0.5f)); }
struct crag; static const crag& MAIN();
#include "bank_end.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -0.2f, V(57.0f, 3.0f, 0), V(60.0f, 5.0f, 0), V(50.0f, 5.0f, 0), 11.0f, -3.0f, 0.90f, 0.50f, 0.09f); return c; }

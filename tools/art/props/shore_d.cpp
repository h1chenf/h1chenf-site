// 崖脚后一间的水边，左边一件（十七米长，x -16.6 到 1.0）：斜的石坎、歪了的条石、塌掉的那一大口。怎么摆见 bank.hpp，跟右边那件（shore_e）放在同一个点上，不转不缩。
#include "core.hpp"
#define FLOOR_Y -0.54f
static const box BOX = {{-16.70f, -0.54f, 0.80f}, {1.15f, 0.14f, 4.40f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "bank.hpp"
static const int SEED = 5;
static float CUT_(v3 p) { return std::fmax(p.x - seam(p), -16.5f - p.x + 0.3f * (p.z - 2.5f) + 0.2f * (notches(p.z + 20.0f, 0.5f, 203) - 0.5f)); }      // 右头断在塌口边上，跟右边那件对着同一道缝
struct crag; static const crag& MAIN();
#include "bank_end.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -0.2f, V(13.0f, 2.6f, 0), V(9.0f, 5.0f, 0), V(20.0f, 5.0f, 0), 11.0f, 3.0f, 0.90f, 0.50f, 0.09f); return c; }

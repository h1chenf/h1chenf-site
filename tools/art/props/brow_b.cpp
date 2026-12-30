// 崖边路底下的崖身，右段（第一章 x 94 到 108.3）：两口大的加一口小的掏空，里头四米深的地方是一面石壁，挡死；右边的石层一直连到台阶底下，搭进路和桥的 zc_step_ledge。左边接 brow_a。大形在 brow.hpp。原点 x = 101。
#include "core.hpp"
#define AT 101.0f
#define FROM -11.2f
#define TO 99.0f
#define FLOOR_Y -4.70f
static const box BOX = {{-7.4f, -4.70f, -5.60f}, {7.5f, 0.02f, 2.50f}};
#include "brow.hpp"
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -2.6f, V(45.0f, 5.2f, 0), V(47.5f, 5.0f, 0), V(44.0f, 5.0f, 0), 6.8f, 18.0f, 2.10f, 0.62f, 0.20f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 110.0f, 0.6f, 0.2f, 0.8f, 0.3f); return c; }
#include "brow_end.hpp"

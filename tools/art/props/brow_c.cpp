// 崖边路底下的崖身，右段（第一章 x 110 到 119）：台阶底下那一层硬的石头斜着下来，压在一块站在水里的大石脚上，脚往前铺开两块。左边接 brow_b。大形在 brow.hpp。原点 x = 115。
#include "core.hpp"
#define AT 115.0f
#define FROM 2.9f
#define TO 99.0f
#define FLOOR_Y -6.60f
static const box BOX = {{-5.6f, -6.60f, -3.10f}, {5.0f, -1.40f, 3.15f}};
#include "brow.hpp"
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -3.9f, V(30.0f, 6.4f, 0), V(27.5f, 6.2f, 0), V(32.0f, 6.0f, 0), 5.0f, 27.0f, 1.60f, 0.80f, 0.26f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, -35.0f, 0.9f, 0.5f, 0.8f, 0.3f); return c; }
#include "brow_end.hpp"

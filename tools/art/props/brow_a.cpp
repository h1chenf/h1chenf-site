// 崖边路底下的崖身，左段（第一章 x 92 到 104）：一整块黑，三四道斜着的亮边。右边是一道顺着节理斜下去的缝，接 brow_b。大形在 brow.hpp。原点 x = 98。
#include "core.hpp"
#define AT 98.0f
#define FROM -99.0f
#define TO -7.6f
#define FLOOR_Y -5.60f
static const box BOX = {{-6.1f, -5.60f, -2.90f}, {6.4f, -0.44f, 2.50f}};
#include "brow.hpp"
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -2.9f, V(16.5f, 6.3f, 0), V(20.0f, 6.0f, 0), V(17.0f, 6.0f, 0), 6.6f, 21.0f, 2.00f, 0.80f, 0.28f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 40.0f, 0.2f, 0.7f, 0.8f, 0.3f); return c; }
#include "brow_end.hpp"

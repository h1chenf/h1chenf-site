// 崖边路底下的崖身，中段（第一章 x 98 到 113）：一层一层断在半空，越往右越薄；断口底下是空的，看得见里头还有一层石头。左边接 brow_a，右边接 brow_c。大形在 brow.hpp。原点 x = 106。
#include "core.hpp"
#define AT 106.0f
#define FROM -7.6f
#define TO 2.9f
#define FLOOR_Y -5.60f
static const box BOX = {{-8.9f, -5.60f, -3.30f}, {7.4f, -0.44f, 2.50f}};
#include "brow.hpp"
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -2.6f, V(45.0f, 5.2f, 0), V(47.5f, 5.0f, 0), V(44.0f, 5.0f, 0), 6.8f, 18.0f, 2.10f, 0.80f, 0.28f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 110.0f, 0.6f, 0.2f, 0.8f, 0.3f); return c; }
#include "brow_end.hpp"

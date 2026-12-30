// 探石层之二（栈道后头，八米宽）：跟头一件一条龙接着走，摆法不一样。上头三片：左边一片矮而长，中间一片翘得高，右头又压上来一小片，上头立着半块没掉完的；
// 底下的厚板拖得长，右边再吊两片，一片比一片往里缩；左边下沿缺了一大口。数和头一件一样：前脸 z = -1.30 上下 15 厘米，梁和斜撑的地方实到 -1.70。
#include "core.hpp"
#define FLOOR_Y -3.0f
static const box BOX = {{-4.15f, -3.05f, -4.40f}, {4.15f, 0.62f, -0.92f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "ledge.hpp"
static const flag T[] = {
	{-3.72f, -0.30f, 0.02f, 0.106f, 0.76f, -1.33f, 0.08f, 0.35f},       // 上左，矮而长
	{-0.95f, 2.80f, 0.20f, 0.118f, 1.10f, -1.46f, -0.45f, 0.20f},        // 上中，翘得高
	{1.70f, 3.66f, 0.02f, 0.120f, 0.62f, -1.26f, 0.50f, 0.30f},         // 右头压上来的一小片
	{-3.68f, 0.80f, -0.60f, 0.135f, 1.50f, -1.49f, 0.02f, -0.35f},      // 左边的厚板，齐着左头的断口，一口气厚到底
	{-3.62f, -1.25f, -1.92f, 0.150f, 0.66f, -1.30f, 0.05f, 0.80f},      // 左头底下再吊一片
	{0.20f, 3.58f, -0.76f, 0.128f, 1.00f, -1.32f, 0.45f, 0.30f},        // 右边
	{0.65f, 2.50f, -1.66f, 0.140f, 0.56f, -1.52f, 0.30f, 0.90f},        // 右边往里缩的一片
};
static const bite GONE[] = { {{3.10f, -1.98f, -1.35f}, {0.60f, 0.24f, 1.00f}, 0.55f, 0.50f}, {{-0.55f, -2.40f, -1.40f}, {0.70f, 0.30f, 1.00f}, 0.45f, 0.45f} };
static const int SEED = 47;
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -1.0f, V(12.5f, 5.4f, 0), V(33.0f, 5.0f, 0), V(24.0f, 5.0f, 0), 6.0f, 3.0f, 0.90f, 0.50f, 0.13f); return c; }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.12f, 1.0f, 35.0f, 0.1f, 1.4f, 0.9f, 0.3f); return c; }
#include "ledge_end.hpp"

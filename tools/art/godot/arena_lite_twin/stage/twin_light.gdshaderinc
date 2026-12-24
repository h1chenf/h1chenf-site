// 两套光：整间都亮，和天光收掉、只剩蜡烛。暗的那套存的是亮的那套的几倍（blender/arena_lite_twin/night.py），拿亮的乘上去就是。
// 打双影时一半亮一半暗。分界是一道竖着的面，从镜头穿过两个影子正当中，所以画面上总是一条竖直的过渡；
// 照倒影的镜头在正底下，也在这道面上，倒影里的分界自己就对得上。
uniform float dusk = 0.0; // 天光收掉多少：0 = 全亮，1 = 只剩蜡烛
uniform float halves = 1.0; // 1 = 只收一半，0 = 整间一起收
uniform float edge = 0.0; // 分界在人走的那条线上的哪一处（x，米）
uniform float dark_side = 1.0; // 暗的在右边写 1，在左边写 -1；换边时慢慢从 1 走到 -1，中间那一下两边一样
uniform float soft = 0.29; // 从亮到暗过渡多宽：离镜头一米远的地方，往两边各多少米
uniform vec3 night_fog = vec3(0.0695, 0.0733, 0.0837); // 线性

// 这一点的天光收掉了几成。人走的那条线是 z = 0
float gone(vec3 world, vec3 eye) {
	float ahead = max(eye.z - world.z, 0.1);
	float line = eye.x + (edge - eye.x) * ahead / eye.z;
	return dusk * mix(1.0, smoothstep(-soft, soft, dark_side * (world.x - line) / ahead), halves);
}

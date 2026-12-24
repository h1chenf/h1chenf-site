// 雾：和做细版（needle_gallery/paint.py 的 FOG）同一条线。离镜头 24 米开始，越远越快浓起来。
uniform vec3 fog = vec3(0.5767, 0.6135, 0.7055); // 线性
uniform float fog_start = 24.0;
uniform float fog_scale = 46.0;
uniform float fog_power = 1.6;

float haze(float d) {
	return 1.0 - exp(-pow(max(d - fog_start, 0.0) / fog_scale, fog_power));
}

// 一颗颗点着隐掉：gone 从 0 到 1。点子每帧换一遍位置，看着才是匀的。flip 时正好反过来，两份叠着换，合起来始终是满的。
bool vanish(vec2 at, float time, float gone, bool flip) {
	at = floor(at) + 5.588238 * mod(floor(time * 60.0), 64.0);
	float n = fract(52.9829189 * fract(dot(at, vec2(0.06711056, 0.00583715))));
	return flip ? n >= gone : n < gone;
}

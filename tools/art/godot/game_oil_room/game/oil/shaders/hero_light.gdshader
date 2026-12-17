// 跟着主角的那团光（12-17）：画在雨、鹤、主角下面，只提亮主角身后的雾和墙。
// 规范 docs/08 §2.1：主角背后要比裸影亮 2 档以上；§2.3 主角周围低对比、不加碎亮点；Shader 红线：不全屏泛光。
// 形状：一个包住整个人的竖椭圆（inner，里面基本满强度），往外到 inner × spread 慢慢收到 0；
// 脚底以下收一半（地面不要被照出一块亮斑）；外圈带一点很慢的低频起伏，免得像一张贴上去的圆片。
// 颜色是加上去的：add_color 由 oil_room.gd 按背后明暗算好（背后越黑加得越多，封顶）。
shader_type canvas_item;
render_mode blend_add;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec2 center = vec2(960.0, 700.0);      // 光心（屏幕像素，胸口）
uniform vec2 inner = vec2(45.0, 100.0);        // 满强度的椭圆半径（屏幕像素）
uniform float spread = 2.4;                     // 收到 0 时是 inner 的几倍
uniform float floor_y = 800.0;                  // 脚底在屏幕上的 y
uniform float floor_px = 40.0;                  // 脚底往下多少像素收到 floor_keep
uniform float floor_keep = 0.5;
uniform vec3 add_color = vec3(0.0);
uniform float breakup = 0.18;

varying vec2 world;

void vertex() {
	world = VERTEX;
}

void fragment() {
	vec2 q = (world - center) / inner;
	float e = length(q);
	float f = 1.0 - smoothstep(0.75, spread, e);
	float n = texture(noise_tex, world / 1400.0 + vec2(TIME * 0.006, TIME * 0.002)).r;
	f *= 1.0 + breakup * (n - 0.5) * 2.0 * smoothstep(1.0, spread * 0.8, e);
	f *= mix(floor_keep, 1.0, smoothstep(floor_y + floor_px, floor_y, world.y));
	COLOR = vec4(add_color * f, 1.0);
}

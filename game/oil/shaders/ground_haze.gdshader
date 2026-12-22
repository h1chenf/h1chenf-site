// 12-17 洇影批量：残亭往右接的两屏，石台和矮墙脚下一层贴地雨雾（画在主角和怪后面）。
// 那两屏的石头是 V 1.1–1.6 的暗墨色，墨黑的主角（V 0.5）和洇影（0.4–1.4）站在前面会糊进去（08 §2.1：背景要比主角亮 2 档）。
// 雾从地面往上 0.25 米起、1.2 米以上慢慢散掉，左头（靠鹤那边）淡入，所以残亭原来的取景里看不到它。
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 mist_color = vec3(0.515, 0.515, 0.508);
uniform float density = 0.42;
uniform float len_m = 24.0;          // UV.x 0..1 对应多少米
uniform float top_m = 2.8;           // UV.y 0 在这么高（米），1 在地面
uniform float fade_in_m = 1.6;       // 左头淡入
uniform float t = 0.0;

void fragment() {
	float xm = UV.x * len_m;
	float zm = (1.0 - UV.y) * top_m;
	float fx = smoothstep(0.0, fade_in_m, xm);
	float fz = smoothstep(0.0, 0.25, zm) * (1.0 - smoothstep(1.2, 2.7, zm));
	float n = texture(noise_tex, vec2(xm * 0.055 + t * 0.012, zm * 0.16)).r;
	float n2 = texture(noise_tex, vec2(xm * 0.16 - t * 0.02, zm * 0.42 + 0.31)).r;
	float a = density * fx * fz * (0.62 + 0.55 * n + 0.3 * (n2 - 0.5));
	COLOR = vec4(mist_color, clamp(a, 0.0, 0.85));
}

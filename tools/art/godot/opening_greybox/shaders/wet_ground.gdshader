// 湿青石板路面的倒影。贴图是 paint/grade_near.py 出的 *_wet.png：
//   R = 这块地反光多强（积水最强，糙面和石缝几乎没有）  G = 这个像素在“屋脚线”下面第几行（÷128）
//   B = 每块石板一个随机数（倒影按石板左右错开一两个像素）  A = 是不是地面
// 做法：把屋脚线以上的画面倒过来压扁了叠在地上（一行地面映上面 squash 行），所以高处的灯会在
// 地上拖成一道竖的暖光。取样按整像素，最近邻，不做模糊（08 §7.3：不许泛光糊掉剪影边缘）。
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest, repeat_disable;
uniform float squash = 3.0;           // 一行地面映多少行画面
uniform float strength = 1.0;
uniform float ripple = 1.0;           // 积水被雨点打得晃（0 = 不晃）
uniform vec3 tint : source_color = vec3(0.95, 0.965, 1.0);

void fragment() {
	vec4 w = texture(TEXTURE, UV);
	if (w.a < 0.5) {
		discard;
	}
	float d = floor(w.g * 128.0 + 0.5);
	float j = floor((w.b - 0.5) * 4.6 + 0.5);
	if (w.r > 0.8) {
		// 积水：整片一起轻轻晃，每秒六拍
		j = floor(sin(floor(TIME * 6.0) * 1.7 + d * 1.3 + UV.x * 240.0) * 0.9 * ripple + 0.5);
	}
	float up = d * (1.0 + squash) + 1.0;
	vec2 px = SCREEN_PIXEL_SIZE;
	vec3 c = texture(screen_tex, SCREEN_UV + vec2(j, -up) * px).rgb * 0.5
		+ texture(screen_tex, SCREEN_UV + vec2(j, -(up + 4.0)) * px).rgb * 0.3
		+ texture(screen_tex, SCREEN_UV + vec2(j, -(up + 9.0)) * px).rgb * 0.2;
	// 倒影只取三级不透明度，边上不出渐变
	float a = clamp(w.r * strength, 0.0, 1.0);
	COLOR = vec4(c * tint, a);
}

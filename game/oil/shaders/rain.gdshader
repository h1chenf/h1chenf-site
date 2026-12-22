// 画的雨：竖向干笔细笔触贴图往下卷，按 12 帧/秒走格（和角色一样“一拍两”的节奏，不是丝滑卷动）。
shader_type canvas_item;

uniform sampler2D rain_tex : filter_linear, repeat_enable;
uniform vec2 tex_size = vec2(1024.0, 1080.0);
uniform float speed = 900.0;     // 像素/秒
uniform float slant = 0.03;      // 每下落 1 像素往右偏多少
uniform vec3 tint = vec3(0.86, 0.87, 0.88);
uniform float strength = 1.0;
uniform float fps = 12.0;
uniform float x_offset = 0.0;
uniform float t_override = -1.0;

varying vec2 world;

void vertex() {
	world = VERTEX;
}

void fragment() {
	float t = t_override >= 0.0 ? t_override : TIME;
	t = floor(t * fps) / fps;
	vec2 p = world;
	p.x += x_offset - p.y * slant;
	p.y -= t * speed;
	float a = texture(rain_tex, p / tex_size).a;
	COLOR = vec4(tint, a * strength);
}

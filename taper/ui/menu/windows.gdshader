shader_type canvas_item;
render_mode unshaded;
// 选档那一页：夜里，雨里，一面黑墙，三扇窗。窗里是她铺子那面土墙，灯照着，墙上是她和猫的影子；空的那个档没点灯。
// 窗里的画和影子是先画好的（tools/taper/menu/windows.py），这儿管哪扇亮、她的影子还剩几成、外头的墙和雨。灯上的火是 title.gd 贴的。
#include "res://ui/map/sheet.gdshaderinc"
#include "res://ui/map/rain.gdshaderinc"

uniform sampler2D room : repeat_disable, filter_linear_mipmap;
uniform sampler2D shade : repeat_disable, filter_linear;
uniform vec2 full = vec2(1920.0, 1080.0);          // 画布多大
uniform vec3 mid = vec3(400.0, 960.0, 1520.0);     // 三扇窗正中在哪儿
uniform float top = 132.0;
uniform vec3 on = vec3(0.0);         // 灯多亮
uniform vec3 her = vec3(1.0);        // 她的影子还剩几成
uniform vec3 cut = vec3(0.0);        // 她的影子上抽走了一条没有
uniform vec3 cold = vec3(0.0);       // 没点灯的那扇，雨夜里那点冷光，看得见空着
uniform float night = 1.0;           // 看得见几成：0 只剩一片黑，火还在
uniform float cover = 1.0;           // 盖住底下那一幕几成

const vec2 HALF = vec2(196.0, 574.0);              // 窗半边多宽、多高。跟 windows.py、title.gd 开头的一样
const float WALL = 20.0;
const vec3 BLACK = vec3(0.045, 0.048, 0.060);      // 跟 main.gd 的黑场一个颜色

vec3 lin(vec3 c) {
	return pow(c, vec3(2.2));
}

void fragment() {
	vec2 p = UV * full;
	float one = full.y / screen.y;                 // 一个像素是画布上多少
	vec3 c = lin(BLACK);
	float mist = 0.0;                              // 窗里漏出来的光，照在雨雾上
	float pane = 0.0;
	for (int i = 0; i < 3; i++) {
		vec2 q = p - vec2(mid[i], top);
		vec2 off = max(vec2(abs(q.x) - HALF.x, max(-q.y, q.y - HALF.y)), 0.0);
		float in_ = clamp((HALF.x - abs(q.x)) / one + 0.5, 0.0, 1.0) * clamp(min(q.y, HALF.y - q.y) / one + 0.5, 0.0, 1.0);
		if (in_ > 0.0) {
			vec2 uv = vec2(q.x / HALF.x * 0.5 + 0.5, q.y / HALF.y);
			vec3 lit = lin(textureLod(room, uv, log2(max(one * 2.0, 1.0))).rgb);
			vec3 s = textureLod(shade, uv, 0.0).rgb;
			float dark = max(s.r * her[i] * (1.0 - cut[i] * s.b), s.g);
			float y = dot(lit, vec3(0.2126, 0.7152, 0.0722));
			vec3 see = lit * on[i] * (1.0 - 0.945 * dark) + vec3(0.72, 0.90, 1.18) * (0.10 + 0.9 * smoothstep(1.2, 0.0, q.y / HALF.y)) * pow(y, 0.62) * cold[i];
			c = mix(c, see, in_);
			pane += on[i] * in_;
		}
		// 外窗台接住一条光
		float sill = clamp((HALF.x + 16.0 - abs(q.x)) / one + 0.5, 0.0, 1.0) * clamp(min(q.y - HALF.y, 12.0 + HALF.y - q.y) / one + 0.5, 0.0, 1.0);
		float edge = clamp((3.0 + HALF.y - q.y) / one + 0.5, 0.0, 1.0);
		float along = exp(-pow((q.x - 26.0) / 230.0, 2.0));
		c = mix(c, vec3(0.0016) + vec3(1.0, 0.86, 0.70) * along * on[i] * mix(0.022, 0.15, edge) + vec3(0.72, 0.90, 1.18) * cold[i] * mix(0.05, 0.30, edge), sill);
		mist += (on[i] + 0.12 * cold[i]) * exp(-pow(length(off) / 92.0, 0.92)) * (1.0 - in_) * (1.0 - sill);
	}
	c += mist * 0.0105 * vec3(1.0, 0.91, 0.80);
	float drops = rain(p / 118.0, one / 118.0, clock + 20.0, 0.10);
	c += drops * vec3(0.90, 0.96, 1.0) * (0.0040 + 0.070 * mist + 0.045 * pane);
	vec3 col = pow(max(c, vec3(0.0)), vec3(1.0 / 2.2));
	col += grain(UV, col.g, 0.013);
	COLOR = vec4(mix(BLACK, col, night), cover);
}

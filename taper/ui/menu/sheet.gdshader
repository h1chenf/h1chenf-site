shader_type canvas_item;
render_mode unshaded;
// 停住、设置那两页的白蜡纸，跟地图是同一张纸。盖在眼前这一幕上，底下的影子、灯火隔着纸还隐隐看得见。
// on 从 0 到 1：雾一点点厚成纸，亮的雾先白，黑的影子最后才淡下去。字少的页纸薄些（sheer），看得清停在哪儿。
#include "res://ui/map/sheet.gdshaderinc"

uniform sampler2D now : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform float on = 1.0;
uniform float sheer = 0.0;           // 纸有多透：0 底下那一幕只隐隐看得见，1 看得清楚。左边写字的地方一直厚

const vec3 EYE = vec3(0.2126, 0.7152, 0.0722);

// 隔着纸看，这么亮的东西透过来有多亮
float seen(vec3 c) {
	return pow(clamp((dot(c, EYE) - 0.03) / 0.52, 0.0, 1.0), 0.75);
}

void fragment() {
	float clear = sheer * smoothstep(0.12, 0.50, UV.x);
	float through = mix(0.15, 0.58, clear);        // 透得出几成
	float haze = mix(1.0, 0.42, sheer);            // 隔着纸看有多糊
	vec3 back = vec3(0.0);
	for (int i = 0; i < 12; i++) {                 // 隔着纸看是糊的
		float a = float(i) * 2.4;
		back += textureLod(now, UV + vec2(cos(a) * screen.y / screen.x, sin(a)) * 0.0135 * haze * sqrt((float(i) + 0.5) / 12.0), 3.0 * haze).rgb;
	}
	back /= 12.0;
	float light = seen(back);
	float all = 0.0;                               // 这一幕平均多亮。纸不管盖在哪儿都是一样白，透出来的只有深浅
	for (int i = 0; i < 6; i++) {
		all += seen(textureLod(now, vec2(0.17 + 0.33 * float(i % 3), 0.25 + 0.5 * float(i / 3)), 8.0).rgb) / 6.0;
	}
	float warm = clamp(back.r - back.b, 0.0, 1.0) * smoothstep(0.10, 0.35, dot(back, EYE));
	float p = sheet(UV) * 0.988 + 0.012;
	p *= 1.0 + through * clamp(light - all, -0.7, 0.45);
	p = min(p, 0.79 + 0.075 * (1.0 - exp(-max(p - 0.79, 0.0) / 0.075)));     // 再亮也亮不过灯火（规范：8.8 以上只留给火）
	vec3 page = vec3(p) + warm * vec3(0.045, -0.005, -0.08);
	float n = texture(noise, on_sheet(UV) * 0.0011).r - 0.5;
	float a = on >= 1.0 ? 1.0 : smoothstep(0.0, 1.0, on * 1.75 - 0.75 * (1.0 - light) + n * 0.35 * on);
	COLOR = vec4(mix(textureLod(now, UV, 0.0).rgb, page, a) + grain(UV, p, 0.015) * a, 1.0);
}

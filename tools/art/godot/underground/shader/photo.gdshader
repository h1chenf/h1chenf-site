// 直接用用户那张图的一层：颜色就是图上的，照他那个镜头投到立着的网格上。停在图上那个镜头，和原图一个点对一个点；镜头往两边挪，远近才错开。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D pic : filter_linear_mipmap, repeat_disable;
uniform vec4 box = vec4(0.0, 0.0, 1.0, 1.0); // 这一层占图上哪一块：左、上、宽、高，都是图的几成
uniform vec3 from; // 画这张图的镜头在哪
uniform vec3 shot = vec3(0.5952, 1.75, 0.6576); // 焦距 ÷ 图宽，图宽 ÷ 图高，天边在图上几成高
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 光在蜡里慢慢走动用的花
uniform float mixed = 0.0; // 1：贴图里的颜色已经乘过透明度。边上半透明的点和旁边的点混起来才不会冒亮线、黑线
uniform float alive = 0.0; // 光在里头走动多明显
uniform vec4 beat = vec4(7.0, 0.0, 0.0, 0.0); // 几秒亮一下；针尖的 x、z；亮多少
uniform vec4 hang = vec4(0.0, 6.0, 0.0, 0.0); // 吊着的东西慢慢晃：底下晃多远（米）、几秒一个来回、从哪儿晃起、吊在多高
uniform float drop = 1.0; // 从吊着的地方到底下有多长
uniform vec4 spark = vec4(0.0, 0.0, 0.01, 0.0); // 一闪一闪的亮点：在图上哪儿、多大（都是图宽的几成）、闪多亮
uniform vec2 lift = vec2(0.0); // 人走起来的时候，暗的幕布和台口底下亮一点，衬得出黑的人：图上的光放大几倍（减一）、再蒙几成薄雾
uniform vec3 lift_col = vec3(0.066, 0.076, 0.098);
uniform vec2 lift_high = vec2(1.2, 5.5); // 从几米高开始淡、到几米没有
uniform float sway = 1.0; // 0：都停住，拿来和图对
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (hang.x > 0.0) {
		float t = clock < 0.0 ? TIME : clock;
		float k = clamp((hang.w - world.y) / drop, 0.0, 1.0);
		VERTEX.x += hang.x * sway * k * (sin(6.2832 * t / hang.y + hang.z) + 0.35 * sin(6.2832 * t / hang.y * 2.3 + hang.z * 1.7 - k * 2.0)); // 底下那截慢半拍
	}
}

void fragment() {
	if (world.y < water && CAMERA_POSITION_WORLD.y < water) { // 拍倒影的镜头在水底下：伸到水里的那一截别挡着它
		discard;
	}
	vec3 q = world - from;
	vec2 at = vec2(0.5 + shot.x * q.x / -q.z, shot.z - shot.x * shot.y * q.y / -q.z);
	vec4 c = texture(pic, (at - box.xy) / box.zw, -0.7);
	vec3 lit = to_linear(mixed > 0.5 ? min(c.rgb / max(c.a, 0.002), vec3(1.0)) : c.rgb);
	if (alive > 0.0) {
		float t = clock < 0.0 ? TIME : clock;
		float n = texture(puff, vec2(world.x / 9.0, world.y / 26.0 + t * 0.021)).r + texture(puff, vec2(world.x / 5.0 + 0.4, world.y / 13.0 + t * 0.034)).r - 0.9; // 往下淌
		float tip = exp(-max(world.y, 0.0) / 1.5) * exp(-3.0 * fract(t / beat.x)) * beat.w; // 针尖隔几秒亮一下，水上那圈圈跟着荡开
		lit *= 1.0 + alive * n * smoothstep(0.05, 0.45, lit.g) + tip;
	}
	if (lift.x + lift.y > 0.0) {
		float m = smoothstep(lift_high.y, lift_high.x, world.y);
		lit = max(lit, mix(lit * (1.0 + lift.x * m), lift_col, lift.y * m)); // 只往亮里走：本来就亮的地方不蒙
	}
	if (spark.w > 0.0) {
		float t = clock < 0.0 ? TIME : clock;
		vec2 o = (at - spark.xy) * vec2(1.0, 1.0 / shot.y);
		lit *= 1.0 + sway * spark.w * exp(-dot(o, o) / (spark.z * spark.z)) * sin(t * 1.9 + hang.z) * sin(t * 0.7 + 2.0 * hang.z);
	}
	ALBEDO = finish(airy(lit, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = c.a;
}

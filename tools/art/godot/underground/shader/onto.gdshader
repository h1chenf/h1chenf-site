// 后厅：颜色是用户那张图照他那个镜头投到模型上的（tailor_stage/onto.py）。停在图上那个镜头和原图一样；镜头往两边挪，柱子、墙、旧布各在各的远近，真的错开。
// 镜头一挪，原来让前头的柱子挡着的地方会露出来：那儿没有图，拿取糊了的图补，凹进去的地方暗一点。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D pic : filter_linear_mipmap, repeat_disable;
uniform sampler2D near_map : filter_nearest, repeat_disable; // 图上每一点最前头的东西离镜头几米：红、绿两个字节
uniform vec4 box = vec4(0.0, 0.0, 1.0, 1.0); // 这张图占用户图上哪一块（像素）：左、上、宽、高
uniform vec3 from; // 那张图的镜头在哪
uniform vec3 shot; // 焦距、中线在第几列、地平线在第几行
uniform float deep = 72.0; // near_map 最远存到几米
uniform float last = 1.0; // 图最底下几成是台面，墙脚别取到
uniform vec3 home = vec3(0.0); // 会开的门：合着的时候轴心在哪
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 rest; // 合着的时候在哪：图照这个位置投
varying float open;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	rest = VERTEX + home;
	open = COLOR.a;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	vec3 q = rest - from;
	float far = -q.z;
	vec2 at = (vec2(shot.y + shot.x * q.x / far, shot.z - shot.x * q.y / far) - box.xy) / box.zw;
	at.y = min(at.y, last);
	vec2 g = textureLod(near_map, at, 0.0).rg * 255.0;
	float hid = smoothstep(0.7, 1.5, far - (g.x * 256.0 + g.y) / 65535.0 * deep);
	vec3 c = mix(to_linear(texture(pic, at, -0.6).rgb), to_linear(textureLod(pic, at, 4.6).rgb) * (0.72 + 0.40 * open), hid);
	ALBEDO = finish(misty(c, world, CAMERA_POSITION_WORLD) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}

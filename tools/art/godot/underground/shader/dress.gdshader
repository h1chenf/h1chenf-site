// 裙子：颜色、细褶、碎边都在那张大图上（第四个数是图上的透明），大褶子是真的面。会转，光按朝向现算（turning.gdshaderinc）。
// 点上带的：COLOR 挤不挤（开方存）、边（轮廓边上是 0）、换（转开了以后颜色改从 UV2 取几成）、挤不挤；CUSTOM0 的第四个数是深浅；CUSTOM1 实（1 不听图上的透明）、露（0 看不见）、往镜头右手边挪多远、是不是窄条。
// 停着的时候轮廓全听图上的：边上不当它实，背面探出去的不露；转开了才是一圈完整的布。
// 一件裙子是一张网，里头先画背面再画正面，碎边才透得出后头那层布。
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_always, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "turning.gdshaderinc"
uniform sampler2D atlas : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_white;
uniform float gain = 1.0; // 大图和点上的深浅合起来还不够亮的，在这儿补
uniform float through = 0.25; // 背后的光透过来几成
uniform float hollow = 0.35; // 里头剩几成亮
uniform float metal = 0.0; // 1：转开了以后是一件银器（弦轮用）：暗底子，棱上朝着左上方的地方才亮
uniform vec3 key = vec3(-0.42, 0.72, 0.55); // 亮从哪边来
uniform float faint = 0.2; // 转开了以后，透到几成以下就不画
uniform float worn = 0.0; // 1：转着呢，路过正面也不换回图上那副样子（弦轮用）
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec3 lit;
varying vec3 behind; // 背面照到的光
varying vec4 cut; // 深浅、实、露、换
varying float thin; // 比这还透的不画

void vertex() {
	vec4 more = unpack(CUSTOM1.x);
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = normalize(mat3(MODEL_MATRIX) * NORMAL);
	if (more.a > 0.5) { // 窄条（铁丝胳膊、脖子上的钉子）：总朝着镜头，转到侧面也不会没了
		world += normalize(INV_VIEW_MATRIX[0].xyz) * (more.b - 0.5) * 0.5;
		facing = normalize(INV_VIEW_MATRIX[2].xyz * vec3(1.0, 0.0, 1.0));
		VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
	}
	vec3 a = around(facing, world.y), b = around(-facing, world.y);
	lit = COLOR.r * COLOR.r * (a + through * b);
	behind = b * COLOR.a * hollow;
	float away = max(worn, smoothstep(0.985, 0.90, MODEL_MATRIX[0].x / length(MODEL_MATRIX[0].xyz))); // 转开了多少：十度以内算停着
	thin = mix(0.02, faint, away * step(unpack(CUSTOM0.x).x, 0.75)); // 转开了以后，快看不见的地方也会挡住后头那层布，挡出一片毛边；纱不管
	cut = vec4(unpack(CUSTOM0.x).a * 2.0, more.r * mix(COLOR.g, 1.0, away), mix(more.g, 1.0, away), COLOR.b * away);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec4 dye = mix(texture(atlas, UV), texture(atlas, UV2), cut.w);
	float a = max(dye.a, cut.y) * cut.z;
	if (a < thin || (eye.y < water && world.y < water)) {
		discard;
	}
	float front = smoothstep(-0.15, 0.15, dot(normalize(facing), normalize(eye - world)));
	vec3 c = dye.rgb * dye.rgb * cut.x * gain * max(mix(behind, lit, front), vec3(0.0));
	if (metal > 0.0) {
		float s = max(dot(reflect(normalize(world - eye), normalize(facing)), normalize(key)), 0.0);
		c *= mix(vec3(1.0), vec3(1.03, 0.98, 1.02) * (0.11 + 0.85 * pow(s, 3.0) + 2.2 * pow(s, 20.0)), metal * cut.w);
	}
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = a;
}

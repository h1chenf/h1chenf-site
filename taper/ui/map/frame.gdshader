shader_type canvas_item;
render_mode unshaded;
// 打开那一下：眼前这一幕往后退，雾一点点变成纸。镜头不真的往后拉，是把游戏画面缩小，框外头接上近处的影子和雾，所以不重影、不割裂。
#include "res://ui/map/sheet.gdshaderinc"
#include "res://ui/map/near.gdshaderinc"

uniform sampler2D now : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform vec4 game;                   // 游戏画面在大纸上占哪儿：左、上、宽、高
uniform vec4 core;                   // 最后留下的那一格：正中，半宽、半高
uniform float far_ = 200.0;          // 一开始罩到格子外头多远，要盖得住整个画面
uniform float z = 0.0;               // 0 游戏画面，1 纸
uniform float indoor = 0.0;
uniform vec4 ends;                   // 这间房左右两头：左头在哪儿、那儿的地面，右头在哪儿、那儿的地面

void fragment() {
	vec2 k = on_sheet(UV);
	vec2 uv = (k - game.xy) / game.zw;
	vec2 e = min(uv, 1.0 - uv);
	float in_ = z <= 0.0 ? 1.0 : smoothstep(0.0, 0.05 * smoothstep(0.0, 0.05, z) + 0.0001, min(e.x, e.y)) * (1.0 - smoothstep(0.30, 0.60, z));
	vec4 c = near_at(k);
	float side = clamp(k.x, ends.x, ends.z);
	if (side != k.x && c.a < 1.0 && k.y > (side == ends.x ? ends.y : ends.w)) {
		c = mix(near_at(vec2(side, k.y)), c, c.a);          // 房间两头再往外没搭，脚底下的土接着往外铺，不齐齐切一刀
	}
	// 画面外头的雾：拿同一高低那一条上、没被近处东西挡住的雾匀一匀，天就接得上，不拖影子
	vec4 mist = vec4(0.0);
	for (int i = 0; i < 9; i++) {
		vec2 s = vec2(0.06 + 0.11 * float(i), clamp(uv.y, 0.04, 0.96));
		vec2 q = (game.xy + s * game.zw - shot_at.xy) / shot_at.zw;
		mist += vec4(textureLod(now, s, 5.0).rgb, 1.0) * (0.02 + 1.0 - textureLod(shot, q, 0.0).a);
	}
	mist.rgb *= (1.0 - indoor) / mist.a;           // 屋里往外是黑的
	vec3 col = mix(c.rgb + mist.rgb * (1.0 - c.a), textureLod(now, uv, 0.0).rgb, in_);
	vec2 pr = print_of(c, mix(0.93, 0.0, indoor));
	float y = sheet(UV) * pr.x;
	col = mix(col, vec3(y) + pr.y * vec3(0.42, 0.02, -0.42) * 0.62, smoothstep(0.05, 0.50, z));
	vec2 dv = max(abs(k - core.xy) - core.zw, 0.0);
	float d = length(dv);
	float n = texture(noise, k * 0.0076).r - 0.5;
	float n2 = texture(noise, k * 0.033 + 0.5).g - 0.5;
	float to = mix(far_, -24.0, smoothstep(0.0, 0.86, z));
	float a = (1.0 - smoothstep(to - 36.0, to + 36.0, d + n * 76.0 + n2 * 18.0)) * (1.0 - smoothstep(0.72, 1.0, z));
	COLOR = vec4(col + grain(UV, y, 0.015) * smoothstep(0.0, 0.3, z), z <= 0.0 ? 1.0 : a);
}

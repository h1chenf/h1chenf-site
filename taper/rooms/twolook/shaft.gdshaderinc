// 一道斜光，戏台上用：塔顶那盏火照下来的，从破了的顶上漏进来，斜着落到台中间。主的一道宽，旁边两道是小裂口漏的，又细又淡。
// 火不晃，它们也不晃；设定里这盏火照到的地方没有影子，所以谁站进来都没有影子。
uniform vec2 shaft_foot = vec2(0.9, 0.0);        // 落在台上哪儿（左右、高）
uniform vec2 shaft_dir = vec2(-0.469, 0.883);    // 顺着光往回走，朝哪边
uniform float shaft_wide = 1.7;                  // 脚下半宽几米
uniform float shaft_on = 0.0;                    // 0 = 这种画法里没有这道光
uniform vec3 shaft_col = vec3(1.0, 0.92, 0.78);

const vec3 SHAFT_SIDE_A = vec3(2.60, 0.27, 0.32);        // 旁边两道：离主的多远、半宽、多亮
const vec3 SHAFT_SIDE_B = vec3(-2.35, 0.17, 0.26);

vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
vec3 scr(vec3 c) { return pow(max(c, vec3(0.0)), vec3(0.4545)); }
float hash1(float n) { return fract(sin(n * 91.7) * 4375.85); }
float wob(float x) { float i = floor(x); float f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(hash1(i), hash1(i + 1.0), f); }

// 离光的正中多远（横着量）、顺着光往上多远。
vec2 shaft_at(vec2 p) {
	vec2 d = p - shaft_foot;
	return vec2(d.x * shaft_dir.y - d.y * shaft_dir.x, dot(d, shaft_dir));
}

// 这一点（左右、高）在光里几成。
float shaft(vec2 p, float soft) {
	vec2 q = shaft_at(p);
	float w = mix(1.0, 0.78, clamp(q.y / 12.0, 0.0, 1.0));
	float k = smoothstep(1.0 + soft, 1.0 - soft, abs(q.x) / (shaft_wide * w));
	k = max(k, SHAFT_SIDE_A.z * smoothstep(1.0 + soft * 1.6, 1.0 - soft * 1.6, abs(q.x - SHAFT_SIDE_A.x * w) / (SHAFT_SIDE_A.y * w)));
	k = max(k, SHAFT_SIDE_B.z * smoothstep(1.0 + soft * 1.6, 1.0 - soft * 1.6, abs(q.x - SHAFT_SIDE_B.x * w) / (SHAFT_SIDE_B.y * w)));
	return k * shaft_on;
}

// 光落在地上那一摊：地上的一点（左右、离人往里多深）。边是破口的样子，不是圆的。
float shaft_pool(vec2 g) {
	float x = (g.x - shaft_foot.x) * shaft_dir.y + (g.y - 0.6) * 0.22;
	float z = (g.y - 0.7) / 3.6;
	float rag = 0.16 * (wob(g.x * 1.7 + 3.0) - 0.5) + 0.10 * (wob(g.y * 2.3 + g.x + 9.0) - 0.5);
	float k = smoothstep(1.16, 0.84, abs(x) / shaft_wide + rag + 0.30 * z * z) * smoothstep(1.25, 0.70, abs(z) + rag);
	k = max(k, SHAFT_SIDE_A.z * smoothstep(1.5, 0.5, length(vec2((x - SHAFT_SIDE_A.x) / (SHAFT_SIDE_A.y * 1.3), z * 1.7))));
	k = max(k, SHAFT_SIDE_B.z * smoothstep(1.5, 0.5, length(vec2((x - SHAFT_SIDE_B.x) / (SHAFT_SIDE_B.y * 1.3), z * 2.0))));
	return k * shaft_on;
}

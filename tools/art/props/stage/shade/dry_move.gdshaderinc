// 晒坪上的布、绳子、夹子怎么动：一圈里每一格每个点在哪儿、朝哪边，都写在两张图里（drying_move.py 出的），照着时间取。
// move_tex：位置；turn_tex：红绿蓝 = 朝向，第四路 = 贴图的右边朝哪儿（绕着朝向转了几分之一圈）。一个点占一列，UV2 指着它。
uniform sampler2D move_tex : repeat_disable, filter_nearest;
uniform sampler2D turn_tex : repeat_disable, filter_nearest;
uniform int rows = 5;                    // 一格占几行
uniform float frames = 210.0;            // 一圈几格
uniform float fps = 15.0;
uniform float late = 0.0;                // 晚几秒起：一间房里摆两副就错开
uniform float still = -1.0;              // 0 往上 = 停在这一格不动（拍照用）

ivec2 where_(vec2 uv2) {
	return ivec2(int(uv2.x * 2048.0 + 0.5), int(uv2.y * float(rows) + 0.5));
}

// 现在在两格当中的哪儿：x、y 是前后两格，z 是走到几成
vec3 beat(float t) {
	float f = still >= 0.0 ? mod(still, frames) : mod((t + late) * fps, frames);
	float a = floor(f);
	return vec3(a, mod(a + 1.0, frames), f - a);
}

vec3 spot(ivec2 at, float frame) {
	return texelFetch(move_tex, at + ivec2(0, int(frame) * rows), 0).xyz;
}

void face(ivec2 at, float frame, out vec3 n, out vec3 t) {
	vec4 q = texelFetch(turn_tex, at + ivec2(0, int(frame) * rows), 0);
	n = normalize(q.xyz * 2.0 - 1.0);
	float s = n.z >= 0.0 ? 1.0 : -1.0;
	float p = -1.0 / (s + n.z);
	float k = n.x * n.y * p;
	float a = q.w * 6.2831853;
	t = vec3(1.0 + s * n.x * n.x * p, s * k, -s * n.x) * cos(a) + vec3(k, s + n.y * n.y * p, -n.y) * sin(a);
}

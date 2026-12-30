// 绳头、断绳、垂着的链子跟着风飘。没有骨架的绳子全靠它；带骨架的桥，骨头管大的动静，绳头再叠上这一层。
// 用法：在石头、木头那份表面着色器的 vertex() 最前头加两句——
//   vec3 go = rope_ends((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, COLOR, TIME, wind);
//   VERTEX += inverse(mat3(MODEL_MATRIX)) * go;
// 点色（吊桥和栈道这一路的都这么写）：红 = 挨着的地方的暗（跟石头、木头一样，不是给风用的），
//   绿 = 顺着绳子离拴着的地方多远，两米算满；木头、石头、缠紧了的绳圈是 0，一动不动，
//   蓝 = 每根绳一个乱数，挨着的几根不会齐着飘。
// much 填 wind，跟草木、雾、雨同一个数：1 = 残石古亭现在这么大，从右往左吹；0 = 停；最大 2。阵风的算法也照草木那一套。
vec3 rope_ends(vec3 at, vec4 c, float t, float much) {
	float d = c.g * 2.0;
	if (d <= 0.0) {
		return vec3(0.0);
	}
	float k = c.b * 6.2832;
	float gust = 0.5 + 0.5 * sin(t * 0.42 + at.x * 0.11) * sin(t * 0.23 + at.x * 0.05 + 1.3);
	float late = t - 0.35 * d;                       // 越往梢上越晚跟上
	float loose = 0.35 + 0.65 * gust;
	float lean = 0.055 * gust + 0.050 * loose * sin(late * (2.3 + 0.8 * c.b) + k);
	float fore = 0.045 * loose * sin(late * (1.9 + 0.7 * c.b) + k * 1.7);
	vec3 go = vec3(-lean, 0.5 * (lean * lean + fore * fore), fore) * d;
	go.xz += vec2(0.0045, 0.0035) * gust * min(d * 2.5, 1.0) * sin(vec2(5.7, 4.9) * t + k * 3.0 - d * 7.0);      // 梢上细碎的抖
	return go * much;
}

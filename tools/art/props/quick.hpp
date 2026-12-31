// 快的噪声已经并进 core.hpp，十路都用得上。这个名字留着，枯树和藤那些件头一行写的是它，不用改。
#pragma once
#include "core.hpp"
#ifdef __AVX2__
#define HAVE_CROWD
#endif

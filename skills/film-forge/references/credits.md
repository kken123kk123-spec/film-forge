# 着色器公式与作者

**坐标噪声**　[山湖](../assets/first-light/alpine.metal)、[沙丘](../assets/first-light/dunes/dunes.metal)、[海岸](../assets/first-light/coast/coast.metal)和[星球](../assets/ringtide/world.metal)的 `hash` 函数与 David Hoskins 的 [Hash without Sine](https://www.shadertoy.com/view/4djSRW) 同属一组算法。这里按三个分量分别缩放坐标，再返回单个数值。可对照 David A. Roberts 的 [WGSL 移植版](https://gist.github.com/davidar/5f9677a0ccfbd63d7a8657ad9af3a856) 中的 `hash22` 和 `hash12`。

**色调映射**　两部影片用 Krzysztof Narkowicz 的 [ACES Filmic Tone Mapping Curve](https://knarkowicz.wordpress.com/2016/01/06/aces-filmic-tone-mapping-curve/) 拟合曲线压缩高光。可在[山湖后期](../assets/first-light/post.metal)、[《环潮》后期](../assets/ringtide/end.msl)和[粒子镜头](../assets/ringtide/dust/dust.metal)中查看这五个系数。

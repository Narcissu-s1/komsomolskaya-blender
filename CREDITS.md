# 许可与素材署名 · Komsomolskaya Blender

## 本项目的原创部分

- 原创代码及其使用文档采用 MIT 许可。复制代码时请保留 LICENSE 中的版权和许可声明。
- 原创模型、程序绘制的纹理与标牌、运镜和合成环境声采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。署名为 **Komsomolskaya Blender contributors**。分享时请附项目来源与许可链接，改动过的部分请注明修改。
- 下文列明的第三方作品各自保留原许可。工程打包、导出或渲染后仍需区分所用素材，不能将整份混合素材统一标为 MIT 或 CC BY 4.0。Blender、系统字体和第三方运行库均未随工程分发。

## 拱顶镶嵌画与换乘纪念章

拱顶组画原作 **Павел Дмитриевич Корин（帕维尔·科林）**。摄影 **Nikolai Bulykin**，2023-12-08，Wikimedia Commons。下列照片及对应改编贴图按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 署名和分享。项目对照片作裁切、曲面展开、色彩校正与金色区域分离，分别生成 `assets/mosaics/NN.png` 和 `NN_gold.png`。摄影许可所指的是照片，项目没有另行取得画作原件的独立授权，也不主张拥有原作权利。

| 贴图编号 | 题材 | 摄影来源 |
| --- | --- | --- |
| 01 | 亚历山大·涅夫斯基 | [原照 1](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%281%29.jpg) |
| 02 | 德米特里·顿斯科伊 | [原照 2](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%282%29.jpg) |
| 03 | 米宁和波扎尔斯基 | [原照 9](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%289%29.jpg) |
| 04 | 亚历山大·苏沃洛夫 | [原照 4](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%284%29.jpg) |
| 05 | 米哈伊尔·库图佐夫 | [原照 8](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%288%29.jpg) |
| 06 | 列宁向赤卫队员演说 | [原照 5](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%285%29.jpg) |
| 07 | 苏军在国会大厦前 | [原照 6](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%286%29.jpg) |
| 08 | 祖国母亲和斯帕斯克塔 | [原照 7](https://commons.wikimedia.org/wiki/File:Москва,_Комсомольская-кольцевая,_потолочная_мозаика_%287%29.jpg) |

换乘纪念章照片 `assets/transfer/commemorative.jpg` 由 **Osazemen** 于 2023-08-31 拍摄，取自 [Wikimedia Commons 第 7 张](https://commons.wikimedia.org/wiki/File:Station_of_the_Moscow_Metro_of_the_Circle_Line_%22Komsomolskaya%22_7.jpg)，在模型中作投影校正，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 使用。再分发上述照片的改编版本请保留作者、来源、修改说明和相同或兼容许可。

## CC0 来源

以下原始素材按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供。

- **Antares 610**，2012 年车站细节照。北厅铭牌 [18](https://commons.wikimedia.org/wiki/File:Комсомольская-кольцевая_18.jpg)、南端拱门 [37](https://commons.wikimedia.org/wiki/File:Комсомольская-кольцевая_37.jpg) 在 `assets/termini/` 下。两种拱肩图案 [20](https://commons.wikimedia.org/wiki/File:Комсомольская-кольцевая_20.jpg) 和 [45](https://commons.wikimedia.org/wiki/File:Комсомольская-кольцевая_45.jpg) 在 `assets/smalt/` 下，按曲面投影。
- **ambientCG** 提供 [Marble007](https://ambientcg.com/view?id=Marble007)、[Marble014](https://ambientcg.com/view?id=Marble014)、[Marble018](https://ambientcg.com/view?id=Marble018)、[Marble024](https://ambientcg.com/view?id=Marble024) 的色彩图和粗糙度贴图，见 [素材许可](https://docs.ambientcg.com/license/)。其余石材纹理由矿物和纹脉脚本生成。
- **Blender Studio** 发布的 [Human Base Meshes 1.4.1](https://www.blender.org/download/demo-files/#assets) 头部基础网格经重塑后保存在 `assets/termini/portrait.blend`。该文件只含雕像网格。衣领、肩部和基座另由脚本构建。

## 字形、声音和参考资料

前厅的四组文字网格用 Blender 自带的 [Inter](https://rsms.me/inter/) 生成。导向牌和站台线网条采用本地 Segoe UI 和 Arial 输出的整幅位图，未附带字体文件。另见 [Inter 的字体许可](https://github.com/rsms/inter/blob/master/LICENSE.txt) 和 [Microsoft 字体使用说明](https://learn.microsoft.com/en-us/typography/fonts/font-faq)。

环境声由 `scripts/acoustics.py` 合成。工程图、实景照片和步行视频用于核对尺度与机位，各自权利归原作者。

网页漫游的穿梭机片头采用项目原创配乐《环行》。漫游时播放柴可夫斯基《花之圆舞曲》的钢琴选段，由 Luis Kolodin 于 2024 年演奏，取自 [IMSLP #941711](https://imslp.org/wiki/Special:ImagefromIndex/941711)。录音经过节选、音量调整和交叉淡化，原录音与改编音频均采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。[网页素材署名和运行库许可](realtime_walk_v2/dist_web/credits/)随站点保留。

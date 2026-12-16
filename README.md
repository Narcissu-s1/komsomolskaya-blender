# 莫斯科地铁 · 共青团站

**Komsomolskaya · Комсомольская**　|　Blender 5.3.1　·　Cycles　·　原生 4K　·　60 秒一镜到底

**[在线游玩 · 共青团站 3D 全站漫游](https://komsomolskaya-metro.pages.dev/)**　·　[漫游源码与本机启动](realtime_walk_v2/)　·　[离线图册 · HTML，96 MB](https://github.com/Narcissu-s1/komsomolskaya-blender/releases/download/v1.0.0/Komsomolskaya-Offline.html)　·　[下载 Blender 工程](https://github.com/Narcissu-s1/komsomolskaya-blender/releases/download/v1.0.0/Komsomolskaya-Blender-5.3.1.zip)　·　[全部下载](https://github.com/Narcissu-s1/komsomolskaya-blender/releases/tag/v1.0.0)

![从北侧望向共青团站中厅，吊灯沿黄色拱顶依次延伸](docs/images/axis.jpg)

从北楼梯走进大厅，沿着吊灯向前，右转穿过大理石柱廊。到了站台，再折回大厅，抬头看第六幅镶嵌画。这条约 64 米的路线由一台 23.5 mm 摄影机连续走完。你也可以把摄影机转过来，从任何一根柱子背后观察车站。

这是莫斯科地铁环线（5 号线）共青团站的三维复原。项目使用 Codex 辅助查阅资料、编写 Blender Python 脚本、对照实景修改模型和优化渲染，创作者通过试镜确定路线和画面取舍。仓库包含可离线重建的模型输入、建模脚本、相机轨迹生成代码，以及针对静态建筑的多帧降噪工具。

[快速开始](#快速开始) · [复原依据](docs/RECONSTRUCTION.md) · [出片与防闪](docs/RENDERING.md) · [素材署名](CREDITS.md) · [参与修改](CONTRIBUTING.md)

## 快速开始

**[在线漫游](https://komsomolskaya-metro.pages.dev/)**　用电脑浏览器打开，跟随 52.5 秒的穿梭机镜头，从四柱换乘厅一路飞到列宁像前。也可以跳过片头，等场景就绪后点击「进入漫游」。用鼠标转动视角，WASD 移动，F 切换自由飞行，G 选择站位，T 开启自动导览。

**离线看全景**　下载[《参观与复原记录》](https://github.com/Narcissu-s1/komsomolskaya-blender/releases/download/v1.0.0/Komsomolskaya-Offline.html)，用浏览器直接打开 HTML 文件，无需安装 Blender。点击缩略图切换 12 处全景，拖动画面环顾四周，或在「实景对照」里滑动分界线比较照片与模型。60 秒原生 4K 影片已在本机渲染完成。图册用 15 张试镜展示运镜路线，附有车站环境声，未嵌入完整视频。

**直接打开工程**　如果从 GitHub Releases 下载了 `Komsomolskaya-Blender-5.3.1.zip`，解压后用 Blender 5.3.1 打开 `Komsomolskaya.blend`。在场景 01 按小键盘 0 切换相机视角，拖动时间轴预览。按 F12 渲染当前帧。第一次使用建议先将输出比例改为 25%。

**从源码重建**　下载并解压源码，或用 Git 克隆仓库。保留各目录的相对位置。在仓库根目录运行以下命令。构建只需要 Blender 自带的 Python 和 NumPy，无需联网或安装插件。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build.py
```

输出为 `delivery/Komsomolskaya.blend`。再次运行会覆盖这个文件，手工改动请先另存。只想查看几何结构时，在命令末尾加 `-- --draft`，生成引用仓库贴图的 `work/draft.blend`。

如果 Windows 没有把 Blender 加入 PATH，在 PowerShell 里可以这样运行。

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build.py
```

**先试一帧**　下面的命令使用 CPU 渲染第 925 帧的站台，写入 `work/review/0925.png`。低采样便于检查构图。使用 NVIDIA OptiX 时去掉 `--cpu`。Windows 用户可将命令开头的 `blender` 换成 `& $blender`。

```sh
blender -b --factory-startup --disable-autoexec delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/render.py -- --cpu --frames 925 --width 640 --samples 2
```

## 三个场景

| 场景 | 内容 | 规格 |
| --- | --- | --- |
| 01 | 从北楼梯经站台回到大厅，一台摄影机 | 3840 × 2160，24 fps，1–1440 帧 |
| 02 | 中轴、柱头、吊灯、站台与换乘空间等 12 个静帧机位 | 3840 × 2160，每帧一个机位 |
| 03 | 按南端到北端顺序仰看 8 幅镶嵌画 | 2560 × 3840，每帧一幅 |

| 从柱间望向站台 | 中厅换乘口与吊灯 |
| --- | --- |
| ![柱廊与站名](docs/images/profile.jpg) | ![换乘口上方的吊灯](docs/images/hero.jpg) |

三张预览均由公开版工程渲染。拱顶组画原作帕维尔·科林，摄影 Nikolai Bulykin，校正贴图采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。完整来源见[素材署名](CREDITS.md)。

## 从哪里开始改

| 想改的内容 | 入口 |
| --- | --- |
| 网页漫游、飞行控制和片头 | [运行说明](realtime_walk_v2/) · [Three.js 源码](realtime_walk_v2/src/) · [静态网站](realtime_walk_v2/dist_web/) |
| 空间比例、站台和结构 | [shell.py](scripts/shell.py) · [platforms.py](scripts/platforms.py) |
| 拱顶、吊灯、石材和浮雕 | [masterpieces.py](scripts/masterpieces.py) · [luminaires.py](scripts/luminaires.py) · [surfaces.py](scripts/surfaces.py) · [stucco.py](scripts/stucco.py) |
| 两端与换乘设施 | [termini.py](scripts/termini.py) · [transfer.py](scripts/transfer.py) · [upper.py](scripts/upper.py) |
| 改路线、拍静帧或全景 | [camera.py](scripts/camera.py) · [render.py](scripts/render.py) · [panoramas.py](scripts/panoramas.py) |
| 加快渲染与减轻闪烁 | [均衡出片](scripts/balanced.py) · [几何重投影](work/deflicker/stabilize.py) · [着色器](work/deflicker/accumulate.glsl) |

## 版本和许可

公开版用两种有来源记录的拱肩纹样、简化的圆形换乘示意图和 Inter 文字网格。保留 60 秒合成环境声。部分装饰、照明和尺寸根据照片推定。与配乐视频的具体差异见[复原记录](docs/RECONSTRUCTION.md)。

原创代码采用 [MIT](LICENSE)，原创模型、纹理、运镜与合成环境声采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。第三方照片和改编贴图分别按 [CREDITS.md](CREDITS.md) 所列许可使用。

---

**English** · A Python-built reconstruction of Komsomolskaya station on Moscow Metro Line 5. Open the packed Blender file from the release archive or run the first build command above from the source root. Blender 5.3.1 includes all dependencies for building the scene offline. Scene 01 is a continuous 60-second shot. Scenes 02 and 03 contain 12 architectural views and 8 ceiling mosaics. See [asset credits](CREDITS.md) before redistributing the artwork.

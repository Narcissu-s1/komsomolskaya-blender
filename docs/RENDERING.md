# 从单帧到 60 秒成片

所有命令默认从源码根目录执行。先按 [README](../README.md) 生成 `delivery/Komsomolskaya.blend`。Blender 脚本通过 `-P` 运行，普通 Python 工具在系统解释器下运行。两套解释器各自独立。

## 选一条路线

| 目标 | 入口 | 需要什么 |
| --- | --- | --- |
| 直接操作场景、CPU 试拍一帧 | [快速开始](../README.md#快速开始) | Blender 5.3.1 |
| 12 个静帧、8 幅镶嵌画 | [albums.py](../scripts/albums.py) | 小图可用 CPU，整套默认走 OptiX |
| 12 处可交互全景 | [panoramas.py](../scripts/panoramas.py)、[walkthrough.py](../scripts/walkthrough.py) | 正式渲染需 OptiX，封装需 NumPy 和 Pillow |
| 本机 4K 动画 | [balanced.py](../scripts/balanced.py) | NVIDIA OptiX、Python 3.11+、NumPy、OpenCV、FFmpeg、FFprobe |
| 多帧防闪 | [stabilize.py](../work/deflicker/stabilize.py) | 另需 ModernGL、OpenGL 4.3、支持 h264_nvenc 的 FFmpeg 和驱动 |
| 多机渲染或其他显卡 | [独立包说明](../scripts/cloud_readme.md) | Blender Cycles 可用设备，支持指定 CPU |

需要全部可选工具时，可在系统 Python 的虚拟环境运行 `python -m pip install -r requirements.txt`。FFmpeg 和 FFprobe 需单独安装并加入 PATH。只构建或从 Blender 渲染单帧可跳过这些步骤。示例在 Windows 版 Blender 5.3.1 上验证，其他平台的设备后端和字形工具可能不同。

## 拍静帧和环视

```sh
blender -b --factory-startup delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/albums.py -- --proof
blender -b --factory-startup delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/panoramas.py -- --test
python -X utf8 scripts/walkthrough.py --test
```

第一行检查两组静帧的首张图，结果在 `work/isolated/`。后两行生成低分辨率全景与 `work/环视试片.html`。去掉 Blender 命令末尾的 `-- --proof` 和 `-- --test`，以及封装命令中的 `--test`，即可生成正式静帧、5120 × 2560 全景及 `delivery/十二处环视.html`。查看器内嵌图像与素材署名，运行时不访问网络。

## 本机均衡出片

先从主工程另存一份均衡版。已有同名副本时脚本会停止，保留之前的工程。第二行仅渲染并合成第 923–927 帧。

```sh
blender -b --factory-startup delivery/Komsomolskaya.blend --python-exit-code 1 -P work/balance/preset.py
python -X utf8 scripts/balanced.py --range 923 927
```

满意后执行 `python -X utf8 scripts/balanced.py`。全片为 3840 × 2160、24 fps，主场景上限 6 采样，采用 OpenImageDenoise，合成时再对相邻三帧做光流对齐。输出为 `delivery/Komsomolskaya_Balanced_4K_24fps.mp4`。想先看 12 fps 可用 `--odd-only`，随后运行完整命令补齐偶数帧。

- 原帧按均衡工程文件的 SHA-256 前 16 位分目录存入 `renders/Balanced/`。重新执行同一命令可复用完整的 PNG。修改脚本中的渲染参数时，请另存工程或换空的帧目录。
- 保留 PNG 直到防闪合成完成。设备差异和场景改动都会影响速度，先用短片实测再安排整片。
- 主工程保持 48 采样上限。需要按主工程的 16 位配置逐帧出片时，使用下方独立包的 `uhd` 模式。

## 减轻石材和阴影闪动

这条路线针对静态建筑和移动摄影机。先从**同一份均衡版**导出几何与 1,440 帧摄影机矩阵，生成 `work/deflicker/geometry.npz`。脚本为每一帧寻找前后最多各 9 帧的对应表面，遮挡、出画或明显色差会降低邻帧权重。细小高光仍可能跳动，移动人物和列车需要额外处理。

```sh
blender -b --factory-startup Komsomolskaya_Balanced.blend --python-exit-code 1 -P work/deflicker/export_depth.py
python -X utf8 work/deflicker/stabilize.py
```

完整处理需要 1,440 张原始 PNG 和均衡版 MP4 的音轨，输出 `delivery/Komsomolskaya_Stable_4K_24fps.mp4`。改动几何或相机后重新导出深度数据。若只检查第 925–929 帧，先用 `python scripts/balanced.py --range 916 938` 覆盖前后邻帧，再运行 `python work/deflicker/stabilize.py --range 925 929`，得到无声短片。

可选的 `work/deflicker/compare_video.py` 对两条完整影片生成五处局部左右对照。字幕使用 Windows 微软雅黑粗体，需 FFmpeg 支持 drawtext。

## 生成独立渲染包

运行 `python -X utf8 scripts/cloud_bundle.py`，结果在 `delivery/云端渲染包.zip`。解压到空目录后按包内 README 操作。包内提供打包工程、环境声、渲染与合成脚本、许可和 SHA-256 清单。只检查配置时运行下面的命令，不加 `--run`。

```sh
blender -b --factory-startup Komsomolskaya.blend --python-exit-code 1 -P cloud.py -- --profile uhd --device CPU
```

## 重新生成单项素材

这些文件均已随源码提供。只有修改对应素材时才需要执行生成器。脚本会写回同名文件，重新构建后才能在打包工程中看到改动。

- 花岗岩与大理石纹脉由 `scripts/mineral.py`、`scripts/veins.py` 生成，镶嵌片法线由 `scripts/smalt.py` 生成。三者使用 NumPy 和 OpenCV。
- 换乘上厅釉面砖由 `scripts/draw_vine.py` 绘制，另需 pycairo 和 Pillow。脚本同时导出 `work/upper_vine.svg`。
- `scripts/routeprint.py` 和 `assets/transfer/graphics.py` 需要 Windows 本地的 Arial 和 Segoe UI 字体。前厅文字可在 Blender 后台执行 `assets/termini/letter_source.py` 重建。头像底模来源和重刻脚本见 [CREDITS](../CREDITS.md) 和 [portrait_source.py](../assets/termini/portrait_source.py)。
- 环境声由 `python scripts/acoustics.py` 生成，需 NumPy、SciPy 与 FFmpeg。预先提供的 `delivery/Ambience_48k.wav` 为 60 秒、48 kHz、24 位立体声。

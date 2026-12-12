# 共青团站　|　云端渲染一镜到底

解压后进入含 Komsomolskaya.blend 的目录。需要 Blender 5.3.1、可用的 Cycles 设备。合成影片还需要 Python 3、FFmpeg 与 FFprobe。模型、纹理和环境声已打包在工程里，脚本不联网。可只把 BLEND 交给支持直接提交工程的渲染服务，选场景 **01　Комсомольская  ·  Кольцевая линия**。帧号从 1 到 1440，步长 1。每秒 24 帧，共 60 秒。六个标记都使用同一台 23.5 mm 摄影机。

## 在带命令行的云主机运行

以下命令在解压根目录执行。如果 Blender 没有加入 PATH，请将 blender 改成可执行文件路径。

**先检查**工程、设备、首帧和末帧。下面这条命令仅输出配置。

~~~sh
blender -b --factory-startup Komsomolskaya.blend --python-exit-code 1 -P cloud.py -- --profile uhd
~~~

**直接出原生 4K 正片**，按工程设置写入 3840 × 2160、16 位 RGB PNG，Cycles 自适应采样上限 48。第二行在全部 1440 张图完成后执行，生成 Komsomolskaya_Onetake_UHD.mp4。

~~~sh
blender -b --factory-startup Komsomolskaya.blend --python-exit-code 1 -P cloud.py -- --profile uhd --run
python3 assemble.py uhd
~~~

**先看 1080p 审片**时可单独使用以下两行。24 fps，20 样本上限，输出 Komsomolskaya_Onetake.mp4。

~~~sh
blender -b --factory-startup Komsomolskaya.blend --python-exit-code 1 -P cloud.py -- --profile review --run
python3 assemble.py review
~~~

审片与正片的序列分别存入 Frames/review 和 Frames/uhd。脚本在写完整张 PNG 后才将文件改成正式帧名。断点续渲使用原命令。若只想确认画面或分批派发任务，可在 --run 后加 --start 1 --end 24。起止帧均包含在内。分机计算时，按 1–360、361–720、721–1080、1081–1440 分配也可以。不同主机应使用同一版本的工程、采样和渲染内核。汇总同规格序列后合成。

默认使用可见的 GPU，找不到设备会停止并打印提示。可在最后指定 --device OPTIX、--device CUDA 或 --device CPU。若修改模型或灯光，请使用新的空输出目录，确保所有帧使用相同设置。4K 的 16 位序列按本机静帧估计约 55–65 GB，另需为 Blender 临时文件和 MP4 预留空间。实际体积随画面而变。

## 其他交付物

- 独立的 Ambience_48k.wav 从第一帧开始，时长 60 秒，48 kHz 立体声。assemble.py 验证帧号和尺寸，用 H.264、BT.709 和 AAC 制作便于放映的 MP4。16 位 PNG 序列保留在原目录。
- 静帧场景 02 是十二个横幅机位。场景 03 是八个纵向机位，按帧序对应八幅画。单独重拍第八幅可运行以下命令。

~~~sh
blender -b --factory-startup Komsomolskaya.blend --python-exit-code 1 -P cloud.py -- --profile art08 --run
~~~

- 云端完成后，核对影片时长、声音同步和六个时间标记处的运动连续性。逐帧检查吊灯高光、地面反射、镶嵌画细节与降噪效果。
- 八幅拱顶主画作者为 П. Д. Корин，原照为 Nikolai Bulykin 于 2023 年 12 月 8 日所摄，[原照组](https://commons.wikimedia.org/wiki/Category:Mosaics_at_Komsomolskaya-Koltsevaya)。贴图做了曲面、颜色和反光分区校正。[换乘纪念章原照](https://commons.wikimedia.org/wiki/File:Station_of_the_Moscow_Metro_of_the_Circle_Line_%22Komsomolskaya%22_7.jpg)署名 Osazemen。原照及对应改编纹理均为 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。完整署名与许可范围见包内的 CREDITS.md。

# 参与复原

模型采用米为单位。确认建筑细节时，请先阅读[复原依据](docs/RECONSTRUCTION.md)。调整尺寸、年代或文字时，在同一处记录来源、拍摄日期和推定理由。新素材需附作者、来源页、许可和修改内容，更新 [CREDITS](CREDITS.md)。

建议用 Python 生成可重复放置的部件。构建时不要依赖个人目录、外网、未收录的参考影像或系统字体。主场景、静帧集和镶嵌画集共享主体几何。请保留相对路径和编号规则。

## 修改后如何检查

在仓库根目录执行。第一行会重建并覆盖 `delivery/Komsomolskaya.blend`，手工调整请先另存。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build.py
blender -b --factory-startup --disable-autoexec delivery/Komsomolskaya.blend --python-exit-code 1 -P scripts/audit.py -P scripts/standalone.py
```

- `work/audit.json` 记录场景资源、三组机位及连续镜头的统计数据。
- `work/网格净距.csv` 列出每帧最近实体和距离。调整路线时复核最近一帧和各段转向。
- `delivery/Checks/资源校验.csv` 将内嵌图像和音频的散列与源码中的素材对应。

视觉变化请提供同一机位或相同帧号的前后对照，并注明 Blender 版本、采样和分辨率。提交源码和必需输入即可，渲染缓存、成片、个人配置及参考资料原件请留在本地。

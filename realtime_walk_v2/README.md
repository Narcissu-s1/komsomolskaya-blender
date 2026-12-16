# 共青团站 · 3D 全站漫游

**[打开在线漫游](https://komsomolskaya-metro.pages.dev/)**　·　[网页源码](src/)　·　[可直接部署的站点](dist_web/)　·　[音乐、素材与运行库署名](dist_web/credits/)

从四柱换乘厅沿扶梯下行，穿过纪念章厅和花砖通廊，左转上站台。片头会前往红星厅，再回转穿过中厅，最后停在列宁像前。点击「进入漫游」后可以自行选择路线。推荐使用支持 WebGL 2 的桌面浏览器和键鼠。

| 操作 | 按键 |
| --- | --- |
| 移动、转动视角 | WASD、鼠标 |
| 加速、跳跃 | Shift、空格 |
| 切换步行与飞行 | F，飞行时用空格上升、C 下降 |
| 传送、自动导览、音乐 | G、T、M |
| 释放鼠标 | Esc |

## 在本机运行

下载完整的 `realtime_walk_v2` 目录。安装 Python 3 后，在 Windows 双击 [启动部署版.cmd](启动部署版.cmd)，或在本目录运行以下命令。浏览器会自动打开，关闭终端即可停止服务。

```sh
python scripts/preview.py
```

已有静态服务器时，直接将 [dist_web](dist_web/) 设为网站根目录，保留目录层级和署名文件。请通过 HTTP 或 HTTPS 访问，双击 HTML 文件会导致浏览器拦截模型加载。

## 修改前端

场景用 Blender 分区烘焙，经降噪和压缩后由 Three.js 加载。仓库提供网页所需的模型、碰撞数据、102 张光照图和 18 处反射环境。只修改界面、控制或片头时无需重新烘焙。

在本目录使用 Node.js 22.12+ 和 pnpm，修改 [index.html](index.html) 或 [src](src/) 后执行以下命令。

```sh
pnpm install --frozen-lockfile
pnpm build
pnpm preview
```

构建会更新 `dist_web` 中的前端入口，保留预先生成的场景文件。请勿在构建前清空该目录。若手动替换场景数据，请同时更新 [vite.config.js](vite.config.js) 中的 `__WALK_VERSION__`，让浏览器重新读取资源。

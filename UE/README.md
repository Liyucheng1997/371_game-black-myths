# 天命 · 黑风山（UE 5.7 版）

一场完整的 Boss 战：标题、开场运镜、齐天大圣对避水金睛獸、二阶段、胜负结算。非官方致敬作品，与游戏科学无关，不含《黑神话：悟空》的任何素材。

![开场](docs/hero.jpg)
![妖王](docs/boss.jpg)
![身外身](docs/clones.jpg)

运行 `Release/Windows/Tianming.exe`（整个文件夹要在一起）。

| 键鼠 | 动作 | 手柄 |
|---|---|---|
| WASD / Shift / Ctrl | 移动 / 疾跑 / 跳 | 左摇杆 / RB / A |
| 左键 | 轻棍五连 | X |
| 右键长按后松开 | 蓄力：0–1 格跳劈，2 格翻身劈地，3 格如意伸长 | Y |
| 空格 | 闪身，临击触发“识破” | B |
| 1 / 2 | 定身法 / 身外身 | LT / RT |
| R / Q / Esc | 葫芦 / 锁定 / 暂停 | LB / 按右摇杆 / — |

## 素材来源

- 角色、动作捕捉、部分特效和吼声：Epic Games 免费发布的 Paragon: Wukong 与 Paragon: Grux，只允许用于虚幻引擎项目，不随仓库分发，需自行在 Fab 领取后放进 `Content/`。
- 树木、岩石、草、地表贴图：Poly Haven（CC0），`Tools/ph_download.py`、`Tools/ph_alpha.py` 下载。
- 字体：Noto Serif SC（SIL OFL），由 `Tools/make_fonts.py` 裁剪。
- 古寺、石佛、山门、地形、布局、音效、配乐、战斗、镜头、界面：本项目代码生成。

## 改东西

- 招式、命中时机、突进、特效触发：`Tools/gen_moves.py`，运行后直接生效，不用编译。
- 场景摆放：`Tools/world/gen_world.py layout`；材质：`Tools/ue/make_materials.py`；光照：`Source/Tianming/TMWorld.cpp`。
- 截图 `Tools/shots.sh all`，自动试玩 `Tools/test.sh fight|intro|title`，录像 `Tools/movie.sh out.mp4 90`，打包 `Tools/package.sh`。

## 从源码构建

仓库里只有代码和脚本，素材要自己准备。需要 Windows、UE 5.7、Visual Studio 2022（C++）、Blender 5、Python 3（numpy、scipy、shapely、matplotlib、Pillow、fontTools）和 Git Bash。

1. 工程路径含中文时，建一个纯英文目录联接指向本文件夹，默认是 `F:/UEProjects/Tianming`。路径写在 `Tools/env.sh` 和 `Tools/blender/*.py` 开头，按自己的位置改。
2. 在 Fab 免费领取 Paragon: Wukong 和 Paragon: Grux，把 `ParagonSunWukong`、`ParagonGrux` 放进 `Content/`。
3. 运行 `Tools/setup.sh`（下载约 3.5 GB，生成并导入全部资源），再运行 `Tools/package.sh`。

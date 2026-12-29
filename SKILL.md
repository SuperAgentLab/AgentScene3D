---
name: agentscene3d
description: 用一句话生成写实的静态三维场景（房间、广场、街道、院子等），用 Blender 程序化建模，交付可在另一台电脑渲染的 .blend、渲染脚本和预览图。用户给出场景描述并想要 3D 场景、室内/建筑场景、Blender 场景或效果图时使用，例如“一个现代化欧式风格的房间”“一个俄罗斯风格的广场”。不做人物走动、动画和声音。
---

# AgentScene3D：一句话 → 三维场景

用户的一句话：`$ARGUMENTS`（为空就取对话里的场景描述）。

做得像照片靠五件事，缺一件就会像样板间渲染图：**真照片尺子、岁月痕迹、杂物与遮挡、有方向的光、反复打磨**。

用户只负责给这句话。尺寸、布局、配色、时间、机位全部由你定，写进设计书，不要逐项去问。
默认没有人物、动画和声音。用中文汇报。

## 准备

- 引擎在本文件所在目录的 `engine\`；下文 `S3D` 指 `python <本目录>\engine\agentscene3d.py`。
- 需要 Blender 5.x、Python 3 及 `pillow`、`numpy`。缺了再装。
- 新场景放用户主目录下的 `AgentScene3D\<英文短名>\`，用户指定了就用指定的。素材缓存 `AgentScene3D\_assets`（环境变量 `AGENTSCENE3D_ASSETS` 可改），各场景共用。
- 范例源码：室内看 `examples\euro-room\`，室外看 `examples\russian-square\`，中式园林、水池、大量植物看 `examples\suzhou-garden\`。**写模块前先读一遍对应的 `mod_shell.py` 和 `scene.json`**，学写法，不要照抄布局和配色。做旧和杂物的写法看 `mod_props.py`、`paint.py`。

## 步骤

### 1. 设计书
`S3D new <目录>`，再写 `DESIGN.md`：一句话的画面主张；时间和太阳方向；总尺寸和原点；每件主要东西的位置（坐标）；三到四个主色和两三个点缀色；住在这里的是谁、这一刻之前发生了什么（决定放哪些杂物）；每种脏从哪来（雨水、鞋底、炉火、手）；3–4 个机位（一个主镜头、一个正面、一个反向、一个近景）。

风格要落到具体构件。例如“俄罗斯广场”是洋葱顶、红砖白线脚、帐篷顶塔、方石地面，不是泛泛的“欧洲广场”。不照搬某一座真实建筑。

### 2. 真照片尺子
先看实拍再动手，不凭印象建模。
- `S3D refs <目录> 组名 英文搜索词...` 从 Wikimedia Commons 下照片；搜索忙或跑题时改用 `"Category:分类名"`。室内一组，室外可按教堂、街道等分组，每组留 12 张以上。
- 看拼图 `refs\<组名>.jpg`，删掉跑题的（绘画、黑白、航拍、季节或室内外不对）。
- 对着照片写下十条“真的长这样、我多半会漏掉的”，加进 `DESIGN.md`，例如落水管、乱拉的电线、踩脏的雪、塞满的书柜、挂歪的画。
- 每个机位在 `scene.json` 写 `"ref": "组名"`，以后 `S3D measure <目录>` 逐项比，并生成 `preview\compare.jpg`（渲图和实拍混排）。

照片只用来看和量：不打包、不当贴图、不照着复制某一处真实建筑。

### 3. 素材
- `S3D find model|tex|hdri 英文词...` 搜 Poly Haven（全部 CC0），看缩略图 `_assets\_find_<类>.jpg` 再选，不要只凭名字。
- 写进 `assets.json`：`{"model": {"名": "2k"}, "tex": {...}, "hdri": {"名": "4k"}}`，然后 `S3D get <目录>`。
- 用了模型就跑 `S3D inspect <目录>`，看 `preview\inspect.png` 里的朝向、尺寸和部件名。
- 库里没有的画、地毯、招牌、整块石材，在 `paint.py` 里用 Pillow/numpy 画到 `tex\`。脏污和磨损的遮罩图、书脊图集、报纸杂志也在这里画。石材直接用 `from paintlib import marble`。

### 4. 白模
按类拆成 `mod_*.py`（外壳、木作、家具、摆件……），每个都有 `build()`，并列进 `scene.json` 的 `mods`。
`S3D preview <目录> --clay --top 2.3`（室内切在天花下；室外切在最高物之上，如 45）。**逐张看图**，核对比例、间距、朝向、穿插、悬空、镜头有没有被挡。布局不对先改布局，不要带着问题上材质。

### 5. 材质、做旧和杂物
**做旧**：主要大面都要有来路说得清的脏。
- 整体做旧用 `M.aged`：外墙 `patch+peel+damp+streak`，线脚 `streak+grime`，木器 `wear+dust`。同一材质只加一次。
- 有固定位置的用 `M.stain` 加遮罩图：门口到沙发的走道、炉口熏黑、桌上的杯印。
- 室外地面用 `M.ground` 叠层：石头、压实的雪、泥水。
- 布和软垫：`A.cushion(sag=, crease=)` 给坐痕和折痕，`A.toss` 扔毯子，`A.pile` 给地毯真绒。

**杂物与遮挡**：成堆放、互相压着、部分被挡住，不要一件一件摆开。
- 每个机位前景要有东西切进画面边缘，但不能挡住主角。
- 室内至少 20 处生活杂物；书柜用 `A.shelf` 塞满。
- 室外要有落水管、招牌、电线、垃圾桶、停着的车、扫雪工具一类的街具，用 `lib\street.py`。
- 高度、角度都要随机一点：画挂歪一两度，椅子偏几度。

### 6. 光线
- 只有一个主光，方向明确，能在地上看到光斑和长影子；补光压低，允许暗角。
- 室外 HDRI 用 `"rot": "sun"`，让天空的亮处和太阳对齐。
- 先调主光和 `fill` 的比例，再调曝光，最后用 `wb` 去色偏。
- 镜头后期（`lens.py`：泛光、柔化、色差、暗角、噪点）默认开着，成品渲染也会套用。参数写 `scene.json` 的 `lens`，`false` 关掉。

### 7. 反复修改（至少 4 轮全彩，这一步决定质量）
每轮：渲图 → 用看图工具逐张看 → `S3D measure` → 写下最假的三处 → 改。
- **等渲完再看图**，不要把看图和渲染放进同一批调用，否则看到的是旧图。
- 近景机位至少看两次；可疑的地方临时加机位凑近看，看完删掉。
- 只重渲受影响的机位：`--cams hero,detail`。最后一轮要全部机位都重渲。
- 指标是体检表，不是考卷：✗ 要么改掉，要么说得出理由（浅景深近景的边缘密度天然偏低）。指标全过，图仍可能假，以看图为准。

停止条件：做满 4 轮，下面“验收”全部满足，且最近一轮挑不出明显假的地方。

### 8. 交付
1. `S3D pack <目录>`。检查有问题时它会拒绝打包，先修。
2. 把 `out\` 复制到临时目录，设 `NOPAUSE=1`，跑 `render.bat --cpu --res 1600x900 --spp 128`，确认脱离素材目录也能渲；结果图放回 `<目录>\preview\`，再删临时目录。
3. 汇报：成品路径、预览图路径、另一台电脑怎么渲、指标还有几项超范围、哪里还不够真、实际用时。

另一台电脑：装 Blender 5.3，拷走整个 `out\`，双击 `render.bat`。默认 2560×1440、512 采样，图在 `out\render\`。可加 `--cams hero --res 3840x2160 --spp 1024 --force`；没有显卡加 `--cpu`。Blender 不在默认位置时设环境变量 `BLENDER`。

## 验收
- `CHECK 0 problems`；没有悬空、穿插、闪面、缺贴图。
- 主镜头没有东西挡在近处，画面里近、中、远都有内容。
- 白的东西是白的；高光没有大片死白，暗处看得见细节；光的方向和设计书一致。
- 大面不是纯平色；边缘有倒角；同类物体大小、角度、颜色有差别。
- 重复排列看不出规律（书、窗、石块、树）。
- `S3D measure` 每个机位的 ✗ 都改掉或写明理由。
- 主要大面都有做旧，每种脏说得出来路；找不到一块崭新的大面。
- 每个机位都有互相遮挡的杂物，没有“一件一件摆开”的感觉。
- 看得出太阳从哪来：有光斑、有影子、有暗的地方。
- 真的做满了 4 轮，不是渲了 4 次没改。

## 硬规则
- 单位米；+X 东、+Y 北、+Z 上。
- 只用 CC0 素材或自己画的。不出现真实商标、真人面孔、受版权保护的作品。
- 除 HDRI 外贴图最大 2048。随机种子固定，重跑结果一致。
- 重复的东西用 `K.dup` 或 `K.scatter` 共享网格，不重复的三角面控制在约 500 万以内。`CHECK` 报的总数把每个复制品都算进去，植物多的场景到 3000 万也能渲。
- 每个模块只做自己的东西，共用尺寸从外壳模块导入，不抄数字。

## 引擎速查
模块开头：`from lib import arch as A, core as K, light as LT, mat as M, props as P`。场景目录是 `os.environ['AGENTSCENE3D_DIR']`。

**core（K）**：`coll(名)` 建集合；`box(name, 尺寸, 中心, rot, mat=, c=, bev=倒角)`；`lathe(name, [(半径,高)...], seg, mat, c, loc=)` 车削件（瓶、柱、穹顶）；`tube(name, 点列, 半径, mat, c, cyclic=)` 管线栏杆；`grid(name, w, h, nx, ny, mat, c, fn)` 曲面；`mesh_obj(name, 点, 面, mat, c)`；`solidify`；`dup(ob, loc, rot, scale)`；`scatter(name, 源物体, 点, c, rots, scales)`；`uv_planar`；`noise`。完整参数看 `engine\lib\core.py`。

**arch（A）**：`Wall(p0, p1, 高)`，从 p0 走到 p1 时屋里在左手边，方法 `build(洞口)`、`rect` 护墙板线框、`run` 踢脚腰线、`casing` 门窗套、`box`、`knob`、`at(s, z, d)`；`sweep` 沿折线扫线脚；`ogee(宽, 凸出)` 常用截面；`cushion(…, sag=, crease=)`、`pillow`、`curtain`、`books`、`flat_books`、`drape`。
`shelf(name, x0, x1, z, h, y, covers=(书脊图集材质, 列, 行), page, c, seed)` 塞满一层乱书，返回留给摆件的空位；`toss(name, 宽, 高, mat, [下面的物体], 起落点, rot, bunch, c, seed)` 真布料模拟；`pile(name, lie, 宽, 高, 图案路径, c, loc, rz)` 地毯绒，`lie` 与铺地毯的 `K.grid` 共用。
室外：`outer_walls(x0, y0, x1, y1, 高)` 返回南西北东四面墙，d 朝外（独立建筑一律用它，别自己拼 `Wall`）；`Wall.arch` 圆拱窗套；`Wall.plate(name, [(s,z)...], 厚)` 任意轮廓的板，配 `arch_pts(s, z0, 宽, 高, tip=)`；`onion` 洋葱顶，返回尖顶高度；`orthodox_cross`。

**mat（M）**：`ph(name, 贴图, tile=一张图铺几米, tint=, color=, sat=, rough=, nor=, coat=, sheen=)`；`plain`；`picture(name, 路径, rough, tile, coat=)`；`glass('GL_…')`；`sheer('SH_…')`；`emit`；`hexc('#rrggbb')`。
做旧：`aged(材质, damp=, streak=, grime=, wear=, patch=, peel=, dust=, snow=)`；`stain(材质, 遮罩图, (宽, 高), 脏色, 'XY'|'XZ', 左下角)`，R 脏、G 磨；`ground(name, layers, mask, size, bump)`。同名材质只按第一次的参数建。

**street（S）**：`from lib import street as S`。`downpipe` 落水管、`signboard` 招牌、`wires` 电线、`pole` 木电杆、`park_bench`、`bare_tree`、`icicles` 冰凌、`cap` 窄檐积雪、`lump` 平面积雪、`shovel`。

**garden（G）**：`from lib import garden as G`，中式建筑、石头、水、植物。
- 屋顶：`pavilion_roof` 攒尖、`hip_gable_roof` 歇山、`gable_roof` 两坡、`wall_cap` 墙头瓦脊（可起伏成云墙）。逐片瓦，带滴水和翘角。
- 墙窗木作：`slab` 带洞的板，`shape` 洞口轮廓，`lattice` 漏窗花样，`fret` 挂落，`rail` 栏杆，`beauty_rest` 吴王靠；线段用 `bars` 变成木条。
- 石和水：`taihu(name, 宽, 深, 高, mat, holes=, res=)` 太湖石，`water` 池水，`lily_pads`。
- 植物：`tree`（给主干折线和几团树冠，自己长枝）、`shrub`、`cascade` 垂枝、`bamboo`、`plantain`、`tuft`、`creeper` 爬藤、`litter` 落叶。先做两三个原型，再用 `moved` 或 `K.dup` 复制。
- 材质：`leaf(name, [色号...])` 每片叶颜色不同，`varied` 每片瓦深浅不同，`boxmap` 三向投影给石头，`painted` 自画铺地。三者都加在 `M.aged` 之前。
- 大量小件攒进 `Bag()`，最后 `make()` 一次出网格。

**props（P）**：`put(模型名, 位置, rz=角度, scale, only=, skip=, mats={'材质名子串': 材质}, tilt=, drop=, center=)`，原点在底面中心；`center=True` 改成包围盒中心，只用于挂墙和吊挂，落地的东西用了会埋掉一半；`floor_under(点)` 返回下方台面高度。

**scene.json**：`mods`、`exposure`、`look`、`wb`（白平衡色温）；`light` 里有 `sun [方位, 高度角, 强度, 颜色, 视直径]`、`sky {hdri, rot, see, fill, cap}`（或 `top/low` 渐变色）、`portals`（窗口减噪）、`fills`（补光）；`lens` 镜头后期；`cams` 支持 `ref`、`lens`、`level`（竖线不倾斜）、`fstop`、`focus`、`ev`。

## 踩过的坑
- `M.ph(color=)` 会丢掉整张贴图颜色，只留凹凸，适合刷漆墙和素布；木地板、石材用它会没有纹理，要改用 `sat=` 加 `tint=`。
- 名字叫 marble、granite 的贴图多半是拼砖，带缝；桌面、壁炉这类整块石材用 `paintlib.marble`。
- 室内白天显得像夜里：灯太强、天光 `fill` 太弱。先压灯，再加 `fill` 和曝光；仍偏黄用 `wb` 5000 左右。
- 按固定次序轮换摆法，列数一凑巧就每列一样。每列单独洗牌。
- 贴着天花、地面、墙的面要错开至少 1 毫米，否则闪面。
- Poly Haven 家具 `rz=0` 时正面多半朝 -Y，仍以 inspect 图为准。
- 墙角、线脚交接处出现黑块：两个面完全重合。外转角用 `outer_walls`；线脚和壁柱的凸出量不要取一样的数。
- 雪、垫子这类铺在模型上的东西，高度用 `P.floor_under` 找，不要手填。
- 室外发平：天光 `fill` 降到 1 以下，太阳加强并压低（高度角 15–20°），阴影才有冷暖对比。太阳太低时整个广场会落在楼影里。
- 地面积雪用一张起伏的 `K.grid` 与路面相交，自然露出斑块；树、窗、路灯做一个原型再 `K.dup`。
- 看不出细节问题时别猜，加临时机位凑近看。
- 白线脚用斑驳的石膏贴图再做旧，会变成大理石；底图要素。`peel` 要 1.1–1.7，远处才看得见。
- AgX 高对比会放大饱和度，大面的色号先往灰里压约 40%。
- 倒角方块当积雪很假：平面用 `S.lump`，窄檐用 `S.cap`。
- 书柜每格留空、沙发没有坐痕、毯子像板，是室内最常见的三处假。
- 室内补光一高就平：`fill` 从 13 降到 5 左右，太阳加强，曝光补回来。
- 地毯只贴图近看像塑料布，用 `A.pile`；绒会让颜色变暗发褐，靠 `lift` 补。放在绒上的东西要抬高约 1 厘米。
- 噪点加重会让“空白面积”失真，别靠它过指标。
- 单色小方块（火柴盒、药盒）在近景像积木，至少加一层标签。
- 墙上贴整张图时文字镜像了，用 `K.uv_planar(ob, 'Y', (1, 0, 0, 1))` 翻回来。
- Blender 5.x 用 `foreach_set` 新建的网格默认平滑着色，平板会出假阴影；用 `Bag.make(smooth='edge')` 或 `shade_flat`。
- 露天场景的 HDRI 选 `*_puresky`。全景里带建筑的会被放大，糊在背景里抢戏。
- `M.stain` 要在 `M.aged` 之前；`M.sheer` 的名字必须以 `SH_` 开头，否则不透光。
- 树叶每个末梢 25–35 片、叶长约 .1 米才不稀。松针一类细叶宽度小于 2 毫米，远看会糊成灰雾。
- `tree()` 缩小当盆景只剩铁丝，改放一块小湖石。
- 浅色石头和竹器在太阳下会过曝发黄：石头 `tint` 压到 .33–.55，竹帘压到 .13 左右。
- 架在水上的房子，底下的地形要一起挖深，再放暗色挡墙和石头，否则会露出一片亮土坡。
- 近景地上的石头单独压矮。复制品放大到镜头前，会露出光滑的尖角。
- 茶壶这类有方向的小件，把有特征的一面侧对镜头，并确认没被画面下沿裁掉。
- 编辑工具的“新建文件”不能覆盖已有文件；一条 PowerShell 命令别塞进多个大文件，会超长。

## 许可
代码改自 [garycaogan/gary-hometown-3d](https://github.com/garycaogan/gary-hometown-3d)，MIT，见 `LICENSE`；文档和图片 CC BY 4.0，见 `LICENSE-场景和文档.md`。Poly Haven 素材为 CC0，可商用、无须署名。

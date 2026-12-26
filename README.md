# MC 3D 头像（名字牌 + 投影）生成手册

`mc-head-kit` — 把 Minecraft 正版账号的皮肤，渲染成「等轴 3D 头颅 + 头顶名字牌 + 双层投影」的透明 PNG。

![效果图](examples/banner-1280.png)

## 快速开始

```bash
pip install numpy Pillow

# 1) 按 MC 用户名取皮肤（打印官方大小写名与皮肤路径）
python fetch_skin.py LOU0122

# 2) 渲染：输出文件 yaw pitch（默认 -26 16）
SKIN_PATH=LOU0122_skin.png NAME_STR=LOU0122 python mc_head.py out.png -26 16
```

跑完得到 `out.png`（透明底）和 `out_preview.png`（白底预览）。

离线也能跑（自带示例皮肤）：

```bash
SKIN_PATH=examples/skins/LOU0122_skin.png NAME_STR=LOU0122 python mc_head.py LOU0122_out.png -26 16
```

PowerShell：

```powershell
$env:SKIN_PATH="examples\skins\LOU0122_skin.png"; $env:NAME_STR="LOU0122"; python mc_head.py LOU0122_out.png -26 16
```

## 目录结构

```
mc-head-kit/
├ mc_head.py                 ← 主脚本：3D 头（帽子层 1.06）+ 双层投影 + 水平名字牌（与头等宽）
├ mc_head_plain.py           ← 同上，不带名字牌
├ mc_head_plate3d.py         ← 备用：名字牌做成 3D 斜板（跟随等轴透视 + 厚度）
├ mc_head_glasses_hat.py     ← 备用：把帽子层 front 整面凸出 1px 做 3D 眼镜
├ fetch_skin.py              ← 从 Mojang 官方接口按名字取 64×64 皮肤
├ font/minecraft_font.ttf    ← Minecraft 字体（名字牌用；脚本优先按相对路径读取）
├ requirements.txt           ← numpy / Pillow（pymupdf 可选，仅校验用）
└ examples/                  ← 示例成品 PNG + 示例皮肤（examples/skins/*.png）
```

## 参数

| 位置 | 含义 | 默认 |
|---|---|---|
| `argv[1]` | 输出 PNG 路径 | — |
| `argv[2]` | yaw（度；负值 = 脸朝左前） | `-26` |
| `argv[3]` | pitch（度；俯视程度） | `16` |

环境变量：

- `SKIN_PATH`：64×64 RGBA 皮肤 PNG
- `NAME_STR`：名字牌文字（用 Mojang 返回的官方大小写）

`mc_head_plain.py` 用法相同（无名字牌）；`mc_head_plate3d.py` 读 `NAME_STR`。

## 原理

### 皮肤头部 UV（64×64 标准，1.8+）

| 面 | 基础层 | 帽子层（第二层） |
|---|---|---|
| top | (8,0)-(16,8) | (40,0)-(48,8) |
| bottom | (16,0)-(24,8) | (48,0)-(56,8) |
| right | (0,8)-(8,16) | (32,8)-(40,16) |
| **front（脸）** | **(8,8)-(16,16)** | **(40,8)-(48,16)** |
| left | (16,8)-(24,16) | (48,8)-(56,16) |
| back | (24,8)-(32,16) | (56,8)-(64,16) |

每个面 8×8 像素，第 0 行在上；帽子层按 alpha 叠在基础层上。很多皮肤的帽子层是黑发遮脸，所以成品看起来像「黑方块 + 下巴露肤」，这是皮肤本来就这么画的。

### 等轴投影

- 画布 `SIZE = 1200`；立方体坐标 ±0.5（x 右 / y 上 / z 朝屏幕），正脸在 z = +0.5
- 旋转 `R = Rx(pitch) · Ry(yaw)`，正交投影 `screen = (CX + x·S, CY − y·S)`，
  `S = 0.39·SIZE = 468`，`CX = 600`，`CY = SIZE/2 − 0.02·SIZE = 576`
- 面可见性：旋转后法线 `n.z > 0.02` 才画
- 每个面 = 一个四边形 + 仿射反解 (u,v)，**最近邻**采样 8×8 贴图（保留像素阶梯，不模糊）
- 明暗系数：top 1.0 / front 0.96 / right 0.84 / left 0.74 / back 0.78 / bottom 0.55

角度参考：`-26 16` 是默认（正面 + 右侧 + 一点顶面）；`-40 22` 更斜、侧面顶面更多；`26 16` 是镜像；`0 18` 正面朝前；`-45 35` 俯视更强。

### 帽子层

先把「基础+帽子」合成当基础面画一遍，再把帽子层单独按 `grow = 1.06` 的立方体画第二遍（alpha=0 跳过）。这 6% 的膨胀就是 MC 里帽子层的台阶，顶边会有一圈参差小齿。

想去掉帽子层（露出基础层）：注释掉 `draw_cube(H, grow=1.06)` 那行，并把 `comp()` 改成只返回基础层。

### 投影

用头颅 alpha 轮廓做两层高斯模糊并向下偏移：

| 层 | 模糊 σ | 偏移 (dx, dy) | alpha |
|---|---|---|---|
| wide | `0.038·SIZE` | (0.020, 0.075)·SIZE | 0.30 |
| tight | `0.014·SIZE` | (0.010, 0.040)·SIZE | 0.34 |

合并 `a = 1 − (1−a1)(1−a2)`，颜色 `(52, 38, 74)` 深紫灰；先画阴影再叠头颅。

### 名字牌

- 字体 `font/minecraft_font.ttf`（Minecraft Regular）
- 字号：从 F=10 递增，直到 `tw + 1.10·th ≥ head_w`（`head_w` = 头颅 alpha>10 的横向像素宽）→ **牌宽 = 头宽**，名字越长字越小（`LOU0122` 7 字 → 字高 94px；更长的名字自动缩）
- 内边距 `padx = 0.55·th`，`pady = 0.42·th`
- 底板：纯黑 `alpha = 120/255`（≈47%；原版 25% 在白纸上白字看不清，所以加深），矩形不圆角
- 文字：白 `(255,255,255)` + 右下阴影 `(63,63,63)`，偏移 `th/10`
- 位置：水平居中于头颅，底边距头颅最高像素 `0.06·head_w`
- 摆法：水平矩形（不斜切）

裁边：bbox 外扩 `0.02·SIZE`（24px）透明边。

## 取皮肤

`fetch_skin.py` 只走 Mojang 官方两个接口：

1. `GET https://api.mojang.com/users/profiles/minecraft/<Name>` → `{id, name}`（`name` 是官方大小写）
2. `GET https://sessionserver.mojang.com/session/minecraft/profile/<uuid>` → `properties[name=textures].value` base64 → JSON → `textures.SKIN.url` → 下载 64×64 RGBA PNG

不建议用第三方头像 API：`mc-heads` 会 403，`crafatar` 有旧缓存可能返回旧皮肤。

## 贴进 Word（可选）

把成品 PNG 作为**浮动图片**贴进 docx 的某一页（不占行、不影响排版）：

1. 必须是浮动 anchor（不是 inline）：`w:r > w:drawing > wp:anchor`
2. 关键属性：`behindDoc="1"`、`wrapNone`、`wp:positionH/positionV relativeFrom="page"`、`wp:docPr name="mc_avatar"`
3. 尺寸/位置写在四处，**必须一起改、保持一致**：`wp:extent@cx@cy`、`pic:spPr/a:xfrm/a:ext@cx@cy`、`wp:positionH/posOffset`、`wp:positionV/posOffset`（EMU = pt × 12700；两处 extent 不一致时 Word 会按旧值缩）
4. 换图：`word/_rels/document.xml.rels` 里找 `rId` → 对应 `word/media/imageXX.png`，zipfile 直接覆盖字节（其余部件原样写回）
5. 等比例缩放 + 对齐：用 Pillow 读 PNG 的 alpha 量三件事：`pad`（最上面 alpha>0 的行号，裁边留了 2% 透明边）、`top_px`（顶部内容首行 = `pad`）、`bot_px`（**实体像素**最后一行，即最后一个 alpha>200 的行，不算投影）。
   顶对齐 A 线、底对齐 B 线：`s = (B−A)/(bot_px−top_px)`，`H = imgH·s`、`W = imgW·s`、`y0 = A − pad·s`，`x0 = cx − W/2`；**全程同一个 s**
6. 校验：`page.get_image_rects()` 与所有文字行 bbox `intersects` 必须为空；总页数不变；放大截图目视

导出 PDF 检查（Windows PowerShell + Word COM）：

```powershell
$w = New-Object -ComObject Word.Application; $w.Visible=$false; $w.DisplayAlerts=0
$doc = $w.Documents.Open('C:\path\in.docx', $false, $true)
$doc.ComputeStatistics(2)          # 页数
$doc.ExportAsFixedFormat('C:\path\out.pdf', 17)
$doc.Close(0); $w.Quit()
```

导出报错会留下 WINWORD 进程锁文件：`Get-Process WINWORD | Stop-Process -Force`。

## 声明

- `font/minecraft_font.ttf` 是 Mojang AB 的 Minecraft 字体资源，版权归 Mojang 所有；此处仅作学习 / 个人作品用途，商用请自行替换或删除
- `examples/` 里的头像来自作者本人的 Minecraft 账号皮肤，仅作示例
- 其余脚本可自由参考 / 修改

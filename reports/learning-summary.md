# 学习摘要：《常轨脱离Creative》→ REDMI Watch 5 移植先修

## 1. Artemis 引擎与 PF8 / PF6 归档格式
- **PF8 归档**（`hamidashi.pfs` + `.pfs.000`–`.003` + `补丁/原版备份/hamidashi.pfs.010`）：
  - 文件头：`b"pf8"` (3 B) + `index_size` (u32 LE) + `index_data` (`index_size` B)。
  - 索引表：`count` (u32 LE) + `count` 项 `[name_len(u32), utf8_path, unk(u32), offset(u32), size(u32)]`。
  - 解密：`key = sha1(index_data)` (20 字节)，对每个条目的数据做 `byte[i] ^ key[i % 20]` 异或解密。
  - **分卷覆盖优先级**：编号大覆盖编号小，顺序为 `hamidashi.pfs` < `.000` < `.001` < `.002` < `.003` < `.010` (R18/更新卷) < 汉化补丁 `.099`。
- **EVB 容器**（`hamidashi_cn.pfs`，25,109,334 B）：
  - 头部魔数 `EVB\0`（Enigma Virtual Box），偏移 `0xD2` 为原始未压缩大小（40,744,476 B），`0x109` 起为 622 个 64 KiB 分块表（每项 12 B：`<Q rel_offset, <I comp_size`）。
  - 各分块以 **aPLib** 压缩，解压拼合后得到未加密的 **PF6** 归档 `hamidashi.pfs.099`（449 项，含 194 个中文 `.ast` 剧本、汉化 UI PNG 及 `.tbl`）。

## 2. Artemis `.ast` 剧本、`.tbl` 鉴赏表与立绘坐标
- **`.ast` 结构**：合法 Lua 表 `ast = { {指令块...}, ..., text = { [N]={name=..., ja={...}, select={...}} }, label = {...} }`。
  - 舞台指令包括 `bg`（`:bg/`, `:ev/`, `:sd/`, `:cg/`）、`fg`（`id` 槽位、`ch`、`file`、`face`、`mode`、`x`、`y`、`dir`）、`cgdel`、`fgdel`/`fgdelall`、`select`、`excall`/`jump`/`call`/`goto`、`eval`（`f.*` 路线变量与 `g.hiy`/`g.kan`/`g.asu`/`g.shi` 全局通关标志）、`movie`（`共通-24.ast` 内联触发 `op`）及 `staffroll`。
- **立绘拼合与坐标换算**：
  - 原作舞台 `1280×720`，Watch 5 16:9 舞台 `432×243`，严格缩放比 `scale = 432 / 1280 = 0.3375`。
  - 立绘身体与表情 PNG 的 `comment` 块含 `pos,px,py,pw,ph[,frames,com]`，结合 `fg` 标签的 `x` 偏移即可精确还原 Watch 端身体与表情两层叠放坐标；多帧眨眼条带取首帧 `(0,0,pw,ph)` 裁剪。
- **标题界面与解锁规则**（`system\ui\title.lua`）：
  - 原作通过 `g.hiy`、`g.kan`、`g.asu`、`g.shi` 判定 `gscr.clearflag`（任一线通关）与 `gscr.allclear`（4 线全通），标题 BGM 固定为 `bgm99`（`sound\bgm\bgm99.ogg`）。
  - 移植版忠实实现 6 张可解锁标题背景（默认、`g.hiy==1`、`g.kan==1`、`g.asu==1`、`g.shi==1`、`allclear`），支持解锁后即时切换并写入存档。

## 3. 参考 `air-rw5` 的 OP 同步方案与打包规格
- **OP 同步方案**：参考 `e:\Antigravity\air-rw5\tools\prepare_opening.py` 与 `src/common/opening.js`，将 `movie\omt2rs7.wmv`（89.69 s）按 `432×243 @ 6fps` 抽帧，使用 `16×9` 网格块 MAE 去重生成关键帧 JPEG 与 `[atMs, kfIndex]` 时间轴表，配合 40 kbps Opus 音轨 `opening-bgm.opus` 以经过毫秒数二分查表驱动。
- **工具链与包体约束**：`aiot-toolkit 1.1.0` + `PreserveWatchAssets` 防二次压缩挂钩 + R1 内外双签名；总包体 `< 25,000,000` B，ZIP 条目 `<= 4,100`，子集字体使用 `sourcehansans-medium.otf` 并设 `desubroutinize=True, hinting=False`。

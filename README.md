# 《常轨脱离Creative》三部曲 → REDMI Watch 5 移植合集

面向 **REDMI Watch 5**（`432×514` Xiaomi Vela QuickApp）的 **Madosoft（まどそふと）《常轨脱离Creative》系列三部曲** 完整中文非官方移植仓库，严格满足手腕端 **`< 25,000,000 B`** 与 **`<= 4,100` ZIP 条目** 上限，完整保留原作高画质 16:9 主视觉、2 层立绘、`zev_*` 镜头裁切、`cgdel` 图层栈、无滑动条触控阅读框、原作中文按键与选项条、全预览 CG 鉴赏、按角色分页记忆回想、具体篇章目录、抽帧同步 OP 动画与标题曲严格门控。

---

## 三部曲标题界面预览

| 本篇《常轨脱离Creative》 | FD1《常轨脱离Creative凸》 | FD2《常轨脱离 Creative ReRecall》 |
| :---: | :---: | :---: |
| ![常轨脱离Creative 标题界面](screenshots/title-default.png) | ![常轨脱离Creative凸 标题界面](totsu/screenshots/title-default.png) | ![常轨脱离 Creative ReRecall 标题界面](rerecall/screenshots/title-default.png) |

---

## 三部曲规格与 Release 下载总览

> **验证与免责说明**：三部移植均已完成全部单元单测（本篇 `7/7`、凸 `6/6`、ReRecall `6/6`）、R1 内外双层签名与资产全检（[package-audit.json（本篇）](reports/package-audit.json)、[package-audit.json（凸）](totsu/reports/package-audit.json)、[package-audit.json（ReRecall）](rerecall/reports/package-audit.json)）、本地 `432×514` Web 模拟器验证；均为 `physicalDeviceTested: false`（尚未连接物理手表实机安装测试）。

| 作品 | 仓库目录 | 包名 / 应用名 | 实包体积 / ZIP 条目 | 剧本规模与特典 | 标题 BGM / OP | 字体子集（0 缺字） | Release 下载 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **《常轨脱离Creative》**（本篇） | 根目录 `./` | `com.antigravity.hamidashi.rw5`<br>`常轨脱离Creative` | `23,640,529 B`<br>`3,108` 条目 | `194` AST / `293` 节点 / `32,095` 帧 / `5` 线 `129` 章节 / `21` 回想 | `bgm99`<br>OP `5fps q30` (`435` 帧) | `3,500` 码位<br>0 CFF 子程序 | [v0.1.0](../../releases/tag/v0.1.0) |
| **《常轨脱离Creative凸》**（FD1） | [totsu/](totsu/) | `com.antigravity.hamidashi.totsu.rw5`<br>`常轨脱离Creative凸` | `23,162,609 B`<br>`3,153` 条目 | `187` AST / `201` 节点 / `14,586` 帧 / `5` 线直选 / `127` 章节 / `22` 回想 / `79` 组 CG | `bgm37`<br>原版中字 OP `5fps q24` (`440` 帧) | `3,030` 字形<br>0 CFF 子程序 | [totsu-v0.1.0](../../releases/tag/totsu-v0.1.0) |
| **《常轨脱离 Creative ReRecall》**（FD2） | [rerecall/](rerecall/) | `com.antigravity.hamidashi.rerecall.rw5`<br>`常轨脱离ReRecall` | `18,906,913 B`<br>`1,969` 条目 | `48` AST / `53` 节点 / `4,834` 帧 / `35` 章节 / `4` 回想 / `16` 组 CG（标题已去汉化水印） | `bgm99`<br>首篇 Digest/OP `8fps q32` (`737` 帧) | `2,333` 字形<br>0 CFF 子程序 | [rerecall-v0.1.0](../../releases/tag/rerecall-v0.1.0) |

---

## 本篇《常轨脱离Creative》画面预览（[根目录](.)）

| 单人两层立绘与对称文本框 | 双人同屏两层立绘 | 事件 CG（含 `zev_*` 镜头裁切） | 抽帧同步 OP 动画 |
| :---: | :---: | :---: | :---: |
| ![单人立绘](screenshots/play-single-sprite.png) | ![双人立绘](screenshots/play-multi-sprite.png) | ![事件 CG](screenshots/play-event-cg.png) | ![OP 动画](screenshots/op-frame.png) |

## 新增两部移植特性与界面预览

### 1. 《常轨脱离Creative凸》（目录：[totsu/](totsu/) · 发布页：[totsu-v0.1.0](../../releases/tag/totsu-v0.1.0)）
- **5 路线独立直选**：点击「开始游戏」进入单页 5 路线选择器（**和泉天梨线本篇主线 + 和泉妃爱 / 常磐华乃 / 锦亚澄 / 镰仓诗樱 After**），匹配原作 Fandisc 开局流程，选择页保持播放标题曲 `bgm37`。
- **Artemis `astver=2.0` 编译与剧情还原**：完整支持 `block_XXXXX` 块跳转、`s.scene==0` 回想条件、全量 `2,419` 张图像（`69` BG + `1,100` EV 含 `zev_*` 裁切 + `44` SD + `27` CG + `301` 身体 + `876` 去重表情）与 `5` 线 `127` 节具体篇章目录。
- **水青色主题 UI 与特典**：采用 `pc/ja/extra/bg99.png` 无水印底纹、原作天蓝 `btn.png` 图标与 `mw/select.png` 选项条，以及 `22` 段按角色分页记忆回想与 `79` 组全预览 CG 鉴赏（已清理双右引号等笔误并确认 0 汉化水印）。

| 单人两层立绘（天梨） | 双人立绘（里 / 天梨） | 事件 CG（天梨线） | 抽帧同步 OP（含中文字幕） |
| :---: | :---: | :---: | :---: |
| ![凸 单人立绘](totsu/screenshots/play-single-sprite.png) | ![凸 双人立绘](totsu/screenshots/play-multi-sprite.png) | ![凸 事件 CG](totsu/screenshots/play-event-cg.png) | ![凸 OP 动画](totsu/screenshots/op-frame.png) |

### 2. 《常轨脱离 Creative ReRecall》（目录：[rerecall/](rerecall/) · 发布页：[rerecall-v0.1.0](../../releases/tag/rerecall-v0.1.0)）
- **无水印高清主视觉替换**：针对汉化补丁 `hamidashirerecall.pfs.099` 在标题背景图右上角印制的汉化组水印，已从原版基础封包（`include_cn=False`）自动提取高清无水印 `pc\ja\title\bg.png` 重绘主视觉与圆形图标，同时保留简体中文标题 Logo、按键与对白。
- **莉莉子篇全内容收录**：解析 `48` 个 `.ast`（`4,834` 帧、`8` 处选项含主线结局与支线分支）、`1,085` 张高画质 `q32` 场景/CG/立绘图像、`35` 节直达具体篇章目录、`4` 段记忆回想与 `16` 组 CG 全预览；已过滤 `astver=2.0` 内联 `rt2` / `exfont` 标签并统一规范角色名与外层半括号 `「」`。

| 单人两层立绘（莉莉子） | 双人立绘（礼良 / 莉莉子） | 镜头裁切 CG（`zev_*`） | 首篇 Digest / OP 动画 |
| :---: | :---: | :---: | :---: |
| ![ReRecall 单人立绘](rerecall/screenshots/play-single-sprite.png) | ![ReRecall 双人立绘](rerecall/screenshots/play-multi-sprite.png) | ![ReRecall 事件 CG](rerecall/screenshots/play-event-cg.png) | ![ReRecall OP 动画](rerecall/screenshots/op-frame.png) |

---

## 核心特性（三部共享架构）

- **包体与编译规范**：均基于 `aiot-toolkit 1.1.0` + `PreserveWatchAssets` 原图直打 + `repack-rpk.cjs` R1 双层重签名构建，单分块严格 `<= 28 KiB`，静态子集化思源黑体（`desubroutinize=True, hinting=False`，0 缺字 / 0 CFF 子程序），圆形 `192×192` 四角透明 RGBA 图标。
- **阅读框与触控交互**：剥离人物台词外层半括号 `「」`（保留 `『』` 与旁白），移除右上角章节字样与右侧滚动条，直接触控上下拖动长文本；严格 `340px` 行宽 + 禁则断行 + 英数单词保护 + 行底基准线对齐；`dialogueLines` 的 `tid="id"` 强制携带 `':' + text.length` 确保小米 Vela 逐字模式逐字符刷新，逐字期间点击文本区立即显示整句；底部居中放大三键（`上一句 / 菜单 / 下一句`，`108×42px`）；`30` 槽位独立存档。
- **音频策略**：标题曲仅在 `TITLE` / `TITLE_SUB` 播放，进入阅读与菜单即停；排除角色语音（`sound/vo/*`）与音效（`sound/se/*`）以满足 25 MB 限制。

---

## 本地构建、校验与 Web 预览

进入任意一部工程目录（`.`、[`totsu`](totsu/) 或 [`rerecall`](rerecall/)）：

```bash
# 1. 运行完整单元测试（本篇 7/7、凸 6/6、ReRecall 6/6）
node --test tests/*.test.cjs

# 2. 编译 QuickApp 并生成 R1 双层签名 dist/*.rpk 与 dist/*.bin（需 aiot-toolkit 1.1.0）
node tools/build.cjs

# 3. 执行全包完整性、签名、图片解码与 0 缺字审计
python tools/audit_package.py

# 4. 渲染手表 432x514 验证截图至 screenshots/
python tools/render_screenshots.py

# 5. 启动本地交互式 Watch 5 预览端（本篇 :43150 / 凸 :43151 / ReRecall :43152）
node tools/preview-server.cjs
```

---

## 安装使用

请前往本仓库 [Releases](../../releases) 页面按需下载对应作品的双签名安装包：
- **本篇**：[v0.1.0](../../releases/tag/v0.1.0) → `hamidashi-rw5-v0.1.0.rpk` / `.bin` + [SHA256SUMS.txt](SHA256SUMS.txt)
- **凸（FD1）**：[totsu-v0.1.0](../../releases/tag/totsu-v0.1.0) → `hamidashi-totsu-rw5-v0.1.0.rpk` / `.bin` + [totsu/SHA256SUMS.txt](totsu/SHA256SUMS.txt)
- **ReRecall（FD2）**：[rerecall-v0.1.0](../../releases/tag/rerecall-v0.1.0) → `hamidashi-rerecall-rw5-v0.1.0.rpk` / `.bin` + [rerecall/SHA256SUMS.txt](rerecall/SHA256SUMS.txt)

校验 SHA-256 后，通过小米 Vela 调试工具或支持 `.rpk`/`.bin` 的穿戴设备安装工具部署至 REDMI Watch 5（`432×514`）即可体验。

---

## 版权声明

本项目仅为个人学习、技术移植与非营利交流目的开发的 REDMI Watch 5 非官方移植壳与资源转换脚本。《常轨脱离Creative》《常轨脱离Creative凸》《常轨脱离 Creative ReRecall》的全部剧本、美术 CG、角色立绘、音乐与影片版权均归 **Madosoft（まどそふと）** 及对应汉化组所有，如有侵权请联系删除；请在体验后支持购买官方正版作品。

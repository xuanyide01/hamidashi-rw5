# 《常轨脱离Creative》→ REDMI Watch 5 移植版 (`com.antigravity.hamidashi.rw5`)

面向 **REDMI Watch 5**（`432×514` Xiaomi Vela QuickApp）的 **Madosoft（まどそふと）《常轨脱离Creative / ハミダシクリエイティブ》** 完整中文非官方移植工程（含全路线与 R18 特典回想）。在严格满足手表端 **`< 25 MB`**（`23,640,529 B` / `22.55 MiB`）与 **`<= 4,100`** ZIP 条目（`3,108` 条目）包体上限的前提下，完整收录 **共通线 + 和泉妃爱 / 常磐华乃 / 锦亚澄 / 镰仓诗樱 / 广梦普通结局 + 21 段记忆回想 + 全 CG 鉴赏 + 标题曲 (`bgm99`) + 抽帧同步 OP (`omt2rs7.wmv`)**。

> **测试与审计说明**：全路线剧本可达性、目录全节点校验、`screenState` 音频策略、2 层立绘状态机、28 KiB 分片解码与 UI 规格均已通过 `node --test tests/*.test.cjs`（**`7/7`** 全部通过）；包体体积、ZIP 条目数、R1 内外双签名、全文件摘要、全图片解码、字体 `0` 缺字、0 CFF 子程序与 Opus 音频头均已通过 [audit_package.py](tools/audit_package.py) 审计；已通过本地 REDMI Watch 5 Web 预览端完整验证；`physicalDeviceTested: false`（尚未连接物理手表实机安装测试）。

---

## 标题界面与画面预览

标题上方采用基于原作主视觉与汉化组 Logo 合成的高清无损 PNG（`432×243`），下方重新排版为 2×2 大触控圆角按钮并直接裁切使用原作汉化图标（`START 开始游戏` / `CONTINUE 继续游戏` / `SPECIAL 特典` / `CONFIG 环境设置`）：

| 标题界面（高清主视觉 + 原作按键） |
| :---: |
| ![标题界面](screenshots/title-default.png) |

### 剧情阅读、立绘、CG 与 OP 预览

| 单人两层立绘与对称文本框 | 双人同屏两层立绘 | 事件 CG（含 `zev_*` 镜头裁切） | 抽帧同步 OP 动画 |
| :---: | :---: | :---: | :---: |
| ![单人立绘](screenshots/play-single-sprite.png) | ![双人立绘](screenshots/play-multi-sprite.png) | ![事件 CG](screenshots/play-event-cg.png) | ![OP 动画](screenshots/op-frame.png) |

---

## 核心特性

- **包体与编译规格**
  - 包名 / 应用名 / 版本：`com.antigravity.hamidashi.rw5` / `常轨脱离Creative` / `0.1.0`（`designWidth: 432`）
  - 签名包体积：**`23,640,529` 字节**（`< 25,000,000 B` 上限），ZIP 条目数：**`3,108`**（`<= 4,100` 上限）
  - 应用图标：[src/common/logo.png](src/common/logo.png)（`192×192` 四角透明圆形 RGBA，由标题主视觉与汉化 Logo 合成）
  - 编译器：`aiot-toolkit 1.1.0` + `PreserveWatchAssets` 原图直打挂钩 + R1 双层重签名
- **完整中文剧本、精准分章目录与 R18 全收录**
  - 合并 7 卷游戏归档（`hamidashi.pfs` < `.000`..`.003` < `.010` R18 卷 < EVB 解包的 `hamidashi.pfs.099` 汉化补丁），完整解析 `194` 个中文 `.ast` 剧本与 `21` 个 `scene_*.ast` 回想。
  - 编译为 **`293`** 节点、**`32,095`** 帧（`351` 个 `<= 28 KiB` 分片）、`34` 处分支选择、`5` 条完整结局与 `21` 段记忆回想，0 悬空跳转、0 未解析素材。
  - **精确章节目录**（并入「CG 与特典」）：第一层单页显示 5 条路线，第二层分页精准列出原作每话标题与跳转入口：
    - 共通线（`46` 章：`01` ~ `46`）
    - 和泉妃爱线（`21` 章：`01` ~ `18`、`ED`、`EP`、`AF`）
    - 常磐华乃线（`20` 章：`01` ~ `17`、`ED`、`EP`、`AF`）
    - 锦亚澄线（`22` 章：`01` ~ `16`、`ED`、`EP`、`AF-1/2`）
    - 镰仓诗樱线（`20` 章：`01` ~ `16`、`ED`、`EP-1/2`、`AF`）
  - **记忆回想**：按角色分页（一页一位女主：妃爱 `6` / 华乃 `5` / 亚澄 `5` / 诗樱 `5`），并独立设置 `is_scene=1` 标记确保不影响主线剧情正常跨越 `sceneend` 向下推进。
- **CG / 镜头裁切 / 图层栈对齐与两层立绘**
  - 严格按原作 `system/image/image.lua` 坐标与裁剪公式保留全部 **`413`** 组 `zev_*` 局部特写裁切（不再误以整图 `ev_*` 替代局部镜头），并实现图层栈与 `cgdel` 清场还原（`id=1/6/9` 切出/清除后自动恢复底图与立绘状态）及两轮 BFS 跨节点状态继承。
  - 全量 `2,249` 张正文图像（`70` BG + `1,086` EV + `55` SD + `13` CG + `284` 身体裁剪 PNG + `739` 去重表情 PNG + `2` 纯色底图），立绘按 `1280×720 → 432×243`（比例 `0.3375`）合成身体 + 表情两层 256 色 RGBA PNG。
  - **CG 鉴赏**：并入「CG 与特典」，采用全解锁「全部预览」模式，配备加大触控尺寸（`70×42px`）的 5 角色分类标签页（`妃爱 / 华乃 / 亚澄 / 诗樱 / 共通`）。
- **阅读界面、换行排版与原作分支框**
  - 已剥离角色台词外层的 `「` / `」` 半括号（保留 `『』` 通话语气与旁白），去除文本框右上角多余章节标题，隐藏右侧滚动条并支持直接触控拖曳滑动长文本。
  - 启用中文避头尾（禁止行首出现标点、行尾留孤立左括号）与英数单词不断行策略，消除跨横线错位与文字裁切；支持 **即时显示 / 快速逐字 / 标准逐字 / 慢速逐字** 与 **逐字期间点击立即完整显示**，底部三键（`上一句 / 菜单 / 下一句`）放大居中为 `108×42px`。
  - 分支选项采用原作 `pc/ja/mw/select.png` 裁切而成的 [choice-bar.png](src/common/ui/choice-bar.png) 与 [choice-bar-active.png](src/common/ui/choice-bar-active.png) 搭配深褐字体 `#3a241b`。
- **标题曲与抽帧同步 OP**
  - 标题曲：`sound/bgm/bgm99.ogg` → `title-bgm.opus`（`40 kbps`, `76.06 s`），由 `screenState` 严格限制仅在 `TITLE` / `TITLE_SUB` 界面播放。
  - OP 动画：`movie/omt2rs7.wmv`（`89.69 s`）按 `432×243 @ 5 fps` 抽帧并以 `16×9` 网格块 MAE 去重为 `435` 个关键帧 + `opening-bgm.opus`（`40 kbps`），可在「CG 与特典 → OP 动画」及 `共通-24` 剧情节点按毫秒时钟同步播放。
- **静态子集字体**
  - 基于原作汉化字体 `sourcehansans-medium.otf` 子集化为 `src/common/hamidashi-text.otf`（`desubroutinize=True, hinting=False`，`3,500` 码位 / `0` 缺字 / `0` CFF 子程序）。
- **已排除资源**：角色语音（`sound/vo/*`）与音效（`sound/se/*`, `sound/sysse/*`）。

---

## 本地构建与校验

```bash
# 1. 运行全套单元测试（7 项：音频策略 / OP 时钟 / 全路线与 129 章节可达性 / 标题 / 立绘 / 分片编码）
node --test tests/*.test.cjs

# 2. 编译 QuickApp 并执行 R1 双层重签名生成 dist/*.rpk 与 dist/*.bin
node tools/build.cjs

# 3. 审计包体积、ZIP 条目、R1 签名、全图片解码、0 缺字与 Opus 音频头
python tools/audit_package.py

# 4. 渲染手表界面验证截图至 screenshots/
python tools/render_screenshots.py

# 5. 启动本地 REDMI Watch 5 (432x514) 交互式 Web 预览（http://127.0.0.1:43150/）
node tools/preview-server.cjs
```

---

## 安装使用

可前往本仓库 [Releases](../../releases) 页面下载已签名安装包 **`hamidashi-rw5-v0.1.0.rpk`**（或 **`hamidashi-rw5-v0.1.0.bin`**），结合 [SHA256SUMS.txt](SHA256SUMS.txt) 校验文件完整性后，通过小米 Vela 调试工具或支持的穿戴设备安装工具部署至 REDMI Watch 5（`432×514`）体验。

---

## 版权声明

本项目仅为个人学习、技术移植与非营利交流目的开发的 REDMI Watch 5 非官方移植壳与资源转换脚本。《常轨脱离Creative（ハミダシクリエイティブ）》的全部剧本、美术 CG、角色立绘、音乐与影片版权均归 **Madosoft（まどそふと）** 及对应汉化组所有，如有侵权请联系删除；请在体验后支持购买官方正版作品。

# Aurelia

[English](README.md) | 简体中文

> [!IMPORTANT]
> Aurelia 仍处于早期开发阶段（0.2.4 版）：可能有 bug，部分窗口[尚未实现](#尚未实现)，皮肤设置也可能在版本之间变化。目前只在 Kodi 21.3（macOS）上测试过。

一款适用于 Kodi 21（Omega）/ Kodi 22（Piers）的皮肤，外观接近 Jellyfin 网页端：深色背景、横向海报行、强调色 `#00A4DC`。
支持 **Jellyfin for Kodi**（`plugin.video.jellyfin`）、**JellyCon**（`plugin.video.jellycon`），也可以只用 Kodi 本地媒体库。

皮肤从零编写，不是 Estuary 的分支，所有贴图都由脚本生成。
名字取自海月水母的属名 *Aurelia*，呼应 Jellyfin 名字里的 jelly（水母）。

| 插件 | ID | 说明 |
|---|---|---|
| Aurelia | `skin.aurelia` | 皮肤本体（1920×1080，`xbmc.gui` 5.17.0） |
| Aurelia Fonts | `resource.font.aurelia` | Noto Sans CJK 常规 / 中等 / 粗体，随皮肤一起安装 |
| Aurelia Helper | `script.aurelia.helper` | 信息页选轨、剧和季的页面及信息页之间跳转、点击剧、电影或剧集时打开信息页，以及首页的继续观看和下一集；随皮肤一起安装 |
| Aurelia Repository | `repository.aurelia` | 插件仓库，负责安装和更新上面的插件。它也提供不在 Kodi 官方仓库里的 Jellyfin for Kodi 和 JellyCon，直接从 Jellyfin 官方服务器下载 |

## 功能

- **Jellyfin 风格的首页**：顶栏（搜索、收藏、设置、电源、时钟）加横向行：
  - 我的媒体
  - 继续观看、下一集
  - 最新电影、最新剧集
  - 收藏、收藏的剧集
  - 为你推荐、最新音乐

  获得焦点的条目的背景图会淡入作为背景；每一行都可以单独隐藏。

  继续观看和下一集的规则和 Jellyfin 网页端一样。继续观看是看到一半的电影和剧集，最近看的排在前面。下一集是每部在看的剧里、最后看完那一集的下一集；如果这一集已经看了一半，它会出现在继续观看里。使用 JellyCon 时，这两行直接取服务器自己的列表；使用 Jellyfin for Kodi 或 Kodi 媒体库时，由 Aurelia Helper 从 Kodi 媒体库生成。
- **可选内容来源**（皮肤设置 → 常规 → 内容来源）：
  - **自动**（默认）：装了 Jellyfin for Kodi 就用它，否则用 JellyCon，再否则用 Kodi 媒体库。
  - **Jellyfin for Kodi**：各行读取同步到 Kodi 的数据库，"我的媒体"列出插件同步的媒体库。
  - **JellyCon**：各行使用 JellyCon 的 `WIDGET_CONTENT` 小部件，搜索打开 JellyCon 自己的搜索。
  - **Kodi 媒体库**：不使用 Jellyfin 插件，各行和"我的媒体"直接用 Kodi 自己的媒体库。
- **媒体视图**：海报、列表、详情列表、缩略图、方形（音乐）。顶栏胶囊按钮可以切换视图、排序字段、排序方向和筛选。
- **详情页**：电影 / 剧集 / 音乐详情，带标签、演职员行，以及版本 / 花絮管理。
  - **选轨**：和 Jellyfin 网页端一样，电影或剧集的详情页有 **音频** 和 **字幕** 按钮（有多条视频轨的文件还有 **视频**）。选择会在这个条目开始播放时生效；保持 **自动** 的轨道不做改动，仍由 Kodi 和 Jellyfin 插件自己的偏好决定（Jellyfin for Kodi 用的是你的 Jellyfin 用户的字幕设置）。
  - 轨道列表来自 Kodi 掌握的条目信息：Jellyfin for Kodi 同步的媒体库，或 JellyCon 的列表。Kodi 只记录轨道的语言、编码和声道，不记录名称，所以在能直接读到视频文件时（本地文件，或 SMB、NFS、WebDAV 共享上的文件），辅助插件会从文件本身读取其余信息：MKV 文件里各轨道的名称和语言标签，以及视频旁边的字幕文件（`电影.chs.srt`、`电影.zh-Hant.ass`、`电影.繁體中文.srt`），扫描媒体库之后才放进去的字幕文件也算。
  - **简体和繁体中文** 字幕按语言标签（`zh-Hans`、`zh-CN`；`zh-Hant`、`zh-TW`、`zh-HK`）或名称、文件名（简/簡 或 繁、`chs`/`cht`、`sc`/`tc`、`hans`/`hant`）区分。名称里有更多信息的会保留下来，比如“简体中文 · 简英双语”“英语 · SDH”“中文 · 粤语 · Dolby Digital 5.1”（文件里这样命名时）。字幕文件标为 **外挂**。
  - 辅助插件按名称、语言、声道和编码在播放器里找到所选轨道。通过插件播放的条目（JellyCon，或插件模式的 Jellyfin for Kodi）不读文件：同一语言的两条字幕仍显示为“中文 (1)”“中文 (2)”，按文件中的顺序排列。
  - Jellyfin for Kodi 在插件播放模式下，会在开播约两秒后套用服务器的默认轨道；辅助插件会把所选轨道换回来。
  - **剧和季**，和 Jellyfin 网页端一样：在媒体库视图、首页行或搜索里选中一部剧，打开的是剧的详情页，而不是 Kodi 的季列表（只有一季时是剧集列表）。剧的详情页有 **播放**（从下一集上次停下的地方开始）、**下一集** 行和各季。
  - **季的页面** 把这一季的剧集横向排开，上方是这部剧各季的标签。顶部的信息跟随当前选中的剧集变化，不用逐集点进去看；选中一集就播放，从上次停下的地方继续。旁边的圆形按钮可以从头播放，或打开这一集自己的详情页（选轨、演员）。页面打开时停在最后看过的下一集，或打开它时指定的那一集。
  - **单集的详情页** 下方有这一季的剧集行，从这一集开始。在这一行里左右移动，上方立即显示所选剧集的信息，不用按确认键；从这一行往上移，或选中这一集，页面就换成这一集的详情页，按钮和选轨也随之换成这一集的。按 **返回** 不会逐集退回经过的剧集。
  - **页面之间跳转**：标题上方，单集的详情页链接到所属的剧和季。选中某一季、下一集里的剧集或同一合集里的电影，会打开它的页面；按 **返回** 回到上一个页面，停在原来的季和剧集。这需要辅助插件；没有辅助插件时，显示的是 Kodi 自己的季列表和剧集列表。
- **点击电影或剧集打开详情页**，媒体库视图和首页各行都一样；可在 **皮肤设置 → 播放** 里关闭。点击后做什么由 Kodi 自己的 **默认选择动作** 设置决定，所以使用 Aurelia 时辅助插件会把它设为 **显示信息**，换用其他皮肤时恢复原值。
- **播放**：
  - OSD 控制条：进度条、章节、音轨 / 字幕快速切换、书签。开启字幕时还有一个 **字幕偏移** 按钮，直接打开偏移滑块（可在 **皮肤设置 → 播放** 里隐藏）。
  - 播放时打开的面板（音频、字幕、视频设置，轨道列表，滑块，播放信息，书签）都是半透明的（默认 30%，可在 **皮肤设置 → 播放 → 播放时面板透明度** 里从不透明调到全透明），也不会把画面压暗；从设置里打开的列表或滑块出现时，设置面板暂时让开。
  - 拖动进度时显示进度条，暂停时显示暂停图标。
  - **自动播放下一集**：一集播完不退出播放器，直接播放这部剧的下一集。10 分钟以上的剧集快结束时（和 Jellyfin 网页端一样，提前 30 秒，长剧集提前 40 秒）会显示下一集卡片，带倒计时和 **立即播放**、**隐藏** 按钮。你自己加在这一集后面的条目会先播放；你自己排的播放列表按原样播放，不会往里加剧集。可在 **皮肤设置 → 播放** 里关闭；启用了 Up Next 插件时由它负责。需要辅助插件，对媒体库里的剧集生效（Kodi 媒体库或 Jellyfin for Kodi）；JellyCon 的条目不在媒体库里。
  - **回到详情页**：从详情页开始的播放结束后（停止，或最后一集、电影播完），会重新打开这个详情页，和 Jellyfin 网页端一样，而不是回到 Kodi 原本回到的首页或媒体库列表。在这一页按 **返回** 仍然回到之前的页面；季的页面会停在最后播放的那一集上。如果在播放器里按了返回，让视频在别的窗口后面继续播放，就保持 Kodi 原来的做法。需要辅助插件。
  - 播放中 5 秒后自动隐藏 OSD；暂停或打开子对话框时保持显示，也可以关闭自动隐藏。
- **搜索窗口**（`Custom_1107_Search.xml`）：用智能播放列表查询，同时搜索电影、剧集、单集和音乐视频。
- **完整的系统窗口和对话框**：
  - 设置、插件浏览器与详情、文件管理器、媒体源、智能播放列表、配置文件。
  - 屏幕校准、事件日志、键盘与数字键盘、选择 / 确认 / 进度对话框、颜色选择、滑块等。
- **字体**：
  - Noto Sans CJK：泛 CJK，完整覆盖中日韩，带真正的常规 / 中等 / 粗体三个字重。字体作为独立插件发布，皮肤更新时不用重新下载字体（皮肤约 1.4 MB，字体约 22 MB）。
  - Material Symbols Rounded 图标（实心与线框），包含在皮肤里。
- **界面语言**：英文、简体中文。第一次使用本皮肤时（在 Kodi 的"是否保留此更改？"确认之后），会弹出一次提示（`Custom_1108_LanguagePrompt.xml`），询问是否把 Kodi 切换为简体中文。缺少中文语言包时，会先从 Kodi 官方仓库下载。界面已经是中文的用户不会看到这个提示。

## 运行要求

- Kodi 21.x Omega 或 Kodi 22 Piers。Kodi 22 通过向下兼容的 ABI 接受 `xbmc.gui` 5.17.0 依赖。
- 可选：[Jellyfin for Kodi](https://github.com/jellyfin/jellyfin-kodi) 或 [JellyCon](https://github.com/jellyfin/jellycon)。这两个插件都不在 Kodi 官方仓库里。哪个没装，皮肤设置的"Jellyfin 设置"页就会为它提供安装按钮：装了 Aurelia 仓库（1.1.0 及以上）或 Jellyfin 自己的仓库时直接安装，否则会说明怎样添加 Jellyfin 仓库（`Custom_1109_JellyfinRepo.xml`）。

## 安装

### 通过仓库安装（推荐）

仓库就是 GitHub Pages 上的一个网页目录：<https://gladtbam.github.io/skin.aurelia/>，Kodi 可以把它当作文件源。

1. **设置 → 文件管理 → 添加源**：选中 `<无>`，输入 `https://gladtbam.github.io/skin.aurelia/`，源名称填 `Aurelia`，确定。
2. **设置 → 插件 → 从 zip 文件安装 → Aurelia**，选择 `repository.aurelia-x.y.z.zip`。
   第一次操作时 Kodi 会提示允许 **未知来源**：允许之后再重复这一步。
3. **从库安装 → Aurelia Repository → 界面外观 → 皮肤 → Aurelia → 安装**。
   Kodi 会把 **Aurelia Fonts** 和 **Aurelia Helper** 作为依赖一起装上，然后询问是否切换到这个皮肤。

之后它们都会像官方仓库里的插件一样自动更新。

### 不使用仓库

在同一个源里分别进入 `resource.font.aurelia/`、`script.aurelia.helper/` 和 `skin.aurelia/`，用 **从 zip 文件安装** 装这三个 zip。
**必须先装字体和辅助插件。** 缺少依赖、又没有已安装的仓库能提供它时，Kodi 会拒绝安装皮肤。用这种方式安装的插件不会自动更新。

### 开发（软链接）

把皮肤、字体插件和辅助插件链接到 Kodi 的插件目录。

macOS：

```bash
ln -s "$PWD" ~/Library/Application\ Support/Kodi/addons/skin.aurelia
```

```bash
ln -s "$PWD/addons/resource.font.aurelia" ~/Library/Application\ Support/Kodi/addons/resource.font.aurelia
```

```bash
ln -s "$PWD/addons/script.aurelia.helper" ~/Library/Application\ Support/Kodi/addons/script.aurelia.helper
```

Linux 的目录是 `~/.kodi/addons/`。重启 Kodi 后在 **插件 → 我的插件** 里启用这三个：字体在 **界面外观 → 字体**，皮肤在 **界面外观 → 皮肤**，辅助插件在 **服务**。
字体插件也可以直接从仓库安装，不用链接。修改 XML 时，给某个按键绑定 `ReloadSkin()`，就能不重启 Kodi 直接重载皮肤。

## 发布仓库（GitHub Pages）

每次推送到 `main`，`.github/workflows/publish.yml` 都会用 `tools/build_repo.py` 生成仓库，并通过 GitHub Pages 发布。

- **一次性设置**：在 GitHub 仓库的 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
- **地址**：工作流会把站点的实际地址传给 `build_repo.py`，仓库插件里写的就是这个地址；使用自定义域名也一样。
  用户装上仓库插件后，地址就固定在里面了，所以发布之后不要再更换站点地址。
- **发布更新**：只有 `version` 变大，Kodi 才会更新插件。
  - 改了皮肤：调高 `addon.xml` 里的 `version`。
  - 改了字体：调高 `addons/resource.font.aurelia/addon.xml`。目前用 2.4.x 对应 Noto Sans CJK 2.004，只改打包时调最后一位。如果皮肤需要新字体，皮肤里 `<import addon="resource.font.aurelia" …/>` 的版本号也要一起调高。
  - 改了辅助插件：调高 `addons/script.aurelia.helper/addon.xml`。如果皮肤需要新版本，皮肤里 `<import addon="script.aurelia.helper" …/>` 的版本号也要一起调高。
  - 改仓库插件本身（很少需要）：调高 `addons/repository.aurelia/addon.xml`。
- **站点结构**：

  ```
  index.html                          目录页（Kodi 和浏览器都读它）
  addons.xml, addons.xml.md5          仓库索引
  repository.aurelia-1.0.0.zip      放在顶层的副本，方便"从 zip 文件安装"
  <id>/<id>-<version>.zip             各插件的 zip，旁边各有一个 .sha256
  <id>/icon.png, <id>/resources/…     Kodi 插件浏览器里显示的图标和背景图
  ```

- **本地预览**：

  ```bash
  python3 tools/build_repo.py --out build/repo --base-url http://127.0.0.1:8000/
  ```

  然后用支持 HTTP Range 请求的服务器提供 `build/repo`：Kodi 读取 zip 时会用到 Range，而 Python 自带的 `http.server` 不支持。最后在 Kodi 里把 `http://127.0.0.1:8000/` 添加为源。

## 皮肤设置

| 页面 | 设置 | 皮肤变量 |
|---|---|---|
| 常规 | 内容来源 | `Skin.String(source)`：空 / `jellyfin` / `jellycon` / `library` |
| 常规 | 显示时钟 | `hide_clock` |
| 常规 | 媒体库显示背景图 | `views_no_backdrop` |
| 常规 | 减少动画 | `reduce_motion` |
| 首页 | 首页显示背景图、逐行显示 / 隐藏 | `home_no_backdrop`、`hide_row_<id>` |
| 播放 | 显示暂停图标、自动隐藏播放控制条、点击电影或剧集时打开信息页 | `osd_no_pause_icon`、`osd_no_autoclose`、`click_plays` |
| 播放 | 播放控制条上显示字幕偏移按钮 | `osd_no_subtitle_delay` |
| 播放 | 自动播放下一集 | `no_autoplay_next` |
| 播放 | 播放时面板透明度 | `Skin.String(osd_transparency)`：`0`（不透明）/ `15` / 空（30%）/ `50` / `70` / `100`（全透明） |
| Jellyfin 设置 | Jellyfin for Kodi / JellyCon 的设置、同步、切换用户、清除缓存等；没装的插件有安装按钮 | — |

## 目录结构

```
addon.xml                         皮肤清单（skin.aurelia）
xml/                              皮肤窗口与 include（Includes_*.xml、Variables.xml、Defaults.xml …）
colors/defaults.xml               配色（强调色 #00A4DC）
fonts/                            Material Symbols（静态 TTF）
media/                            贴图（脚本生成）
resources/                        皮肤图标与背景图（脚本生成）
language/                         en_gb / zh_cn 字符串
playlists/                        首页各行用到的智能播放列表（继续观看和下一集只在没有辅助插件时使用）
addons/resource.font.aurelia/   字体插件：resources/NotoSansCJKsc-{Regular,Medium,Bold}.ttf
addons/script.aurelia.helper/   辅助插件（Python）：选轨、剧和季的页面及页面之间跳转、使用 Aurelia 时的默认选择动作、继续观看和下一集
addons/repository.aurelia/      仓库插件
tools/                            生成与打包脚本
.github/workflows/publish.yml     生成仓库并通过 GitHub Pages 发布
```

### 生成与打包脚本

部分文件由脚本生成。要修改它们，请改脚本后重新运行，不要直接改输出文件。

| 脚本 | 生成内容 |
|---|---|
| `tools/gen_xml.py` | `Font.xml`、`Includes_Icons.xml`、`Includes_Libraries.xml`、`language/*/strings.po` |
| `tools/gen_windows.py` | `DialogKeyboard.xml`、`DialogNumeric.xml`、`SkinSettings.xml`（网格状、手写导航很繁琐的窗口） |
| `tools/gen_media.py` | `media/` 下的全部贴图，以及四个插件的图标和背景图（需要 Pillow） |
| `tools/build_fonts.py` | `fonts/` 里的图标字体，以及字体插件里的 CJK 字体（需要 fontTools 和 skia-pathops，详见下文） |
| `tools/build_repo.py` | 仓库站点：zip、`addons.xml`、校验文件、目录页（只用 Python 标准库） |

```bash
python3 tools/gen_xml.py
```

```bash
python3 tools/gen_windows.py
```

```bash
python3 tools/gen_media.py
```

`build_fonts.py` 以官方字体为输入：

- [Material Symbols](https://github.com/google/material-design-icons/tree/master/variablefont)：`MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf`
- [Noto Sans CJK](https://github.com/notofonts/noto-cjk/tree/main/Sans/Variable/TTF)：`Sans/Variable/TTF/NotoSansCJKsc-VF.ttf`

```bash
python3 tools/build_fonts.py icons 'MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf'
```

```bash
python3 tools/build_fonts.py cjk NotoSansCJKsc-VF.ttf
```

Kodi 如何处理字体，以及字体为什么这样制作：

- **皮肤按文件名选字体。** `Font.xml` 里每个字体都指定一个 `.ttf` 文件。Kodi 打开文件后只用默认实例，从不设置可变字体的轴。`<style>bold</style>` 是把轮廓加粗的伪粗体。
- **Material Symbols**：固化为实心和线框两个静态实例，皮肤按码位引用图标。固化时会合并互相重叠的轮廓，否则 FreeType 会在重叠处画出细缝。
- **Noto Sans CJK**：
  - 静态版只有 CFF 轮廓的 `.otf`，Kodi 21 能加载但一个字也画不出来。
  - 唯一的 TrueType 版是可变字体，默认实例又是最细的 Thin。
  - 所以把可变字体固化成常规、中等、粗体三个文件，每个约 13 MB，三个加起来和可变字体本身差不多大。Kodi 用不到的排版特性同时去掉。
- **Kodi 查找字体文件的顺序**：先找皮肤的 `fonts/`，再找 `special://home/media/Fonts/` 和 `special://xbmc/media/Fonts/`，最后找每个已安装的 `kodi.resource.font` 插件的 `resources/` 目录。皮肤就是这样找到独立字体插件里的字体的。

## 开发中总结的 Kodi 注意事项

这些坑在开发中遇到过，很容易再踩。

### 皮肤

- **同名标签只认第一个。** 一个控件里有两个同名标签时，Kodi 只读第一个，所以覆盖值必须写在 `<include>` **之前**。
- **标签里的数字。** 纯数字的 `<label>` 会被当成字符串编号；要显示数字本身，用 `$NUMBER[1]`。
- **点击后做什么。** 在媒体库视图和首页小部件里，选择电影或剧集后做什么都由 **默认选择动作** 设置（`myvideos.selectaction`）决定。皮肤改不了设置，要用 Python（JSON-RPC `Settings.SetSettingValue`）。
- **脚本插件与“程序”。** `xbmc.python.script` 类型的插件即使不写 `<provides>`，也总会出现在“程序”里。只给皮肤调用的辅助脚本用 `xbmc.python.library`，`RunScript` 同样能运行它。
- **grouplist 子控件的 id。** `grouplist` 里夹在可获得焦点控件之间的子控件都需要 `id`，标签、图片也不例外；缺了 id 会切断导航链（上下，水平 grouplist 则是左右）。grouplist 设定的导航链会盖过子控件自己的 `<onleft>`/`<onright>`（或 `<onup>`/`<ondown>`），所以夹在两个按钮之间的标签要和其中一个按钮放进同一个 group。
- **自定义对话框。** `type="dialog"` 的自定义窗口是模态的：`ActivateWindow` 会运行它自己的循环，直到它关闭。带 `<visible>` 条件的自定义对话框则是非模态的，随条件自动打开和关闭。
- **从详情页打开另一个详情页。** 视频详情对话框收到 Info 动作就会关闭，所以不能靠它自己的列表打开另一个页面。Aurelia 的辅助插件先关闭当前页面，再在一个不可见的对话框（`Custom_1110_InfoJump.xml`）里载入包含目标条目的媒体库列表，选中条目后对它发送 Info。期间由另一个对话框（`Custom_1111_InfoJumpVeil.xml`）盖住屏幕。
- **选中一部剧。** 在媒体库视图里选中一部剧，Kodi 会打开它的季列表（只有一季时是剧集列表），没有设置能改，皮肤也改不了：容器的 `<onclick>` 只对带 `<content>` 的列表有效。Aurelia 的辅助插件会盯着视频窗口：一旦剧的列表变成某部剧的季或剧集列表，就返回上一级（Kodi 会重新选中这部剧），再打开它的详情页。期间皮肤把季列表遮住。
- **接着播放下一集。** 大多数开始播放的方式（详情页、`Player.Open`、媒体库列表）都是从视频播放列表播放的，所以加在它后面的条目会接着播放，不会退出播放器。带列表项调用 `xbmc.Player().play()` 则不经过播放列表：播放器报告的位置是 -1，只能等这一集播完再打开下一集。辅助插件只在最后几十秒才把下一集加进播放列表，这样看的时候你自己加的条目仍然排在前面。要立即跳过去，就直接打开播放列表里的那个位置：`PlayerControl(Next)` 在有章节的文件里会跳到下一章，而对话框正在关闭时，Kodi 会丢掉 `Player.GoTo` 发出的动作。
- **从播放器回来。** Kodi 从视频详情对话框开始播放前会先关闭它，播放结束后显示的是对话框下面的窗口，没有任何东西会把详情页带回来。Aurelia 的辅助插件会记住打开的页面，播放器出现时保留它，播放停止或最后一项播完时再重新打开（和页面之间跳转的方式一样）。视频播放时用 `Player.Open` 或打开播放列表的某个位置换成另一项，会直接替换，不会触发 `onPlayBackStopped`。
- **视频详情对话框里的 `ListItem`** 始终是页面本身的条目，即使焦点在它的某个列表上。要读列表里的条目，用 `Container(id).ListItem`。
- **列表到头会绕回另一端**，除非设置了 `<onleft>`/`<onright>`（竖向列表是 `<onup>`/`<ondown>`）；设成 `noop` 就不会绕回。**grouplist** 获得焦点时会回到上次获得焦点的子控件，除非用 `<defaultcontrol always="true">` 指定。`Control.Move(id,offset)` 可以移动列表的选中项而不让它获得焦点。
- **轨道名称。** Kodi 媒体库只记录轨道的语言，所以文件里的“简体”和“繁體”字幕都记成 `chi`；播放器倒是会显示名称。播放器把字幕文件排在文件自带的字幕前面，名称取视频文件名之后的部分（只认 ASCII），再加上“（外挂）”：`电影.zh-Hant.srt` 是中文、“Hant（外挂）”；`电影.chs.srt` 没有语言；`电影.繁體中文.srt` 语言和名称都没有。媒体库里的字幕文件列表停留在扫描那一刻。
- **详情页背后的条目。** 列表打开详情页后，Kodi 会一直持有这个列表条目，直到页面关闭；而这个条目仍指向它所在的列表。如果条目已经不在列表里，而列表随后又被释放（比如重新加载皮肤），Kodi 放开这个条目时就会崩溃。所以辅助插件会等页面关闭、Kodi 从中返回之后，才让那个列表载入别的内容。窗口淡出时 `Window.IsActive` 已经是假，`Window.IsVisible` 要等它彻底消失才变成假。
- **空容器和隐藏容器。** 空容器不能获得焦点，Kodi 也不会刷新隐藏的列表。需要在隐藏状态下加载的列表，要用 `<visible allowhiddenfocus="true">`。
- **滑块。**
  - 默认方向是垂直。
  - 圆点按"控件高度 ÷ 轨道贴图高度"缩放，所以轨道贴图和圆点等高（`media/slider/bar.png`）。

### 通过 HTTP 提供插件

- **链接文字。** Kodi 只认链接文字和 `href` 完全相同的链接；文件夹以 `/` 结尾，链接后面还必须跟着一些文字。
- **目录页必须列全。** Kodi 列出过一个目录后，凡是不在列表里的文件都直接当作不存在：这是目录缓存，根本不发请求。所以每个 `index.html` 都列出目录里的*全部*文件，包括 `addons.xml.md5` 和 `.sha256`。否则用户浏览过这个源之后，仓库更新或插件下载就会失败。
- **Range 请求。** Kodi 用 HTTP Range 请求读取 zip。GitHub Pages 支持，Python 的 `http.server` 不支持。

## 尚未实现

- 天气（`MyWeather.xml`）
- 游戏（`GameOSD`、`DialogGameControllers`）
- PVR / 直播电视窗口

测试环境为 Kodi 21.3（macOS），Kodi 22 还没有在真机上测过。

## 许可证

- 皮肤代码与贴图：GPL-3.0-only（[`LICENSE`](LICENSE)）。
- Noto Sans CJK：SIL Open Font License 1.1（`addons/resource.font.aurelia/LICENSE.txt`）。
- Material Symbols：Apache License 2.0（`fonts/MaterialSymbols-LICENSE.txt`）。

本项目与 Jellyfin 项目无关，提到 "Jellyfin" 只是为了说明它适配的插件。

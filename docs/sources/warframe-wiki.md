# Warframe Wiki 获取调查 · 2026-12-20

这是前期只读调查的汇总，日期以本次会话观测为准。在线样本在内存中处理，未留存整套响应。下列数量不能充当当前生产计数，复验要记录新时间、返回状态和版本，不能要求未来返回相同数量。旧输入核实见 [恢复说明](../RECOVERY.md)。

## 入口和限制

[Weird Gloop API](https://api.weirdgloop.org/) 当时以 RuneScape 和交易接口为主，页面数据查站点 MediaWiki。未找到最新公开完整 SQL/XML 导出，不能推断站方没有内部导出。Special:Export 是按标题的 XML，不能单独保证依赖和媒体完整。[第三方历史快照](https://huggingface.co/datasets/LLukas22/wf-wiki) 与 [模块镜像](https://github.com/420gaming420/wf-wiki-module-data) 仅作定版输入。

[条款](https://weirdgloop.org/terms/) 中自动化条目要求事先同意，所读条目未明确要求书面形式。[robots.txt](https://wiki.warframe.com/robots.txt) 当时限制 api.php、REST、Special、Bucket、action、oldid、diff 等，并对部分爬虫全面限制。技术可达、机器读取条件、内部留存、翻译和公开再分发分别核实。不得绕过挑战。站方 [许可](https://meta.weirdgloop.org/w/Licensing) 涉及 2025-01-31 19:00 UTC 前后 BY-SA 与 BY-NC-SA、衍生和例外，[Wiki 许可](https://wiki.warframe.com/w/WARFRAME_Wiki:Licensing) 与页脚表述有差异。逐修订、逐媒体查明署名和适用范围，见 [NOTICE](../../NOTICE.md)。

siteinfo 样本 en_warframewiki，09:50:57 UTC，192,702 pages、12,033 articles、100,948 uploads，三种口径不同。27 个实际空间、2 个虚拟空间，内容空间 0/112/2900。Special:Version 见 MediaWiki 1.47.1、PHP 8.3.38、MySQL、LuaSandbox 4.2.1、Lua 5.1.5，含 Scribunto、Variables、ParserFunctions、Tabber、TemplateStyles、DPL4、LabeledSectionTransclusion、Bucket。未验证本地等价复现。

## 目录调查

[官方索引](https://wiki.warframe.com/images/sitemaps/index.xml) 标注 06:47:44 UTC，前后相同，SHA-256 为 7b54e0305a11c5b86852cd3b82a05216dba770821b0573a6caecbaf0d41dc446。默认客户端遇 403，明确项目身份后本次可读。26 个 gzip 分片约 1.70 MiB，24 个空间。7 片 HTTP 修改日为 20 日，19 片为 19 日。File 三片 50,000、50,000、5,688。不可假定同时快照。

按命名空间、一次 URL 解码、下划线还原空格和 NFC 比较，不折叠大小写。根网址依据旧 source_url 单列为 WARFRAME Wiki。旧归档 171,466 行，File 重复 7 个标题，去重 171,459。当前 160,010，共同 144,739，仅本次 15,271，仅旧 26,720。旧重定向 23,055 中只有 134 个同名命中，旧非重定向未匹配 3,799。未命中不能推断删除，命中不能证明同 ID 或同内容。

| NS | 历史去重 | 本次 | 同名 |
|---|---:|---:|---:|
| 0 Main |28949|11415|9656|
| 1 Talk |446|510|416|
| 2 User |34423|34131|33890|
| 3 User talk |69|98|67|
| 4 Project |134|125|116|
| 5 Project talk |14|17|14|
| 6 File |100985|105688|94473|
| 7 File talk |24|23|21|
| 8 MediaWiki |314|1829|314|
| 9 MediaWiki talk |7|6|5|
| 10 Template |1173|1244|1104|
| 11 Template talk |45|50|40|
| 12 Help |0|1|0|
| 13 Help talk |0|1|0|
| 14 Category |1282|1380|1241|
| 15 Category talk |40|42|39|
| 110 Forum |20|20|20|
| 112 Conclave |679|632|623|
| 113 Conclave talk |1|1|1|
| 500 User blog |2255|2108|2107|
| 828 Module |578|667|572|
| 829 Module talk |13|15|13|
| 2900 Map |6|6|6|
| 2901 Map talk |1|1|1|
| 9592 Bucket |1|0|0|

111、9592、9593 无分片。主空间旧普通页 9,623 命中 9,538，旧重定向 19,326 命中 118。三内容空间 12,053，加模板模块 13,964。含斜杠标题 Main 1,761、Template 364、Module 540、Conclave 112。Main 多级 223，17 个无首级标题，如 60/60 Mods。Quotes 370、Patch History 95、Rewards 61。新样本含 Racket、Mayhem、Chimeric Distillate、Distilled Lashali。文件后缀 PNG 38,035、JPG 14,658、GIF 2,261、JPEG 379、SVG 366、WebP 230、Ogg 44,388、MP3 43、MP4 66。后缀不证明原件类型或可用性。

目录只有 loc、lastmod、priority。主空间 12 月 18–20 日时间共 10,032 项，其中 20 日 5,643。共同标题有 137,494 项时间晚于旧修订，7,245 项相等。[1.47 生成器](https://raw.githubusercontent.com/wikimedia/mediawiki/REL1_47/includes/Page/SitemapGenerator.php) 可跳过重定向，时间取 [page_touched](https://www.mediawiki.org/wiki/Manual:Page_table#page_touched)，模板变化会触发。未核站方定制。Racket/Rewards 修订日 13 日、目录日 19 日；Tau System 在索引生成后已有 08:23:05 UTC 修订 2835640。必须补扫事件。

## 小样本交叉验证

普通 HTTP 15 个选定 URL 均返回 200。内置浏览器四组 API 查询成功。旧 PowerShell 直查曾遇 Cloudflare 403，Atom 不可用。不能据此启动常驻任务。

- [Query](https://www.mediawiki.org/wiki/API:Revisions) 一次 8 标题，取 info、revisions、imageinfo，main 槽含 ids、timestamp、contentmodel、content、sha1、size。Template:Rewards 1176307/2810513 共 572 B，Module:Void/page 1548809/2810509 为 Scribunto 19,391 B，Template:AdminListBox/style.css 1644462/2807551 为 sanitized-css 421 B。历史归档的 text_format 不足以判别模型。
- [Racket/Rewards](https://wiki.warframe.com/w/Racket/Rewards) 1650498/2831297 仅 24 B，调用 Rewards 与 FornaxRacket。[parse](https://www.mediawiki.org/wiki/API:Parsing_wikitext) 取 text、revid、templates、images、modules、sections。1 模板及 18 Lua 依赖，12 图片、44 处引用。普通 HTML 与 API 同为 16 行 90 个数据格，3 表头各跨两列。内置浏览器逐格文字顺序 93/93 相同，末行 B 两格空，A/B/C 实测宽度 315/324/315 px。仅此表通过，不能推及全站。Racket/Quotes 1650643/2831818 有 4 播放器与 12 source。
- 不跟随 HTTP 跳转也会收到目标页 200 且 wgIsRedirect=false。API 不自动解析跳转时 Warframe 2217/4944 → Warframes 2075/2833086，Excalibur Prime 2694/750834 → Excalibur/Prime 40558/2817827。Perita 旧重定向 1604626，现为 1648018/2834688。保留原身份。
- allpages 过滤重定向、allimages、categorymembers 各取 2 条均有 continuation。此前 RecentChanges 取 5 条有 rccontinue。Category:Warframes 的 200 个成员和 23 个子分类位于普通解析容器之外。Perita 与 Tau System 分别 24、23 张表，各 3 个 Tabber。Excalibur 270 个图片元素。尚缺切换、悬浮、嵌套、移动端及无障碍复核。
- [Imageinfo](https://www.mediawiki.org/wiki/API:Imageinfo) 返回 Credits.png 512×512、264411 B、SHA-1 d08523ed896f3bc8f4926c205c5e66f76106495b。原件地址 HEAD 250745 B，CF-Polished 标记 orig_size=264411。LotusJuggernautGone1.ogg 5.09 秒、75843 B，HEAD 同长度，MIME 从 application/ogg 到 audio/ogg。未下载校验字节或像素。先核容量与可取得版本。
- 旧 RelicPage 与 Void/page 存在版本变化，约 748 个直接调用页需复核。四月 DropTables/data 缺 FornaxRacket，后续镜像出现，名称存在不能证明依赖有效。Racket 的 AABC 与撤离条件按版本单核，勿混入官方掉落表。

P1 优先确认读取通道及允许范围，再做有限分页续读、失败恢复、媒体抽检和复杂实页验证。若 API 不可持续，使用许可范围内的目录、HTML 和导出，保留源码、重定向、日志及媒体缺口，不能降低验收标准。

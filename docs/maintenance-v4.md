# 资料检查、英文正文与翻译审核

## 版本分开维护

先按 [维护说明](maintenance.md) 与 [v3 读取说明](read-v3.md) 重建原有输入。接着执行以下检查。每个命令从仓库根目录运行，缓存仅保存在 .local。当前没有自动发布、写回 Git 或邮件步骤。

| 指令 | 作用 |
| --- | --- |
| `python tools/watch.py` | 分别读取第三方历史数据集、GitHub 模块镜像 dev 提交、DE 中英文导出索引及掉落表、PC 热修目录和所跟踪的公告。输出 .local/watch/report.json 与 events.sqlite |
| `python tools/signals.py check` | 校验已固定的 22 个模块和对应元数据，需要时下载缺失的文件 |
| `python tools/signals.py candidate` | 以新提交独立保存 .local/modules/提交号/lock.json 和 review.json，比较变更和时间倒退 |
| `python tools/archive.py candidate` | 在完整数据集版本变动时准备候选历史库 |
| `python tools/companion.py` | 对比 12 个任务的两套来源，生成本机审查报告，并复算 v4 公开文件 |
| `python tools/wiki.py preview` 与 `python tools/serve.py 18569` | 启动仅本机可用的资料阅读入口。只有回环服务能查本机英文全文 |

watch 用检查历史与去重候选列表分别保存观测和变化。unavailable 时看单项状态，保留上次可用版本。第三方导出的模块时间见 [固定输入](../data/modules.json) 的 selected。changed 对应 JSON 文件内容变化，可能仅含转换信息变化。探测结果永远不能代替逐页修订确认。PC 公告正文比较先去掉站点导航、标签与空白差异。热修公告追加或变动后重新读原文，再决定数据是否要改。数据集提交没变只表示该数据集没发新版。

英文 PC 公告的段落指纹按版本与全文指纹保存在 .local/watch/patch-paragraphs/，仅在本机留存摘要。patch-paragraph-report.json 优先和留存过的核准版本比较，其次和上次实际观察版本比较。changes 的左右区间分别对应两版可见内容块的位置，从 0 开始，右端不含在内。baseline 为 unavailable 时旧版无可比样本。空 changes 只表示该基线和当前内容块相同，全文告警仍以原有指纹为准。

## PC 45.0.5.1 与来源刷新（2026-12-19）

2026-12-18 UTC 复查 DE PC 45 热修目录，最新可见路由仍是 45.0.5；该官方正文页已补入独立的 45.0.5.1 小节。45.0.5.1 暂时移除熔城赏金中的“击杀 X 名卓越者”目标，DE 说明熔城卓越者出场率有更广泛问题、核心问题仍在修复，目标暂时停用至新年，但未公布具体恢复日期。正文还新增把视觉效果强度设为 0 以关闭熔城闪电特效的选项。简中术语依据锁定 WFCD `zh.json` 语言键 `SeasonWeeklyPermanentKillEximus`，其目标描述为“击杀 |COUNT| 名卓越者”。当前内容分别写入 `tau-hotfix-45-0-5-1`、熔城地图和熔城赏金；同一页面未提到 Tau A/B/C 奖励轮次条件变更，因此没有改动奖励轮次事实。

此页正文指纹更新为 `e949e5de8cc7ec701ca533e6310a45b6c5dc077134fc1102aa6065f5d2dcdf0b`。DE 中英文导出索引仅更换 `ExportWeapons` 文件地址；对照两份新表后，847 个普通装备项的身份与非 `damagePerShot` 字段均未变化，180 行仅该非公开字段变动，现有公开数据生成器未消费该字段。索引与武器快照已推进到当前候选。`pc305.html` 全文规范化文字相同；`tau.html` 的变化仅为资讯栏轮换，两者保留原锁定快照。

另复查 [LLukas22/wf-wiki 数据集卡](https://huggingface.co/datasets/LLukas22/wf-wiki)：截至 2026-12-19 页面仍标明全站正文快照为 `2026-04-09T17:39:11Z`，共 171,466 行、68.8 MB；尚未找到该已登记来源的更新完整快照。数据集元数据标有 CC BY-NC-SA 3.0，同时声明原 Wiki 许可适用；在直接核准 Wiki 许可条件前，不把该数据集卡视为全文或翻译再分发授权。

本批 `collect.py --refresh` 核验 39/39 个候选输入。v1 发布生成与验证、v2 Atlas 生成与验证、v3 目录生成与验证、v4 companion 生成与验证均通过；版本为 v1 21 条、v2 `v2-02c879a72d7ace07` 4,338 条、v3 `v3-c681a09198ae342f` 28,949 个标题、v4 `v4-17c44b82e2164d41` 5,156 条。`FULL=1 ARCHIVE=1 PASSAGES=1 MODULES=1` 下 Python 197 项中 196 项通过，1 项缺可选 Mod 元数据固定快照而跳过；Reader、Atlas、Reference、Unified 四组 Node 检查均通过。本批更新了热修来源断言与修订指纹预期；归档章节数改与非空正文页面比对（Arcane Fortifier 正文为 0 字节），同时核对正文总字节一致。

Edge 实际回环页刷新后，`http://127.0.0.1:18569/#entry/tau-hotfix-45-0-5-1` 显示新条目、两条 DE 依据、关联熔城页面和 5,156 条目录计数。浏览器可访问树读取成功；CDP 截图连续超时，故本批未取得视觉截图或移动端实测。旧页面保存在 `.local/desk-review/stage-129-preview-before.html`。审计详见 `.local/desk-review/goal-129-official-refresh-review.json`。队列 14 条中仅最新 2 条完成来源复核并记为 acknowledged；12 条旧候选继续保持 open。工作树有此前未提交内容，本批未暂存、提交、推送或部署。

## Wiki 修订发现与授权边界复核（阶段 130，2026-12-19 北京时间）

使用 Edge 普通浏览器只读访问 [Wiki RecentChanges JSON API](https://wiki.warframe.com/api.php?action=query&list=recentchanges&rcprop=title%7Cids%7Ctimestamp%7Cflags&rclimit=5&format=json&formatversion=2)，实际返回页面标题、page ID、revision ID、old revision ID、rcid、时间和 continuation 字段。样例包含 Settings/Accessibility（page 1557561、revision 2834676，2026-12-18 20:40:30 UTC）、Kinspeak、Bounty、Drowner Raknolyst 等记录。这证明浏览器中的小页读取和分页令牌可用；本样例只有 5 条，不是全站清单、完整首次回填或内容快照。

[RecentChanges Atom feed](https://wiki.warframe.com/w/Special:RecentChanges?feed=atom)明确返回 feed unavailable。另按只读方式在本机 PowerShell 请求相同 JSON API 时遇到 Cloudflare 托管浏览器检查并返回 403；本轮停止重试，未复用浏览器 Cookie、未绕过挑战。故 JSON API 当前只验证为普通浏览器可读，未验证脚本、CI 或 Actions 可稳定访问；没有实现轮询程序、首次回填、断点续读或定时任务。

按 [MediaWiki RecentChanges 文档](https://www.mediawiki.org/wiki/API%3ARecentChanges/en)，接口提供 rccontinue 分页，最大 rclimit 为 500；连续轮询需保留重叠窗口以覆盖时间戳略有乱序的更新。此为通用 MediaWiki 行为说明，仍需在本 Wiki 的可访问环境验证边界和长期稳定性。任何候选都必须按 page ID、revision ID 和页面状态去重、审查移动/删除日志并对原文做单独读取；RecentChanges 只表示发生变化，不证明事实变更、版本兼容或使用权。

直接复查 [Wiki Licensing](https://wiki.warframe.com/w/WARFRAME_Wiki:Licensing)：页面把用户贡献文字描述为除另有说明外采用 CC BY-SA，同时页脚声明站点内容为 CC BY-NC-SA 3.0 且可能受补充条款约束；媒体部分又列有 DE 获许可素材、合理使用图片、节目内容及社区媒体等不同来源。不能把这些说明压成一项覆盖全文、翻译和图片直链的统一授权。本项目继续把监测、内部留存、翻译、分发和图片复用分别核验；在权利边界明确前不采集或发布 Wiki 全文、不自动翻译。

可复核记录见 `.local/desk-review/goal-130-wiki-increment-review.json`。本阶段只补维护证据，没有写入 Wiki 正文或游戏事实，也未启动任务。下一步先寻找无需绕过 Cloudflare、可稳定复现的获准机器读取通道；并行核对 Wiki 许可条款在不同内容类别的适用范围，再决定是否能接入既有 watcher。未经实际脚本访问、断点续读、变更去重及失败恢复验收，不启用 Actions 或每日两次监控。

顺带只读复查本地更新队列：14 项中 12 项仍为 open、2 项 acknowledged、0 项 deferred。本阶段未调整任何队列状态。

## Tau System 现行修订与术语依据（阶段 131，2026-12-19 北京时间）

普通浏览器只读查看 [Tau System revision 2834339](https://wiki.warframe.com/w/Tau_System?oldid=2834339)，page ID 1553613；页面有“仍在编写/可能不完整”及“推测不应作为关键事实主来源”的提示，并对 Tau 的天体分类存在互相冲突的说法。本次只记页面状态和版本，没有采录或翻译正文，也没有声称比较出两版间逐句变化；上一条本机复核记录的 revision 为 2833677。

术语 `Tau System`→`Tau 星系` 依据锁定的 DE 国际服 PC `ExportCustoms_en.json` 与 `ExportCustoms_zh.json`：四个 Helios Deluxe Sentinel 外观稳定 ID 的描述逐一对应英语短语与简中原文。`Tau` 单独保留；未有证据支持的复数 `Tau Systems` 也保留英文。此映射只解决术语写法，不判定 Tau 的天体分类。相应中英导出 SHA-256 分别为 `aeed91081f58180dcbd5124783365639488cd48ad86ad48f08de49792e0379d4` 与 `5f323cb46592d583df12b0cfbe7c672043b4de184d87888f0fb8fca27a569348`，来源地址和四个稳定 ID 见本机审计记录。

在术语表增加单数映射和反例回归；当前修订器版本为 `bc20b79089543ca89afe1a64ee0b4c739d83bb9644a92fa1c23140dc426f6f86`。校订台 22 项检查通过；默认仓库离线套件 198 项通过、20 项按现有条件跳过；没有生成或写入候选数据库、Inbox、决定账本或公开条目。历史决定序号 3839–3842 在当前 Inbox 中均无对应行，仅作为历史留存。本批不复制/翻译 Wiki 正文；Wiki 正文翻译授权仍关闭，全文许可与机器增量读取问题仍未解决。审计 `.local/desk-review/goal-131-live-tau-terms-review.json`，SHA-256 `a17bd16c20fd632acc4ff3b288abef8fee918dfb7ffb3418f7b4fa2379d9304b`。

本批基于 `main` / `origin/main` 同步基线 `03b770f82645dd24202f8b3badc8211fbe58b412`；此前 62 项本地差异继续保留，未暂存、提交、推送、部署或启动服务。下一步继续从稳定 ID 的 DE/WFCD 中英来源审校高风险术语和完整上下文；仅在来源和语义均能复核时扩展，不运行批量重译。

## DE 与 WFCD 简中名称差异复核（阶段 132，2026-12-19 北京时间）

以锁定的 DE 中英 PublicExport 和 WFCD 固定提交逐项复算 `baseline.json` 中 17 条 `WFCD vs DE` 简中差异。17 条均能按同一稳定游戏 ID 找到一条 DE 英文名称、对应 DE 简中名称及 WFCD `zh.json` 名称；没有发现身份错配或 DE 导出对照错误。DE 简中名继续作为公开规范名，WFCD 名称只作本机比较字段，不能因对照差异就自动认定哪一方是错译。

17 条中 12 条有当前 v2 公开资料卡；生成包只含 DE 中文名与英文名，未把 WFCD 对照名作为公开别名。其余 5 条依现有 v2 收录规则排除：4 条 DE 导出标记 `codexSecret`，另 1 条资源没有配方或可形成公开卡片的 profile 事实。WFCD 来源的 `public_export` 仍为 `comparison_only`，不扩大授权。

本机 `python tools/wiki.py terms <exact-label>` 现可用 DE 英名、DE 简中名、稳定 ID 或本地 WFCD 对照名定位记录，并把每个稳定 ID 单独返回。真实本机查询 `感知弹壳` 返回两个不同 Mod ID，分别显示各自 DE 官方名称与来源差异，证明不会把同名对照误并为一个物品。公开 v2 文件、第三方查询合同、候选库和决定账本均未修改。

修正维护规则中过时的“4 项简中差异”描述；当前完整锁定基线为 17 项，另有 5 项英文名差异待按 ID 复核。本机 14 项校订台回归中 10 项通过、4 项按现有锁定输入条件跳过；`FULL=1` 的 Atlas 构建/身份/公开范围回归 7 项全过，检查逐项验证 17 个差异及 12/5 公共收录分界；默认离线测试 199 项通过、20 项按条件跳过。审计 `.local/desk-review/goal-132-wfcd-de-term-differences.json`，SHA-256 `c96d2d89f521eed9c9c6db11dc2c3c12cd37726dd19278c01bc6fda5a47a270a`。

本批来源哈希复核覆盖 10 份 DE/WFCD 输入；保留 `main` / `origin/main` 同步基线 `03b770f82645dd24202f8b3badc8211fbe58b412` 与此前 62 项本地差异，未暂存、提交、推送或部署。下一步检查其余英文名差异和无 WFCD 对照记录，仍以稳定 ID 和已锁来源逐项判断。

## 英文显示名差异复核（阶段 133，2026-12-19 北京时间）

核对固定 DE `ExportWeapons_en/zh` 与 WFCD commit `28365bd447b65f8b95d8c6f0ae157bd44cf8729d` 的 `frames.json`、`weapons.json`，四份输入 SHA 均与来源锁吻合。当前 5 条 `EN variant` 候选分别为 AX-52、EFV-5 Jupiter、MK1-Paris、MK1-Strun、MK1-Braton；逐项按稳定 game ID 对照后，WFCD 与 DE 英文名只有大小写差别，五项简中对照也都来自同一 DE ID。没有发现身份错配或英文内容差异。公开 v2 继续使用 DE 英文与简中名称，未加 WFCD 英文别名。

`tests/test_atlas.py` 的完整输入构建现在断言：5 条差异均能在 WFCD 英名集合中以 casefold 匹配对应 DE 英名；`FULL=1` Atlas 检查 7 项通过，默认仓库测试 199 项通过、20 项按条件跳过。审计 `.local/desk-review/goal-133-english-name-variants.json`，SHA-256 `3055050f1fdcdcddd903e47af41e141c7eedf9798f6e7ddf66dfd2497c7baf1a`。

本阶段没有改公开名称、搜索合同或 WFCD 对照策略。Wiki main / origin/main 仍为 `03b770f82645dd24202f8b3badc8211fbe58b412`；此前本地差异继续保留，未暂存、提交、推送或部署。下一步检查 56 个没有 WFCD 对照的稳定 ID，分开判断是否有 DE 官方中英配对、是否在 v2 公开范围内，以及哪些确实需要补充证据。

## 无 WFCD 对照身份的 DE 双语覆盖复核（阶段 134，2026-12-19 北京时间）

在完整重建并核验 39 份锁定输入后，逐项审查所有 56 条 `comparison=no-reference` 身份记录。56 条均在 DE 国际服 PC 同一稳定 ID 下同时有英文名和简中名；没有缺少简中字段或英中字段错位的记录。来源分类为 `ExportOther` 46 条、`ExportResources` 10 条；其中 9 条已进入公开 v2，公开卡片名称均与 DE 同 ID 名称相符。其余 47 条不在当前 v2 名称卡片范围：46 条 `ExportOther` 不属于现有公开事实类型，另 1 条 Sagek Prime Stock 虽有双语名称，但固定配方导出中没有其成品结果或材料引用，不能据此生成配方卡。

这里的“无 WFCD 对照”只表示锁定 WFCD 资料没有相应比较行，不代表缺中文、身份待核或获取信息已确认。此批只核验名称身份和当前公开收录边界，不增加获取途径或正文说明，不改变 public v2、搜索别名、数据合同或 WFCD 使用范围。`FULL=1` Atlas 回归 7 项通过，逐项断言 56 个 DE 双语身份、类别总数、9/47 的收录分界及公开名称一致；默认离线套件 199 项通过、20 项按现有条件跳过。审计 `.local/desk-review/goal-134-de-bilingual-no-wfcd-review.json`，SHA-256 `3d490a49d5d8829ea936130729a01a14d5c91a81cf14aa0540851895750e6df5`。

Wiki 工作区仍以 `main` / `origin/main`=`03b770f82645dd24202f8b3badc8211fbe58b412` 为基线；此前 62 项本地差异均保留，本批未暂存、提交、推送或部署。下一步继续从锁定 DE/WFCD 身份数据中挑选有明确公开用途的高频名称与字段校验；获取事实和 Wiki 正文仍需各自的直接证据与权利依据，不能从名称对照扩推。

## 无 WFCD 对照的公开卡配方复现（阶段 135，2026-12-19 北京时间）

对阶段 134 中已进入 v2 的 9 个 DE-only 双语身份再做一次完整构建：6 个 Equinox 白昼/黑夜组件、3 个 Chroma 信标组件。使用锁定 DE `ExportResources_en/zh` 名称与 `ExportRecipes_en/zh` 配方图，在内存中重建条目，并逐卡与当前 v2 比较名称、摘要、事实、配方和材料明细。9 张卡均完全一致，共 9 条配方结果；逐项核对配方结果稳定 ID、材料稳定 ID、数量、产量、现金和制作秒数均匹配。没有写入公开包或本地生成数据库，也没有新增获取渠道说明。

`FULL=1` Atlas 全量检查 7 项通过；新增断言要求这 9 张卡与 DE 锁定配方图及当前 v2 逐项一致。审计 `.local/desk-review/goal-135-de-only-public-recipe-parity.json`，SHA-256 `c7b5ca12fe9cdfc63662990c309431472731b4af3f8a01a769a2396c6a34b7d9`。该结果证明当前展示的制作配方可按锁定 DE 导出复现，不验证物品在任务中的获取方式，也不补充 Wiki 正文。

仓库继续以 `main` / `origin/main`=`03b770f82645dd24202f8b3badc8211fbe58b412` 为基线，保护本地差异，未暂存、提交、推送或部署。下一步继续核对能由官方导出直接检验的公开字段，遇到来源只给名称而无获取事实时保持边界，不把制作配方描述成任务获取途径。

## 核心事实反例与来源观察器复验（阶段 136，2026-12-19 北京时间）

重跑 D01–D03 关键反例：D01 把黑产 C 轮与跨地点赏金的 4.67% / 4.70% 对调时，独立字段绑定在 `stock.summary` 拒绝构建；固定来源完整构建继续校验正确的两条原始记录。D02 把后纪 A22 的 `2X Forma Blueprint` 数量改成 1 时，在 `forma.axi` 拒绝；相关回归仍区分 ×2 项与单张 Forma，保留各自来源槽位。D03 的属性/数值比较允许正确配对与调整语序，拒绝数值分配到错误属性；保存层错误输入不写入历史，正确输入能保存。定向 `test_bindings` 5 项、`test_modifiers` 19 项通过。

刷新既有只读 watcher：`snapshot`、`modules`、`publicExport`、`patches`、`zh` 五项均为 `unchanged`；`420gaming420/wf-wiki-module-data` 模块镜像提交仍为 `4d8a016e1855d776999d695d718d51e3840d6d1f`（该镜像不是 WFCD/warframe-items），DE 热修目录路由仍为 `45-0-5`。4 条旧 PublicExport 候选已被较新的锁定索引覆盖；4 条旧模块候选为当前锁定提交的祖先或重复观测，23 个选定模块通过 `signals.py check`。以上仅为队列分流，不代表批准游戏事实。14 项队列现为 10 项 acknowledged、4 项 open（均为公告候选）。归档仍指向 `2026-04-09T17:39:11Z`、171,466 行旧快照；不能据此宣称 Wiki 全文与当前同步。

默认离线套件 199 项通过、20 项按条件跳过；完整输入 Atlas 7 项通过。审计 `.local/desk-review/goal-136-source-refresh-core-regressions.json`，SHA-256 `dec1c37ba27ba109a43ac33038381a968890e4e82d35369218abf82bc7cc12f3`。来源观察和候选分流只写本机 `.local`。四条公告候选的旧观测只记录受影响版本及状态，缺少当时可复现的完整前后差异，继续保留 open。工作区仍在 `main` / `origin/main`=`03b770f82645dd24202f8b3badc8211fbe58b412` 原位开发，未暂存、提交、推送或部署。

正式更新前，在 .local 中核对候选差异，保留原有快照。检查 module 中的 page、wiki_timestamp、原始链接、许可与稳定 ID，尤其注意同名地图、任务和跨据点奖励。旧模块不能自动降级较新的引用。授权维护者审核后才更新来源锁和中文说明，执行 `python tools/companion.py --write` 并检查整个版本。未改变的 v1、v2、v3 保持兼容。继续采用第一版定稿后再开启每天两次检查的约定。

## Tau 全能裂缝与霍克拉兄弟

[DE PC 45](https://www.warframe.com/en/patch-notes/pc/45-0-0) 与[简中公告](https://forums.warframe.com/topic/1534725/)确认 Tau 全能裂缝的两处上限、首发节点和钢铁之路入口。[DE PC 35.5](https://www.warframe.com/en/patch-notes/pc/35-5-0)确认全能裂缝可装备古纪、前纪、中纪、后纪遗物。[PC 45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3)修复护送车队裂缝反应物不足时可能失效的问题，开启仍需 10 个反应物。普通任务结算继续独立。

霍克拉兄弟对照五个固定游戏 ID。PC 45 公告给出每次击杀 2 个钢铁精华与 1 款赋能，固定 [DE 掉落表](https://www.warframe.com/droptables)核对五条钢铁精华原表记录和 25 条赋能记录。两种表的敌人标签格式不同。五个击杀池各有相同的五款赋能，各占 20%，行中保留池内概率和进池字段。概率不推广到每场任务。赋能名称采用双语游戏导出，例如次要·圆盾，公告的「次要·目标」不作为显示名。完成熔城钢铁赏金的 1 个钢铁精华与四款赋能是独立结算。

## PC 45.0.4 更新边界

[DE 官网 PC 正文](https://www.warframe.com/en/patch-notes/pc/45-0-4)确认全局异常递归调整回退，剧毒鞭笞与近战·侵染相关问题修复。霰弹·逆转独立重做。官网正文的满级门槛为 3 颗弹丸，与英文公开导出一致。论坛作者索引早先显示 6 颗，简中公开导出仍保留不同的效果和时长。网页以官网正文发布满级效果，原双语输入继续固定。PC 正文同时修复作乱的非房主轮次奖励、追杀小队未出现和熔城单独撤离带走全队。

霰弹·逆转的 [双语字段证据](../data/tau-arcanes.json)保存两个新版导出地址、整个文件和六档字段的指纹。英文导出从 0 级到满级依次需 8、7、6、5、4、3 颗弹丸，两分支的数值均为 150%、持续 5 秒。简中候选的两项效果名称、时长仍有旧字段残留，因此公开结构化值按英文导出，并与满级公告交叉校对。未整体替换武器和赋能导出锁定版本。

这是 12 月 10 日 PC 表快照下的首次核查记录：当时已逐张比对 27 张 Mod 的敌人清单，71 个敌人和 Mod 对应关系见固定表；另六条 Alliance Clotholyst 行当时无法由公告解释。45.0.4 公告确认影响 21 张 Mod，但 10 日表没有热修后的池内权重。该快照仅保留作版本历史，现行概率与来源以文末 12 月 16 日快照复核为准。

2026-12-17 复查 PC 45 首发和 45.0.4 两份正文。首发公告的七处可见内容变动都修正了腐蚀系列的英文 Mod 名称，已与词条名称一致，数值未变。45.0.4 改的是 Mod 清单标题与折叠呈现。只更新两份公告的指纹，掉落表和双语导出继续固定。

## 娜塔喀萨货单

[DE PC 45](https://www.warframe.com/en/patch-notes/pc/45-0-0)和[简中公告](https://forums.warframe.com/topic/1534725/)核对解锁门槛、星图入口和支付资源的大范围。[2026-12-16 商店实录](https://www.youtube.com/watch?v=mFuSZDESQSI&t=54s)核对七种每周货品、限额和各自的两种材料。Archgun Arcane Adapter 同时需要熔城的巢溺核心和佩里塔的提纯拉沙利。逐项时间戳见 [货单](../data/fornax-activities.json)，SDK 可从娜塔喀萨词条的 `reading.offers` 读取单项成本、限购类型和证据链接。

[荧尘实录](https://www.youtube.com/watch?v=mFuSZDESQSI&t=65s)与[赤毒实录](https://www.youtube.com/watch?v=mFuSZDESQSI&t=67s)各显示五份、每位玩家限购一次，条目保留单份数量和整包总数。两项未显示单品重置周期。价格是当期货单快照，本次未实测购买到账或之后的轮换。

## 熔城筹码的活动入口

[PC 45 正文](https://www.warframe.com/en/patch-notes/pc/45-0-0)与[简中公告](https://forums.warframe.com/topic/1534725/)分别核对波陶两种对局、环道两种筹码来源、三眼小丑的拾取与冷却。对局返还含本金。环道的 1,000 与 500 分别按拾取和击毁计，到站后入账。三眼小丑的 25,000 是抽中的可拾取金额，公告未给概率。牌桌筹码、波陶奖章与常驻任务原表独立。牌桌装饰的英文公告包含战甲，简中公告只点名漂泊者。公开说明采用两处都确认的漂泊者权限，是否能用战甲互动待核实实机。

三条活动按原有稳定筹码 ID 关联，两向链接延伸到三个据点、前注及对应玩法。[PC 45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3)分条核对对战提示、环道统计、三眼小丑的主机迁移和骑乘交互修复。

## 科研奖励、1999 日历与全能 Forma

[时光科研首发](https://www.warframe.com/en/patch-notes/pc/38-5-0)、[简中公告](https://forums.warframe.com/topic/1443074/)与[深层科研首发](https://www.warframe.com/en/patch-notes/pc/35-5-3)分别核对入场和两种资源。两项科研与衰退室共用每周搜寻脉冲，各用 2 个开启当周入口。5／10 点各抽白银，20／31 点各抽黄金，34 点抽钻石。PC 44.0.0 曾把传奇池推到 37 点，[PC 44.0.3](https://www.warframe.com/en/patch-notes/pc/44-0-3)恢复 34 点传奇池和 37 点资源奖励。时光科研的 28／37 点是 6／9 个贴纸芯片，深层科研同档是 20／50 荧尘。固定 12 月 10 日 [DE 原表](https://www.warframe.com/droptables)核对六池 61 行。界面显示的「钻石」对应原表 Legendary，各档概率独立列出。

全能 Forma 成品与配方按双语游戏 ID，普通 Forma 使用不同身份。成品虽然继承了导出中的 Codex 隐藏标记，但 [PC 38.5.2](https://www.warframe.com/en/patch-notes/pc/38-5-2)和[虚空余货公告](https://www.warframe.com/zh-hans/patch-notes/pc/39-0-0)明确公开发放成品。只按该 ID 例外收录，保留原始导出标记。研究白银、仲裁三轮及钢铁沉沦之地终层给蓝图；时光科研黄金与钻石、凝寒冰冠宝箱、虚空余货给成品。兼容用旧称「光环 Forma」搜索。[PC 38.5](https://www.warframe.com/en/patch-notes/pc/38-5-0)把日历奖励改为蓝图并改稀有度，没有给出具体概率。2026 [瘟疫之星的成品](https://forums.warframe.com/topic/1522892-operation-plague-star-returns-2026-concluded/)按已结束活动处理。

六个科研奖池之外，核对 7 条钢铁终层和 17 条虚空余货常规记录。虚空余货的头环是额外机会，不加入常规池。虚空余货的普通 Forma 成组发放两件。卡娅用 6 芯片换 200 荧尘及六人组 5 级门槛来自固定商人模块。各当周商店库存与奖励轨实际结算未在账号内操作。

## 三伏天与救赎者外观

[DE 2026 简中活动说明](https://www.warframe.com/zh-hans/news/dog-days-2026)与[官方论坛结束公告](https://forums.warframe.com/topic/1518944/)确认活动、日期与四个任务的娜卡珍珠。重玩第 4 个警报的 30 颗基础珍珠，和每次击杀 2 颗、助攻 1 颗的奖励分别记录。单次加成对照 [DE 2024 规则](https://www.warframe.com/en/news/kanikuly-2024)与[英文 Wiki 2026 活动记录](https://wiki.warframe.com/w/Dog_Days)。周末「愤怒的浮具」警报的 175 颗不加入主活动的重复结算。

救赎者深渊与烈焰外观各由一组独立的双语 ExportCustoms 游戏 ID 和描述指纹核对。早期旧价分别为 200 与 450 颗，[DE 2025 公告](https://forums.warframe.com/topic/1465469/?do=findComment&comment=13366682)调为各 225 颗。2026 款目金额采用同一期的英文 Wiki 货单。固定历史正文中，烈焰和深渊两个页面曾复用深海描述，校订台的跨页候选保留复核，公开词条按各自的游戏字段分开。2026 活动已结束，后续以每期活动公告和实际货单为准。

## 历史行动的赋能兑换

[活动构建模块](../tools/arcane_events.py)按游戏 ID 生成四个活动、三种新增货币和 30 个已有赋能的关联。猩红之矛和奥影之毒核对 DE 活动公告及固定 Vendors 模块，保留 PC 档期。合成兽像的悲鸣按 [DE 结案](https://forums.warframe.com/topic/1375452-operation-gargoyles-cry-has-concluded/page/7/)区分任务结束与商店关门。赋能·复原及赋能·抗毒按 [活动 Wiki 货单](https://wiki.warframe.com/w/Operation%3A_Gargoyle%27s_Cry#Grotesque_Splinters_Rewards)和[同期攻略](https://progametalk.com/warframes/operation-gargoyles-cry-event/)记录 5 个怪异碎片，来源栏也保留物品页标 3 的差异。

兽之腹从 [2025 复刻调价记录](https://www.reddit.com/r/Warframe/comments/1ijasjj/operation_belly_of_the_beast_returns_live_now/)核对首期与首次复刻价格，从 [2026 活动货单](https://warplantool.com/activities/belly-of-the-beast)核对第二次复刻的逐项价格，并用 [DE 2026 简中公告](https://www.warframe.com/zh-hans/news/torna-loperazione-belly-of-the-beast)核对商品范围、氏族商店与每种每位玩家限购 42。将来增加档期时，先查当期名单和价格，再增加独立年份记录。

## 安魂遗物与钢铁守望

组合枪货单按固定中英游戏导出的完整 ID 对齐部件，再检查固定 Vendors 模块的蓝图、集团等级、价格和数量。固定双语配方的 resultType 必须唯一对应每个成品部件，生成单独的蓝图 ID，并保留原有部件 ID 和货单 item。配方材料逐项以游戏 ID 对照固定双语资源导出和既有材料词条，核对名称与正整数数量，保留现金、时间及源链接。主要武器四个握把对照英文 Wiki 商人货单及 DE 公告，固定模块缺少其中三个，保留差异提示。稳击须与固定模块共同核验。游戏本地化名称作为术语依据，分类名称「枪膛」「握把」「填弹器」参照中文 Wiki，尚需国际服客户端界面复核。部件原始 attributes 保持兼容，用户可读的主要或次要栏位由握把的 weaponSlot 标明。

组合枪材料中 20 种可精炼资源的成品与配方按 resultType 游戏 ID 唯一绑定，输出数量和可重复使用标记由固定中英配方确认。矿商货单要求名称、产出数量和唯一商品行一致，并单列集团等级与声望价格。配方输入材料关联固定资源 ID 和名称。

另有 20 种鱼类材料登记在 [DE 描述核对表](../data/kitgun-fish-sources.json)，按资源游戏 ID 固定中英名称和两份描述指纹。构建时任一描述变化即停止并要求重新审核地点、天气、鱼点和其他途径，不推导掉率。多目鳗的鱼点细节以同版英文描述为依据。

其余 12 种材料登记在[野外来源核对表](../data/kitgun-wild-sources.json)。DE 双语资源描述按游戏 ID 和指纹锁定，植物、容器和隔离库拾取的细节另引用 Wiki。奥布山谷及魔胎之境赏金原表按物品键、完整入口、阶段和数量保留 75 行，构建时核验行数与指纹。原表 A/B/C 为赏金奖励池轮换，不作为同一任务中连续阶段的 A/B/C 轮。其他任务、动态活动及容器概率不在此批原表行中，未将这些来源合并或外推。

[更新 42 的安魂遗物说明](https://www.warframe.com/en/patch-notes/pc/42-0-0)和[简中直播总结](https://www.warframe.com/zh-hans/news/devstream-193)确认永恒遗物的八项等奖励，以及旧安魂 I 至 IV 转由 Palladino 兑换。旧遗物的 96 条开启记录保留原表位置、游戏 ID、数量及精炼档。当前永恒遗物的赤毒虹吸器与赤毒洪潮各有一条结算记录，概率分别是 50% 和 100%。

永恒遗物的八种安魂 Mod 由同版双语导出的奖励游戏 ID 核对。DE 公告确认等权，公开掉落表八行各写 9.50%，不足完整概率总和。公开版单独保留原表八行及 76.00% 总和，等待完整表或实机证据。安魂通牒的 25% 来自 [30.5 官方说明](https://www.warframe.com/en/patch-notes/pc/30-5-0)，作用于处置本人的玄骸或姐妹。Palladino 价格核对固定 Vendors 模块及[商店资料](https://wiki.warframe.com/w/Palladino#Wares)，旧遗物限购 10 枚与通牒限购 1 份分别按周记录。

## 荣誉称号

[称号登记](../data/honoria.json)使用站内稳定 ID。装备步骤对照 [DE PC 41 简中说明](https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0)的「荣誉称号」。七个已点名称号和《Tau》系列任务奖励对照 [DE PC 45 英文公告](https://www.warframe.com/en/patch-notes/pc/45-0-0)的「NEW HONORIA」与 [DE PC 45 简中公告](https://forums.warframe.com/topic/1534725/)的「全新荣誉称号」。维亚坦所属据点以两种公告的商人章节为准，使用「万生巢 90-BF」。

已有四个称号可查具体声望商人，一个可查解锁条件，两个可查购买位置。候选 `Honorias-data` 补充了「佩里塔昆虫学家」可能的等级和费用，以及另一称号可能的声望等级来源。公开字段目前取自 DE 公告。要加入精确费用、集团等级或其他未公开列明的解锁条件，先核对对应版本的游戏面板、官方说明或可定位到原始出处的证据。若后续公告提到价格、兑换限制或新途径，按同一个站内 ID 补充并复验关联页和消费者。

### 《旧日和平》公开商店货单

[英文公告](https://www.warframe.com/en/patch-notes/pc/41-0-0)与[简中公告](https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0)列出的 44 个罗瑟称号、5 个学派先锋称号可逐项查询。[对照表](../data/honoria-old-peace.json)记录原公告位置、稳定称号 ID 及材料 ID。构建分别对照固定的 Honorias 与 Vendors 模块。大手笔、一掷千金、挥金如土按英文公告和商人货单取 100,000、1,000,000、2,500,000 现金。男家主在简中公告误复用了女家主的名称与货币，现用 [Warplan 简中条目](https://warplantool.com/zh/decorate/patriarch-honoria)复查名称，付款项由英文公告、商人货单及游戏资源 ID 共同确认。五个称号的前后位置在英文公告与固定模块之间有分歧，词条保留两方字段，等待游戏预览确认。

Tau 的「佩里塔昆虫学家」仍沿用公告确认的商人和货币，补记公告展示的后缀位置。镜像新增的 5,000 声望、5 级门槛和 Blood in the Sand 授予条件等待同版接取或标题授予画面。镜像另两处变化仅为素材文件名。

## 始源钢铁之路与钢铁精华

[PC 38.5.3](https://www.warframe.com/en/patch-notes/pc/38-5-3)与 [39.1](https://www.warframe.com/zh-hans/patch-notes/pc/39-1-0)分别核对始源星图解锁范围与 Teshin 的缺项提示。双衍和 Tau 进入条件独立维护。每日警报按 30.5 的每场奖励、35.5 的区域扩展以及 45 的 Tau 入口分别核对。[PC 43.0.6](https://www.warframe.com/en/patch-notes/pc/43-0-6)把钢铁航道星舰的钢铁精华改为成功结算固定发放 2 个。击败六个追随者或五位霍克拉兄弟的拾取独立保留 DE 原表位置。Teshin 的常见商品金额使用固定商人模块，对照 [DE 32.3](https://www.warframe.com/en/patch-notes/pc/32-3-0) 限购及 [30.5](https://www.warframe.com/en/patch-notes/pc/30-5-0) 的每周商品条件。

## 护盾保险

「护盾保险」的常规时长、催化护盾与腐朽龙钥的变化来自 [DE PC 更新 34](https://www.warframe.com/en/patch-notes/pc/34-0-0)的护盾调整章节。国际服术语核对 [DE 简中开发直播总结](https://www.warframe.com/zh-hans/news/devstream-173-overview)，满级名称和描述同时对照锁定的双语升级导出。固定旧稿中「恢复任意护盾后都能获得 1.33 秒」的说法留作待复核。官方例子区分破盾前实际护盾和最大护盾，其中 1.33 秒对应催化护盾装备后从满值被打空。

## 布鲁图斯扬升

玩法、姐妹信标与微粒对照 [DE PC 更新 36](https://www.warframe.com/en/patch-notes/pc/36-0-0)和 [DE 简中说明](https://forums.warframe.com/topic/1400331-%E6%9B%B4%E6%96%B0-360%EF%BC%9A%E3%80%8Ajade-%E4%B9%8B%E5%BD%B1%E3%80%8B/)。从 [DE 掉落表](https://www.warframe.com/droptables)读取三个入口。布鲁图斯任务结算列 15 行，含 Jade 三张部件蓝图与三张武器蓝图。任务中的帕尔沃斯姐妹按普通和钢铁之路分开，保留 33% 与 100% 的池触发率，以及池内的五条 20%。这三个入口的概率各有独立口径。

残存微粒与不稳定微粒使用不同的双语游戏 ID。常规兑换在漂泊者营地，活动复开时以当期公告为准。历史索引仍保留大小写不同的 `Arcane fortifier` 和 `Arcane Fortifier`。现行查询使用已核实的小写标题跳转作为次要·筑垒的别名依据。历史空白修订仍按其原有 ID 读取。

普通难度的通关残存微粒数量需继续核对。PC 36 首发公告记为 11–13 个，历史 Wiki 的残存微粒修订写作 11–14 个。实时 DE 掉落表只列布鲁图斯随机结算项，这份固定任务奖励数量应查当前国际服 PC 的普通任务结算，并与姐妹击败奖励分开。公开词条目前只写该途径会结算微粒。

## 天王星比邻星域前哨战

[DE PC 更新 43](https://www.warframe.com/en/patch-notes/pc/43-0-0)与 [DE 简中说明](https://forums.warframe.com/topic/1509594-%E6%9B%B4%E6%96%B0-43%EF%BC%9A%E3%80%8Ajade-%E4%B9%8B%E5%BD%B1%EF%BC%9A%E4%BC%97%E6%98%9F%E3%80%8B/)确认双节点、进入方式、天赋币和渡界之塔的兑换。其中赤毒女巫号对应翠绿天赋和骄傲蓝图，火山石天使号对应猩红天赋和愤怒蓝图。两个任务分别有七条常规蓝图原表记录与四条额外赋能记录，均按独立入口返回。Sirius & Orion 主蓝图的两个 14.29% 原表记录仍列在附注，等待对应结算证据。

铸造所读者可从 Sirius & Orion 到渡界之塔或两个前哨战，从武器页可回到对应节点。天赋条目使用不同游戏 ID。固定任务奖励数量与射击目标的额外天赋分开。[英文 Wiki 商人清单](https://wiki.warframe.com/w/Hunhow)及 [Sirius & Orion 首发攻略](https://www.shacknews.com/article/149691/how-to-get-sirius-and-orion-in-warframe)共同记录主蓝图 275、三个部件各 90，两币等价，每张任选其一。[商店录像 10:54](https://www.youtube.com/watch?v=cGazh1M1ml4&t=654s)能看到两个主蓝图商品项，价格被已拥有标记遮住。系列任务送主蓝图，只缺三个部件时需 270 个天赋。核对商店价格时沿用两个支付项分别确认的口径。

按同版简中 ExportCustoms ID 绑定嗜血头环和凯圣头环，分别回到赤毒女巫号与火山石天使号。官方 43 双语公告确认藏在两舰的密室。公开攻略录像分别展示 5 台控制台与 7 个绿色全息目标，完成后在密室领取。实际限时及多人重置触发条件仍需单独测，条目不报具体秒数。

## 至日广场舞台防御

[DE PC 38.5 英文](https://www.warframe.com/en/patch-notes/pc/38-5-0)及[简中说明](https://forums.warframe.com/topic/1443074/)核对任务入口、六人组 4 级门槛、普通与赏金入口及每 3 波按 A、A、B、C 结算。至日广场地图使用 SolNode858、律动心弦使用资源原始键，Temple 和暴乱-848 通过稳定物品 ID 连回任务。DE 原表的 24 条现行蓝图按轮次各列 8 张，每张概率为 0.97%、1.98%、4.23%。2025 年录像的说明栏和英文 Wiki 检索结果仍见 4.58% C 池，现版包按 DE 原表。炽蛇军尖啸者只使用独立敌人掉落表，100% 入池，池内八种赋能各 12.50%。

弗莱尔词条以 DE 公告确定商店入口与 4 级开放，以固定商人模块和[公开商店实录](https://www.youtube.com/watch?v=AnkkzHkAClM&t=92s)的商品价交叉核对。录像的 Temple 机体显示为已拥有，其 65 个价格另由固定模块和英文 Wiki 对照。固定商人模块的 Prereq 与官方 4 级开放口径不同，保留源数据字段，不直接据此把页面门槛改为 5 级。律动心弦按轮次发放，首发公告、旧录像推算和 Wiki 数量范围的统计口径有差异。同版普通及钢铁之路的独立结算样本仍缺，词条只写明确获取入口和资源加成修正。英文官站新增跟踪 38.5.0、38.5.1、38.5.6；对应简中首发从人工核验的 DE 论坛公告取词，官站 zh-hans URL 当前返回英文。

## 终幕武器、活体心肌细胞和杀毒赏金

[终幕武器实现](../tools/coda.py)按稳定游戏 ID 同时核对英文、简中导出和固定版本的埃莉诺商品表。A、B 批来自 DE PC 38.5.0 与 42.0.0。横痃重炮随 42.0.0 加入 B 批。检查所有武器均消耗 10 个活体心肌细胞、精通要求 17。常规轮换与游戏面板的当前货单分开。首发公告含基础消灭奖励，联机额外奖励单独采用 38.5.7。防病毒科腐者赏金的杀毒 Mod 使用 DE 原表六人组 115–120 最终阶段，同名的歼灭完成与储藏箱保留独立来源。

## 佩里塔外观与敌对阵营

[佩里塔词条](../tools/perita_resources.py)采用 DE PC 45.0.0 公告确认的八件达扎纳武器外观与双语公开导出的游戏 ID。奈雷诗酋长提供兑换，卡图拉斯特提供称号等其他商品。晋升录像确认五级可选的曲翼枪械和战刃外观。各件外观随集团等级解锁，具体价格和等级以游戏面板为准。污沼派达扎纳词条使用对照过的简中公告和阵营主键，关联佩里塔与同阵营单位。镜像中的外观和阵营图标文件名发生过变化，当前词条使用游戏身份和文字证据。

## 任务轮次和术语

准备好历史库、章节库和同版中英导出后，运行 `python tools/verify_rotations.py`。本机的 `.local/desk-review/rotation-evidence.json` 记录 8 篇资料的 13 个章节定位和指纹。逐项核对由人完成，程序检查来源是否漂移、v3 与 v4 是否一致，并独立解析中断的四行四列。不要把指纹复算当作新版本机制认证。

| 页面与固定版本 | 复核位置及边界 |
| --- | --- |
| [中断](https://wiki.warframe.com/w/Disruption?oldid=2758698#Rewards) | 机制和奖励。先按轮数选行，再按成功守住的导管数选列。表头、末行的加号、单元格有变化时重新核对 |
| [生存](https://wiki.warframe.com/w/Survival?oldid=2760468#Security_Bypass) | 安保速通装置及奖励。计时与现实时间分开 |
| [防御](https://wiki.warframe.com/w/Defense?oldid=2730045#Rewards) | 普通防御结算间隔及失败后果。固定波数任务另计 |
| [挖掘](https://wiki.warframe.com/w/Excavation?oldid=2758682#Rewards) | 机制和奖励。完成台数、永冻晶矿数量、遗物开启条件分开。材料名称核对 ExportResources 中的 `/Lotus/Types/Items/MiscItems/Cryotic` |
| [拦截](https://wiki.warframe.com/w/Interception?oldid=2654932#Mechanics) | 机制和奖励。控制进度满后还有清敌阶段 |
| [间谍](https://wiki.warframe.com/w/Spy?oldid=2758694#Affinity) | 机制、经验章节中关于奖励顺序的说明。按成功取得的数据份数判断 |
| [虚空裂缝](https://wiki.warframe.com/w/Void_Fissure?oldid=2759896#Gameplay) · [能量电池](https://wiki.warframe.com/w/Power_Cell?oldid=2657010) | 分别核对玩法章节和开头的挖掘说明 |

普通生存的控制台和计时见 [PC 42](https://www.warframe.com/en/patch-notes/pc/42-0-0) 与 [DE 简中更新 42](https://forums.warframe.com/topic/1497703-%E6%9B%B4%E6%96%B0-42%EF%BC%9A%E3%80%8A%E7%BB%98%E5%BD%B1%E8%80%85%E3%80%8B/)。熔城生存的交付对象见 [PC 45](https://www.warframe.com/en/patch-notes/pc/45-0-0) 与 [DE 简中更新 45](https://forums.warframe.com/topic/1534725-%E6%9B%B4%E6%96%B0-45%EF%BC%9A%E3%80%8Atau%E3%80%8B/)。英文公告在维护清单中比对，论坛简中帖仅人工核对术语。文章更新时逐项复核来源和适用场景。

在回环服务运行 `node tests/rotations-preview.mjs`，检查 14 篇攻略、Tau 分池、同名选择、关联和前进返回。首次运行先安装与其他浏览器检查相同的 Playwright 环境。

新增的元素转换、仲裁、叛逃、镜像防御与扎里曼虚空覆涌沿用 v4 的 reading 和 links。维护位置为 [任务说明](../data/mission-notes.json)。每项登记官方原表章节与完整入口名、证据链接、别名和相关文章。构建时逐入口验证 A、B、C 奖励池，仲裁按动态地点奖励核对。攻略给出达成条件，概率只取自对应的 DE 原表。核对时也应检查各部件是否跨轮次掉落，如 Harrow 系统蓝图在三个普通叛逃节点均同时出现在 B、C 池。

镜像防御以两端目标各防守一次为结算条件。英文 Wiki 机制与奖励章节对用时的表述有差异，当前省略固定分钟数的说明。虚空覆涌的未限定查询同时列出扎里曼与熔城的候选，涂沃主厅和熔城的地图、任务和奖励仍各归其入口。浏览器检查也覆盖这五个词条、来源标签和同名选择。

[PC 45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3) 已在来源观察清单中。黑产计数在 [DE 简中公告](https://forums.warframe.com/topic/1538528/) 写为「已协助区域」，对应已完成轮次。结合既有黑产奖励证据，普通星图数到第 4 轮即首次结算 C，仍要区分跨据点赏金。作乱机制与奖励按英文 Wiki 固定修订 [2834582](https://wiki.warframe.com/w/Mayhem?oldid=2834582) 复核：累计每 100,000 破坏价值结算一次，轮次为 A-A-B-C；首次到 100,000 同时开放撤离，继续后每再累计 100,000 结算下一轮。每 20,000 触发的追杀小队与区域进度不等同于奖励轮次。PC 45.0.3 明确轮次没有固定计时、波次或预设时长，完成速度取决于击杀与破坏。Wiki 的概率表标为过时，奖励概率只取 DE 官方 PC 掉落表。

熔城、作乱与熔城赏金的已知问题按确认时的 PC 版本展示，分别涉及单人撤离触发全队撤离、作乱非房主无法带走轮次奖励、个别熔城赏金不生成敌人。更新 PC 热修时查看 [DE 现行问题清单](https://forums.warframe.com/topic/1534579-known-issues-tau/) 及热修说明，分别复核三项是否修复。概率仍按 DE 掉落表，已知问题不进入奖励池。

佩里塔珍稀标本由 `tools/perita_resources.py` 把六个 DE 游戏 ID 和双语名称对应到 [DE 发售公告](https://www.warframe.com/en/patch-notes/pc/45-0-0) 的声望数。固定掉落表有 37 条任务结算和 6 条击杀池记录，指纹校验不依赖表块排列。[PC 45.0.2](https://www.warframe.com/en/patch-notes/pc/45-0-2) 已明确钢铁之路击杀远古重击者固定获得拉沙利胡蜂。未标难度的原表击杀行继续按原样公开，普通难度的实际分布需实机或新官方记录确认。更新时分别核对任务、难度、击杀、地面拾取和兑换，尤其区分同名物品的基础导出记录。公开表不推算公告缺少的兑换成本、刷新时间或敌人掉落概率。

佩里塔解锁顺序另有版本冲突：[DE 简中 45.0.2 热修](https://forums.warframe.com/topic/1536391-%E3%80%8Atau%E3%80%8B%EF%BC%9A%E7%83%AD%E4%BF%AE-4502-45021/)明确修复了完成橄榄石后卵石未解锁的问题，并说明旧行为只有绿洲枢纽开放、需先访问枢纽；[英文 Wiki Perita 修订 2833518](https://wiki.warframe.com/w/Perita?oldid=2833518)仍将绿洲访问列在橄榄石与卵石之间。当前候选依据官方热修记录：卵石在完成橄榄石后解锁，绿洲是枢纽，不是额外任务节点或卵石前置。英文 Wiki 修订只作变更监视和差异记录。45.0.3（12 月 15 日）及 45.0.4（12 月 16 日）均未记载撤销这条修复；没有声称已在游戏客户端实测。六个任务节点名称以 DE 国际服 PC `ExportRegions` 固定 ID 与同版中英名称核对。

首次进入世界播种器绿洲还需完成佩里塔歼灭，按 DE PC 45 英文及简中首发说明核对。裂刃部落五级晋升对照[玩家录像的晋升确认框](https://www.youtube.com/watch?v=Um56Kd0k1EA&t=8s)。四级声望达到 99,000 是晋升门槛，贡品为 200,000 位元币、75 份提纯拉沙利和六种珍稀标本各 1 份。位元币是熔城与佩里塔显示的现金名称，以 [DE 简中首发公告](https://forums.warframe.com/topic/1534725/)为准。晋升录像未覆盖较低等级的贡品或佩里塔昆虫学家的兑换门槛，继续单独复核。

[Tau Mod 清单](../data/tau-mods.json)按 27 个稳定游戏 ID 锁定名称、装备槽、满级双语效果和 77 条当前敌人掉落行。21 张受 PC 45.0.4 影响的 Mod 已全部按 12 月 16 日官方表更新，其中 58 条来源行相较 10 日快照变化；另六张战甲、光环与灭骸之刃 Mod 保留 19 条当前记录。重命名以 [PC 45.0.2 公告](https://www.warframe.com/en/patch-notes/pc/45-0-2) 为准。敌人 Mod 池触发率与单卡池内权重分开列示。Alliance Clotholyst 的六条当前行由 Update 45 所列的 90-BF 第五项据点挑战支援装备召唤，不能解释为常规自然出场。当前游戏导出未提供 Alliance Clotholyst 与 Kuva Bailiff 的可链接单位 ID；页面仍保留官方表英文来源名和可确认的来源条件，不伪造实体链接。

2026 年 12 月 16 日更新的 [DE 现行问题清单](https://forums.warframe.com/topic/1534579-known-issues-tau/)新增剧毒鞭笞、佩里塔暴怒突进与回避恢复的已知问题。Yareli 的 Tau 落地卡住和非房主每次射击只触发一次 Tau 或组合异常在同一清单。按受影响词条显示版本说明。暴怒突进的佩里塔位置误判与已登记在修复栏的双持卡死须分别追踪。新热修检查当前与已修复两栏，避免旧说明继续出现在现行玩法中。

## 熔城赏金据点和赋能商人

[PC 45 公告](https://www.warframe.com/en/patch-notes/pc/45-0-0)列出三处接取地点及每处四种可接模式。三张据点卡分别用已固定 DE 原表所对应的 Brysko 部件核对。可接模式是据点能力范围，当前生效的任务和难度档位以接取面板为准。跨据点任务以接取点区别部件。[长者锈园接取画面](https://media.itemlevel.net/wp-content/uploads/2026/12/10124235/05-warframe-brysko-mantanimax-chassis-reward.jpg)与 [45.0.3 公告](https://www.warframe.com/en/patch-notes/pc/45-0-3)共同支持发布人 Mantanimax 的用名。

[系列任务实录 09:45](https://www.youtube.com/watch?v=_7IpaY1gHTo&t=585s)可核实剧情阶段的赏金和跨点结算。该录像处于《Tau》任务内，不能用于常驻普通四档映射。[45.0.2 公告](https://www.warframe.com/en/patch-notes/pc/45-0-2)确认此前剧情筹码花掉后仍可用波陶牌局赚回，并限制了部分剧情商人。攻略提示归入 Tau 入门，部件概率仍从常驻接取面板与 DE 原表核对。

[Helamek 货单录像 00:56](https://www.youtube.com/watch?v=KymEjZkfEzA&t=56s)可核对兑换人及四种赋能。录像为已拥有状态，价格和等级未显示。[社区攻略](https://progametalk.com/warframe/elder-rustgarden-npc-guide/)列每份 5,000 声望，保留为后续核价线索。PC 世界状态中的熔城联盟无赏金档位字段。后续热修重新核对名字、货单和赏金档位，钢铁赏金的固定附奖与声望兑换分开记录。

## Tau 赋能与热修效果

在 [Tau 赋能配置](../data/tau-arcanes.json) 逐项记录这次正式公布的 13 件赋能。游戏 ID 与同一份 DE 英文、简中导出绑定，六档效果保留双语指纹。构建时只为逐项核对过的公开赋能生成卡片。导出的可见性标志不能证明已发布，另查 [PC 45](https://www.warframe.com/en/patch-notes/pc/45-0-0) 的列表和获取机制。

普通佩里塔按节点及奖励池核对，霍克拉兄弟记录按敌人分别核对。熔城钢铁之路赏金和长者锈园兑换来自官方公告，当前固定掉落表没有这四件赋能的独立条目，因此不填写单项概率或兑换价格。每件赋能沿用 reading 和 links。两种来源、两个难度的固定奖励以及概率各自解释。

[PC 45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3) 确认赋能·切除修复后的每秒生命恢复为 2% 至 12%，持续时间仍按游戏导出。简中导出里的触发图标与切割文字不一致，类型结合英文和公告核对。霰弹·逆转的满级说明带本次热修版本，[DE 后续公告](https://forums.warframe.com/topic/1538614/)只作为改动预告。赋能·积蓄照录官方所列上限值，基础能量是否计入仍待独立实测。下次更新先核对这三项及围剿、战术箭袋、磁吸力场、石榴石固定材料。

2026 年 12 月 17 日新发现两种语言的 RelicArcane 与 Weapons 导出变动。霰弹·逆转英文六档改为 150% 暴击几率或暴击伤害、5 秒。简中六档仍描述非弱点触发几率或弱点伤害、4 秒，只将数值改为 150%。两种语言的武器导出另有同一批 180 个 ID 的伤害数组变动，包含非武器部件及超大占位样数值。公开掉落表不变，该次观测的 PC 最新目录为 45.0.3。两种语言的候选分别留存，之后以正式热修为准。

在回环预览执行 `node tests/arcane-preview.mjs`，检查中文、英文、旧名别名、关联阅读、回退操作以及已发布效果和预告出处。浏览器报告和截图按 v4 版本存入本机 .local/desk-review，便于比较版本。发布前按固定提交验证 Python 和 JavaScript 读取相同的 summary、reading 和游戏 ID。

[常用赋能配置](../data/reviewed-arcanes.json)另登记 120 件赋能。[兑换赋能配置](../data/vendor-arcanes.json)登记 38 件常驻商人及 2 件历史活动赋能。构建时核对两种语言的游戏 ID、名称与等级指纹，复核固定 Arcane 模块的内部 ID、类别和档数，再以固定 Vendors 模块验证唯一商品行、币种、门槛、价格及数量。若固定 DE 原表新增同名奖励行，构建会要求复核。瘟疫之星日期和活动名单查 DE 公告。2020 年 [DE 开发公告](https://forums.warframe.com/topic/1171232-2020%E2%80%99s-first-mainline-review-revise-refresh/?comment=11391905&do=findComment)将 Arcane Defense、Arcane Detoxifier、Arcane Liquid、Arcane Protection、Arcane Shield、Arcane Survival、Arcane Temperance 标为未发布。上述名称仍见于固定导出，但当期掉落表和商人模块均无获取记录，公开查询暂未建立物品词条。四个同名的赋能·坚定监听器另属无等级的内部对象。每条同时固定中英全部等级（通常六档，残差组合枪四档）序列和全部匹配 DE 奖励行的指纹，包括原表区块、行位置、轮次、触发率与池内概率。已核对追随者、平原夜灵、航道星舰 C 轮、扎里曼、Nokko、镜像防御、扬升、时光科研、深层科研和沉沦之地等入口。夜灵捕获的 Special 行与普通击败行分开。无尽回廊的档位、任务轮次、科研奖励级别以及沉沦之地的狱层分别保留。

正直·突波、熔炉、尖刺和特洛伊分别按游戏 ID 核对：满级卡面为 98%，四个英文 Wiki 条目均将实际单项转换率列为 96%。[DE 更新 28.3](https://forums.warframe.com/topic/1212935-derelict-shift-update-2830/) 说明转换上限为 98%，不等同于逐件实测。页面分别标明出处；多种转换赋能同时装备另有计算规则。本次未在当前国际服客户端实测，维护时应复查四个词条的 Notes 与版本。

复核时重点查实际效果对象。赋能·冰冷对应火焰异常，赋能·温暖对应冰冻异常，赋能·复原对应辐射异常。壁垒的回满护盾有冷却，神盾的效果持续一段时间。近战·刃影按一阶暴击触发。近战·渐强通常只为执行处决的武器累计初始连击。灭骸之刃的处决是例外，见 [PC 38.5.3](https://www.warframe.com/en/patch-notes/pc/38-5-3)。对沉沦之地的六条新增说明逐项核对条件、数值上限、作用范围和禁用条件。第 6 与 13 狱层共用一个 DE 掉落表记录。第 20 狱层的三份同种赋能按 [PC 41](https://www.warframe.com/en/patch-notes/pc/41-0-0) 说明记录。赋能·坚定绑定 NoCostCastChanceOnCast，四个无等级且从资料库隐藏的同名技能监听器不作为掉落物。火山石天使号与赤毒女巫号的附加池按 [PC 43](https://www.warframe.com/en/patch-notes/pc/43-0-0) 与 DE 掉落表核对，任务固定交付一件随机赋能，两节点的单件池内记录均为 25%。隔离库和附加赏金按各自轮次与任务阶段列示。双衍王境分别记静态地穴支线池、无尽回廊每周进度档位及第 11 档起的重复奖励。言录使的机遇 9 级门槛与苦栓价格另列，价格和夜帽、Yonta 兑换参照固定的 Vendors 模块。深矿赏金的 B、C 轮按实际难度读取。[PC 39](https://www.warframe.com/zh-hans/patch-notes/pc/39-0-0) 公布的钢铁之路沃尔八件赋能是刺杀任务结算奖励。原表快照没有这组单件概率，页面仅显示固定给一件随机赋能。

无情、死首、熟练各有主要和次要两个独立的游戏 ID。按种类查询会提供同名候选。曲翼枪械在解锁后可安装相应类型，规则见 [PC 更新 40](https://forums.warframe.com/topic/1470951/)。满级额外复活只在英文与简中导出均列出时显示，同一效果在原字段重复出现时只写一次。蜕化·重塑的 1 点初始耗能在英文原句用 each 表达，简中显式写 1。近战·侵染的范围和持续时间在双语原句中的顺序不同，两项按实际对象各自核对。

## 同伴连结 Mod

[更新 34](https://www.warframe.com/en/patch-notes/pc/34-0-0)首次公布同伴连结系列。当前路线以固定 [Vendors-data](https://wiki.warframe.com/w/Module:Vendors/data) 的价格、等级、数量和商人关联校验，三家货单分别为希图斯 5 张、福尔图娜 5 张、殁世幽都 4 张。多种连结在首发 PC 公告列入殁世幽都，固定货单与[对应词条](https://wiki.warframe.com/w/Manifold_Bond)均列希图斯。空中连结对照原公告和现版卡，35% 是冰冻异常触发几率。坚韧连结现版双语卡面是最终倍率加 1.2×，首发公告记载的数值仅供查旧版本。未逐条实机购买。莱卡对双影连结的装备兼容及与其他同伴的叠加行为仍待现版配装复验。

## 冰封羁绊

[DE PC 44.1.0](https://www.warframe.com/en/patch-notes/pc/44-1-0) 和对应简中公告用于核对青春峰顶的入口、冰珠铃、通关保底及两种钥匙。投票规则按 [44.1.1](https://www.warframe.com/en/patch-notes/pc/44-1-1)。裂罅熔接器以双语 ExportResources 游戏 ID 对照，入场时不把可选支线当作保底条件。按 [DE 官方掉落表](https://www.warframe.com/droptables) 分别绑定 `The Icebind: Crested Frozen Chests` 和 `The Icebind: Frozen Chests`。每个原表入口 16 行，A 栏是额外奖励，B 栏是赤毒，保留原始字段和行号以供回查，页面用「额外奖励」「赤毒奖励」显示。保底熔接器另写在完成条件，既不并入宝箱抽取池，也不借用表内两栏添加轮次条件。裂罅转换器的中央宝箱概率直接复用同一奖励行。Palladino 与研究 Dante 的兑换价锁定商人模块，Palladino 的每周限额由 DE 42 公告确认；夜灵捕获奖励取英文 Wiki 证据。

## 裂罅倾向性与弹药效率

当前条目以 [PC 44.1.3](https://www.warframe.com/en/patch-notes/pc/44-1-3) 为准：武器各自的裂罅倾向性已取消，旧系统 1.2 仅用于说明统一倍率。循环时的属性锁定与裂罅熔接分别追溯 [PC 44.0.0](https://www.warframe.com/en/patch-notes/pc/44-0-0) 和 [PC 44.1.0](https://www.warframe.com/en/patch-notes/pc/44-1-0)。效率类加成上限为 75%，明确授予无限弹药的增益仍按自身条件处理。历史卡面或模板有 100% 以上的效率字段时保留其版本语境，核对是否改为无限弹药或下调，避免把历史字符串当当前上限。

## 异常状态连锁与死亡爆炸

[PC 44.1.3](https://www.warframe.com/en/patch-notes/pc/44-1-3)对七项死亡爆炸与元素弹药的联动作了修正，酸性弹药半径由 15 米调至 10 米。七张 Mod 的现有卡面效果锁双语导出的完整游戏 ID、适用对象和满级字段。[PC 45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3)的异常触发全局规则另查，[DE 后续公告](https://forums.warframe.com/topic/1538614-psa-changes-to-shotgun-chipflip-recursive-change-revert-and-more-coming-in-our-next-hotfixes/)提出回退这次全局规则及重做霰弹·逆转。收到后续热修时，分别核对全局规则、赋能实际卡面和 44.1.3 的独立 Mod 改动。热磁弹药的卡面将 40% 最大生命值项列在 80 点磁力伤害之后；社区资料将该项列为爆炸伤害，仍需当前版实机分别核对两项伤害类型。

## 航道星舰残骸

准备好与历史快照同版的章节库、校订队列和 DE 数据库后，运行 `python tools/verify_wreckage.py`。仅在本机写出 `.local/desk-review/wreckage.json`。当前检查 13 页、117 个物品 ID。按物品全名与明确的 MK 档位对应 DE 原表拼写。未涵盖所有航道星舰物品，也不更新任何玩家页面或批准译文。

每个物品保留原始区块、行号、等级段、触发概率及池内概率。只在对照历史说法时，用十进制数将同一行的触发概率与池内概率相乘，不合并不同等级或区块。按原表显示精度做精确比较。英文资料中的敌人名称只使用列出的单复数映射，普通单位与精英单位分开。地区仅检查对应地区是否存在该物品的前哨战记录，不能推断每个节点都能获得该物品。

- `consistent` 表示该敌人和物品匹配到的行均与历史百分比一致，不证明所有等级均会掉落。
- `partial` 表示只与其中一部分记录相符，需要补充等级或条件。
- `different` 表示找到相同来源，但按显示精度没有一条匹配，需查版本及精度。
- `missing` 表示在这份表里找不到同名来源，不自动改为精英单位。

## 本地解析和单页修订

```sh
python -m pip install --only-binary=:all: --target .local/lingua mwparserfromhell==0.7.2
python tools/passages.py
python tools/align.py
```

passages.sqlite 按页面号、修订和章节序号保存原始段、文字摘取、模板名称、链接、表格数和段落指纹。检查每页所有原始段按顺序拼回后的文本与输入完全相同。JSON 页面单独解析。段落库只呈现静态文字，不执行模板、Lua、脚本或远程资源。`html_table` 与 `html_table_row` 另外保留表格原文、嵌套父级、行序及每格的原始/静态文字；单元格合并和模板展开仍须对照原文。普通 `plain` 中的表格行标记为 `〔表格行〕`，不当作叙述句。当前锁定的 2026-04-09 历史快照含 5,249 个表格标签/结构记录、55,526 行；此计数只说明本地解析，不表示表格已译或当前 Wiki 已覆盖。简单等宽表格有本地阅读视图。英文正文中的通用标签只帮助理解语境。

parallel.sqlite 按精确英文整行匹配同一游戏 ID 的 DE 中英说明。英文不一致、候选译文不唯一、数字不同或含动态占位符则跳过。记录保留候选 ID、章节和签名。换库后重建，旧版匹配不能在新章节复用。

本机阅读页把每个 RelicPage 历史标题关联到对应的 DE 开启奖励。数据分属不同日期，不能用开启奖励断言遗物当前可获取。当地资料表共有 841 组名称、3,358 个精炼表和 20,150 条记录。无编号 Requiem Relic 仅按自己的来源展示，不并入任何编号。前纪 D1 同档的两个 Forma ×2 槽位保留独立概率。安魂永恒只展示已列出的 8 行，不对剩余概率进行归一化。本地阅读补充不计入 v4 的公开正文。

收到有来源记录的本地单页修订文件后运行 `python tools/revisions.py 路径.json`。目前支持由维护者整理的 JSON，不自动请求原站。根对象包含 site（wiki.warframe.com）、sourceReview（审核记录编号）和 pages 数组。每项须包含整数 pageid、revid、ns（0），以及 title、timestamp（带时区）、content（完整原文）、sha256（content 的 UTF-8 摘要）。只纳入适用来源范围，文件不入 Git。输入缺页不视作删除。只将候选差异写在 .local/revisions/输入摘要/ 下，旧修订、标题碰撞和空白页隔离。同修订摘要不一致直接报错。重复标题的章节按内容与次数比较。需同时审查变动的上下文和跨页依赖，复用译文仍需语境审核。

标题冲突默认隔离。若有直接证据证明旧页面删除后以新 page ID 重建，可另外用 `python tools/dump.py --source "审核记录" --identity-review .local/身份复核.json 导出.xml` 提交逐页身份复核。复核记录须列准确标题、新旧 page ID、原因、删除日志及旧/新 ID 的 Special:Redirect URL。导入器核对记录与当前标题所有者相符后，只把新 ID 作为 `recreated` 候选，不继承旧 ID 的章节或译文，也不删除旧记录；低于已知标题修订的来源仍会被拒绝。导出文件和身份复核记录留在 `.local`，不得据此自动发布。

## 本地阅读页等级数字的例外

刺骨寒霜（Biting Frost）的锁定中英游戏导出逐级将暴击伤害显示为 29%、50%、75%、100%，与同源的暴击几率序列不一致。固定英文 Wiki 历史修订 2729803 的 Stats 表分别列出 130%、150%、175%、200%；[DE 31.1 公告](https://www.warframe.com/en/news/update-311-echoes-of-war)确认满级暴击几率与暴击伤害均为 200%。本机阅读器对该稳定游戏 ID 使用完整等级表并锁定双语原始序列哈希，输入变化时停止重建；此处不是客户端实机验证，公开 v4 数据未新增该等级表。

狂暴尚武（Martial Fury）的锁定导出能量恢复率为 -87.5%、-75%、-62.5%、-50%，英文 Wiki 固定修订 2587865 的等级表为 -12.5%、-25%、-37.5%、-50%。本机阅读页采用历史表并直接提示分歧，绑定双语输入指纹；0–2 级未实机复测，不将该校正推广到其他 Mod。

## 离线机器草稿

仅维护者使用。本地模型为 [Zoowr 转换版本](https://huggingface.co/Zoowr/opus-mt-en-zh-ct2-int8/tree/ab1bacf09e2b2666025328d0dbf109503df2cf95)，来源为 Helsinki-NLP / OPUS-MT。按 [锁文件](../data/translator.json) 将五个文件放入 .local/mt，运行时逐一核对 SHA-256。禁止加载来源不明的模型和脚本。模型、英文原文和机器生成的草稿不在分发包内。

```sh
python -m pip install --only-binary=:all: --target .local/lingua ctranslate2==4.6.0 sentencepiece==0.2.1
python tools/translate.py --device cpu --limit 128
```

仅需 CPU 即可试跑。Windows 可选在 .local/accelerate 下使用 nvidia-cublas-cu12==12.4.5.8，本机实测 RTX 2060 和 --device cuda。limit 是本次最多新增的独立句数，已处理内容按模型版本、英文句子与术语候选共同生成的键复用。每一批次独立提交。不要同时写入同一审核库。

仅提取合适长度的普通英文句子；表格行保存在结构记录中，须经行列感知的独立审核流程，不能从拼接单元格直接生成翻译候选。未知模板保持 `〔模板〕`，其前方完整句子可保留；模板后的首个片段继续隔离，直到出现明确句界。链接与公式等结构字符仍按规则隔离。位置表按修订和章节重建。草稿库 .local/drafts.sqlite 的 position 表保留页号、修订、段号、句序、对照词。draft 表保存英文、初译和检查原因。查当前版本须连接这两张表，不能把已淘汰版本的缓存计入现有进度。校订 fingerprint 同时绑定归档版本、`PARSE_VERSION`、上下文与术语字段；改变文本/表格解析语义时必须提升解析版本，使历史决定留在原账本但不会被误当作新解析上下文的批准。number、term、condition、language、length 可同时出现，unchecked 也未经人工核验。逐句确认语境、术语、否定、适用条件与数值后，再由作者独立撰写可公开的内容。阅读服务没有机器草稿读取入口。

## Wiki 路径映射与 Pages 回退

运行 `python tools/route_inventory.py` 可从校验过的 v3 历史目录生成本机 `.local/atlas-review/route-inventory.json`。每条保留页面 ID、主命名空间、原始标题、编码路径、修订及重定向目标/章节；另将固定 Wiki 来源与历史目录逐项对应。目录外引用和不同修订分别报告，不将较新引用覆盖到历史页面。此报告不访问网络，不代表当前全站目录或正文覆盖；最新全站分母保持未知。路径标题中的百分号、井号、问号和非 ASCII 字符按 URL 编码，子页面斜线与命名空间冒号保留。

公开阅读器保留旧 `#wiki/<pageID>` 链接，并为 v3 固定历史主命名空间目录生成 `/w/<标题>?oldid=<修订>#章节` 路径。标题仅用于寻址；数据仍按 pageID 读取，不以标题作为文件名。标题和重定向只从当前公开目录中精确解析，首字母规范化仅作路径兼容；不能用大小写折叠猜测目标。显式 `oldid` 与本地收录修订不一致时显示未收录提示，不冒充已提供该修订。固定目录内的章节锚点会保留在源站回查链接中。

构建器把同版阅读器写入仓库发布根目录 `404.html`，由 GitHub Pages 在缺少物理路由页时作为客户端入口；请求 `/site/w/<标题>` 时，阅读器按该路径找到 `/site/` 资源并显示历史索引记录。Pages 对不存在的物理文件仍返回 HTTP 404；这项回退保证浏览器内可用，不保证服务端 200、搜索引擎收录或任意命名空间均已镜像。根目录回退文件带生成标记，维护检查会验证其与 `site/index.html` 完全同版，遇到无标记的既有文件会拒绝覆盖。若要取得正确的深路径 HTTP 状态码，须由最终托管服务提供 `/w/*` 重写，或在构建时生成可部署的静态路由文件。

当前路径覆盖严格等同于已发布的 v3 历史主命名空间快照，不是当前 Wiki 全站目录，也不代表正文已采集或翻译。`Special:`、用户与讨论页面、动态操作页、文件许可和非主命名空间须分别盘点；未列入目录的路径会明确显示未收录。路径可用于后续按 pageID 对照改名、修订和重定向，自动访问与内容监控仍受来源用途配置约束；不得把 URL 映射视作获取自动采集或分发许可。

## 验收

完整输入设 FULL、ARCHIVE、PASSAGES、MODULES 均为 1 后执行 `python -m unittest discover -s tests`。运行 tests 下的 reader、atlas、reference、unified 四组 Node 读取检查。安装 Playwright 后启动回环站点，运行 `node tests/preview.mjs` 及 `node tests/tau-preview.mjs`，需要时使用 WIKI_CHROMIUM 指定 Chromium。截图写入 .local，不在工作流推送。

## 简中来源与模块读取

[简中公告基线](../data/zh-patches.json)单独记录 DE 41.0.0 正文指纹，正式来源目录以 `de-pc41-perita-rotation-zh` 登记其版本、语言、PC 平台、章节和正文 SHA-256。佩里塔叛乱的轮次条件以该公告“遭遇战奖励 / 普通任务奖励”为依据：每 3 次遭遇战结算 A、每次遭遇战结算 B、任务完成结算 C。watch 先核对文章结构和中文正文规模，英文回退或明显残缺记为不可用。更改进入复核队列，需复查 `perita-rebellion`、三个 Recall 路径、掉落池边界与 Tauron 打击术语后再更新基线。技能或 Mod 模块有变化时检查 skillReview、重新生成本机 skill-gaps.json 并复查技能关联。若匿名 GitHub API 不可用，在已经配置 gh 的维护机上可运行 `python tools/watch.py --github-cli`。此选项只对固定模块库的 dev 提交与 Git 树发出读取请求，未启用写入或排程。

## 满级效果和校正案

[data/mod-notes.json](../data/mod-notes.json) 按游戏 ID 保存英文名、简中名、适用对象、满级等级和效果键。生成前，tools/mod_notes.py 按字段核对两份锁定导出。带特殊条件的效果另外锁定两种语言的原序列指纹。修改数值、字段顺序、适用对象或来源时，逐项核对原文后再更新。禁止直接按新输入重置预期值。tools/watch.py 随 PC 公告检查同时复查 34.0、35.5 和 37.0 的已用依据。文章若变化，需要复核引用该篇的每项说明。

[data/mod-effects.json](../data/mod-effects.json) 另外收录 151 条直接来自 DE 双语导出的原创说明。按游戏 ID 保存英文名、简中名、英文适用对象、简中适用对象、满级等级、中文效果和校验值。校验覆盖 ID、上述六项和同一档的两种语言原序列。用 export_tip 检验，缺少限定词、同名换卡、错误配对和字段变更都必须重新审阅。没有升级档位时显示固定效果。英文链接直达该版 DE JSON，原始导出只保存在本机。对照时另查 WFCD 固定版本同一 ID，字段完全相符也不能据此声称实机验证过。

核对带条件的效果时，先按完整游戏 ID 匹配等级序列。WFCD 的液压准心、尖锐子弹和尖刃弹头把换行保留为反斜杠和 n，与 DE 行尾不同。仅在比较时统一两种换行，保留原始字段及指纹。不要给仅有名称相似的卡复制效果。例如「准确射手」的 3 级档和 5 级档满级触发几率加成分别为 4% 和 90%。「漂移接触」只写这张卡本身的 10 秒和 40% 两项加成，不附带配装总时长。

本机等级面板对七张省略条件、单位有误或作用对象不明确的卡使用逐级校订，保留原始导出。用 `node tests/mod-preview.mjs` 验证四种视口、中英搜索、同名版本选择、满级说明与原始链接，再点选 34 个等级。历史表差异另外按[工作台说明](studio.md)核对。

## Prime 传奇遗物

[DE PC 45](https://www.warframe.com/en/patch-notes/pc/45-0-0) 列出 22 枚计划遗物与十套 Prime 战甲。构建按双语 ExportRelicArcane 的四档游戏 ID 绑定各遗物，以奖励游戏 ID、蓝图配方、DE 奖励名和数量核对 528 条开启记录，另读 46 条佩里塔来源记录。战甲的主蓝图和三个部件通过 ExportRecipes 的产物和用料关联，每项指向对应遗物。页面分别列取得与开启概率，接口保留原始节点、精炼档、数量和 DE 行号。

[PC 45.0.2](https://www.warframe.com/en/patch-notes/pc/45-0-2) 修正 Axi B13 与 Meso V19 的成品误发并将前纪 Meso V20 的掉落由 V21 接替。古纪 Lith V20 保留现行佩里塔来源。卡图拉斯特的公开货单图只足以核准 12 枚遗物的单价，其中 11 枚同时可见集团等级；其余仅按 DE 公告列可兑换途径。未实际开遗物或进行声望交易。

## 六人组赏金蓝图

[DE PC 38](https://www.warframe.com/en/patch-notes/pc/38-0-0) 确认霍瓦尼亚中央商场的赏金入口及三类装备来源。[英文 Wiki 的普通赏金档位](https://wiki.warframe.com/w/Bounty#Höllvania) 与逐物品页提供接取参考。Cyte-09 三件另核对两套历史普通面板录像，首发期可查[机体 03:51](https://www.youtube.com/watch?v=KgbwYgFy04o&t=231s)、[头部 04:00](https://www.youtube.com/watch?v=KgbwYgFy04o&t=240s)、[系统 04:40](https://www.youtube.com/watch?v=KgbwYgFy04o&t=280s)。DE 原表五处索引依次为 55–60、65–70、75–80、85–90、95–100，当前参考的普通接取档依次为 65–70、75–80、85–90、95–100、105–110。两组分别维护，不能把等级偏差外推到其他六人组档、钢铁之路或 Tau。概率由五条独立 DE 原表行读取，赏金最终阶段与无尽任务的奖励轮次分别说明。阿米尔的三种装备价格、声望档及蓝图种类对照锁定商人模块。

## 普通战甲蓝图

Brysko 三个赏金面板将公开图片中可读的奖励名称及数量登记在各自蓝图的 panel。构建逐项核对当版 DE 原表同一奖池，并要求只匹配到一个原表档位。裁掉的难度或等级不能由表格反填。Sirius & Orion 在火山石天使号的首发期玩家报告与当前原表、官方公告和结算截图使用不同的证据标签。

[维护数据](../data/warframes.json)逐项登记普通战甲的 DE 游戏 ID、配方 ID、英文原表奖励键和来源依据。非随机记录整理自 WFSpeed 既有战甲核验资料。构建时只需要 Wiki 固定输入，不依赖其他站点的脚本、API 或运行环境。新战甲与替换配方须按游戏 ID 逐项增补，不能仅凭名称生成。逐条追踪规则的 source、Wiki 页面历史、更新说明和游戏版本，避免把旧活动和补领当成首次奖励。

运行 `python tools/companion.py --write` 前先核对锁定输入。变更后重建 `python tools/expand.py`，并按原流程预览。更新规则时检查维护数据、受影响的部件、原表新增或删除记录、嵌套材料和旧链接。当前基线 273 张，168 张有原表记录，105 张没有随机行，425 行中 36 行作为历史及活动单列。331 条固定路线与 30 条前置说明按件登记。Chroma 另有 4 件跨战甲成品用料。未逐件实机兑换或刷取。

`data/warframes.json` 的 `rewardEvidence` 按配方 ID 记录这 7 张蓝图与 17 条 DE 原表行。校验覆盖来源分类、任务、阶段、进池条件和概率。原表行仅换位置时仍可构建，任务、概率等内容变化时重新审阅注记和录像后再更新指纹。Cyte-09 的三件以固定 Wiki Acquisition 修订、历史普通面板录像和 DE 原表交叉核对；Brysko 三个据点分别核对钢铁之路奖励面板和 DE 原表，普通接取四档仍没有足以消除社区攻略分歧的同版面板证据。Sirius & Orion 主蓝图来源冲突已依据最新官方 PC 表厘清，见下方独立复核记录。

2026 年 12 月 17 日重新读取 DE 官方 PC 掉落表，并对照本机锁定快照：网页声明的更新日期为 12 月 10 日；在线响应与本机 4,665,696 字节文件 SHA-256 均为 `310e86fd629fb7341f4ad46e17326dba2486fe3f6113da0b9d7d3b6b416c54a3`，七张蓝图的 17 条记录一致。Cyte-09 的固定 Wiki Acquisition 修订列出普通面板 65–70、75–80、85–90 级，分别对应官方表 55–60、65–70、75–80 级行；另有首发面板录像。Brysko 仍只把接取地点、部件归属、官方表概率和钢铁之路证据作为已确认内容，不能拿钢铁之路录像或彼此冲突的攻略反推普通面板四档。熔城终绽休息室的另一个[公开录像](https://www.youtube.com/watch?v=VTFg8j4ZENs&t=988s)可核对 190–195、200–205、170–175 级的头部蓝图奖励预览，不用于确定普通接取四档。

Sirius & Orion 的主蓝图有三个独立途径：DE Update 43 明确其为任务后收件箱奖励，并可在渡界之塔兑换；同一版 PC 官方掉落表（2026-12-10）也将主蓝图列在 `The Kuva Wytch` 和 `Scoria's Angel` 两个常规结算池，各 14.29%，并非 `Extra` 赋能池。PC Hotfix 43.0.3 记录了针对连续任务重复蓝图的修复；历史论坛异常报告不作为当前掉率证据。概率来源与官方更新说明分别归档，不把任务保底与随机掉落合并成一个数值，也不宣称本轮实机结算验证。

新增三处 Brysko 录像定位。[02:15](https://www.youtube.com/watch?v=VpsZTL1yJs8&t=135s)确认终绽休息室 180–185 级头部；[03:42](https://www.youtube.com/watch?v=VpsZTL1yJs8&t=222s)确认万生巢 90-BF 接取、前往长者锈园的 200–205 级黑产仍列系统；[04:21](https://www.youtube.com/watch?v=VpsZTL1yJs8&t=261s)确认长者锈园 200–205 级机体。全部为钢铁之路奖励预览，普通四档仍需同版面板。同一更新首周的另一段[商店实录](https://www.youtube.com/watch?v=7AwFtkoJ6iM&t=133s)确认三个部件各 20,000 声望及对应等级，也确认塔卡塔玛两项已知称号各 50,000 声望、传奇人物档。

在回环服务 18569 运行 `node tests/foundry-preview.mjs`，逐件检验桌面与窄屏，覆盖筛选、部件切换、历史回退和链接复制。另运行 tests/test_foundry.py 与 tests/unified.test.mjs 中的完整关系检查。

## 2026-12-17 官方掉落表快照更新

DE 官网 PC 掉落表当前标注 `16 December, 2026`。保留 10 日旧快照作为历史证据，并将 16 日原始 HTML 锁定为 SHA-256 `2573a0692ff6aea9d800653e4889bf352c11c974c83e6d64948c65711a5f33cb`；旧文件 SHA-256 为 `310e86fd629fb7341f4ad46e17326dba2486fe3f6113da0b9d7d3b6b416c54a3`。两版均解析为 45,323 行；按奖励、分区、来源、阶段、条件和概率构成的行身份对照，全表有 72 行移除、72 行新增。Tau 的 77 条 Mod 来源行中 58 条变更，全部以 16 日快照重建，不再把旧表概率作为当前注释。

PC 45.0.4 明确腐蚀 Mod 敌人 Mod 池触发率由 3% 提升为 6%；16 日原表列出该池中每张腐蚀 Mod 的 14.29% 权重。感知与弱点 Mod 的具体当前条目分别列出原表 `Mod Drop Chance` 和单卡池内权重，例如感知弹壳／Drowner Clotholyst 为 3.00% 与 5.24%，集中火力／Drowner Clotholyst 为 3.00% 与 1.57%。两项是不同结算阶段，界面分开列出，不相加、不合并。公告的敌人清单与新版官方表一起作为证据；其他六张支援 Mod 保留表中的 3.00% Mod 池触发率及各自权重。

16 日官方表仍有 Alliance Clotholyst 的六条行。PC Update 45 的 Fornax Ante Challenge 5 将可重复使用的 Alliance Brawler Support 空袭装备列为召唤 Clotholyst 和 2 名 Soldatos 的来源，因此这些 Mod 行标注为支援装备召唤，不能解释成常规任务自然出场。当前本机游戏导出未提供该来源的可链接单位 ID；Kuva Bailiff 也保留明确的赤毒要塞来源文本但没有本机导出单位 ID。二者仍以原表英文来源名显示，不伪造游戏实体链接。

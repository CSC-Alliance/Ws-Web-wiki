# 数据维护与审核

本轮新增的 Tau、Wiki 模块检查、历史正文解析、翻译审核和统一查询操作请参阅 [v4 维护说明](maintenance-v4.md)。既有各版的格式和重建入口继续保留。

## 责任与变更边界

Wiki 独立构建。现有 Item 和其他消费者只作为可选的只读对照。任何将 Wiki 数据切入消费者、公开运行 API、启用 Wiki 采集和站点部署的变更均单独评审。公共 Git 只提交允许分发的代码、索引、样例、规则和审计结果。不得通过工作流回写数据或使用机器人身份提交。

## 来源

1. tools/collect.py 按锁文件校验输入，支持已有匹配文件直接使用。DE 公开语言索引尾部可能有额外字节。仅使用校验完成的语言文件路径，排除最后的图片清单。EN 与 ZH 按导出类型和稳定 ID 归并。两份索引各自锁定，不能据时间相近断言属于同一次客户端构建。
2. tools/collect.py --refresh 只写本地 .local/candidate/ 和候选锁 .local/candidate.json。审阅候选后在隔离副本中验证再替换目标输入和锁文件。不要跳过哈希校验。及时备份旧库与有权保留的输入。无法取得历史字节时只运行离线试点，不能宣称重建成功。
3. WFCD 仅处理固定版本的 zh 字典、战甲与主武器英文表。英文名与游戏 ID 分离。允许同一显示名关联多个游戏 ID。DE 如有多义记录则隔离。WFCD 若只提供组件短名，保留 DE 完整名称；简中分歧记录在 review 并采用 DE 同 ID 名称。英文原样保留的 491 项不据此自动认定为漏译。4 项差异和 5 项英文大小写差异仍可人工核对。
4. DE 任务表保留真实表块、内层阶段、外层轮次、原始数量和百分数字符串。gate 为表头原文，存在大于 100% 的记录，不能推导单次概率。proof 是便于核对的行级摘要，相同显示组合仅列一次，不可反推重复权重。检查任意独立消费快照可运行 python tools/compare.py 跟本地 drops-index.json 文件路径。只比对分区、原键、轮次、奖励名、行概率和重复次数。
5. 历史 Wiki 引用仅为检索线索。不自动请求 Wiki。项目不发送许可请求邮件、提醒邮件或其他邮件，变更检查只生成本地报告。DE 员工公告以公开帖子逐条复核记录，不自动认定其他账号身份。

## 受控收件与翻译

使用 tools/wiki.py inbox 或 draft，参数为本地 JSON 数组文件路径。示例结构如下，仅用于合成数据测试。导入方必须掌握来源许可及审核记录，不接收外部任意调用。inbox 的 approved 字段仅记录操作者的判断，工具不能代替授权审核。

```json
[{"site":"wiki.warframe.com","id":11,"revision":3,"title":"Example","status":"active","dependencies":[12],"approved":true,"proof":"synthetic-test-only","sha256":"0000000000000000000000000000000000000000000000000000000000000000"}]
```

同一来源、页面 ID 和修订号不能悄悄更改。活动、跳转、移除依次使用 active、redirect、removed。依赖按页面 ID 反查并处理循环关系。这里只接收元数据，编辑候选不能改动已审核词条。重建时停止并发编辑，保留 revisions、dependencies、translations 三表。

```json
[{"segment":"demo","en":"Serration adds +165% damage.","zh":"膛线增加 +165% 伤害。","ids":["/Lotus/Upgrades/Mods/Rifle/WeaponDamageAmountMod"]}]
```

draft 检查专名、数字、占位符、常见否定和时间距离单位。通过的草稿仍为 candidate，异常为 blocked。禁止将自动检查等同语义复核。需人工核对条件、语气、版本、术语、表格脚注与来源许可。修改译文另存新段落版本，不覆盖已审稿。

## 试点验收

1. `python tools/wiki.py build` 从固定输入构建本地库。data/bindings.json 单独维护批准过的语句模板、事实键、来源修订和表块位置。新增或修改语句时同时审查原始证据及兼容词条。禁止从待检稿件自动重置通过基线。相同概率或同标题不足以合并两个事实。修改标题时保留字段键。
2. `python tools/impact.py wiki-racket` 或传入事实键，列出直接受影响的字段和需核对的关联入口。它只产生复核清单。自动访问、持久通知和外发不在该脚本内。data/usage.json 为各来源设置六个独立使用边界，未知来源拒绝打包。适用条件变化后重新复核。
3. `python tools/calibrate.py` 用固定源先跑 20 条，再跑五组各 20 条的整批样本。未确认简中的敌人来源保留英文，样本只写入本地 .local/review。用例覆盖不能换算成 Wiki 正文翻译率。
4. `python tools/release.py --write` 需通过完整来源验证后才生成 v1 下的两份文件。先生成内容，再写清单，同一个 Git 提交发布。离线运行 `python tools/release.py`、`python -m unittest discover -s tests -v` 和 `node tests/reader.test.mjs` 检查文件集合。完整测试另设 FULL=1。下游读取遵循[版本合同](read-v1.md)。
5. 回退时从仍允许使用的旧提交重新取得整套文件，复核摘要与授权，禁用撤回的数据。编辑库保留 revisions、dependencies、translations，使用独立副本演练后再切换。读者端拒绝损坏包与未知结构。

运行 README 的离线和完整检查。全量核对通过后才替换本地数据库。用 preview 检查移动与桌面宽度、同名候选、数字、证据及异常。公开快照、署名清单和第三方下载包另行验收。首版通过后再实施每日两次变更检查。检测游标、提醒状态、审查状态和发布指针分开管理，独立观察漏跑。

## 资料卡和变更检查

1. 运行 `python tools/atlas.py`。从锁定输入重建内存数据库，校验基线、v1 与 v2 发布文件，在 .local 生成派生的 atlas.sqlite 和 atlas-review/coverage.json。编辑库 wiki.sqlite 保持独立。发布新数据时在审阅过来源差异后使用 `python tools/atlas.py --write`，整组提交，清单与分片必须来自同一提交。
2. `python tools/changes.py` 读取本机已导入的修订元数据，从已有 171 个标题寻找精确匹配。定位到页面 ID 后按 ID 跟踪改名、重定向、移除和嵌套依赖。修订 ID 不等于页面 ID。同名冲突会留下多个候选。首次报告只建对照。后续比较保存在 .local/atlas-review/changes.json，historical-only 表示没有可比的输入，不能证明页面未变化。报告不发布、不发送，也不访问 Wiki。修订输入沿用上方 inbox 格式。
3. 可选 `python tools/changes.py --check-de` 额外下载 DE 两个导出索引和 PC 掉落表供本次比较。保留来源摘要和发生变化的文件名，不替换锁定输入。unavailable 对应退出码 2，changed 需要单独检查。在资料版本定稿前按需执行。
4. 运行 `node tests/atlas.test.mjs` 核验公开文件。完整浏览器验收在已安装 Playwright 的开发机进行。启动 `python tools/serve.py`，另一个终端运行 `node tests/preview.mjs`。允许用 WIKI_CHROMIUM 指定本机可执行文件，截图只写入 .local/atlas-review。

## 本地快照与术语补充

[第三版读取说明](read-v3.md)独立描述第三方历史快照，不向英文 Wiki 发起自动请求。快照文件不进入原来 42 个锁定输入的自动导出范围。第三方数据集只提供历史定位依据和本机检索来源。保留已有独立引用，不能按标题覆盖较新修订。每次变更应检查缺页、模板变动与手工说明。

WFCD 字典的战甲子表使用 abilityUniqueName 与 abilityName。跨版本同 ID 必须只有一个译名。312 个技能与 DE 精确一致。缺少同 ID 对照的 56 项继续使用 DE 简中。另有 14 个奖励名称的 60 行采用基于原名、分区清单与行数的显示对照。名称原文、游戏 ID、任务条件互不替代。data/drop-labels.json 中保留对应版本和摘要，来源变化后逐项复核。

完整开发验收还应运行 node tests/reference.test.mjs，并在准备好本地历史快照后使用 FULL=1 及 ARCHIVE=1 同时测试。日常检查只记录状态和差异，不发送邮件。

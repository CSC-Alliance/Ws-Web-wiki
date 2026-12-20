# Ws-Web-wiki 开发交接

检查点：2026-12-20（北京时间，Roc 本机）。本文件用于换机接续；每次重要里程碑后更新此处，仅在 WS 范围、跨项目合同或长期限制变化时同步 Total-memory 的对应决定。新机器必须重新检查现场，不能把下列数字当成实时结果。

## 先读什么

1. 按实际生效的 AGENTS.md 从 Total-memory 的 registry/projects.json 确认范围。优先从本交接接手，按需查项目卡对应章节、协议及维护规则。若规则与项目卡不同，核对用户最新指示及实际仓库，记录差异。不要修改全局规则以迁就本文件。
2. 先看下文「下一步优先顺序」和「未完成及禁止误报」。按任务查 README.md、NOTICE.md、docs/maintenance.md、docs/maintenance-v4.md、公开接口与源锁文件的相关章节。项目卡链接到 Total-memory 的 plans/Ws-Web-wiki-v1.md 正式计划；本交接不替代该合同。
3. 在 Ws-Web-wiki 根目录执行 `git status --short --branch`、`git diff`、`git diff --cached`、`git log -5 --oneline`，检查其他会话和未跟踪文件。保留已有修改、手工校订及备份，不执行 reset、clean、强推或覆盖数据库。查证远端 main 与本机各自的 SHA。
4. GitHub 仓库为 CSC-Alliance/Ws-Web-wiki，直接在既有 main 开发，不另建分支。在本次授权范围内提交及常规推送，只用 AdminRoc 身份，先核对认证账号、作者和提交者、暂存全集，推送后读回远端、Actions、Pages 和实际页面。不要提交 .local、凭据、正文快照或草稿。其他仓库和部署权限不随之扩大。

## 目标和边界

目标是可验收、可复现、可长期维护的中文 Warframe 知识库：中文/英文身份、摘要、详细事实、出处、版本、关联阅读与第三方查询都应准确，复刻可映射的 Wiki 路径。需要保留英文的术语照原文；优先按同一稳定游戏 ID 对照国际服 DE 中英导出，WFCD 作交叉证据。不得猜测译名、游戏机制或将同名条目合并。图像直链须按来源许可逐项处理。

G1 事实可信；G2 范围与权利；G3 中文质量；G4 搜索；G5 视觉与交互；G6 分享和第三方复用；G7 性能及恢复；G8 发布准备。每项分别提交证据，不能用局部样例、CI 或推送代替全量验收。先完成获准范围内的数据和功能，再交 Roc 验收。EdgeOne Makers 由 Roc 部署；不更改 Item 或其他消费者，不发送任何邮件、不代拟联络。首版定稿且输入条件具备后才启用每天两次只读监控（拟北京时间 08:17、20:17），只生成报告。

完整 Wiki 正文、翻译、图片和自动访问各有来源条件。NOTICE.md 和维护文档记录了不同许可与旧修订问题；仍未确定全站机器读取与全文翻译分发范围。不得绕过访问限制、自动采集或发布原文/整篇译文。历史数据集只是固定快照，不证明最新全站覆盖；最新全站分母未知。继续独立事实、可许可的原创说明、索引、工具和审核，不把自动检查当人工终审。

## 当前代码与发布检查点

- 检查时本机及 origin/main 均为 `6fabfb3c187a19073e39f80fc3aed61ec9baedf2`，提交标题“临时推送”，GitHub 读回作者与提交者均为 AdminRoc。此提交已包含 `tools/passages.py`、`tools/translate.py`、`tests/test_passages.py` 的表格解析改动。
- 在写本交接时另有五个本地未暂存文件：`docs/maintenance-v4.md`、`tests/test_companion.py`、`tests/test_desk.py`、`tools/desk.py`、`tools/passages.py`；暂存区为空。它们属于当前解析复核：保留空表、绑定解析版本的校订指纹、历史空页测试与说明。后续如有交接提交，按实际 `git log` 和 `git status` 判断是否已纳入远端。
- GitHub Actions 对上述 SHA 的两次运行均成功：[50556114947](https://github.com/CSC-Alliance/Ws-Web-wiki/actions/runs/50556114947)、[50556113761](https://github.com/CSC-Alliance/Ws-Web-wiki/actions/runs/50556113761)。Pages API 当时报告 built，入口为 [GitHub Pages](https://csc-alliance.github.io/Ws-Web-wiki/)。这是平台状态；新机器仍须实测页面及最新提交对应的线上内容。
- 本地最后一次完整检查：`FULL=1 ARCHIVE=1 PASSAGES=1 MODULES=1 python -B -m unittest discover -s tests -q`，共运行 227 项，1 项按既有条件跳过，结果 OK；相关 Python 编译与 `git diff --check` 通过。完整检查依赖本机固定输入和解析器，缺少输入时跳过不能算完整通过。CI 的离线检查与完整本机检查范围不同。

## 数据、解析与校订现状

| 范围 | 检查点 |
| --- | --- |
| 锁定历史输入 | `data/archive.json`：`5f787139f961eefcdcf7c412bd39d974eccd933b`，2026-04-09 17:39:11 UTC，171,466 行；不是当前全站。 |
| 本地解析 | 9,623 页、55,604 段，68,314,115 原文字元；55,603 个共有段落的 id/rev/part/raw/signature 差异为 0。旧解析中非空、现为空的 8 段仍保留原文，须逐项定性。 |
| 表格 | 5,249 个表格标签均有结构记录，55,526 行、185,149 格，823 个嵌套关系；25,238 格含未解析模板。`html_table` / `html_table_row` 保存原文、父级和格文本，`〔表格行〕` 不进入普通叙述句。单元格合并、Lua 和动态模板尚未展开。 |
| 隔离候选 | `.local/desk-review/reparsed-drafts-table-aware-v3.sqlite` 为候选，169,239 个现行句组、195,154 个位置；旧键保留 146,309、退役 5,544、新增 22,930（新键无译文）。原草稿 151,896 行逐字段保留。 |
| 旧账本 | `.local/inbox.sqlite` 151,853 条、173,505 上下文；`.local/decisions.sqlite` 3,946 条。旧队列状态 approved 2,311、hold 241、open 149,299、skip 2。均未切换、覆盖或自动迁移；退役键含 10 个 approved、15 个 hold，必须重审。 |
| 待查位置 | 旧的 2,709 个过滤句组中 2,469 个已进入新位置，240 个仍需核查；退役键精确定位为表格格 611、plain 中仍有但未入句表 768、未找到精确现行文本 4,165。另有 72 个缺少旧处置分类。位置相同不能证明译文正确。 |

解析版本 `mwparser-nested-table-grid-v1` 已纳入校订 stamp。任何解析语义变更都要提升版本，不能仅凭 raw hash 或相同英文继承历史批准。两份本机审计为 `.local/desk-review/position-reconciliation-v3.json`（SHA-256 `c783a3487825db4b6eeb0e18641bc25ffcc6b25e9c8cb5c0db8f194269c3e036`）和 `table-cell-index-v1.json`（SHA-256 `c4297d1e8414d9558a841a950c29ba34445a30c30fab6be838ecc86259c9ca6f`）。报告只记录定位和摘要，非公开知识包。

## 换机恢复

- Git 只同步跟踪文件。原始归档、游戏锁定输入、模型、生成库、个人校订和备份均在 .local，被 Git 忽略。仅克隆仓库不能恢复这些数据。请通过 Roc 认可的私密方式单独迁移有权留存的本机资料；不要把它们提交到公库。不要覆盖另一台电脑已有的手填校订。先保留两端备份、比较哈希与 SQLite 完整性，再决定合并。
- 优先保护 `.local/decisions.sqlite`、`inbox.sqlite`、`drafts.sqlite`、`desk-review/` 的审计与备份；解析/来源输入在 `.local/passages.sqlite`、`.local/archive/`、`.local/wiki.sqlite` 和按 `data/sources.lock.json` / `data/archive.json` 固定的输入中。候选库可单独复制，不能代替决定账本。保留现存 `pre-*-passages.sqlite` 快照。按需要迁移已锁定的 .local/lingua 与 .local/mt；平台依赖不兼容时按维护文档重建，不下载未知模型。
- 如旧机还在运行写库进程，先确认进程归属并停止相关写入，或用 SQLite backup 创建一致副本；不要只复制正在写入的主文件而遗漏 WAL。迁移后用只读连接逐库执行 `PRAGMA integrity_check`、核对行数和审计摘要。不要先运行会替换库的脚本。
- 若没有迁移原始输入/账本，记录缺项，先跑仓库离线检查。不得用空数据库冒充已迁移的校订；固定源不可取得时保留原机副本，并继续可独立完成的工作。
- 按 `docs/maintenance-v4.md` 安装固定解析器：`python -m pip install --only-binary=:all: --target .local/lingua mwparserfromhell==0.7.2`。PowerShell 可先设置 `$env:FULL='1'; $env:ARCHIVE='1'; $env:PASSAGES='1'; $env:MODULES='1'`，再运行上述完整测试；每次检查跳过原因。仅在备份且核对源锁后才运行 `tools/passages.py`，它会替换本地解析库。`tools/desk.py` 会重建 Inbox，不能直接对现有库运行。

## 下一步优先顺序

1. 对 8 个 plain 变空段落、240 个仍未入句表的旧句组及 72 个缺历史分类的键逐项定性；区分分类/图库/模板、真实正文、缺上下文、结构性过滤和身份变化。报告保留原始定位、修订、指纹与处置依据。没有证据时保留隔离。
2. 建立行列感知的表格审阅与术语映射；同一行的表头、阶段、数量、单位、条件和脚注必须一起核对。先用真实正反例验证嵌套表、错行、错单位和未解析模板，再考虑审核流程；不把拼接文本送入批量翻译。
3. 在隔离副本中制定队列迁移方案：逐项比较新旧位置、上下文与指纹，旧决定留在历史账本；新上下文必须重审。先做只读差异和回滚演练，获得可复核结果后才切换。避免覆盖另一台的人工修改。
4. 继续按稳定 ID 核对 Tau 等高风险术语、条件、数值、否定及奖励池；多来源各自保留入口、版本、阶段和原始概率。只将可验证的内容独立撰写为公开资料。追踪当前来源和许可，不能以旧快照冒充最新正文。
5. 继续完善搜索、类型详情、关联、主题、分享及第三方读取，使用实际桌面与手机视口和固定版本示例验收。报告公开事实、内部草稿、人工终审、历史索引与未核项目各自的分母。定稿前补齐增量、撤回、回滚和跨机恢复证据。

## 未完成及禁止误报

当前不能宣称全站正文已取得、已全量精准汉化或许可已解决。校订候选未切换；表格格含动态内容，页面模板与跨页依赖仍须逐项验证。新机的完整数据、GPU、浏览器和 GitHub 身份须实测。公开部署、运行中的定时监控、EdgeOne 与 Item 接入分别验收。长期目标仍在推进，不因额度暂停或换机标为完成。

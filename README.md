# Ws-Web-wiki

CSC-Alliance 维护的 Warframe 双语知识库试点。为中文玩家、机器人和工具作者提供可回查的简短回答和结构化依据。社区项目，与 Digital Extremes 无隶属关系。

[打开知识库交互页面](site/) · [来源与复用边界](NOTICE.md)

**2026-12-16 · 试点阶段**　[19 个原创中文条目](data/entries.json)覆盖战甲、武器、Mod、遗物、赋能、资源、任务、地图、剧情及公告。可直接查看[术语差异与规模](data/baseline.json)、[来源清单](data/sources.lock.json)、[引用索引](data/wiki-index.json)和[数据结构](data/schema.sql)。英文 Wiki 引用保留具体历史版本。未直接抓取 Wiki 站点，不发送邮件，尚未部署动态接口或正式站点。

## 本机翻译校订与模板关联

[工作台和 XML 导入说明](docs/studio.md)覆盖英文导出分批对照、历史模板关联、重译、批量复核和独立校订记录。工作台仅在维护者本机运行。网页与公开 SDK 不读取任何机器草稿或校订决定。第三方可通过 [v4 批量查询](docs/read-v4.md#一次查询多个名称) 同时解析多个名称并按词条类型选择。

## 普通战甲获取图册

[蓝图与用料查询](docs/read-v4.md#普通战甲的蓝图与制作清单)收录 67 套普通战甲及其 273 张蓝图。可按获取条件筛选，查看单张获取方式、整套用料和当前数据依据。保留非随机来源、活动记录、原表概率与入口差异。非随机说明以固定资料为准，轮换和活动需在游戏内确认。

## 统一查询 v4 与 Tau

[第三方查询说明](docs/read-v4.md)提供 [Python](examples/unified.py) 和 [JavaScript](examples/unified.mjs) 的统一入口。公开知识条目可按名称、别名或稳定 ID 读取，规模以 [v4 版本清单](v4/manifest.json) 为准，另可定位 v3 的 28,949 条历史页面记录。Tau 的 12 个任务按入口展示，收录普通星图的奖励列、三个据点的 Brysko 部件对应、39 个地区敌人记录以及 PC 45.0.3 的相关变化。熔城可查询武器蓝图、波陶奖章、资源、夜游、线报案件和三个据点的前注升级。佩里塔六种标本可分别查询声望、任务结算与敌人掉落，也可回查裂刃部落五级晋升的贡品和两位商人的分工。21 张 Tau 武器及兽类利爪 Mod 可查询满级效果、敌人和掉落行，也可反查束缚、穿骨和撕裂的组合及地区限定升级。深溯池回忆有独立入口，可直接查三种回忆材料、「有罪之人」的通关说明、玛丽的轮换规则和五学派文物。119 张战甲资料卡可按技能槽位查看 268 个技能及有依据的强化 Mod。可查询荣誉称号的装备位置，以及 PC 更新 45 公布的七个称号获取途径。护盾保险说明区分常规破盾、催化护盾和腐朽龙钥。布鲁图斯扬升按任务奖励、姐妹赋能和活动微粒三条获取线查看。天王星比邻星域的两个前哨战可回查渡界之塔的双币兑换、各部件所需天赋和两件密室头环。至日广场舞台防御可查波次、Temple 与暴乱-848 的蓝图、尖啸者赋能和律动心弦兑换。Prime 传奇遗物区分任务获取和四档开启奖励，可以从全能裂缝指南查可用纪元。Tau 钢铁之路区分霍克拉兄弟击杀与熔城赏金两组奖励。旧版本仍可独立读取。

```sh
node tests/unified.test.mjs
python -c "from examples.unified import Query; q=Query('.'); print(q.get(q.resolve('护送车队 C 轮')['ids'][0])['summary'])"
```

[更新与正文维护](docs/maintenance-v4.md)说明模块镜像、历史数据集、DE 导出和 PC 更新公告的独立检查。本地英文解析、术语候选和机器草稿不向公库下发。模块日期不能代表英文站全部词条的修订日期。

## 历史索引与中文说明

[第三版读取接口及本机重建方法](docs/read-v3.md)覆盖一份 2026-04-09 的英文 Wiki 历史快照。公开目录提供主命名空间 28,949 个页面定位、14 篇独立中文说明、材料和技能反查、711 张资料卡的数值对照。原始资料限定本机处理。最新游戏版本请同时查看具体词条的修订记录。第一、第二版读取文件均保留。

```sh
node tests/reference.test.mjs
python -c "from examples.reference import Reference; r=Reference('v3'); print(r.page(r.search('中断 C 轮')[0]))"
```

## 读取公库数据

[结构化资料卡 v2](docs/read-v2.md) 提供 4,338 张中英文资料卡、1,856 张配方和可追溯的来源摘要。适合查询技能、制作材料、段位、Mod 等级或地图等级。支持同名选择、按 ID 读取、批量遍历和增量比较。任务机制、组合问法、编辑说明及其证据继续使用 v1。两条读取路径互相独立。

```sh
python examples/atlas_reader.py v2 "Gauss Prime"
python examples/atlas_reader.py v2 "膛线"
node tests/atlas.test.mjs
```


试点提供独立的 [v1 版本清单](v1/manifest.json)和[读取合同](docs/read-v1.md)。19 条编辑词条加上膛线的 2 条同名版本记录，合计 21 个稳定查询 ID。可逐项读取、遍历所有关联和核实字段证据。无须构建 SQLite、登录或访问任何游戏服务。

```sh
python examples/reader.py v1 "黑产 C 轮怎么打？"
node examples/query.mjs v1 "膛线"
```

本地预览还包括独立的术语、原表和 Wiki 引用索引。运行 `python tools/wiki.py preview` 后打开 `.local/index.html`。默认暗金主题，右上角可切换浅色阅读主题。沿用 `?edition=orbit` 可直达浅色。两套主题共用[书脊标志](design/identity.html)。需要本机 HTTP 预览时运行 `python tools/serve.py`，仅在 127.0.0.1:18569 提供列入清单的文件。生成的预览包含本地数据，不作公开发布包。

静态浏览候选可运行 `python tools/site_candidate.py` 重建。构建仅使用已发布的 v4 查询包和 v3 历史标题索引，按构建指纹写入独立的本机目录。用 `python -m http.server 18571 --bind 127.0.0.1 --directory <生成的目录>` 验收；目录末端包含该次构建的指纹。页面先加载检索索引，选择词条时再读取详情，切换到历史索引时才读取历史目录。浏览器校验每个数据文件的字节数和 SHA-256。公开版使用相同生成器；更新公开数据或页面后运行 `python tools/site_public.py --write`，提交前运行 `python tools/site_public.py` 验证生成文件与数据一致。公开版不包含本机校订、原始全文或数据库；来源及复用边界见 NOTICE。

本机安装 Playwright 与 Chromium 后，可以把 `WIKI_CANDIDATE_URL` 指向上述服务地址（结尾带斜线），运行 `node tests/site-candidate.mjs` 复验按需加载、坏分片重试、已打开页面断网后的恢复、前进返回和限速冷启动。性能记录分别保存自动化的完整步骤耗时、浏览器收到输入到候选 DOM 更新的耗时，以及双动画帧代理。后者只表示浏览器已有绘制机会。测试涵盖中英混输、组合条件冲突、部分匹配、无结果与清空。输入法事件和极快清空单列为模拟事件，实际输入法和手机真机另验。截图及报告按构建指纹写入 `.local/desk-review/site-candidate-evidence/`。

## 一个查询

搜「黑产 C 轮怎么打？」时，摘要直接解释首次 C 轮所需的累计组数和赏金限制，详情展示各阶段、奖励表及引用。查「Tau」会得到剧情与更新两个候选项。查「膛线」时，完整词典仍保留不同等级的同名游戏 ID。调用方需明确选择，不能取第一个模糊结果。

## 快速体验

Python 3.11 或更高版本，仅使用标准库。无需令牌。先运行离线检查，直接读取公开试点。输出不含外部脚本或访问凭据。

```sh
python -m unittest discover -s tests -v
python -c "import json; print(json.load(open('data/entries.json',encoding='utf8'))[0]['summary'])"
```

在允许访问上游资料的环境中，可按版本清单重建本地数据库。部分 DE 公开地址是滚动更新的。若远端字节变化，重建会停止并保留旧库。持有匹配输入时可以完全离线。请勿将原始输入、生成的本地预览或数据库重新上传。

```sh
python tools/collect.py
python tools/wiki.py build
python tools/atlas.py
python tools/wiki.py preview
python tools/wiki.py query "黑产 C 轮怎么打？"
python tools/wiki.py terms "Serration"
python tools/wiki.py rewards "Vondar Stock Blueprint"
```

浏览器打开生成的 `.local/index.html`。在 Windows PowerShell 中运行完整核验：

```powershell
$env:FULL='1'
python -m unittest discover -s tests -v
```

## 版本与维护

- 本机试点构建对比 18,682 个中英文身份，保留 1,913 张配方与 45,323 行来源。DE PC 掉落表自述日期为 2026-12-16。18 个正向分区独立处理，排除三个反向视图。条目展示的核对项按相同四字段列出，原表块和行数始终在本地保存。
- [数据处理与复核](docs/maintenance.md)说明获取边界、版本变化、受控输入和翻译检查。[来源与复用](NOTICE.md)说明各类内容的使用范围。
- 固定版测试须同时检查来源哈希、数据规模、主键关系、同名分歧、奖励原键及措辞。GitHub Actions 默认只运行离线部分，使用只读权限，无自动写入或部署。
- 稳定查询以条目 id 为准，具体装备对应 game 字段，词条与游戏对象并非总是一一对应。字段仍属试点。使用方请按提交锁定版本。

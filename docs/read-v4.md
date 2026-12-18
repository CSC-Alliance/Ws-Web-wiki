# 双语查询与 Tau 资料 v4

此版本供社区项目试用。查询可在本地运行，原始英文正文、DE 长说明和机器翻译草稿均未写入发布包。项目主页见 [README](../README.md)，署名与使用范围见 [NOTICE](../NOTICE.md)。

## 第三方如何读取

固定同一个 Git 提交，从仓库根目录加载以下文件。不要把不同提交的清单、索引或旧缓存拼接起来。校验失败时沿用上一次通过验证的完整实例。只有正式审查通过的版本可作生产依赖。

| 文件 | 内容 |
| --- | --- |
| [清单](../v4/manifest.json) | v4 结构号、长度、SHA-256、引用的前三版版本、模块提交与掉落日期 |
| [中文资料与索引](../v4/lookup.json) | entries、index、exclusions、sources、patches、labelSource、skillSource |
| [主空间目录](../v3/pages.json) | 固定历史版本的页面 ID、标题、修订、重定向、标签和锚点 |

`version` 标识中文查询包内容。完整缓存键应使用 Git 提交，或同时锁定 version、wikiHash、modules 和 versions。历史目录来自 2026-04-09 的第三方快照，模块与 DE 的日期分别列示。

在仓库根目录运行以下任一示例，无需令牌或服务进程。

```python
from examples.unified import Query

client = Query('.')
result = client.resolve('护送车队 C 轮')
if result['status'] == 'match':
    item = client.get(result['ids'][0])
    print(item['summary'], item['path'])
    print(item['details']['pools']['C'])
```

```js
import {createQuery} from './examples/unified.mjs'
import {readFile} from 'node:fs/promises'

const client = await createQuery('', file => readFile(file))
const result = client.resolve('溺亡帮蛛行使')
for (const id of result.ids) console.log(client.get(id))
```

通过 HTTPS 读取时，Python 使用 `Query(root)`，现代浏览器或 Node 20+ 使用 `await createQuery(root)`。root 为 `https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/<完整提交号>/`，末尾保留斜线。浏览器需要安全上下文提供 Web Crypto。发布包不读玩家账号、Cookie、存储和交易服务。

需要在本机验证浏览器读取时，启动 `python tools/serve.py 18569`。打开 [v4 清单](http://127.0.0.1:18569/v4/manifest.json)，在该页的开发者控制台中运行以下示例。阅读首页仅使用内嵌脚本，禁止动态加载模块。预览服务只提供列明的公开文件和本机阅读功能，不能用作生产服务器。

```js
const { createQuery } = await import('/examples/unified.mjs')
const q = await createQuery(location.origin + '/')
console.log(q.manifest.version, q.resolve('穿甲口径'))
```

## 查询熔城活动

`informer` 的 `reading.cases` 列出各案 ID 及指认前所需线索数。案件的 `reading.hub`、`reading.clues` 与 `reading.reward` 分别提供案发据点、线索总数和装饰词条 ID。`nightwalk` 的 `reading.scenes` 以终点据点映射首次抵达奖励。

三个前注详情的 `reading.challenges` 每行含挑战条件和两项可选效果，`reading.final` 提供完成全部五项后取得的升级。前注数值适用于熔城任务和赏金。查询一般技能或伤害机制时，可通过关联词条识别此地区限定条件。

## 查询科研奖励与全能 Forma

`时光科研`、`深层科研` 的 `reading.drops` 来自三组独立奖池。每行的 `researchPoints` 是解锁这组奖池的档位列表。例如 `[5, 10]` 对应两次白银奖励机会，行中 `percent` 是其中一次抽取的原表概率。钻石的档位为 `[34]`，原表 `origin` 保留 Legendary。 `reading.guaranteed` 按 `item`、`points`、`quantity` 记录两档固定资源奖励。 `reading.eliteUnlockPoints` 是永久解锁精英所需的普通模式点数。

`全能 Forma` 和 `全能 Forma 蓝图` 有独立条目、游戏 ID 和概率列表。旧称 `光环 Forma` 解析到成品。查蓝图时保留科研白银、仲裁、沉沦之地钢铁终层三个原表入口；日历属于条件奖励，在说明与关联条目中读取。成品的日期限定或历史活动同样只在说明列出。虚空余货的 `2X Forma` 指两件普通 Forma，使用 `quantity: 2`。

## 查询三伏天的历史奖励

`三伏天` 的 `reading.season` 记录所收录档期，`endTime` 为 UTC。`reading.pearls` 分别记录每个警报的首通和重玩基础珍珠数，`reading.replayBonus` 单列警报 4 重玩的击杀和助攻。后续复刻按对应档期的货单另查。

`救赎者 深渊外观` 与 `救赎者 烈焰外观` 对应两个稳定游戏 ID。`reading.exchange` 中的 `item` 和 `currency` 均是可传给 `get` 的 ID，`price` 对应该条记录的 `year`。两件暂载 2026 年的兑换依据；2025 年的价格变化可在词条的证据链接核对。

## 查询历次行动的赋能货单

可按中文或英文搜索猩红之矛、奥影之毒、合成兽像的悲鸣和兽之腹，也可先查赋能，再跟随关联条目回到历史活动。活动详情的 `reading.offers` 和赋能详情的 `reading.archiveOffers` 使用相同记录。每条以 `event`、`year` 与 `item` 区分。可用 `get` 读取 `event`、`item` 和 `currency` 指向的条目。

`price` 是每 `quantity` 份所需的货币数量，`source` 是当期价格证据。`status` 为 `historical` 的记录属于已结束的档期。兽之腹另有每种赋能的玩家限购 `limit` 和是否需氏族商店的 `clan`。活动的 `reading.seasons` 记录各期日期与 UTC 结束时间，兽像商店另有 `shopEndDate`。当前掉落仍查 `reading.drops`，常规扬升兑换的是残存微粒。

## 查询安魂遗物和安魂通牒

读取「安魂永恒遗物」的 `reading.drops` 得到赤毒虹吸器和赤毒洪潮的任务结算。开启规则见 `reading.openingPool`。当 `status` 为 `raw-total-incomplete` 时，`rawRows` 是供核对的原表记录。当前八行各为 9.50%、合计 76.00%，`weighting` 单独记录公告确认的等权机制。

「赤毒虹吸器」的 `reading.harvest` 保存更新 45 确认的成功采集区间。普通虹吸器为 1,100–1,400，洪潮为 2,000–2,800。两项专指赤毒产量，遗物的任务结算仍从 `reading.drops` 取得。

安魂 I 至 IV 遗物的 `reading.drops` 只含四种精炼档的开启奖励，获取途径见 `reading.exchange`。安魂通牒的每周兑换同样读 `reading.exchange`。按 `merchant` 读取 Palladino，可在其 `reading.offers` 查询完整的安魂货单，逐项读取货币 ID、单价、交易数量与限购。

## 查询霰弹·逆转的等级效果

`reading.effectRanks.levels` 从 0 级排至 5 级。每级分别提供 `weakPoint` 的暴击几率和 `nonWeakPoint` 的暴击伤害，弹丸数、时长与效果值都在对应分支。实际生效版本见 `version`，低等级证据见 `source`，满级再以 `maxRankSource` 指向的公告核对。

## 查询荣誉称号和钢铁精华

搜索称号可读取 `reading.exchange.costs`，每项列出数量、游戏 ID，以及存在相应公开条目时可供 `get` 使用的 `id`。罗瑟称号商店与专精学派称号的完整公告清单读取 `reading.offers`。昵称位置以 `reading.titlePlacement` 给出。若状态是 `source-conflict`，读取两条来源字段，等待客户端确认。

钢铁精华的 `reading.drops` 是按敌人区分的掉落记录，`reading.fixedRewards` 按警报完成、航道星舰结算、开启自己的遗物和熔城赏金分别给出固定数量及证据。航道星舰的 `reading.trophy` 为独立的一次性奖杯奖励。Teshin 商店用 `reading.offers` 保存常见商品的价格、每份数量及适用的周期限购。

## 查询熔城的声望和资源

reading.separateSourceRows 用于保留不能并入当前获取路径的原表记录，例如历史快照或尚未确认具体适用条件的行。可选的 reading.separateSourceRowsNote 说明这些记录与现行公告的关系，阅读器和静态候选都会展示该说明。出现新公告但旧表未更新时，应明确写出各自版本与尚未发布的字段；不得将旧池权重套用为新版本的单件概率。

波陶奖章可按名称或游戏 ID 读取。每张牌兑换的声望在 `reading.standing`，赏金记录的单次结算数量在 `reading.drops[].quantity`。例如原表 55–60 级赏金结果中的 J 牌是一次 4 张，每张向加尔文兑换 1,000 声望。赏金的原表等级不替代接取面板。

筹码会按星图、跨据点和赏金列出概率。未确定适用条件的 270,000 筹码单行表块可在 `reading.separateSourceRows` 回查，普通结算统计只读 `reading.drops`。所有行的 `positions` 对应锁定 DE 掉落快照。

## 查询熔城武器蓝图

装备条目如「达博姆」可读 `reading.blueprints`。其中 `main` 是主蓝图条目 ID，`parts` 数组按 `[部件蓝图条目 ID, 制造所需的成品部件数量]` 排列。部件的制造用量与单次奖励的数量分别读取。例如达博姆需刀刃与握柄各两件。

蓝图条目的 `reading.drops` 按原表入口和轮次列出单次奖励概率。可选的 `positions` 保留同一条记录在锁定快照里的全部 `[block, pos]` 位置。完全相同的重复表块共用一条记录，星图与跨据点各自保留。跨据点的 `origin` 含 DE 原文标签，实际开放入口以客户端为准。

## 读取 Mod 的满级效果

用 `resolve` 选定版本后，读取 `get(id)` 返回的可选 `tip`。当前 179 张 Mod 卡沿用已有的 `title`、`text` 和 `url` 字段。机器人可将标题和正文一起发送并保留引用链接。标题标明适用对象。可升级的 Mod 显示满级等级，只有一档的 21 张标为固定效果。其中 128 条说明的 url 指向 DE 英文导出 JSON，可按 game 对应 uniqueName 查找。简中依据见同版 sources 下的 ExportUpgrades_zh.json。机器人只需要显示简明效果，不必对每次查询重新下载导出。缺少该字段的同名版本不能借用别张卡的效果。多档数值仅供本机阅读，客户端不可根据满级数值作线性推算。

```python
from examples.unified import Query

q = Query('.')
for key in q.resolve('星体切砍')['ids']:
    card = q.get(key)
    if card.get('tip'):
        print(card['zh'], card['tip']['title'], card['tip']['text'], card['tip']['url'])
```

[PC 更新 45](https://www.warframe.com/en/patch-notes/pc/45-0-0) 的 40 项物理伤害 Mod 调整中，39 张已有公开卡获补充。重创 Prime 在锁定导出中为隐藏记录。穿甲口径、破裂填装、枪膛、螺钻打击的公告伤害类型与双语导出不同，保留分歧说明。未来可能增加的效果不算作已有加成。

## 返回值与同名

- resolve 支持中英文、已维护的别名、游戏 ID 和完整查询 ID。输入先进行 NFKC、转小写、去空白及末尾问号。显式 `id:racket` 获取机制词条，`wiki:Disruption` 或 `wiki:1421156` 限定历史目录。
- `match` 表示唯一命中。遇到 `choose` 展示全部候选，按 type、variant 和 game 区分。黑产有任务说明和地图资料，膛线有三个同名版本。网页可先展示任务机制，同时保留地图选择。机器人不应擅自认定某个版本。
- `conflict` 说明已知条件互相冲突，例如 Yareli 主蓝图与道场。显示 reason 和可选的 see。其余无对应项返回 `missing`。不要拼合不同条目的多个字段来断言获取路线。
- get 只读确定的 ID。普通资料含 zh、en、type、summary 与 path，按类型附加 game、attributes、rows、details、links 等。路径是站内 fragment，站点部署后再拼接正式域名。历史目录只有定位数据，未写中文说明时不得补造摘要。历史 target 为 null 表示非重定向，0 表示主空间内目标未解析，正数指最终页面 ID。
- 各语言示例采用相同数据。更多历史关联、配方和技能按 v3 合同取用。迁移时先比较两个版本的 ID 集合。旧 ID 不再存在便停止提供旧回答，保留旧提交以便复核。不要按显示名称迁移同名游戏对象。

## 区分任务和奖励池

搜索 `安保速通装置` 或 `Security Bypass` 会返回 `choose`。保留普通生存与熔城生存两个选项，向用户展示各自的摘要。已知场景时可用 `普通生存`、`Fornax Survival Rotation C` 等限定查询。后者确定任务，具体奖励仍从该任务的 `details.pools.C` 读取。返回的 ID 指向任务本身，不含当前选中的轮次。

中文攻略可从 `details.how`、`details.note` 和可选的 [轮次表](read-v3.md#读取轮次表) 取值。关联阅读时先将攻略 `details.links` 中的数字页面 ID 转为 `guide-页面ID`，再与顶层可选的 `links` 合并去重。顶层已经是可直接传给 `get` 的 ID。材料 `永冻晶矿` 和挖掘攻略提供双向入口。

## 概率与证据

Tau 的 12 个星图任务各自绑定 DE PC 原表完整地点键。详情中的 pools 按 A、B、C 或 single 列出每行的简中标签、英文名、原始百分数字符串。single 表示掉落表中没有轮次标签。相同地点的表块只有在阶段、奖励、概率和出现次数完全一致时才共用一份展示，每个原始块号仍列在 blocks。不同入口不相加。星图、据点赏金和跨据点线路不可替换。

无尽任务另有可选的 `details.rotation`：`pattern` 按四次结算给出 A-A-B-C 顺序，`milestones` 逐次说明触发结算的任务进度，`condition` 记录撤离／继续条件，`basis` 与 `basisNote` 区分任务专属明文和 Wiki 通用规则推导，`sources` 是可在顶层 `sources` 中解析的稳定来源 ID。奖励概率仍逐项读取 `details.pools`，不得将四次奖励池的概率相加。卵石按每 5 分钟结算；珊瑚石只明确记载三次成功授粉后出现首个撤离／继续点，不把授粉次数外推为每一轮的固定长度；玄武岩的 A-A-B-C 来自 Wiki 无尽任务通用规则，Convoy 专属模块没有单独轮次字段，页面会明确展示这一证据层级。

赏金的 parts 列出部件、据点、英文蓝图名和四档最终阶段记录。每条依次为原表等级、百分数、表块和行号。面板等级须按接取界面核对。作乱的破坏价值和护送车队首辆抵达属于撤离条件，DE 掉落表本身不记录玩法到奖励轮次的映射。黑产交付轮次沿用 v1 的指定修订。

v4 以 DE 表为概率依据。2026-12-16 对照 Wiki 模块时，橄榄石与硅石均有 1,500 内融核心和 Coleoptera Lashalus 的概率记录差异，玄武岩 C 轮有 Axi F6 与 Neo F6 名称差异。逐行复核由 `python tools/companion.py` 生成到本机 `.local/tau-comparison.json`。同名货币的数量比较允许计算捆数与单份数量的乘积，页面保留原始数量表示。

通过现有的 resolve 和 get 可读到五个任务说明。例如「异化区 C 轮」定位 mission-alchemy，「仲裁挖掘」定位 mission-arbitrations，「Harrow 系统 叛逃」定位 mission-defection，「墓垒 镜像防御」定位 mission-mirror-defense，「涂沃主厅 C 轮」定位 mission-zariman-cascade。简明答复读取 summary，分步说明和出处读取 reading.steps 与 reading.sources。「虚空覆涌」可返回多个候选。只要查询指定了扎里曼节点，就能定位其单独的词条。

公开的 13 件 Tau 赋能使用稳定的 arcane 条目 ID，game 是 DE 游戏 ID，variant 为适用装备。以 `resolve('赋能·切除')` 或 `resolve('Arcane Excision')` 查 ID，再用 get 取得 summary、reading 和 links。「赋能·剔除」也是同一 ID 的历史译名。霰弹·逆转的条目将生效版本和后续公告分行，读取时保留这一条件。熔城四件赋能的获得说明引自官方公告，无独立 DE 原表概率。另有 120 件经核对的赋能资料和赋能·充沛的原有词条。另有 40 件声望或历史活动赋能，沿用同一查询格式。查看「声望兑换」取得地点、等级及价格，查看「历史活动」核对档期。组合近战、组合枪与正直系列在这批资料中最高 3 级，魔导系列最高 5 级。可以检索「技能免耗赋能」定位赋能·坚定，再由残差或定理词条查看另一组可配合的赋能。

常用赋能也用相同方法读取。查询「无情赋能」「死首赋能」或「熟练赋能」会列出主要与次要两种，按 variant 提示用户选择，别自动取第一条。获取说明和池条件在 reading.steps。赋能·电池的普通和钢铁之路记录分别说明池触发率与池内概率，计算前保留两项及难度标签。

查询「组合枪」可阅读组装与镀金说明。两个商人指南的 reading.offers 保留 item 指向部件条目，并以 blueprint 指向单独的蓝图条目，blueprintGame 是蓝图游戏 ID。蓝图的 reading.result 指向成品部件，construction 提供现金、制作秒数及 materials。每项材料保留 entry、game、中英文名称与 quantity，可跳转至材料条目。价格指蓝图，rank 指所属集团等级。握把的 weaponSlot 标明成品使用主要或次要武器栏位。三个旧模块缺列的主要握把附有来源差异和游戏内确认提示。

组合枪所需的 20 种精炼矿石和宝石可从材料词条进入对应蓝图。reading.construction 记录每次产出 quantity、reusable、现金、耗时及原料。货单条件按固定商人模块列出，购买条件与制作材料分开。

组合枪用到的 20 种鱼类材料在材料词条的 reading.steps 列出拆解对象和固定 DE 导出所述的地点、天气或其他来源。鱼类拆解与储藏箱、赏金或敌人来源分列，导出未提供概率的途径不填概率。

其余 12 种野外与通用材料按固定资源描述提供地区或采集方式，并在 reading.drops 保留奥布山谷及魔胎之境赏金的 75 条原表行。每行保留入口、轮换、阶段、单次概率与数量。奖励表以外的拾取和容器途径不赋予概率；其他任务和活动的原表行未纳入这一批。

查询「佩里塔珍稀标本」或「裂刃部落声望」可找到总览。六种标本也可用 DE 中英文名及游戏 ID 单独查找。标本条目中的 `reading.standing` 为单件兑换声望，`reading.drops` 保留每条记录的原表分类、地点、轮次、进池条件、行概率和位置。原表概率为百分数文本。保留 `section` 和 `gate` 后再展示，避免把远古重击者的击杀掉落与石榴石任务结算算成同一个奖励池。

「佩里塔腐蚀 Mod」「Tau 伤害 Mod」和「Tau 弱点 Mod」可查对应系列。单张 Mod 继续使用原有 ID 与等级资料，新增的 `reading.drops` 保留进池条件和池内概率。可辨认的敌人有独立 `entry`，原表列出而未定位出场的来源以 `entry: null` 表示。七张腐蚀 Mod 可使用 PC 45.0.2 前的英文名查询同一张卡。

可用「赋能抗火」「赋能抗冰」「赋能抗辐射」直接定位各自抵抗的异常类型。「回满护盾赋能」定位赋能·壁垒，关联阅读中保留持续护盾恢复的赋能·神盾。科研及沉沦之地的奖励说明使用任务原表的条件和池名称。调用方读取摘要时，保留满级、触发对象和适用入口等条件。

敌人模块只提供有依据的区域、派系和已知档案字段。扫描数不明确时省略。项目名称对照来自 [固定词表](../data/tau-labels.json)。引用与改编的模块数据按 [模块源说明](../NOTICE.md) 保留来源和署名。

## 一次查询多个名称

Python 和 JavaScript 均可调用 `lookup(["膛线", "护送车队 C 轮", "wiki:Disruption"])`。第二参数可选，例如 `lookup(["作乱"], "任务")`。每次接收 1 至 100 个非空字符串，每个最多 256 个 Unicode 码点。按输入顺序返回 version 与 results，保留重复问题。每项包含 query、status、options。match 才是唯一命中。choose 显示所有候选及版本，missing 无匹配，conflict 保留 reason 和 see。类型精确筛选不会取消冲突，不能用第一项代替玩家选择。

每个选项含 id、type、en、zh、path 及可用的 variant 和 summary。历史档案另含 revision、target、anchor，可能没有中文说明。需要完整字段再用 get(id)。相对路径由下游拼接自己的前端地址。无须增加网络请求。此扩展只改变 SDK，沿用原 v4 数据和哈希。

## 技能和深溯池

在包含 skillSource 的 v4 版本中，两个客户端提供相同的可选方法。下面的 q 表示已通过清单校验的实例。

```python
decoy = q.skill("loki", 1)
for key in decoy["skill"]["augments"]:
    print(q.get(key)["zh"])
reward = q.recall("Dactolyst", "B")
print(reward["rows"], reward["path"])
```

```js
const decoy = q.skill('loki', 1);
const names = decoy.skill.augments.map(k => q.get(k).zh);
const reward = q.recall('Dactolyst', 'B');
```

- skill 接受战甲条目 ID 和 1 到 4 的整数。未知战甲返回空，非法槽位报错。战甲的 skillSlots 以槽位字符串为键，共用同一 DE 技能 ID 时共用技能条目。skill.owners 包含该技能对应的全部已收录战甲。matched 表示与 Wiki 技能模块的一致性。augments 是已绑定的 Mod 条目 ID，空数组不能推断没有强化。byEffect 是其中经 DE 英文技能强化说明、适用战甲及名称唯一交叉确认的子集。其余关联按模块标识核对。来源见 skillSource 和 [署名与复用](../NOTICE.md)。
- recall 接受 Hunhullus、Dactolyst 或 Vanguard 和大写 A、B 或 C，非法参数报错。每行依次为显示名、英文名、百分数字符串、DE 原表块和行位置。origin、sources 和 path 分别给出原表入口、出处与选中状态链接。每次遭遇战结算 B，每满三次另结算 A，任务完成时结算 C。三场回忆各自保留全部行，不跨入口合并。结算条件查[英文 Wiki](https://wiki.warframe.com/w/The_Perita_Rebellion#Rewards)，入口及名称查[DE 简中](https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0)，数值以 [DE 掉落表](https://www.warframe.com/droptables)固定快照为准。
- 抒情桥、人格超核、蛔虫 Prime 可直接用双语名或完整游戏 ID 查询，`reading.drops` 只列该材料对应的普通回忆 B 池。有罪之人单独用节点 `SolNode257` 查询，首通和重复通关在 `reading.steps` 中分开。其 B 池原表记录在 `reading.separateSourceRows` 中，触发条件需再查实战，不能假定沿用普通回忆的每次遭遇战结算。入口及通关信息参见 [DE PC 更新 42](https://www.warframe.com/en/patch-notes/pc/42-0-0)与[英文 Wiki](https://wiki.warframe.com/w/The_Guilty#Rewards)。
- `marie-leroux` 关联五件工匠使文物，可按中英文名或「专精学派 工匠使文物」查购置成本和解锁条件。`artifact-thara` 等为稳定的知识库 ID。常设文物按三种回忆材料各 150 份结算，轮换商品读取另列。玛丽每天 00:00 UTC 刷新，回忆材料包为 15 份，费用和具体品种查游戏内界面。[DE PC 更新 41](https://www.warframe.com/zh-hans/patch-notes/pc/41-0-0) · [英文 Wiki 商店说明](https://wiki.warframe.com/w/Marie#Browse_Items)
- 机器人可以先展示 summary，再附上 path。应用自行提供站点基址。原始正文与 DE 长文仍仅在本机阅读。

本机静态候选可以打开 `#entry/racket?pool=C` 和 `#entry/perita-rebellion?recall=Dactolyst&pool=B`。第二条只展示选定回忆的奖励表，切换回忆会保留所选奖励池。候选赏金卡按据点、部件、原表等级和最终阶段列示，面板等级仍由玩家在接取时确认。

## 普通战甲的蓝图与制作清单

从包含 foundry 字段的固定版本读取。Python 和 JavaScript 实例均支持以下操作。

| 调用 | 用途 |
|---|---|
| `q.frames()` | 按英文名排序的 67 套普通战甲 ID |
| `q.frames("dojo")` | 整套从道场取得，包含不需要研究的祭台 |
| `q.frames("dojo-parts")` | 部件在道场，主蓝图从其他地方取得 |
| `q.frames("research")` | 至少一张需要道场实验室研究的蓝图 |
| `q.blueprints("loki")` | 按知识条目 ID 查询整套和用料 |
| `q.blueprint("Loki 系统蓝图")` | 保留精确查询结果，并在 foundry 中指向具体部件 |
| `q.blueprint("Loki 制作材料")` | 在 foundry.path 中返回用料页深链接 |

静态候选支持 `#entry/frame-atlas?filter=dojo`、`#entry/loki?piece=bill`，以及各部件 ID 指定的 `piece`。声望等级和原表证据随部件显示，历史活动记录默认折叠。对接前端时，请保留这些分类和获取条件。

```js
const hit = q.blueprint('Brysko 机体蓝图');
if (hit.foundry) {
  const {parts, selected, path} = hit.foundry;
  const piece = parts.find(p => p.entry === selected);
  console.log(path, piece?.caution, piece?.evidence, piece?.routes, piece?.drops);
}
```

```python
hit = q.blueprint('Yareli')
if hit['foundry']:
    plan = hit['foundry']['plan']
    print(plan['credits'], plan['materials'])
```

- resolve、lookup 和历史词条 ID 保持兼容。blueprint 保留相同的 status、ids 和冲突建议。非普通战甲或未唯一匹配时 foundry 为空，不能把 Prime 关联到普通战甲。blueprints 直接接收条目 ID。核对版本后再使用新增方法。
- `parts[].evidence` 是与该蓝图注记相连的可选出处列表，每项包含 `label` 和 `url`。录像中的接取等级和难度保存在注记里。掉落条目与概率仍读取 `parts[].drops`。
- plan.credits 为每张配方各制作一次的费用总和，不包括购买、研究或加速。材料按游戏 ID 汇总，排除同一套内的中间产物，其他战甲成品保留为外部用料。ingredients 对应的材料保存在各 part.materials，entry 可以为空，仍有游戏 ID 与数量。Equinox 的 parent 关系保留两层子配方。
- 所有 parts 均给出 recipe、reward、entry、parent、path、label、seconds、credits、materials、routes、drops 和 caution。routes 的 condition 表示额外条件，不能单独作为获取方式。circuit 只表示普通无尽回廊的目标档位，不保证当周开放。replacement 为补领。来源链接见 source。
- drops 保留原表 section、origin、stage、gate、block、pos、percent，display 用于展示。percent 为百分数字符串。gate 非空时须单独展示表头条件与池内概率。archive 标记历史、活动或旧入口，其余行也不能据此推断实时开放状态。遇到 caution 应同时展示说明。不能合并行概率或将掉落率解释为时间效率。
- 直接消费原始包时，foundry.frames 的 routes 为规则 ID，需要查 foundry.rules；客户端方法会自动关联规则及部件路径。筛选顺序和中文标签由 foundry.order 与 foundry.filters 提供。

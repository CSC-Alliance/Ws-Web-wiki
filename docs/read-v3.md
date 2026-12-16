# 历史页面索引、中文说明与反查 v3

这是与 [v1 编辑词条](read-v1.md)、[v2 资料卡](read-v2.md) 配套的静态目录。运行时无需抓取 Wiki。使用同一个 Git 提交的完整文件，校验清单后再切换版本。v1、v2 文件未替换。

## 快照和内容

[LLukas22/wf-wiki 的固定数据集](https://huggingface.co/datasets/LLukas22/wf-wiki/tree/5f787139f961eefcdcf7c412bd39d974eccd933b) 标记的最近快照时间为 2026-04-09 17:39:11 UTC。作者归属 WARFRAME Wiki contributors，按记录中的标题和修订号回查贡献历史。详见 [NOTICE](../NOTICE.md)。从该版本提取页面定位事实与跳转关系，编写独立中文说明。公库无英文页面正文、个人主页或讨论内容。资料库另有 171 个独立历史引用，含比这个数据集更新的版本，见 [引用表](../data/wiki-index.json)。两者不得相互替换。

| 文件 | 用途 |
|---|---|
| manifest.json | 架构号、固定数据集提交、快照日期、v2 版本、文件长度、数量、摘要 |
| pages.json | 主命名空间 28,949 个页面 ID。每项依次为标题、修订号、跳转目标、显示标签、锚点 |
| guides.json | 14 篇原创说明，带操作要点、适用范围、关联页面、引用版本，部分含轮次表 |
| uses.json | 材料游戏 ID → 成品资料卡 ID、配方游戏 ID、单次用量 |
| skills.json | 技能游戏 ID → 使用该技能的战甲资料卡 ID |
| headings.json | 111 个常用英文章节名与中文对照 |
| metrics.json | 资料卡 ID → 两种语言原始导出一致的数值。119 个战甲，592 个有有效暴击倍率的装备 |

跳转目标为 null 表示当前记录不是重定向，正整数为本快照中解析到的最终主条目，0 表示主条目范围内未解析到目标。保留标题对应的原始页面 ID 与节锚点。zh 标签来自明确编写的说明或唯一同名双语标签，只用于检索，不等价于身份、版本或获取方式。中文说明仅覆盖 guides.json 列出的页面。若有独立新版本，应核对变化后更新说明。中断矩阵从第 1 轮到第 4 轮及以后，每行按守住 1 至 4 个导管排列。其他带 matrix 的说明依次列出 A、A、B、C 的达成点。

## Python

在仓库根目录运行。查询会返回 ID 数组，多义时保留候选。机器人可以返回说明、历史依据和链接。没有说明时只展示索引信息，不自动套用同名对象的机制。

```python
from examples.atlas_reader import Atlas
from examples.reference import Reference

atlas = Atlas("v2")
ref = Reference("v3", atlas)
hits = ref.search("中断 C 轮")
if len(hits) == 1:
    page = ref.page(hits[0])
    print((page["guide"] or {}).get("summary", page["title"]))
    print(page["url"], page["snapshot"], page["source"])
cell = atlas.get(atlas.search("Orokin Cell")["ids"][0])
print(ref.relation(cell["game"])["uses"][:2])
```

## JavaScript

Node 22 或现代浏览器。通过受信任 HTTPS 目录或本地预览服务读取。

```js
import {openAtlas} from './examples/atlas_reader.mjs';
import {openReference} from './examples/reference.mjs';
const root = 'http://127.0.0.1:18569/';
const a = await openAtlas(root+'v2/');
const r = await openReference(root+'v3/',a);
const hits = r.search('Disruption');
if (hits.length===1) console.log(r.page(hits[0]));
const card = await a.get(a.search('Gauss Prime').ids[0]);
console.log(await r.metrics(card.id));
console.log(await r.relation(card.facts.abilityIds[0]));
```

远端使用 `https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/<40位提交哈希>/` 作为 root。远端只提供静态目录，下载字节损坏或 v2 版本不兼容时应保持旧实例并报告。页面链接指向历史修订。暴击几率和触发几率为 0 到 1 的比值，显示时乘 100。暴击倍率为倍数。数值对应导出记录，其他攻击模式可能不同。

## 读取轮次表

`guides.json` 按页面 ID 查找。中断的 `matrix` 四行对应第 1、2、3、4 轮起，每行的第 1 至 4 个字符分别对应守住 1 至 4 个导管。其他带时间、波数、台数或轮数的数组给出普通模式首次 A、A、B、C 的达成点。间谍按成功取回的数据份数查看说明，不要给没有数组的条目补通用轮次。页面的 `revision` 和关联页面仍按原结构读取。

## 自建本地历史资料库

1. 按 README 完成固定版数据构建。可选保留在 .local 的独立依赖通过 `python -m pip install --only-binary=:all: --target .local/columnar duckdb==1.4.3` 安装。本地历史库需要 Python SQLite 启用 FTS5。
2. `python tools/archive.py fetch` 只读固定第三方快照，校验 128 个文件摘要、逐页 SHA-1 与字节数，生成 .local/archive/index.sqlite。已有文件时用 `python tools/archive.py build` 离线重建。主命名空间 9,622 个非空非跳转条目进入全文索引。原文作为不可执行数据，Lua、模板和外部引用均不执行。静态关系提取仅涵盖明确写出的链接和调用。
3. `python tools/directory.py` 校验 v3。只有维护者更新过固定版本、核对过引用和差异后才用 --write 重新生成。运行 `python tools/wiki.py preview` 和 `python tools/serve.py`。在维基索引输入英文短语，点击“搜英文全文”。只在回环服务内开放主条目全文检索与分页源文，静态文件打开时使用外部修订链接。对外部署不应暴露该本地接口。
4. `python tools/archive.py poll` 仅读数据集版本，将结果写入本机 checks.sqlite。按数据集提交去重，网络失败独立记为 unavailable。无变化仅说明数据集没有新提交，不能代表 Wiki 没有新编辑。DE 更新另用 `python tools/changes.py --check-de`。
5. `python tools/archive.py candidate` 检测新版本，出现变化时把输入、候选库和报告隔离到新提交目录。比较页面 ID、修订、改名、缺席、旧修订和模板依赖。显式模板、模块调用及其命名空间内的跳转也参与依赖传播。例如文章通过旧模板名调用新版模板时，新模板改动会把原文章加入重审清单。已有历史库用 `python tools/archive.py build` 重建后获得修正。缺席不能推断页面已删除。读取差异后核对来源、语义和缺项，保留旧版本。多个候选按提交隔离。不得自动覆盖现行快照。
6. 本轮未开启定时执行、外发邮件或自动发布。完整核验在 FULL=1 和 ARCHIVE=1 环境下运行 `python -m unittest discover -s tests`。仅有公库文件时离线测试跳过依赖本机输入的项目。

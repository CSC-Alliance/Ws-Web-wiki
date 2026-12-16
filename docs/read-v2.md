# 双语资料卡 v2

本版本提供按游戏对象查询的静态 JSON。用固定 Git 提交的文件路径即可完成一次查询。没有远程搜索服务、令牌、用户资料或自动发布任务。使用范围见 [NOTICE](../NOTICE.md)。

## 选择数据

- 查某个战甲的技能、制作材料、Mod 等级或地图基础等级，用 [v2 清单](../v2/manifest.json)。10 类共 4,338 张卡片，其中 119 个战甲身份包含不同版本。该数字不能作为普通战甲套数。
- 查黑产 C 轮、任务限制、奖励证据或手工复核过的组合问法，用 [v1](read-v1.md)。有 11 个 v2 对象的 `editorial` 指向 v1 详情。加载时对比 `manifest.editorial` 与 v1 清单中 catalog 的 SHA-256。两库条目不能直接相加。
- 在本机处理 18,682 个双语身份或 45,323 条掉落行，按 [维护说明](maintenance.md) 从相同输入自建只读库。公库不提供原始数据镜像。历史英文 Wiki 引用不代表已同步的正文或最新修订。

## 接入示例

Python 3.11 及以上版本，在仓库根目录运行。首次查多义词返回候选，机器人应让用户选择具体 ID。

```python
from examples.atlas_reader import Atlas, changes
a = Atlas("v2")
choice = a.search("膛线")
for i in choice["ids"]:
    print(i, a.names[i][:4])
result = a.search("Gauss Prime")
if result["status"] == "match":
    card = a.get(result["ids"][0])
    print(card["summary"], card["recipes"][0]["ingredients"])
```

Node 22 及以上版本或支持 Web Crypto 的现代浏览器，可从同源静态目录读取。最后的斜杠必须保留。

```js
import {openAtlas, changes} from "./examples/atlas_reader.mjs";
const a = await openAtlas("http://127.0.0.1:18569/v2/");
const result = a.search("Serration");
const choices = await a.batch(result.ids);
console.table(choices.map(c => [c.id, c.zh, c.variant]));
```

远端读取时将 base 替换为 `https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/<40位提交哈希>/v2/`。正式接入可自行托管对应的静态文件。不要跨提交拼装文件。浏览器跨域读取还需要目标托管方的 CORS 策略允许。

## 返回与版本

1. 两套客户端均按名称或短 ID 精确查找。名称经 NFKC、小写和移除空白处理。状态为 `match`、`choose` 或 `missing`，返回 `ids` 和 `version`。空结果只说明当前范围未收录。输入名称不会被用于拼文件路径。
2. `names.json` 以短 ID 为键，值为中文名、英文名、类别、版本标识和单卡 SHA-256 的五元数组。短 ID 为 DE 游戏 ID 原始 UTF-8 字节的 SHA-256 前 16 位十六进制，构建时拒绝碰撞。保留完整 `game` 供跨库关联。版本标识中的短码只用于区分同名记录。
3. 按 ID 首字符读取 `part-0.json` 至 `part-f.json`。每卡包含 id、game、zh、en、kind、summary、source、facts。source 与语言后缀对应清单内的输入 URL 和摘要。术语由同一 ID 配对。可选 recipes 的 recipeId 对应 ExportRecipes，count 为单次产出，credits 为现金，seconds 为秒数，ingredients 按原顺序保留数量和双语身份。无 recipes 不能推出不可制作。
4. facts 按类别提供技能及技能 ID、区域和等级范围、Mod 等级上限和带符号的基础容量、段位、材料用途数或配方数。recipeCount 按原始蓝图 ID 去重，visibleRecipeCount 仅统计本地可展示的关系。scope 为 v1-variant 的记录仅沿用已复核的历史字段。3 级膛线没有推测容量。各字段都不能推导敌人出场率、任务奖励轮次或可交易状态。
5. `all()` 遍历全库，`batch(ids)` 按输入顺序返回卡片。同版本可直接复用实例。更新时把旧实例作为第二个参数传给 Atlas 或 openAtlas，再调用 `changes(old.names, next.names)` 获取 added、changed、removed。更新搜索服务前先完整校验新版本，保持旧版本可回退，移除失效 ID。校验失败时不替换旧实例。
6. 校验算法为 UTF-8、按键排序、紧凑 JSON、末尾单个换行。manifest.version 为移除 version 后的摘要前 16 位加 v2- 前缀。文件按原始字节校验长度和完整 SHA-256。摘要用于发现混版和损坏，源可信性依赖使用方选定的提交和托管位置。

## 自建库查询

```sql
SELECT reward,zh,method,section,origin,stage,gate,percent,block,pos
FROM bilingual_rewards WHERE zh='Forma 蓝图 ×2' ORDER BY block,pos;

SELECT c.recipe,c.quantity,t.en,t.zh
FROM component c JOIN terms t ON t.id=c.material
WHERE c.material='/Lotus/Types/Items/MiscItems/OrokinCell';
```

本期 2,900 个不同奖励名称和 45,323 行均有显示标签。原先保留英文的 60 行采用项目词表或市场对照，见 data/drop-labels.json。标签可能保留游戏内的英文写法。method 记录直接双语映射、蓝图、分类消歧、大小写对照、计量单位等依据。标签不能作为 ID。未匹配项的 zh 保持 NULL，读取时回退到 reward。原始记录以快照、block、pos 为准，gate 存在时区分表头条件和行内概率。

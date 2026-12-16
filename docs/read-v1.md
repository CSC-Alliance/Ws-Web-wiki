# 读取 WFSpeed Wiki v1

这是可直接读取的静态社区试点。可按提交固定版本，无账号、密钥或常驻服务依赖。19 个编辑词条和 2 个膛线版本记录共用 21 个稳定 ID。整库术语、原始掉落表、译稿和 100 条本地校准集没有随包分发。使用范围见 [NOTICE](../NOTICE.md)。引用原始链接，保留条目来源、贡献者和版本信息。能读取不表示已获得上游素材、全文翻译、再分发或商业授权。

## 最短路径

1. 选定一个经过审核的 40 位 Git 提交。读取 `https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/<commit>/v1/manifest.json`。已下载仓库可直接使用 `v1/`。测试最新试点可以使用 main，正式消费者建议固定提交。
2. 在同一提交下读取清单指向的 `catalog.json`，使用文件原始字节校验长度和 SHA-256。禁止先解析再序列化计算。校验用于发现错版与损坏，不能代替可信的版本选择。
3. 仅当两份文件完整一致时，一次性替换整个读取实例。v1 采用全量小包。更新时删除旧记录，包括旧索引、旧别名和关联缓存。禁止把新旧对象合并。源被撤权时同步停用旧缓存。一般网络故障可沿用仍有权使用的上一个完整快照并标注版本。
4. 不要逐个查询请求 GitHub。缓存已校验的完整数据。首次读取失败、未知 schema、无权限或超出 4 MiB 限制时拒绝新包。不要把 HTML 错误页解释为空数据。内容摘要、哈希版本和公告日期分别表示不同的事。

### Python 3.10+

```python
from examples.reader import load, search, reply
book = load("v1")  # 或固定提交的 https://…/v1/
print(book["manifest"]["version"])
print(search(book, "Tau"))  # choose，显示两个候选
print(book["entries"]["stock"]["fields"]["summary"])
print(reply(book, "黑产 C 轮怎么打？"))  # 仅格式化，不发送
```

### JavaScript

在 Node 20+ 或本地受信任的现代浏览器应用中导入已审核脚本。URL 基址必须以斜杠结尾。不要把第三方数据作为 HTML 执行。

```js
import {load, search} from "./examples/reader.mjs";
const wiki = await load("https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/main/v1/");
const result = search(wiki, "膛线");
const candidates = result.ids.map(id => wiki.entries[id]);
```

命令行可运行 `node examples/query.mjs v1 "Forma"`。前端若受跨域或网络限制，先校验并缓存可用版本，在许可范围内从自己的后端读取。

## 字段关系

| 对象 | 读取方式 | 约定 |
|---|---|---|
| manifest | schema、version、entries、bytes、sha256、path、update、removed、scope、dropDate | version 指向本包，dropDate 仅为 DE 表日期。首次发布 removed 为空 |
| entries | 按 ID 取嵌套记录 | zh、en、type、summary、rows、alias、links、sources、reviewed。game 可为空，同名用 variant 和 game 区分 |
| index | 规范化查询 → ID 数组 | NFKC、忽略大小写与空白、去末尾问号。使用提供的读者示例。ID 读取与文本检索分开 |
| exclusions | 不相容的组合 → 建议查看的 ID 和说明 | 不返回伪命中。别把两个渠道拼成一个结果 |
| fields | 条目内部稳定字段键 → title、facts、sources | summary 对应摘要。详情按标题对应，位置不是 ID。无奖励关联的字段应看资料来源 |
| facts | 事实 ID → section、origin、stage、reward、quantity、percent、positions | percent 是百分数字符串。quantity 单独表示一次结算数量。positions 是锁定原表的表块与行号，不代表独立机会。stage 空值保留原意 |
| sources | 来源键 → url、revision、usage 及可选 credit、history | revision 可为指纹、历史版本或 null。空值只支持页面定位。保留署名和原链接 |
| cycle | 仅在有明确机制证据的词条存在 | groups、order、firstC、task 分别给出每次所需组数、顺序、首次 C 轮组数和任务原键 |

精确查询返回 match、choose、conflict 或 missing。多义结果先询问玩家所指版本。missing 表示试点未命中，不能据此否认游戏内容。网页的部分输入建议只用于浏览，同样不应作为机器人唯一答案。

示例路径为 `entries.stock.fields.summary.facts[0]` → `facts[该键]` → `sources["drops.html"]`。普通黑产和跨据点是独立入口。展示时不可从重复的源位置推算总概率。

本地预览的详情链接采用 `#entry/stock`。机器人可以配置确实可达的页面地址作为 reply 第三个参数。没有部署时只给出稳定 ID 与原始出处，不拼造正式站链接。

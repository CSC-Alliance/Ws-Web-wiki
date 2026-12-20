# 旧系统保护与恢复

以下为重建前的历史基线。当前读取合同见 [v1](read-v1.md)、[v2](read-v2.md)、[v3](read-v3.md)、[v4](read-v4.md)，旧操作见 [维护](maintenance.md)、[专题记录](maintenance-v4.md) 和 [校订台](studio.md)。旧 6fabfb3 之后五项修改已经纳入 39d5d54，P0 起点 8f95f09。旧测试和部署结果不代表当前状态。

## 数据与校订保护

私人库的迁移基线、位置对账和审计摘要仅在来源机的 `.local/state/P0.md` 维护。缺少该文件时只能核实公开合同，不能推定校订为空或已完成。保护正式账本、原草稿和候选三者，候选未切换。按解析语义更新版本，源文相同也需检查表格行列、位置和上下文。旧译文、未定位组及退役键须隔离复核，经回退演练与批准后才可切换。

## 安全恢复

1. Git 不能恢复 .local。决策电脑不要求复制私人库。来源机缺少账本时报告缺项并继续离线检查，禁止创建同名空库。保护存量 pre-*-passages.sqlite、原始输入、手填内容、模型及快照。
2. 对照 data/archive.json、data/sources.lock.json、data/modules.json 及本机审计摘要。128 份历史 Parquet 来自 4 月 8–9 日多个时间点，不能当同时快照。旧工具 archive.py 的引用分析有限，dump.py、revisions.py 的主空间支持不能代替全站获取。
3. 仅获准迁移时通过认可的私人途径处理。核对写进程和 WAL，使用一致的 SQLite 快照，禁止只复制活跃主文件。只读核对完整性、摘要、实际版本和记录内容，异机差异保全双方。恢复前不运行 passages.py、desk.py 或任何重建命令。
4. 固定解析器 mwparserfromhell 0.7.2。离线运行 `python -B -X utf8 -m unittest discover -s tests -q`，完整旧套件另需 FULL、ARCHIVE、PASSAGES、MODULES 均为 1 及固定输入。区分跳过、失败、实测。不要为恢复状态自行安装、重新下载或重建索引。
5. 旧公开读者、搜索、详情、分享和接口在新版本验收前保留。候选失效时回到上一验证批次，重新核对输入与决定，不倒退 Git 历史。

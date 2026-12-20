# Ws-Web-wiki 接手入口

先读根目录 [AGENTS.md](../AGENTS.md)。在仓库根目录执行 `python -B -X utf8 tools/project.py handoff`，一次检查工程记录并定位当前阶段、证据、阻塞和下一步。

新会话可直接使用以下提示词。

> 请只读接手 Ws-Web-wiki，按项目入口独立验收。核对 Git 现场与记录，报告目标、进度、证据、保护范围、未核项和下一步，区分启动可见规则与手工读取内容。不要修改、同步、采集或启动服务。

按需运行以下离线只读命令，不要求私人库存在。

```powershell
git --no-optional-locks status --short --branch
git rev-parse HEAD
python -B -X utf8 tools/project.py check
python -B -X utf8 tools/project.py status
python -B -X utf8 tools/project.py next
python -B -X utf8 tools/project.py coverage
```

## 去哪里继续

[当前状态](../project/state.json) 指向 [里程碑](../project/milestones.json) 中唯一接手点。以命令输出和现场差异决定下一步。review 等待验收，blocked 先核实阻塞，deferred 不主动推进。阶段顺序见 [路线](ROADMAP.md)，收尾按 [生命周期](LIFECYCLE.md)。检查失败先修复记录冲突，不重置用户改动。当前请求的授权范围优先，下一项不自动授权执行。

## 目标与边界

在唯一仓库重建来源层，每个官方页面与子页独立对应。完整取得英文资料和版本依赖，独立追踪媒体与增量，再做逐位置的官方中英文术语映射、其余翻译和人工校订。不同来源只交叉索引。新增 Item 联动暂缓。

[长期决定](DECISIONS.md) 区分已确认方向与建议。[架构](ARCHITECTURE.md) 描述目标，[获取调查](sources/warframe-wiki.md) 记录实际样本。前期 26 片目录与 API 样本只在内存中核对，不能当成已保存的全站库。重建前的表格、校订及迁移问题见 [恢复说明](RECOVERY.md)，不沿旧流水账推进。

## 机器与数据

长期在线开发电脑持有私人工作资料，本机内部补充见 `.local/state/P0.md`。决策电脑缺此目录属正常分工。公库不包含私人工作进度、数据库和授权细节。按需从 Total-memory 的 ws-web-wiki 项目卡查正式 v1 合同，G1–G8 仍有效。仓库版本、远端收到、对端接收、部署、人工验收分别报告。勿发布私人资料、启动调度、自动联动 Item 或覆盖旧账本。

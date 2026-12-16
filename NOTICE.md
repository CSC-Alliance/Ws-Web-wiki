# 来源与复用边界

社区资料试点由 CSC-Alliance 维护。Warframe 及相关游戏资产归相应权利人所有。当前不作全仓统一开放再许可。代码与内容的正式下游分发许可另行确认。

- [DE PC 掉落表](https://www.warframe.com/droptables)、DE Public Export、[更新 45](https://www.warframe.com/en/patch-notes/pc/45-0-0)、[更新 30.5](https://www.warframe.com/en/patch-notes/pc/30-5-0)、[简中 Tau 公告](https://www.warframe.com/zh-hans/news/tau-zh-hans)提供官方原表、条件和简中术语。遵守[内容政策](https://www.warframe.com/en/contentpolicy)与[网站条款](https://www.warframe.com/en/terms)。
- [WFCD/warframe-items](https://github.com/WFCD/warframe-items/tree/28365bd447b65f8b95d8c6f0ae157bd44cf8729d)用于独立对照。保留其[许可说明](https://github.com/WFCD/warframe-items/blob/28365bd447b65f8b95d8c6f0ae157bd44cf8729d/LICENSE)。上游项目的代码许可不延伸至全部游戏内容。
- WARFRAME Wiki contributors 提供[黑产机制参考](https://wiki.warframe.com/w/Racket?oldid=2831556#Rewards)与[历史署名](https://wiki.warframe.com/w/Racket?action=history)。[Loki](https://wiki.warframe.com/w/Loki#Acquisition) 为页面级参考。详见[附加引用](data/references.json)。页面索引由项目既有引用整理，含部分历史修订，非最新版本证明。条目采用自行整理的简中事实说明，不收录整篇原文、译文或第三方图片。
- 遵守 [Weird Gloop 使用条款](https://weirdgloop.org/terms/)和[各修订的实际许可](https://meta.weirdgloop.org/w/Licensing)。2025-01-31 19:00 UTC 前后的适用许可存在差异，须检查旧内容、例外、署名及改编要求。未获得访问同意前不得启用站点自动采集。图片引用、外部翻译服务处理、下游再分发分别核对。
- 纠错请提供条目 ID、平台、游戏版本和公开证据。不要上传凭据、私信、私人日志或未获准分发的原始内容。

## 第三版历史定位来源

- 页面标题、页面号、修订号和主条目跳转目标依据 [WARFRAME Wiki contributors](https://wiki.warframe.com/) 维护的页面，由 [LLukas22/wf-wiki 数据集](https://huggingface.co/datasets/LLukas22/wf-wiki/tree/5f787139f961eefcdcf7c412bd39d974eccd933b) 定位。时间为 2026-04-09。各条记录可按标题和 oldid 回查原页面，使用 action=history 核对贡献历史。快照发布者说明原站许可继续适用，请参阅 [Wiki 的许可说明](https://wiki.warframe.com/w/WARFRAME_Wiki:Licensing)。本仓不提供英文原文镜像或其整篇译文。
- 中文任务说明为自行编写，资料索引、简中显示名、技能和配方反查为独立整理。术语补充见 data/drop-labels.json，市场对照来自 Warframe Market 对象，项目术语来自现有双语词表。名称仅用于检索和显示，不能推断游戏对象身份。

## 第四版模块源与简中资料

- WARFRAME Wiki contributors 的 [技能](https://wiki.warframe.com/w/Module:Ability/data)和 [Mod](https://wiki.warframe.com/w/Module:Mods/data)关联按 DE 技能、战甲与升级 ID 及描述交叉核对。[派系](https://wiki.warframe.com/w/Module:Factions/data)仅用于本机索引。下列固定镜像、署名与许可说明同样适用于这些模块的衍生字段。
- WARFRAME Wiki contributors 的 [熔城敌人](https://wiki.warframe.com/w/Module:Enemies/data/fornaxdrowners)、[佩里塔敌人](https://wiki.warframe.com/w/Module:Enemies/data/sumpdazannah)和[掉落资料](https://wiki.warframe.com/w/Module:DropTables/data)经 [420gaming420/wf-wiki-module-data 固定提交](https://github.com/420gaming420/wf-wiki-module-data/tree/2694404cc96cd462220600bb380f56bfeaae1bc2) 对照。各模块链接及更改时间见 [锁文件](data/modules.json)。敌人条目节选地区、派系、档案等事实字段，增加简中标签和站内关联，不复制原文描述。模块衍生部分保留 [署名及许可说明](https://github.com/420gaming420/wf-wiki-module-data/blob/2694404cc96cd462220600bb380f56bfeaae1bc2/ATTRIBUTION.md)和 [CC BY-NC-SA 3.0](https://creativecommons.org/licenses/by-nc-sa/3.0/)。非商业、相同方式共享等条件须随相应数据保留。
- WARFRAME Wiki contributors 的 [赋能模块](https://wiki.warframe.com/w/Module:Arcane/data)和[商人模块](https://wiki.warframe.com/w/Module:Vendors/data)用于对照商人库存、声望等级、价格、游戏 ID 和赋能档数。采用上方列出的固定镜像和署名条件。公开包保留取得条件、数值与独立撰写的说明，不分发原始模块。
- [Tau 官方概览](https://www.warframe.com/zh-hans/tau)、[佩里塔](https://www.warframe.com/zh-hans/tau/perita)、[PC 更新 45](https://www.warframe.com/en/patch-notes/pc/45-0-0)、[45.0.2](https://www.warframe.com/en/patch-notes/pc/45-0-2)、[45.0.3](https://www.warframe.com/en/patch-notes/pc/45-0-3)与 DE PC 掉落表为任务说明和行概率依据。地区敌人采用 [项目词表](data/tau-labels.json) 同名对照。部分节点名沿用同项目国际服简中对照。未标注为客户端原句的内容由社区整理。
- 仅本机可选使用 [Helsinki-NLP OPUS-MT](https://huggingface.co/Helsinki-NLP/opus-mt-en-zh) 与 [Zoowr 的 CTranslate2 转换](https://huggingface.co/Zoowr/opus-mt-en-zh-ct2-int8) 做离线候选审校。项目不分发模型、翻译草稿或数据集全文。

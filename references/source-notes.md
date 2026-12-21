# 研究与维护记录

2026 年 12 月 19 日整理，12 月 21 日补充小黑盒等社区的讨论和同类技能对照。

社区讨论记录了读者的感受，语料研究提供了可以核对的写作现象。下文的项目数据采用各作者自报的口径。单个句式和检测分数都不足以判断作者身份或改稿质量。

## 防御性写作与同类技能

[小黑盒《无敌了GPT》](https://www.xiaoheihe.cn/app/bbs/link/b09c72de41e0)的配图从两次衰退的起止时间转到危机成因。评论中有人反感每段都列举尚不能证明的事，也有人认为这处提醒有必要。判断时应先看段落是否在讨论成因，以及现有证据能回答什么。

LINUX DO 有作者反映，[摘要和引言反复交代局限](https://linux.do/t/topic/3014637)，还夹杂了与发现无关的工程细节。另一篇[科研表述讨论](https://linux.do/t/topic/3354221)把统计结果不显著也列为防御性措辞。改摘要时可以省去无关细节，影响结论的统计结果仍须报告。

另两篇讨论分别提到[把写作要求带进正文](https://linux.do/t/topic/3228813)和[技术文档里的自造词](https://www.v2ex.com/t/1241648)。给作者的删改要求通常不必写进成稿。读者需要遵守的规则要写清楚，术语含义不明时先核实。

11 月 25 日一条评论同时推荐了 `anti-defensive-writing`、`stop-that-shit` 和 `de-slop-it`。其他跟帖还提到 `anti-defensive-writing-Skill` 和 “Nature skill”。评论没有附仓库地址，下表按名称和功能匹配公开项目，链接固定到查阅时的提交。

| 对照材料 | 本技能的取舍 |
| --- | --- |
| [Kiterlin 的 anti-defensive-writing](https://github.com/Kiterlin/anti-defensive-writing/blob/f516147d017a3fe43ae99192cb89d8261b0c8679/SKILL.md) | 用样本、条件和任务写明研究范围。保留影响结论的不利结果、技术禁令和实际限制。将否定句改成肯定句时，也须核对新增的主张有没有依据。 |
| [stop-that-shit](https://github.com/lennney/stop-that-shit/blob/736ac7c6c66f5edbe1811c7d1565f0823141a11c/skills/stop-that-shit/SKILL.md) 与同项目的 [stss](https://github.com/lennney/stop-that-shit/blob/736ac7c6c66f5edbe1811c7d1565f0823141a11c/skills/stss/SKILL.md) | 主技能约束工程任务的范围。写作版让作者试删一句话，看看读者的理解或决定会不会变。用这一点检查新写的开场、图注和收尾，分开处理核稿备忘和读者需要的方法。 |
| [ADleiSAY 的 de-slop-it](https://github.com/ADleiSAY/de-slop-it/blob/f993e57fe31465e79a92226e055a9f43fca6c020/skills/de-slop-it/SKILL.md)、[中文正式写作](https://github.com/ADleiSAY/de-slop-it/blob/f993e57fe31465e79a92226e055a9f43fca6c020/skills/de-slop-it/references/zh/formal.md)、[版本比较](https://github.com/ADleiSAY/de-slop-it/blob/f993e57fe31465e79a92226e055a9f43fca6c020/skills/de-slop-it-compare/SKILL.md)和[例子维护](https://github.com/ADleiSAY/de-slop-it/blob/f993e57fe31465e79a92226e055a9f43fca6c020/skills/de-slop-it-examples/SKILL.md) | 借鉴它比较两稿的做法，分清作者改了哪项事实、偏好哪种表达。总结偏好和保存例文分开处理。 |
| [Adkid-Zephyr 的 anti-defensive-writing-Skill](https://github.com/Adkid-Zephyr/anti-defensive-writing-Skill/blob/e65bd9d8bf8ed8b9af809e5aff8237d76370876d/skills/anti-defensive-writing/SKILL.md) | 该版建议围绕论文贡献组织证据，也建议在弱项上重选评价维度。后一条与 Kiterlin 版有分歧。本技能沿用原指标和基线，如实说明影响结论的不利结果。 |
| [nature-skills 的正文取舍](https://github.com/Yuan1z0825/nature-skills/blob/4924448ea5bead6c0727f2bd28adf98a16cc32b1/skills/nature-shared/core/main-text-discipline.md)和[一致性检查](https://github.com/Yuan1z0825/nature-skills/blob/4924448ea5bead6c0727f2bd28adf98a16cc32b1/skills/nature-shared/core/consistency-sweep.md) | 跟帖只写了简称，这里列为候选。参考它分配正文、图注与方法细节的做法，并核对各处数字和结论。 |

楼中楼贴出的《自然中文课程报告写作》提醒我们写清动作主体，区分仿真和实测，核对公式及图表编号。具体字体、间距和表格样式跟随原稿或用户的模板。

## 中文媒体与社交讨论

- [“AI味”到底是什么味儿？——RUC 新闻坊经虎嗅发布](https://m.huxiu.com/article/4784376.html?type=text)，2025-09-24。按点赞收集 142 条小红书笔记并提取 215 条特征表达。读者常提到三段式模板、机翻腔、缺少具体细节和换句式重复观点。
- [AI味，越来越让人受不了了](https://www.huxiu.com/article/4524744.html)，字母榜 / 虎嗅，2025-06-30。记录原创文案被误认作 AI 的经历，提醒不要按单一意象、标点或句式给作者定性。
- [消除“罪证”：给写作去除“AI味”的不完全手册（2026版）](https://m.36kr.com/p/3824601267196037)，有三思 U Sense / 36氪，2026-05-25。收录为媒体编辑的改稿经验。
- [有哪些词让你一看到就觉得是 AI 写的？](https://www.v2ex.com/t/1226775)，V2EX，2026-07-12 至 2026-07-20。用户讨论提到重复的“不是……而是……”、形容词堆叠和总分总，也有回帖反对只凭词语定性。
- [写文章不妨带点“毛边”](https://xinwen.bjd.com.cn/content/s6a4afaabe4b03fa51a80eee7.html)，浙江宣传经北京日报客户端转载，2026-07-06。另见澎湃新闻转载的[智能写作的“AI味”问题](https://www.thepaper.cn/newsDetail_forward_33510419)，2026-07-03。两篇文章都谈到表达趋同。改稿时优先保留作者原有的说话习惯。

## 中文语料研究与开源工程经验

- [lieflat-less-ai-tone 项目研究报告](https://github.com/larashero3-dotcom/lieflat-less-ai-tone/blob/main/RESEARCH.md)及[项目说明](https://github.com/larashero3-dotcom/lieflat-less-ai-tone)。报告作者自述两轮约 1,169 篇、520 万字语料和约 50 万次语义判断，其中包含 270 对同题、同事实配对复测。原始语料未公开，外部读者无法完整复算。报告另有语义分类误差和规则修订记录。
  - 报告所述配对复测中，正文设问、比喻和序数词标题的方向与部分网传“去 AI 味清单”相反。报告给出的设问约 17 倍、比喻约 2.4 倍，以及序数词标题 8.6% 对 4.9%，采用各自的定义和样本轮次，需分开解读。
  - 报告列举了提示语后的冒号和较长的前置修饰。复核时先看它们在正文、标题或清单里各起什么作用。
  - 报告发现“动词名词化”在不同样本中表现不稳定。脚本把检查重点放在连续的长定语上。
- [520万字实测：你跟着做的「去AI味」指南，多半是反的](https://post.m.smzdm.com/p/anvmg3g2/)（什么值得买，2026-11-21）与 [lieflat-less-ai-tone 开源项目解读](https://blog.csdn.net/gitblog_00123/article/details/162002463)（CSDN，2026-11-11）都解读了同一份报告，统计时按一个来源看。
- [三种去AI味路线的完整拆解：规则文件、量化门禁与整段重写](https://blog.csdn.net/gitblog_00700/article/details/159876580)（CSDN，2026-11-02）记录了几种改稿流程。长稿默认局部修改，便于逐处对照原文。

## 视频平台教程

- B 站[想去AI味？别再加错别字了，AI味根本不在文风里](https://www.bilibili.com/video/BV1F88E6hE5o)，2026-08-21。讨论了刻意加错别字的做法。
- B 站[毕业论文降AI率方法教程，论文怎么降AI怎降AI，实操演示从99%到0%避免AIGC检测](https://www.bilibili.com/video/BV1mALH6yEE2/)，2026-05-17。视频展示了作者自报的分数变化，未见独立复现。

## 检测平台公开说明与实测报道

- 万方科研诚信服务平台的[产品技术介绍](https://cx.wanfangdata.com.cn/cnris/hyzx/20241101/1036949234672205824.html)自述其 AIGC 检测使用注意力机制、预训练深度学习模型和自然语言处理，并结合语言模式与语义逻辑分析。平台只概述了技术路线，未公开完整算法。
- 中国宁波网[知网、万方、维普三平台同文实测：AI生成率检测结果悬殊](https://news.cnnb.com.cn/system/2026/11/19/030836383.shtml)（2026-11-19）及澎湃新闻[后续追踪](https://www.thepaper.cn/newsDetail_forward_34548287)（2026-11-24）报道同一文稿在不同平台出现差异，也记录了手写文本被标出疑似比例的案例。
- 旧版记录过一次 Sapling 中文页前后对照（575 字原稿 100.0%，543 字改稿 99.7%），但没有留下足以独立复测的完整样本文本、检测版本和原始报告。这条只作历史记录。

## 许可与引用

项目研究报告的复用应遵循其仓库声明的 [CC BY-NC 4.0 许可](https://github.com/larashero3-dotcom/lieflat-less-ai-tone/blob/main/LICENSE)。本技能只链接和概述其结果，不复制其代码或整段文本。第三方材料沿用各自的许可。

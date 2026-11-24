# 七个自动来源修复与验证（2026-11-24）

生产服务器核验时间：2026-11-24T20:45:01.189653+08:00。发布版本：`20261124-sources-v2`。

验证范围：每个来源的当前列表页、前三篇原文、实际入库、重复采集；不声称覆盖全部历史文章，也不把文章可访问等同于广告智能体相关。

| 来源 | 列表条目 | 原文抽查 | 首轮新增 | 第二轮新增 |
|---|---:|---:|---:|---:|
| Viant | 10 | 3/3 | 10 | 0 |
| Yahoo DSP | 9 | 3/3 | 9 | 0 |
| Magnite | 7 | 3/3 | 7 | 0 |
| PubMatic | 12 | 3/3 | 12 | 0 |
| Amazon Ads | 25 | 3/3 | 25 | 0 |
| OpenAI 产品动态 | 13 | 3/3 | 13 | 0 |
| TikTok for Business | 15 | 3/3 | 15 | 0 |

## 修复内容

- Yahoo、Magnite、OpenAI、TikTok：增加按官方文章路径限定的卡片链接解析，排除导航、分类与站外链接。
- Viant：读取页面声明的同域公开 WordPress 列表过滤接口；不执行网页脚本。
- Amazon：旧列表重定向首页时，跟随首页声明的同域 newsroom 链接；去除文章 referral 查询参数以去重。
- PubMatic：使用保留 FeedMob 抓取器身份的兼容格式 User-Agent；仍保留公开 DNS 校验、地址固定、TLS 校验、重定向逐跳检查、超时和大小限制。
- PubMatic、TikTok 原文优先使用文章正文容器，排除页面导航。
- 7 个来源登记地址与批准状态均未修改。

## 验证结果

- 40 项来源解析/采集回归测试通过；初次本地测试受缺少测试数据库影响，创建独立 UTF-8 测试库后完成。
- 7/7 列表成功；21/21 抽查原文成功；91 条线索入库；重复采集新增 0 条。
- 其余 5 个原本正常的自动来源也完成列表/版本记录和一篇原文复查，均通过。
- 正式采集检查期间付费调用新增 0 次；新增线索待后续正常预算约束下处理，尚未将其全部生成双语候选。

## 抽查原文证据

### Viant

- [Viant Technology Announces Third Quarter 2026 Financial Results - Viant Technology LLC](https://www.viantinc.com/company/news/press-releases/viant-technology-announces-third-quarter-2026-financial-results/)：正文 44623 字符。
- [Viant Announces Date of Third Quarter 2026 Financial Results and Conference Call - Viant Technology LLC](https://www.viantinc.com/company/news/press-releases/viant-announces-date-of-third-quarter-2026-financial-results-and-conference-call/)：正文 2288 字符。
- [Fortune Media and Great Place To Work Name Viant to 2026 Best Workplaces in Advertising & Marketing - Viant Technology LLC](https://www.viantinc.com/company/news/press-releases/fortune-media-and-great-place-to-work-name-viant-to-2026-best-workplaces-in-advertising-marketing/)：正文 6639 字符。

### Yahoo DSP

- [Yahoo Scout Gets a Troop Leader: Jimmy O. Yang Stars in First National Brand Campaign for Yahoo Scout | Yahoo Inc.](https://www.yahooinc.com/press/yahoo-scout-gets-a-troop-leader-jimmy-o-yang-stars-in-first-national-brand-campaign-for-yahoo-scout)：正文 3538 字符。
- [Yahoo Finance Brings Real-Time Stock Prices and Charts to TikTok Through New Partnership | Yahoo Inc.](https://www.yahooinc.com/press/yahoo-finance-brings-real-time-stock-prices-and-charts-to-tiktok-through-new-partnership)：正文 2831 字符。
- [Yahoo Finance Premieres New AI and Technology Show Hosted by Deirdre Bosa | Yahoo Inc.](https://www.yahooinc.com/press/yahoo-finance-premieres-new-ai-and-technology-show-hosted-by-deirdre-bosa)：正文 3005 字符。

### Magnite

- [Building a More Connected CTV Ecosystem with OpenRTB 2.6](https://www.magnite.com/blog/building-a-more-connected-ctv-ecosystem-with-openrtb-2-6-2/)：正文 4894 字符。
- [Why Swedish Streaming Habits Are Good News for Advertisers](https://www.magnite.com/blog/why-swedish-streaming-habits-are-good-news-for-advertisers/)：正文 3891 字符。
- [Falcon Games Unlocks Premium Demand Beyond Gaming with Magnite DV+](https://www.magnite.com/case-studies/falcon-games-unlocks-premium-demand-beyond-gaming-with-magnite-dv/)：正文 660 字符。

### PubMatic

- [PubMatic Named Primary International Partner for Nippon TV's Sugree Platform | PubMatic News](https://pubmatic.com/news/pubmatic-named-primary-international-partner-for-nippon-tvs-sugree-platform/)：正文 6353 字符。
- [Strategus Partners with PubMatic to Unlock Smarter CTV Performance for Advertisers in Live Sports | PubMatic News](https://pubmatic.com/news/strategus-partners-with-pubmatic-to-unlock-smarter-ctv-performance/)：正文 6968 字符。
- [RunnTV Partners with PubMatic to Expand Premium CTV Access in India](https://pubmatic.com/news/runntv-partners-with-pubmatic-to-expand-advertiser-access-to-premium-streaming-inventory-in-india/)：正文 4491 字符。

### Amazon Ads

- [Asda and Amazon Ads sign ad tech partnership | Amazon Ads](https://advertising.amazon.com/library/news/asda-amazon-ad-tech-partnership)：正文 4284 字符。
- [Amazon introduces Alexa+ Agentic Ads | Amazon Ads](https://advertising.amazon.com/library/news/alexa-agentic-ads)：正文 5835 字符。
- [How Amazon Ads creative tools help advertisers produce ads | Amazon Ads](https://advertising.amazon.com/library/news/creative-tools-rec)：正文 6906 字符。

### OpenAI 产品动态

- [OpenAI and Cisco introduce Shirudo](https://openai.com/index/introducing-shirudo/)：正文 6605 字符。
- [Perplexity and Intelligence](https://openai.com/index/perplexity-and-intelligence/)：正文 10303 字符。
- [Can AI help scientists identify promising drug candidates?](https://openai.com/index/introducing-medchembench/)：正文 7887 字符。

### TikTok for Business

- [How To Build Campaigns Your Way With Smart+ | TikTok For Business Blog](https://ads.tiktok.com/business/en/blog/smart-plus-ai-performance-solution)：正文 12366 字符。
- [WARC Report: TikTok And The New Creative Advantage | TikTok For Business Blog](https://ads.tiktok.com/business/en/blog/warc-report-new-creative-advantage)：正文 3451 字符。
- [Getting Started With TikTok Ads Manager: How To Advertise on TikTok | TikTok For Business Blog](https://ads.tiktok.com/business/en/blog/how-to-get-started-with-tiktok-ads-manager-your-step-by-step-guide)：正文 8144 字符。

## 回滚

数据库已备份至 `/srv/feedmob-intake/shared/backups/intake-before-sources-v2-20261124.dump`。无需 schema 迁移；如需回滚应用，将 current 指回 `/srv/feedmob-intake/releases/20261123-v1`，在旧目录执行 `docker compose up -d --no-deps api worker`；旧镜像 `feedmob-intake:local` 已保留，并有 `20261123-before-sources-v2` 标签。保留数据库线索与费用记录，不回滚数据库。

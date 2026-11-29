# LibreTV 综合源订阅

LibreTV / LibreTV-Next 兼容的数据源订阅配置。所有源均于 **2026-11-30** 实测可用。

## 订阅方式

在 LibreTV「设置 → 源管理 → 数据源订阅」填入本仓库的 raw 地址：

```
https://raw.githubusercontent.com/<你的用户名>/<仓库名>/main/sources.json
```

## 点播源（Apple CMS V10，16 个）

| 名称 | 接口 | 实测 |
|------|------|------|
| 量子资源 | http://cj.lziapi.com/api.php/provide/vod | ✓ 1.7s / 20条 |
| 非凡资源 | http://cj.ffzyapi.com/api.php/provide/vod | ✓ 2.0s / 20条 |
| 暴风资源 | https://bfzyapi.com/api.php/provide/vod | ✓ 1.1s / 20条 |
| 优质资源 | https://api.yzzy-api.com/inc/api_mac10.php/provide/vod | ✓ 1.0s / 总量 11 万+ |
| 百度资源 | https://api.apibdzy.com/api.php/provide/vod | ✓ 1.0s / 20条 |
| 光速资源 | https://api.guangsuapi.com/api.php/provide/vod | ✓ 1.5s / 总量 5 千+ |
| 金鹰资源 | https://jyzyapi.com/api.php/provide/vod | ✓ 1.0s / 总量 5 千+ |
| 红牛资源 | https://www.hongniuzy2.com/api.php/provide/vod | ✓ 0.9s / 总量 5 千+ |
| 魔都资源 | https://caiji.moduapi.cc/api.php/provide/vod | ✓ 1.9s / m3u8 直链 |
| 无尽资源 | https://api.wujinapi.com/api.php/provide/vod | ✓ 0.9s / 总量 5 千+ |
| 新浪资源 | https://api.xinlangapi.com/xinlangapi.php/provide/vod | ✓ 1.4s / 总量 5 千+ |
| 豪华资源 | https://hhzyapi.com/api.php/provide/vod | ✓ 2.9s / 总量 5 千+ |
| 如意资源 | https://cj.rycjapi.com/api.php/provide/vod | ✓ 2.8s / m3u8 直链可播 |
| 360资源 | https://360zy.com/api.php/provide/vod | ✓ 1.9s / 20条 |
| 爱坤资源 | https://ikunzy.vip/api.php/provide/vod | ✓ 2.3s / 20条 |
| U酷资源 | https://api.ukuapi.com/api.php/provide/vod | ✓ 1.6s / 20条 |

测试方法：`?ac=videolist&wd=` 搜索往返 + `ids=` 详情接口校验 `vod_play_url` 中
的播放地址（m3u8 直链或播放页链接），并抽查 m3u8 返回 `#EXTM3U` 头确认可拉取。

实测剔除（2026-11-30）：天涯资源（搜索无结果）、卧龙资源（连接失败）、
39影视 / 丝袜 / 乐活 / 优质资源库(1080zyku) / 唐人街 / 探探 / 闪电 / 樱花 /
酷点 / 老鸭 / 艾旦 / 网民 / 快播 / 快车 / 最大 / 飞速 / 索尼 / 快看 / 熊掌 /
极速 / 虎牙 / 飘零 / 天翼 / 华为吧 / 业余 / 丫丫 / 牛牛 / 四九 / 奥斯卡 /
影库 / 快云 / 黑木耳 / 天空 / 海外看 等约 45 个候选源（搜索接口无有效返回）。

## 直播源（M3U，5 个）

| 名称 | 地址 | 频道数 |
|------|------|--------|
| iptv-org 全球 | https://iptv-org.github.io/iptv/index.m3u | 11589 |
| iptv-org 中国 | https://iptv-org.github.io/iptv/countries/cn.m3u | 157 |
| iptv-org 中文 | https://iptv-org.github.io/iptv/languages/zho.m3u | 230 |
| iptv-org 新闻 | https://iptv-org.github.io/iptv/categories/news.m3u | 1074 |
| 国产直播 (xykt) | https://xykt-fix.github.io/unf.m3u | 71 |

## 维护

各源失效频繁，建议定期重测：`bash test_vod.sh`（改 `sources_candidates.txt` 中的列表后运行）。

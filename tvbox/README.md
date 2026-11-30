# LibreTV 源 → TVBox / 影视仓 / OK影视 订阅

把仓库版 `sources.json` 与 gist 版 `LibreTV-SourceList.json` 合并去重，转换成
fnmedia-ext（飞牛影视在线扩展）与 TVBox 系客户端都能导入的订阅格式。

## 产物

| 文件 | 用途 |
|---|---|
| `out/tvbox.json` | TVBox / 影视仓 / OK影视 主订阅（推荐），含 `lives` 直播段 |
| `out/tvbox.xml` | 同内容的 XML 变体，`<sites><site .../></sites>` 结构 |
| `out/sources-merged.json` | 合并去重后的 LibreTV 原生格式，可回写仓库 |
| `generate_tvbox.py` | 转换脚本，可重复运行 |

## 转换做了什么

1. **合并去重**：两份清单共 44 条点播，按域名归并到 33 个唯一接口。
2. **URL 归一**：统一补全为 `/provide/vod/at/json`，`/provide/vod/from/xxxm3u8`
   变体保留原样（直链优先）。
3. **可用性探测**：按 fnmedia-ext 的真实请求方式（`GET api?ac=detail&wd=<热词>`）
   逐个探测，统计命中条数与直链数量，只有搜得到结果的才写入订阅。
4. **直播源**：合并为 `lives` 段（`type: 0` + m3u8 直链）。注意 fnmedia-ext 会按
   名称过滤直播/电台源，因此直播段只在 TVBox 系客户端生效。

## 探测结果

- 可用并写入：**23 个站点**
- 搜索无结果已跳过：丫丫、奥斯卡资源网、樱花资源网、牛牛、索尼、闪电资源
  （接口能返回列表，但按关键词搜索无结果）

## 导入 fnmedia-ext

**方式一：粘贴文本（最省事）**

影视在线扩展管理页 → 片源管理 → 导入订阅 → 把 `tvbox.json` 全文粘贴进文本框。

底层接口 `POST /v/api/ext/source/import-subscription` 接受 `{text}` 参数，
无需先上传到任何服务器。

**方式二：URL 订阅（可自动刷新）**

把 `tvbox.json` 传到任意 HTTP 可达位置（GitHub raw 亦可，插件内置
ghproxy.net / raw.gitmirror.com 等国内镜像兜底），然后：

```
POST /v/api/ext/source/import-subscription
{"url": "https://<你的地址>/tvbox.json"}
```

订阅登记后由后台调度定期刷新。

## 重新生成

```bash
python3 generate_tvbox.py \
  --repo  https://raw.githubusercontent.com/wangjian2056/libretv-sources/main/sources.json \
  --gist  https://gist.githubusercontent.com/wangjian2056/a0c1c6210e374012fb4bdde51e096b00/raw/LibreTV-SourceList.json \
  --out   ./out
```

加 `--no-probe` 可跳过可用性探测（不做检测，全部按归一结果写入）。

## 说明

脚本只做 URL 归一、去重与格式转换，不内置、不改写、不代理任何源内容；
每个站点的解析与播放均由其自身 CMS 服务完成。仅供个人学习交流与合法用途。

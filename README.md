# 每日爬虫 daily-crawler

每天自动跑三次小爬虫，结果写进这个仓库。零依赖 Python，只用标准库。

## 每天抓什么

| 任务 | 来源 | 结果 |
| ---- | ---- | ---- |
| 基金净值日报 | 东方财富公开净值接口（`funds.json` 里的 26 只基金） | `data/navs.csv`，按净值日期追加，不重复 |
| 金价日报 | gold-api.com 免费接口（XAU，现货金价，美元/盎司） | `data/gold.csv`，每天一行 |
| GitHub 热门日报 | GitHub 公开搜索 API（近 7 天新建、按 star 排序前 10） | `data/trending-YYYY-MM-DD.md`，每天一个文件 |

三个接口全部免费、无需注册、无需 API key。

## 本地运行

```bash
python -m crawler.run_all
```

## 自动运行

`.github/workflows/daily.yml` 每天 08:00（北京时间）自动运行一次，抓完自动提交回仓库。也可以在仓库的 Actions 页面点 **Run workflow** 手动触发一次。

注意：GitHub 会在仓库 60 天无人活动后自动停掉定时任务，偶尔动一下仓库（比如加个功能、改个 README）就能保持它一直跑。定时任务到点可能会晚几分钟到十几分钟执行。

## 测试

```bash
python -m unittest discover -s tests -v
```

测试只测解析逻辑，不联网。

## License

MIT

# XYCL 内容仓库

XYCL 启动器的 Minecraft 26.3 基础包与模组下载源。启动器只内置下载中心，内容文件按需下载，不打进安装包。

- 目录索引：`index.json`
- 索引地址：https://ltxxiaoyu.github.io/xycl-content/index.json
- 下载线路：`routes.json`（中国线路：ghfast.top → gh-proxy.com → hk.gh-proxy.com → GitHub 直连；国外线路相反）
- 文件存放：GitHub Releases 附件，不直接放进 Git 仓库

## index.json

`items` 每条包含：`id`、`name`、`kind`（`base` 基础包 / `mod` 模组 / `map` 存档 / `shader` 光影）、`version`、`game`、`author`、`description`、`size`、`sha256`、`url`、`license`、`categories`。

## 发布

在 Actions 手动运行 `publish-content`，会自动下载 Minecraft 26.3 基础文件和注册表模组、校验 SHA256、上传 Release 并更新 `index.json`。

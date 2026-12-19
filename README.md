# XYCL 内容仓库

XYCL 启动器的模组、地图和光影下载源。启动器只内置下载中心，内容文件按需下载，不打进安装包。

- 目录索引：`index.json`
- 索引地址（GitHub Pages）：https://ltxxiaoyu.github.io/xycl-content/index.json
- 文件存放：GitHub Releases 附件，不直接放进 Git 仓库

## index.json 格式

```json
{
  "schema": 1,
  "generated": "2026-12-19T00:00:00Z",
  "items": [
    {
      "id": "example_mod",
      "name": "示例模组",
      "kind": "mod",
      "version": "1.0.0",
      "description": "一句话说明",
      "size": 123456,
      "sha256": "<64位sha256>",
      "url": "https://github.com/LTXxiaoyu/xycl-content/releases/download/<tag>/<文件名>"
    }
  ]
}
```

`kind`：`mod`（Horizon 模组 `.hmod`）、`map`（存档地图压缩包）、`shader`（光影包，可选）。

## 发布流程

1. 把 `.hmod` / 地图 `.zip` / 光影 `.zip` 上传到本仓库的 GitHub Releases。
2. 在 `index.json` 的 `items` 中登记：id、名称、类型、版本、大小、SHA256、下载地址、说明。
3. 启动器拉取 `index.json`，玩家选择后下载并校验 SHA256。

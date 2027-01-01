# 发布输入与安装校验边界

## 在线安装

安装器只接受 Release tag 对应的一个精确文件名（`talosbrain-bundle-<tag>.tar.gz` 或 `.zip`），并要求同一 Release 中唯一的 `SHA256SUMS.txt`。摘要文件必须包含唯一且精确匹配的文件名和 64 位十六进制摘要。缺文件、重复、格式错误或不匹配都会在解包前停止。

`--bundle-file` / `-BundleFile` 仍是显式的本地离线入口：不联网，也不声称这个本地文件经过发布摘要验证。只对自己审核过的包使用它。摘要只校验下载内容一致性，不是独立的作者数字签名。

## 构建公开包

构建器不再递归搜集本机库。`--source-manifest` 为必需参数，提供一个由维护者审核的 JSON 文件：

```json
{
  "schema_version": 1,
  "engine": {"bin/talos-brain": "<64位SHA256>", "07-模板/明确选定的模板.md": "<64位SHA256>"},
  "plugin": {"manifest.json": "<64位SHA256>", "main.js": "<64位SHA256>", "styles.css": "<64位SHA256>"}
}
```

上例只是结构示意，不是可用的发布清单。真实清单必须包含 CLI、全部 11 份标准模板、所需引擎/契约/指标，以及三个插件产物的**精确相对路径和内容摘要**。可选指南只能从代码内已有指南白名单选择，Obsidian 预设也只接受原有四项。个人 Identity、灵魂、soul-locks 等由构建器生成，不接受本机版本。清单不得通过扫描整个真实 Vault 自动扩大；每个路径与版本更新都需审核是否获准公开。

```sh
python scripts/build_release_bundle.py --version v1.2.1 --source-manifest approved-release-inputs.json --engine-src /path/to/reviewed-engine --plugin-dist /path/to/reviewed-dist --output-dir /path/to/output
```

缺清单、重复键、哈希变化、不允许的路径、符号链接/目录链接/非普通文件均停止。先核验全部选定文件，再从已核验字节构建；未列出的文件不会读取或复制。现有脱敏、Python 语法、暂存 CLI 和 doctor 门禁仍保留。此变更不会自动迁移已有本机库或更改已发布包；下一次真实发布前需要补齐审核清单。

## 验证

`python -m unittest discover -s tests -p test_release_boundaries.py -v` 使用临时合成包和替代 HTTP 函数，不接触真实 Vault、GitHub Release、麦克风或模型服务。可用 `TALOS_TEST_PWSH` 指定本地 PowerShell。没有运行时或符号链接权限的宿主会明确跳过对应测试。

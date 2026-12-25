# permratchet


[![ci](https://github.com/xuange-hu/permratchet/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/xuange-hu/permratchet/actions/workflows/ci.yml) [![v1](https://img.shields.io/badge/tag-v1-blue)](https://github.com/xuange-hu/permratchet/releases/tag/v1)

**上一次还是 `permissions: contents: read`，这次变成了 `write-all`——permratchet 比较两个版本的工作流，找出权限往回退的每一步。** 零依赖 Python 3.10+；text/json 双出口共用同一份 Report；每条结论带可复核证据。

## 三步跑通

```bash
cd permratchet
python -m pip install "permratchet @ git+https://github.com/xuange-hu/permratchet@v1"
python -m permratchet --before config/before.yml --after config/after.yml
python -m permratchet --before config/before.yml --after config/after.yml --format json
python -m permratchet --before config/before.yml --after config/after.yml --fail-on critical
```

第一条命令输出：

```text
permratchet report
  scanned   : 5
  findings  : 1
  [critical] PR001 after.yml:1 write-all introduced
             evidence: permissions: write-all
```

## 规则表

| ID | 严重度 | 判据 |
|---|---|---|
| PR001 | critical | permissions escalated to write-all |
| PR002 | high | a scope moved from read/none to write |
| PR003 | medium | a permission scope appeared where none existed |
| PR004 | high | explicit permissions block deleted, inheriting default |

## 设计要点

- Explicit permissions are parsed into a scope->level map, not string-compared.
- write-all is a single critical finding; per-scope read->write is graded separately.
- Removing the whole block is high because the token then inherits the repository default.

## 输出契约

- 零命中必须写 note，明确「未命中 ≠ 安全」。
- 解析失败写 errors，不静默跳过。
- text/json 只消费同一个 Report，格式化阶段禁止二次筛选。
- `--fail-on` 控制 findings 退出码；`none` 对 findings 恒为 0；解析或 I/O 错误固定退出 2。

## 热点交叉

2026 热点：Comment and Control 事件让 GitHub Actions token 成为头号目标。最小权限只能靠 diff 守护，否则一次 PR 就悄悄放大。

## 许可

MIT — xuange-hu

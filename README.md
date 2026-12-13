# docstate-contract

把文档里重复出现的**契约句**登记成一份 `contracts.toml`，检查每份目标文档是否仍包含这句，以及是否出现被禁用的旧句。

它是 docstate 的**并列工具**，不 import docstate，也不改 docstate。分工：

| 工具 | 管什么 |
|---|---|
| `docstate` | JSON → 文档标记块；块与源 drift 即红 |
| `docstate-arch` | 从代码与配置生产架构 facts JSON |
| `docstate-contract` | 手写散文里的同一句契约：在不在、旧句有没有回来 |

## 解决什么

同一条规则常写在 `constitution.md`、设计文档和 operation 清单三处。改一处、另外两处忘改，文档看起来都还“像新的”。docstate 的 `required` / `forbidden` 能锁短语，但只能扫配置根内；管理文档在 vault、工程合同在 external，本来就不在同一个根。

本工具只做三件事：

1. 按 `contracts.toml` 里的 `[[claims]]` 找到目标文件（可跨 vault / external / repo 根）；
2. 每份文件必须原样包含 `expect` 里的契约句；
3. 每份文件不得出现 `forbid` 里的旧句。

## 它不做什么

- 不判断同义改写，不理解语义。它只做**受控短语锁**：契约句必须能在目标文档里原样出现。
- 不做跨行正则、不做 NLP、不做“措辞不同但意思相同”的等价判断。
- 不替代 `doc-consistency` 的语义 review；它只是把“已登记的规则句”从全文对读里拿掉。

如果一份文档需要另一种措辞，就再加一条 claim，写它自己的 `expect`。重复是显式的，不会藏在两段散文里。

## 配置

```toml
version = 1

[roots]
vault = "."
external = "../../../../lui-vault-external"

[[claims]]
id = "sign-file-base"
files = [
  "external:projects/local-agent-team/constitution.md",
  "external:projects/local-agent-team/config/operations.json",
  "vault:40-outputs/projects/local-agent-team/design/multi-role-telegram-agent-design.md",
]
expect = "项目产物相对项目根，run 级产物相对 run 目录"
forbid = ["相对项目根的文件路径", "`file`（相对项目根或 run 目录）"]
test = "external:projects/local-agent-team/scripts/selftest_sign_path.py"
severity = "error"
```

- `[roots]`：路径相对 `contracts.toml` 所在目录；值必须是目录。
- `files`：`根名:相对路径`；不允许绝对路径、`..` 或逃出根。
- `expect`：目标文件必须包含的契约句；每份文件至少命中一次。
- `forbid`：可选；出现即报，带行号。
- `test`：可选；`根名:相对路径` 指向一个 Python 文件。`check` 会用当前解释器运行它（cwd 为测试文件所在目录，超时 300 秒）；非 0 退出记 `test-failed`。
- `no_test`：可选；没有行为测试时写一句理由。`check --require-tests` 要求每条 claim 至少有 `test` 或 `no_test` 之一；两者不能同时出现。
- `severity`：`error`（默认）或 `warn`；`--strict` 时 warn 也算失败。

`test` 是契约与代码之间的闭环：没有它，契约句只能证明“文档彼此一致”，不能证明“文档与代码一致”。

## 输出

```
external:projects/local-agent-team/constitution.md:25: claim[sign-file-base]: missing expected text: '项目产物相对项目根，run 级产物相对 run 目录'
```

模型拿到 `路径:行号 + claim + expected/actual` 后，只需要读那一行并改，不必再全文对读。

`--json` 输出：

```json
{"ok": false, "claims": 1, "files": 3, "tests": 1,
 "counts": {"error": 1, "warning": 0},
 "findings": [{"claim": "sign-file-base", "kind": "expect-missing",
               "path": "external:.../constitution.md", "line": 1,
               "severity": "error", "expected": "...", "actual": "", "test": ""}]}
```

## 安装与运行

```bash
pip install docstate-contract
docstate-contract check --config path/to/contracts.toml --strict
docstate-contract check --config path/to/contracts.toml --skip-tests   # 只查文档
docstate-contract check --config path/to/contracts.toml --require-tests # 每条 claim 必须有 test 或 no_test
```

不装也能跑：

```bash
python3 run.py check --config path/to/contracts.toml --strict
```

退出码：`0` 通过；`1` 有 findings（`--strict` 时含 warn）；`2` 配置或 IO 错误。

## 测试

```bash
python3 -m unittest discover -s tests -t .
```

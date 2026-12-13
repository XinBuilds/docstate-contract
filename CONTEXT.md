# 阶段契约（docstate-contract）

> 这是检查散文契约句的加载清单，不是项目介绍。路径相对仓库根。
> 当前阶段：S4 初始提交 / 发布（见 WORKSPACE.md「Current step」）。

## S1 配置 claims

- 输入：`contracts.toml`、目标文档。
- 不要读：目标项目业务源码；本仓库 tests。
- 做什么：在 `contracts.toml` 里写 `[[claims]]` 的 `expect` / `forbid` 与 `roots`。
- 产出：可被 CLI 解析的 `contracts.toml`。
- 检查：`python3 run.py check --config <contracts.toml> --strict` 能解析配置；exit 2 是配置/IO 错误。
- 来源：README「配置」。

## S2 运行检查

- 输入：`contracts.toml`、目标文档。
- 不要读：目标项目业务源码；本仓库 tests。
- 做什么：`python3 run.py check --config <contracts.toml> --strict`；只查文档时加 `--skip-tests`。
- 产出：findings 列表或空结果。
- 检查：exit 0 通过；1 有 findings；2 配置/IO 错误。
- 来源：README「安装与运行」「输出」。

## S3 测试

- 输入：`tests/`、`docstate_contract/`、`run.py`。
- 不要读：目标项目生产文档。
- 做什么：`python3 -m unittest discover -s tests -t .`。
- 产出：7 tests OK。
- 检查：退出 0。
- 来源：README「测试」。

## S4 初始提交 / 发布

- 输入：仓库文件、`pyproject.toml`、README。
- 不要读：其他项目。
- 做什么：完成初始 git 提交；打 v0.1.0 tag；发布 PyPI。
- 产出：已提交仓库 + 0.1.0 release。
- 检查：unittest 7/7；worktree 干净；包可安装。
- 来源：WORKSPACE.md「Next action」、`pyproject.toml`。

## 说明

- 仓库目前全是未跟踪文件；初始提交前不要发布。
- 域检查 `checks/latest.md` 记录 unittest；工作区检查 `checks/workspace.md`。

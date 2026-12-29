# project-context-management

在新会话接手项目时，帮助 Agent 识别当前工作、查证设计决定、保留未完成事项，并在约定的位置停下。适合长期开发、多人交接、切换 Coding Agent 或整理不断膨胀的文档。

## 快速试用

本目录是本地 Skill 源码。可以直接把下面的请求交给有权读取相应目录的 Agent，替换路径即可。无需安装 Python 包或接入外部服务。

```text
请读取 ~/Documents/workspace/skills/project-context-management/SKILL.md，
以当前已打开的项目根目录为目标执行 resume。
只读，不更新文件。说明当前阶段、当前任务、证据缺口和下一步。
```

若客户端已经识别该 Skill，可用 `$project-context-management` 加自然语言请求。把源码放进个人工作目录不会自动启用全局发现。Skill 提供操作指导，实际权限由运行环境执行。

## 六种用法

| 场景 | 示例请求 |
|---|---|
| init | 在新项目中补建缺失的协作约定、项目介绍和交接快照。保留已有内容。 |
| audit | 只读检查交接里的过期参数、重复待办和授权歧义，优先列影响下一步的三项。 |
| refactor | 只整理 HANDOFF.md 和 doc/validation/，保留验证边界，不调整业务规则或代码。 |
| resume | 从当前工作区接手。告诉我上一阶段做完什么、还有什么没验，先不要实施。 |
| handoff | 只更新 HANDOFF.md。记录当前停点和下次要做的第一步，把历史授权从当前约束中移除。 |
| validate | 给出三份独立会话测试题。我提交新会话回答后，请按证据逐项评分。 |

已有项目可先 audit，再按发现决定是否 refactor。新项目从 init 开始。日常工作通常只用 resume 和 handoff。

## 文档怎么分工

| 层级 | 主要材料 | 何时读取 |
|---|---|---|
| L1 稳定规则 | AGENTS.md、README.md | 进入项目 |
| L2 当前工作 | HANDOFF.md | 恢复停点 |
| L3 任务依据 | 需求、HLD、相关代码和测试 | 判断当前问题 |
| L4 决策与证据 | ADR 索引、验证、归档、学习记录 | 追溯选择和验证范围 |

例如，快照中写着“上一轮允许更新三份文件”，本轮用户只让分析。交付物应当是对话中的分析，文件保持原样。又如，历史报告记载测试通过，新会话可以引用该记录，不能把它当作刚执行的结果。

## 本地辅助检查

在 Skill 根目录执行以下命令，将最后的路径换成目标项目根目录。也可追加指定的 Markdown 相对路径。

```bash
python3 scripts/check_context.py /path/to/project
python3 scripts/check_context.py /path/to/project README.md doc/decisions/README.md
```

脚本使用 Python 3.9+ 标准库。默认仅检查项目根目录的 AGENTS.md、README.md、HANDOFF.md。报告字节数、行数、简单相对路径链接和交接主任务标题数量。不会发网络请求、执行项目命令或写入文件。大小仅用于趋势分析。文件错误或相对链接问题返回非零，项目采用不同结构时可显式指定文件。脚本不判断事实是否过期，不检查内部锚点或所有 Markdown 语法。

## 文件导航

- [SKILL.md](SKILL.md) 是 Agent 操作入口。
- [审计与迁移](references/audit.md) 说明如何判断冲突、维护 ADR 和保护历史记录。
- [独立验证](references/validation.md) 提供三组可复用的测试和评分方法。
- [项目入口](assets/entrypoints.md)、[交接](assets/handoff.md)、[决策与验证](assets/records.md) 提供可裁剪模板。

本地源码版 v0.1。项目间共享方法与模板，分别保存业务规则、手头任务与验证记录。

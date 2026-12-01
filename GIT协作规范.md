# Git 协作规范

本项目为软件工程课程第四组贯穿项目，采用单一主线协作。所有成员须遵守本规范，以保证提交历史可追溯、产物不入库、隐私不泄露。

## 一、分支策略

| 项 | 约定 |
|----|------|
| 主分支 | `master`，唯一集成分支，保持可运行 |
| 功能分支 | 非必要不建；确需并行开发时从 `master` 切出，命名 `feat/模块名`、`fix/问题号`、`docs/文档名` |
| 合并方式 | 功能分支完成后合并回 `master`，合并前须在分支上自测通过 |
| 禁止行为 | 不向 `master` 强推（`push --force`），不提交未自测的代码 |

## 二、提交信息规范

采用 Conventional Commits，格式为 `<类型>(<范围>): <摘要>`。

| 类型 | 用途 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat(frontend): 实现广告审核页面` |
| `fix` | 修复缺陷 | `fix(api): 补齐登录响应 is_admin 字段` |
| `docs` | 文档 | `docs: 编写项目级 readme` |
| `chore` | 构建/依赖/杂项 | `chore: 更新 requirements.txt` |
| `test` | 测试 | `test: 补充事件回传端到端脚本` |

摘要用中文、祈使句、不加句号；正文可列要点，每条以 `- ` 开头。

## 三、提交前四原则核对（强制）

每次提交前逐条核对，缺一不可：

1. **项目代码必须提交**：本阶段新增/修改的源代码、配置、文档全部纳入。
2. **编译生成产物不提交**：`node_modules/`、`dist/`、`__pycache__/`、`*.pyc` 不入库。已由根 `.gitignore` 与 `frontend/ad-platform-frontend/.gitignore` 排除。
3. **含个人隐私的信息不提交**：数据库密码、密钥等只通过环境变量注入或写环境变量名，不写明文值。
4. **非当前阶段所需代码不提交**：无关实验阶段的文件不混入本次提交。

核对通过后，用 `git status` 确认暂存区文件清单与预期一致。

## 四、提交流程

在 `D:\软件工程作业` 目录执行，按顺序逐段进行：

**第 1 步 · 查看状态**

```powershell
cd "D:\软件工程作业"
git status --short
```

**第 2 步 · 暂存**（按实际改动替换路径，不要用 `git add .` 全量暂存）

```powershell
cd "D:\软件工程作业"
git add frontend/src/views/ backend/users/serializers.py 联调记录.md
```

**第 3 步 · 提交**

```powershell
cd "D:\软件工程作业"
git commit -m "feat(frontend): 实现站内信详情与本地已读"
```

**第 4 步 · 提交后验证**

```powershell
cd "D:\软件工程作业"
git status --short
git log --oneline -1
```

> git 提交与仓库变更由各成员本人执行，不代为操作。

## 五、同步与冲突处理

| 场景 | 处理 |
|------|------|
| 拉取他人提交 | `git pull --rebase origin master`，在 `D:\软件工程作业` 目录执行 |
| 合并冲突 | 逐文件解决冲突标记，解决后 `git add <文件>` 再 `git commit` |
| 误提交 | 未推送可用 `git reset --soft HEAD~1` 撤回暂存；已推送须协商，禁止擅自强推 |

## 六、当前仓库基线

| 项 | 值 |
|----|----|
| 主分支 | `master` |
| HEAD | `9b78909`（docs: 编写了项目级readme） |
| 提交数 | 5 |
| 提交身份 | `fdapts <1142004097@qq.com>` |
| 状态 | 工作区干净 |

基线的功能范围与验证结果见 `阶段基线说明.md`。

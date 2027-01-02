# cc-skills

一套面向 AI Coding Agent 的 **SDD（规格驱动开发）+ 分层 TDD** 研发闭环技能集，零第三方依赖，兼容 `npx skills add` 单装或全装。

## 设计原则

- **全显式调用（`disable-model-invocation: true`）**：零常驻上下文消耗，不与日常对话或其他 skill 抢触发，按 `/i-want` → `/plan-it` → `/do-it` → `/double-check` → `/never-again` 显式推进。
- **本地工作目录协议 + 轻量脚本门禁**：5 个 skill 共享 `.specs/<slug>/`（Git 仓库优先写入本机独享的 `.git/info/exclude`，不污染团队 `.gitignore`；非 Git 目录退回 `.gitignore`），由内置的零依赖 Python 3 标准库脚本 `scripts/spec_state.py` 负责建目录、受控状态机（禁越级跳步、允许受控返工）、基线提交追踪（`base_commit`）、多任务按 Git 分支自动匹配与安全归档，跨会话、跨客户端无缝接力。
- **三层渐进披露 + 按需领域手艺**：`SKILL.md` 保持精干聚焦核心流程与反偷懒护栏；通用工程原则（`references/principles.md`）与三大正交领域手艺卡片（`frontend-ui.md`、`backend-api.md`、`library-cli.md`）仅在命中对应场景时按需加载，既不撑爆上下文，又贯穿设计锚定、施工与独立审查。
- **多语言自适应**：指令采用精炼英文编写，所有交互提问与生成的 `.specs/` 文档自动跟随用户当前对话语言。

## 5 步研发闭环

```text
/i-want  →  /plan-it  →  /do-it  →  /double-check  →  /never-again
```

| Skill | 作用 | 核心机制 | 产物 |
| :--- | :--- | :--- | :--- |
| **`i-want`** | 澄清模糊需求、探索边界 | 静默查代码；**规模熔断**（大系统先拆 `.specs/roadmap.md`）；**Fast Track**（清晰小需求/Bug 0–1 轮直出精简 Spec）；每次 1 题 + 原生选择交互；**术语升维**（大白话诉求转约束型专业词 + 白话释义，禁黑话膨胀）；支持修订已有 Spec 受控回退 | `.specs/<slug>/spec.md`<br>（可选 `.specs/roadmap.md`） |
| **`plan-it`** | 深模块设计 + 拆解施工单 | 门禁校验 `spec_approved`；深模块与真实 Seam（禁贴大段实现代码）；按需加载 `principles.md` 与 `craft/*.md` 锁定 UI/API/SDK 锚点；Kiro 风格垂直切片任务单；返工时增量保留已勾 `[x]` 进度 | `.specs/<slug>/design.md`<br>`.specs/<slug>/tasks.md` |
| **`do-it`** | 分层验证编码、勾完任务 | 直读 Seam 与领域锚点；分层验证（核心真红绿 / 胶水禁 mock 自嗨 / I/O 必配集成 / UI 实看 `Visual-Smoke`）；禁改题、禁吞错；连败证伪前提与熔断；踩坑/偏离按需记入 `tasks.md` 备注供跨会话接力 | 代码与测试<br>已勾选的 `tasks.md` |
| **`double-check`** | 双轴独立审查 + 确认修复 | 自动读 `spec.md`/`design.md` 与 `base_commit` 精准圈定 diff（无 `.specs/` 优雅降级单跑工程轴）；双轴并行新上下文子 Agent；按需核查原则与领域手艺（`Craft`），命中时点名标准术语 + 白话影响；无具体反例不报；**严格先报不修**，支持按里程碑增量审查，确认后再红绿修复并核销 | `.specs/<slug>/review.md`<br>逐项核销表 |
| **`never-again`** | 左移自动护栏 + 精干文档 + 归档 | 读 `.specs/<slug>/` 与 `tasks.md` 踩坑备注盘点；**护栏硬度阶梯**（类型 → Lint/CI → 测试 → 文档）；允许零新增直接归档；防 `AGENTS.md` 膨胀；安全移入归档区并同步更新 `roadmap.md` | 自动护栏 / 就地修订的文档<br>`.specs/archive/<日期-slug>/` |

## `.specs/` 目录协议

```text
.specs/                           # Git 仓库优先写入 .git/info/exclude，不污染团队 .gitignore
├── roadmap.md                    # 仅大系统触发规模熔断时生成
├── <slug>/                       # 当前进行中的单个聚焦模块
│   ├── meta.json                 # 状态机：spec_draft → ... → ready_to_archive
│   ├── spec.md                   # i-want 产出
│   ├── design.md                 # plan-it 产出（极简改动可跳过）
│   ├── tasks.md                  # plan-it 产出，do-it 实时勾选 [x]
│   └── review.md                 # double-check 产出与核销
└── archive/
    └── <YYYYMMDD>-<slug>/        # never-again 安全归档（绝不 rm -rf）
```

## 安装

可通过社区标准命令安装全套或单个 skill：

```bash
npx skills add chencheng8888/cc-skills
```

也可以直接将 `skills/` 下对应目录复制到本地 Agent 的 skills 目录使用（每个 skill 目录均完全自包含）。

## 开发自检与同步

本仓库包含共享文件一键同步脚本（`scripts/sync_shared.py`）、GitHub Actions CI、行为回归评测集（`evals/evals.json`），以及针对 `spec_state.py` 生命周期门禁、副本一致性、文档篇幅上限、frontmatter 合法性与内部引用链接完整性的自动化测试（零第三方依赖）：

```bash
# 修改 canonical 源（i-want/scripts/spec_state.py 或 plan-it/references/...）后一键同步到其余 skill
python3 scripts/sync_shared.py

# 校验共享副本一致性 + 全量自动化测试
python3 scripts/sync_shared.py --check
python3 -m unittest discover -s tests -v
```

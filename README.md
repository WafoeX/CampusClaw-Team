# CampusClaw 班级智能助学系统

基于可追溯知识库与 AI 应用平台的班级智能助学系统，面向 Freebird 三人小组学期项目。

## 第 11 课教师核查

- 课程提交报告提供 [PDF 阅读版](report.pdf)和 [Markdown 版](report.md)。首页列出三名成员的分工、北大网盘录屏链接及提取码。
- [详细核查报告](docs/changes/2026-12-05-lesson-11-report.md)记录逐项评分依据、干净检出的实测、原始门禁结果和仍待小组完成的事项。
- [按评分项查证据](reports/README.md)可直接打开缺陷的首次失败与复测、同伴评审、并发与权限断言、压测及安全作业。

**冻结候选记录（2026-12-05）**　当次腾讯云部署为 `827a6ff`，异步 AI 出题验证失败。12 月 6 日，新候选 `72c781f` 在腾讯云隔离环境以真实模型通过同一路径。公网切换和正式签署按部署记录单独核对。第 10 课任务 14/14，项目最终验收任务 21/21。小组实操采用负责人一次汇总确认，安全同伴复验及第 7 课项目汇总已结项，1.5 五类差异已由用户确认。[候选清单](reports/candidate-checklist.md#827a6ff-已冻结) · [人工走查](reports/manual-acceptance.md) · [首次测试部署](docs/releases/2026-12-04-tencent-team-test.md) · [腾讯云复验](docs/releases/2026-12-06-tencent-lesson11-test.md)

## 师生快速开始

用教师分配的班级账号登录，按角色完成资料查看、资料问答、MCP、测验和交卷。[师生使用指南](docs/user-guide.md)

## 开发者快速开始

从 `main` 拉取代码后，用 Docker Compose 启动开发环境。在仓库根目录将 [`.env.example`](.env.example) 复制为 `.env`（已有则沿用），填写 MySQL 库名、应用账号及口令、管理口令和 Qdrant 密钥。默认从本机 `8000` 端口访问；若该端口被占用，在 `.env` 设置 `APP_HOST_PORT`，并同步替换下面的端口。

```bash
export APP_BUILD_REVISION="$(git rev-parse HEAD)"
docker compose up --build -d
curl -fsS http://127.0.0.1:8000/health
```

初始化期间先等 MySQL 和 Qdrant 就绪，再查看 `/health`，两项依赖均为 `ready` 后即可使用完整开发环境。骨架接入修订的候选契约由部署入口按就绪撤流，业务请求各自处理实际依赖故障，应用进入排空后拒绝新的已登记业务请求。启动失败可用 `docker compose ps` 和 `docker compose logs app mysql qdrant` 定位；`/live` 可单独查看应用进程是否还在响应。

日常修改代码后，只重建应用，继续使用正在运行的 MySQL 和 Qdrant：

```bash
export APP_BUILD_REVISION="$(printf 'campusclaw-local-dev:%s\n' "$PWD" | git hash-object --stdin)"
docker compose up --build -d --no-deps app
docker compose logs --tail=50 app
```

这里生成的标识只用于当前克隆的本地迭代，避免覆盖以提交号命名的镜像。正式取证使用[干净源码启动流程](#骨架冷启动)。开发结束执行 `docker compose down`，下次启动可以继续使用原来的数据卷。

### 业务代码从哪里接入

| 要做的事 | 现有入口 |
| --- | --- |
| 注册路由、装配依赖 | 在 [`app/api/`](app/api/) 放 HTTP 处理器，由 [Flask 应用工厂](app/__init__.py) 注册并注入依赖。 |
| 编写业务逻辑 | 在 [`app/services/`](app/services/) 组织业务规则；[通用授权模块](app/services/access.py) 提供身份、功能权限及资源归属检查。新增受保护入口时，在应用工厂传入按端点和 HTTP 方法登记的策略及服务端身份解析器；骨架接入修订候选中，确需匿名的业务入口通过 `public_routes` 登记 `(endpoint, route_rule, method)`。骨架默认只开放探针。 |
| 连接 MySQL、Qdrant 等依赖 | 在 [`app/adapters/`](app/adapters/) 放外部访问代码，由装配层传给服务；骨架已有连通探测，分层检查仅允许适配器导入 SQLAlchemy；锁定依赖、业务仓储和迁移随认证与资料变更加入。 |
| 新增检查 | [`tests/unit/`](tests/unit/) 放单元检查，[`tests/api/`](tests/api/) 放接口检查，[`tests/integration/`](tests/integration/) 放真实依赖集成。GitHub Actions 继续运行 `make check`；本地完整重跑按改动需要安排。 |

登录、资料、问答和教学页面共用靛蓝与薄荷绿主题。配色、状态与窄屏规则见[产品视觉基线](docs/standards/01-产品设计规范.md#术语与视觉基线)。

后续业务入口见[班级认证与资料入库任务](openspec/changes/archive/2026-11-04-add-class-auth-material-ingest/tasks.md)。骨架的交付项见[开发骨架任务](openspec/changes/archive/2026-11-04-add-skeleton/tasks.md)。

### 本地验证班级登录

以下命令适用于包含认证与资料候选代码的开发分支。认证候选使用同源 HTTPS。将 `APP_PUBLIC_ORIGIN` 设置为浏览器实际访问的 HTTPS 源，省略路径、尾随斜杠及默认端口。Compose 应用仍绑定本机回环，由本地 HTTPS 入口代理到应用端口。留空时可继续运行骨架探针。MySQL 就绪后使用应用镜像执行 `docker compose exec app python -m app.auth_admin upgrade`，再访问 HTTPS 入口的 `/login`。

只有专用 `campusclaw_test_` 前缀的合成库可种入测试账号。通过私有环境设置 `CAMPUSCLAW_SEED_PASSWORD`，运行 `docker compose exec -e CAMPUSCLAW_ISOLATED_DATABASE=1 -e CAMPUSCLAW_SEED_PASSWORD app python -m app.auth_admin seed`。账号为 `demo_a_teacher`、`demo_a_student`、`demo_b_teacher`、`demo_b_student`，重跑保留既有角色和口令哈希。登录后进入本班资料列表，可浏览、预览和下载。键盘用户可在页面起点按 Tab、Enter 跳至资料列表，再按 Tab 选中首份资料。教师可从工作台上传文字或 UTF-8 文件、修改标题和排序、删除资料。见[数据字典](docs/data-dictionary.md)及[真实验证记录](docs/changes/2026-11-04-add-class-auth-material-ingest.md)。

使用 `make check CHANGE=2026-11-04-add-class-auth-material-ingest` 运行认证与资料的自动化门禁。命令启动并清理独立的 Compose 测试项目，使用合成 A/B 班数据。场景与断言的对应关系见[任务 4.3 复核记录](docs/changes/2026-11-04-add-class-auth-material-ingest.md#任务-43-自动化回归与评审交接)。

### 请求限流与场景追溯

认证与资料服务升级时，沿用已配置的本地构建标识，在 MySQL 就绪后执行 `docker compose build app`，再使用新镜像运行 `docker compose run --rm --no-deps app python -m app.auth_admin upgrade` 应用追加迁移（含 0003 请求限流、0004 章节与 0005 索引基础），随后用 `docker compose up -d --no-deps app` 切换应用。登录按 WSGI 直连来源、已认证写入按当前账号分别共享每 UTC 自然分钟 60 次配额。超额返回 `429/1600` 和 `Retry-After`，数据库不可用时写入失败关闭。来源忽略客户端 `X-Forwarded-For`，反向代理后的客户端默认共享代理来源额度，部署时须核对实际规模及可信转发策略。固定窗口边界允许相邻窗口各自的额度。

`make check` 通过 `tests/scenario-map.json` 核对已实现场景的 pytest 函数及真实依赖脚本断言。新增或修改能力时同步清单，尚在规划的能力注明状态；工程专项待验证场景绑定真实未完成任务。此清单属于需复核的约束文件。人工评审和正式功能验收继续按对应任务执行。

单 worker 中，资料问答、向量或混合检索、索引构建、连接器发现与既有流式会话共用四个长请求槽位。登录口令校验使用独立的两个并发槽位。满额返回 `429/1600` 及 `Retry-After`。普通关键词检索继续使用常规请求容量。[安全审查与回归记录](docs/changes/2026-12-05-harden-api-boundaries.md)

### 章节管理与验证

登录后进入 `/chapters`。教师可创建、改名、调序和删除章节，将资料归类；学生可按章节或未分类浏览并打开原文。删除章节将资料移回未分类，保留原文字节；两名教师用同一旧修订归类时，只有一人成功，另一人刷新后重试。

章节接口与迁移回归纳入 `make check`。真实浏览器主路径另行执行，需要 Docker、OpenSSL、Node 22+，将 `CAMPUSCLAW_CHROMIUM` 设置为本机 Chromium 可执行文件的绝对路径：

```bash
uv run --locked pytest -q tests/browser
```

该命令使用专用合成库、临时 HTTPS 入口和独立浏览器配置，结束后回收测试容器和卷。两档宽度截图及结果位于 `reports/2026-11-04-add-traceable-retrieval/browser/`。[本轮验证记录](docs/changes/2026-11-04-add-traceable-retrieval.md)分别登记自动化结果及待人工复核项。

### 索引基础升级（开发候选）

0005 迁移增加索引构建、切片、去内容清理凭证及可空发布指针，保留原文、章节和修订。已有 MySQL 卷升级前，先用 `docker compose up -d mysql` 应用本仓库的全文启动参数（保留卷），等待 MySQL 就绪，再用新应用镜像执行 `python -m app.auth_admin upgrade`。全文配置为 ngram 2 码点、停用词关闭；不符合配置时迁移明确失败。

三种切片的确定性回归可运行 `uv run --locked pytest -q --disable-socket tests/unit/test_chunking.py`，真实中文全文、空库/旧库、迁移中断重跑与回退纳入 `make check-integration`。主干提供 Task 2.1 的可运行基础；本地候选已接入教师构建入口、向量写入、发布状态、清理补偿及师生检索问答页面。

### 流式助手存储升级（第 1 组开发候选）

流式助手第 1 组追加 `0008_assistant_storage`，建立班级配置修订、私有会话/逻辑轮次/执行尝试、历史出处及最小反馈的存储约束；同步应用、配置 API、持久会话和 SSE 页面均已接入；本段仅说明 0008 的历史迁移边界。采用新应用镜像前，先按既有升级流程执行 `python -m app.auth_admin upgrade`；本轮资料和章节删除已接入新表的副本清理，不能跳过迁移直接切换旧数据库。

生产形态的应用回退保留扩展表，并暂停涉及新副本协议的资料/章节删除及私人写入；物理降级仅在 `campusclaw_test_` 合成隔离库演练，会移除本课新数据。资料删除在同一事务内清空已登记的私人来源副本；恢复旧数据后先重放独立删除清单，再处理到期记录，完成前不接流量。后续存储写入仍需逐次核对当前身份及归属，表约束不替代授权。见[本组证据](docs/changes/2026-11-04-add-streaming-ai-assistant.md)和[数据字典](docs/data-dictionary.md#流式助手存储基础0008第-1-组)。

### 最小 SSE 通路（Task 2.0 开发候选）

应用已装配统一长请求容量组件，当前固定1 worker、8 threads、最多4条长请求；队列、段落和总时长有界，满额快速拒绝，取消后等上游实际退出再回收槽位。NGINX显式关闭响应缓冲/缓存，已通过真实TLS代理、可控慢上游、取消、排空及满额时10并发资料读取测试。该夹具随 `make check-integration` 执行，需要OpenSSL；测试路由只在独立容器的临时模块中，不进入应用镜像。正式持久会话与 SSE 页面已由后续任务接入；本段只描述早期容量夹具的验证范围，完整状态见下文“本人会话”。见[本轮证据](docs/changes/2026-11-04-add-streaming-ai-assistant.md)。

### 本机 Docker HTTPS 展示

运行 `uv run --locked python scripts/start_demo.py`。脚本使用固定项目 `campusclaw-demo`、[演示覆盖](docker-compose.demo.yml)和非 root NGINX 网关，启动 MySQL/Qdrant，构建应用、升级数据库并在专用合成库种入演示账号。已有 `.env` 值保留，缺少的数据库/Qdrant/种子口令随机生成，文件权限为 600；模型密钥始终由课程平台取得。不要对已初始化的数据卷自行更换数据库口令。

- 入口：[本机登录](https://localhost:8443/login)，账号 `demo_a_teacher`、`demo_a_student`、`demo_b_teacher`、`demo_b_student`。共用演示口令只保存在 `.env` 的 `CAMPUSCLAW_SEED_PASSWORD`，聊天及文档不输出值。
- `DEMO_UID`、`DEMO_GID` 自动取本机身份，用于非 root 网关读取本机证书。私钥保存在忽略目录 `runtime/tls/` 且权限 600；自签证书有效 30 天，浏览器首次会提示本机证书未受信任，脚本不会修改系统信任库。证书到期后停止网关并移走这两份演示证书，再运行脚本生成。
- 真实校验：`curl --cacert runtime/tls/localhost.crt https://localhost:8443/health`。只映射应用及 HTTPS 的回环端口；MySQL/Qdrant 不向宿主机映射端口。该覆盖仅用于本机展示，公网发布另走发布流程。
- 网关后台每秒检查应用就绪，业务请求只读取本地就绪标记。MySQL 不可用时，新业务请求在网关收到 `503`，恢复就绪后自动重新接流。HTTPS `/health` 与 `/live` 仍可查询，便于区分依赖故障和进程退出。
- 停止并保留数据：`docker compose -p campusclaw-demo -f docker-compose.yml -f docker-compose.demo.yml down`。继续启动仍使用同一脚本；不要加 `-v` 删除展示数据。

`RETRIEVAL_MIN_SCORE=0.449357` 来自[独立小型真实网关调参](docs/eval/2026-11-06-retrieval-calibration.md)，每路召回20、输出最多8、RRF k=60。问答只发送当前问题和最多12000码点证据，空命中零对话调用，不保存会话。依赖失败与合法空结果分别显示；数值/单位或引用校验失败拒绝输出，来源在生成期间变化返回409。请求模型为课程指定标识；嵌入响应未提供模型版本，提供方不可变版本及实际教学语义质量仍待上线/最终验收核对。[工程评测](docs/eval/2026-11-07-retrieval-engineering.md)与[本次交付证据](docs/changes/2026-11-04-add-traceable-retrieval.md)区分替身、真实网关和人工未执行项。

### 有界索引构建（本地开发候选）

将 `.env` 中 `EMBEDDING_BASE_URL`、`EMBEDDING_MODEL`、`EMBEDDING_DIM` 分别设为课程网关 `https://ai-gateway.devops.hello1023.com/v1`、`course-embedding`、`2048`，`EMBEDDING_API_KEY` 从课程平台私下取得。`CHAT_BASE_URL` 使用同一网关、`CHAT_MODEL=course-chat`，`CHAT_API_KEY` 从课程平台私下取得；若平台共用密钥，两项 API_KEY 可填同一平台密钥。两类调用均经服务端适配器完成。MySQL/Qdrant 继续全部由 Docker 提供，只有应用绑定本机回环端口；不要把内部服务地址改成容器内的 `localhost`。

先用新镜像执行 `docker compose run --rm --no-deps app python -m app.auth_admin upgrade` 应用只增的 0006 幂等及 0007 清理迁移。教师登录 `/console` 后可选择自动、自定义窗口或 Markdown 标题切片，构建及查询最近状态。每班同时最多一个构建，35 秒租约，单次最多 64 片；同键重放不重复执行，失败后显式重试使用新键。首次向量失败时保留关键词版本，已有完整旧版则保留旧版。师生登录后可进入 `/search`、`/ask`，选择全部、本班章节或未分类及检索模式，回答与结果卡都可打开授权出处。

进程中断后执行 `docker compose exec app python -m app.index_admin recover`，每批处理最多 100 条过期构建、登记精确清理凭证，可重复运行。本地 Task 2.3 候选已接入退役切片去内容映射及 `docker compose exec app python -m app.index_admin cleanup` 精确补偿，每批最多 100 条，失败或待人工项非零退出，完成凭证仍重查迟到写入；三种检索模式删除不可见性已通过真实双库回归。模型 key 缺失会明确失败，不生成替代向量；确定性工程回归与已通过的真实课程网关烟测分别留证。

演示脚本使用合成演示库 `campusclaw_test_demo` 和 HTTPS 源 `https://localhost:8443`。演示覆盖提供容器内 HTTPS 代理，已有登录及检索问答验证记录。本机密码保存在被忽略的 `.env` 中。

## 项目价值与用户场景

| 价值问题 | 本项目的回答 |
| --- | --- |
| 服务谁 | 一个账号属于一个班级的教师和学生 |
| 解决什么问题 | 资料分散、回答缺少依据、练习准备和教学反馈脱节 |
| 比现有做法好在哪 | 以本班材料和可核对出处约束回答，把教师审核、练习和反馈串成闭环，减少反复翻资料和无依据回答 |
| 如何验收 | 用两个班的师生走通资料→检索问答→教师审题与发布→学生提交→错题和统计，核对出处、权限、评分与真实测试证据 |

| 用户 | 场景 | 规划页面入口 |
| --- | --- | --- |
| 教师 | 组织章节与资料、重建索引、配置模板/技能/工具 | 班级章节、教师工作台 |
| 学生 | 按章节浏览资料，检索与提问，核对出处 | 班级章节、资料、检索、资料问答 |
| 教师与学生 | 使用 AI 应用，查看本人执行记录和会话 | AI 应用、个人记录 |
| 学生 | 反馈未解决问题、作答、查看开放后的答案与错题 | 会话、测验、错题 |
| 教师 | 处理教学反馈、审核题目、发布测验、查看本班学习情况 | 问题反馈、题库、测验、学习看板 |

具体路由、入口、术语及实现状态以[产品设计规范](docs/standards/01-产品设计规范.md)为唯一基线。

## 建设范围与进度

| 层次 | 范围 | 本仓库状态 |
| --- | --- | --- |
| 基础平台 | 教师/学生认证、服务端角色检查、班级数据隔离 | Cookie 认证、资料角色权限与班级隔离已接入 |
| 资料与知识库 | 文字、UTF-8 TXT/Markdown 上传，原文预览/下载/删除，自动/自定义/标题切片、索引重建 | 原文管理已接入；已有三种切片与索引结构；本地候选已接入有界构建、发布与向量核验，精确删除补偿已接入 |
| 检索与问答 | 关键词/向量/RRF 混合检索，有限证据、编号出处和引用/数值校验 | 本地候选已实现，自动化和真实网关烟测通过；语义支持与课程效果待最终人工裁决 |
| AI 平台 | 写作润色、学习规划、练习生成、资料问答，班级模板与变量预览 | 工作区已接入四类目录、三类同步执行、班级模板/变量预览、助手绑定与持久会话 |
| 技能与工具 | 内置技能、JSON 技能校验及顺序模型步骤、受控 HTTP/MCP 接入与结果回填 | 内置与 JSON 技能、有界顺序执行及受控 HTTP/MCP 已合入 |
| 私有记录 | 模型参数与响应、技能步骤及工具结果，仅执行者可读 | 同步应用、会话、技能及工具的本人记录已接入，支持到期隐藏和清理 |
| 教学业务 | 题库审核、测验与评分、错题看板、反馈及异步候选题 | 人工教学和 Kafka 候选流程已合入，课程真实模型最小烟测通过 |
| 可选提高 | 文本 PDF 导入、后台索引、检索效果实验页面 | 核心验收后择项，均未实现 |
| 效果评价 | 不少于 30 题的检索对照、依据充分率、无答案处理和耗时 | 冻结题集 34 道、三模式 102 组真实评测已完成；关键词依据充分率上限 87.5%，逐题人工裁决待执行。[实测](docs/eval/2026-12-03-retrieval-acceptance-v2.md) |

首版不引入跨班选课、多角色切换、主观题自动评分、自适应组卷或监考。上述核心能力的规约与实现已建立，剩余收尾按最终验收事项表推进。

选题原计划直接复用另一仓库的认证、资料与 AI 平台。上表将这些能力列为本仓库需重建的基础；选题新增的教学交付是章节组织、答疑与反馈、结构化题库与审核、测验与错题、学习看板。后台索引在核心教学闭环验收后实施。首版计划支持 1 MiB 原文保存与下载，每份最多 32,000 个 Unicode 码点参与检索，超出时上传界面提示按章节拆分。

## 技术方向

拟采用 Python/Flask、HTML 模板/CSS/原生 JavaScript、SQLAlchemy/MySQL 8、Qdrant、pytest、Docker Compose。浏览器只通过服务端访问数据及外部模型/工具。SQLite 仅用于适合的本地测试，不能代替真实 MySQL/Qdrant 集成验收。

主干已提供 Python 3.13 依赖锁、Flask 工厂及 Docker Compose。课程 Go/React 案例仅供规范写法参考。

## 文档与操作技能

每次会话从 [AGENTS.md](AGENTS.md) 开始。下列规则文件须按改动范围实际读取，普通 Markdown 不会自动按源码路径触发。

| 类型 | 规范 |
| --- | --- |
| 五类必修 | [产品设计](docs/standards/01-产品设计规范.md)、[后端开发](docs/standards/02-后端开发规范.md)、[安全开发](docs/standards/03-安全开发规范.md)、[测试](docs/standards/04-测试规范.md)、[部署运维](docs/standards/05-部署运维规范.md) |
| 三类补充 | [AI 应用](docs/standards/06-AI应用规范.md)、[数据](docs/standards/07-数据规范.md)、[评审与完成定义](docs/standards/08-评审与完成定义规范.md) |

| 按需流程 | 技能入口 |
| --- | --- |
| 实现任务或修复缺陷后 | [按规范补测试](.agents/skills/project-add-tests/SKILL.md) |
| 发布准备 | [按规范发版本](.agents/skills/project-release/SKILL.md) |
| 改提示词、模型或检索参数 | [改提示词并评测](.agents/skills/project-prompt-eval/SKILL.md) |
| 数据结构或生命周期变化 | [按规范做数据变更](.agents/skills/project-data-change/SKILL.md) |
| 交付自检和评审 | [按规范评审变更](.agents/skills/project-review/SKILL.md) |

原始依据：[规范资料](规范.md)、[选题说明](选题说明(1).pdf)及[课程网站](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/index.html)。本次[提案](openspec/changes/establish-project-standards/proposal.md)、[组织方案](openspec/changes/establish-project-standards/design.md)、[任务](openspec/changes/establish-project-standards/tasks.md)及[验证记录](docs/changes/establish-project-standards.md)可互相追溯。

## 第 7 课任务与当前缺项

本节“课程任课教师”指评阅本项目的课程教师；系统内“教师角色”是产品业务身份。仓库查看方式的调整不改变系统教师的登录、班级归属、题库/测验操作或数据权限要求。

第 7 课要求**在本课内完成建仓库 → 定规约 → 立规范 → 落骨架**，取得不含业务功能、可以复现的启动基线。下文“后续变更”指实施顺序，不表示这些必交项可以延到下一课。当前 `establish-project-standards` 只交付规范载体；其任务全部勾选或 OpenSpec 严格校验通过，都不等于本课完成。

| 编号 | 本课要完成的任务与判据 | 当前状态与责任角色 |
| --- | --- | --- |
| C7-01 建仓与协作 | 小写短名、成员全加入、首次提交最小集合、忽略规则/许可状态、课程任课教师可查看仓库内容；编码前主干保护 | Git 与文档已建立；命名和首次提交范围有历史偏差；主干保护已启用；仓库公开，课程任课教师无需加入或另行访问确认；成员协作待课程核验，规则阻断已有历史记录；组长与运维责任人 |
| C7-02 骨架规约 | 独立变更具备 proposal、design、specs、tasks；能力→场景对应，每能力至少四条真实失败路径，严格校验通过 | 骨架四类规划齐备并严格校验通过，PR #3 已批准合并；课程逐项人工验收待完成；实施与评审责任人 |
| C7-03 五类规范生效 | 五类最小条目、规则入口与按需技能齐备；用页面、一读一写接口及违规样本验证规则能发现问题 | 八规范、五技能载体已建立；正向页面/接口及移除授权等隔离技术预演已有记录，V2 与正式 V3/V4 人工结论待完成；实施与评审责任人 |
| C7-04 最小运行骨架 | 分层与通用授权机制、空值 `.env.example`、外置配置且缺失失败、匿名 `/health` 返回版本/时间/依赖状态、单行 JSON 请求标识日志、Dockerfile/Compose 一键启动 | 已交付，主干干净源码可启动并达到就绪 |
| C7-05 真实测试与门禁 | 健康能力正常/失败/边界用例，独立数据，一键门禁（本项目选 `make check`）；失败非零、改坏逻辑能变红 | 代码检查、断网测试和真实依赖集成已有结果，完整门禁与故障注入验收见[骨架证据](docs/changes/2026-11-04-add-skeleton.md) |
| C7-06 独立会话与跨成员复现 | 无历史会话只给仓库/变更名能执行，另一次相同改动遵守同一规范；每名成员在自己机器按 README 冷启动 | 未执行；当前审查不充当独立会话或跨机器证据；全组与评审责任人 |
| C7-07 回滚、归档与标签 | 本课完成当前/前一可运行版本的回滚演练，记录步骤/耗时；验收及人工评审后归档骨架变更，建立真实版本标签，证据汇总 `docs/lesson-07/` | A/B 制品与本机回滚已验证；骨架 OpenSpec 已在依赖整理中归档，真实课程验收和版本标签仍待人工完成；运维与评审责任人 |

来源：[四步与课内完成要求](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/pages/project.html)、[仓库与主干保护](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/pages/repo.html)、[规约验收](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/pages/spec.html)、[骨架五维核查](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/pages/skeleton.html)、[本课回滚演练](https://devops.hello1023.com/课件/第7课-课件-小组项目启动/pages/std-ops.html)。深入核对的 33 页来源、正式任务清单、逐项缺口和关闭条件见[第 7 课证据入口](docs/lesson-07/README.md)，文档检查见[验证记录](docs/changes/establish-project-standards.md)。

五类规范是课程下限；AI、数据、评审是课程补充类别，本项目已经选用，其适用规则仍须执行。完整登录、资料问答、题库、测验等属于学期业务增量；骨架仍须明确通用授权检查位置与默认拒绝、显式公开健康入口，不能省略安全机制；30 题检索实验属于选题效果评价，也不是第 7 课骨架验收项。指标接入可按课件后移，日志字段本课必须确定。

2026-10-28 的审查修正只落实第 6 组文档核验，依用户“修正文档推送到main，不要提出pr”的单次授权直接推送 `main`，不创建 PR；该操作不等于课程通过或人工批准全部规范，例外见评审规范；本课独立骨架变更已建规约，后续按任务组实施。

### 四步启动状态

| 步骤 | 已交付载体 | 待验证现象 |
| --- | --- | --- |
| 建仓库 | 本地 Git、已配置的 GitHub origin、README、AGENTS.md、忽略规则及协作约定 | 推送结果见初始化记录和远端分支；主干保护已启用，成员独立复现待课程核验，规则阻断已有历史记录 |
| 定规约 | 本次纯文档变更的规划与校验 | 骨架四类规划和三段式场景已建立，教学业务规约随课次补齐 |
| 立规范 | 八份规则、五个技能、必读映射 | 独立会话待验证；代码正向与违规技术预演已执行，人工结论待完成 |
| 落骨架 | 已合入 main 的 Flask 服务、Dockerfile、Compose 和 Makefile | 本机和远程 CI 门禁已通过，A/B 制品和隔离回滚已验证；PR #3 已批准合并，课程剩余验收及标签待完成 |

本次载体交付不代表整课四步完成。文档自检、人工批准和运行验证分别记录，人工评审状态见验证记录。

仓库地址：[CampusClaw-Team](https://github.com/WafoeX/CampusClaw-Team)。获取仓库可运行 `git clone git@github.com:WafoeX/CampusClaw-Team.git` 后进入 `CampusClaw-Team`。以下启动说明适用于主干及包含骨架源码的变更分支。PR 批准/合并事实与课程验收分别记录，最新状态见[验收收尾](docs/lesson-07/acceptance.md)。Git 初始化及首次推送的核验见[仓库初始化记录](docs/changes/2026-10-27-initialize-repository.md)。

## 命令与配置状态

在仓库根目录执行。规约检查需要 OpenSpec CLI，构建和集成测试需要 Docker、Compose 与 OpenSSL，本机运行测试和静态检查需要 uv 及 Python 3.13。

| 命令 | 用途、前提 | 状态 | 退出码与证据 |
| --- | --- | --- | --- |
| `openspec status --change establish-project-standards` | 查看规划状态 | 可用 | 0 成功；不代表应用已实现 |
| `openspec instructions apply --change establish-project-standards --json` | 查看实际任务进度 | 可用 | 0 成功；以任务完成数判进度 |
| `openspec validate establish-project-standards --strict` | 校验本次规划 | 可用 | 0 通过，非 0 失败；证据见本次验证记录 |
| `make check` | 顺序执行规约、分层、格式、pytest、秘密和漏洞扫描、独立 Compose 验证 | 主干可执行，课程完整验收待完成 | 任一子项失败即非零退出 |
| `docker compose up --build -d` | 用固定镜像和外置配置启动骨架 | 已有隔离项目验证记录 | 以匿名 `/health` 返回 200 及对应版本确认就绪 |
| `uv run --locked pytest --disable-socket tests/unit tests/api` | 断网执行单元和 Flask 接口测试 | 主干可执行 | 真实依赖集成单列 |

### 按接口查看安全检查结果

在仓库根目录运行以下命令。默认输出覆盖摘要、触发规则的 HTTP 方法和路径，以及涉及失败用例的接口。加 `--all` 查看每个接口观察到的状态码，也可导出 JSON。

```bash
uv run --locked python -m scripts.audit_api_security
uv run --locked python -m scripts.audit_api_security --all
uv run --locked python -m scripts.audit_api_security --json > reports/api-security-audit.json
```

脚本用合成配置装配主应用，枚举主应用 `/api/v1/` 与独立教学服务 `/mcp`，并运行已有的断网 `tests/api`。登记检查覆盖公开例外、授权登记、配置与审计管理权限、技能／模板／助手写入的一次性令牌动作。对测试实际返回的响应，还检查成功响应的身份和缓存指令，以及会话 Cookie 的安全属性。MCP 另查机器认证头、浏览器 Origin 和签发会话标识时的缓存指令。退出码 0 表示套件成功且本次规则无告警，1 表示发现规则问题，2 表示检查未完成。未观察到的成功路径、跨班隔离和真实持久化效果需结合隔离集成用例判断。[本次逐接口审查与覆盖记录](docs/changes/2026-11-24-audit-api-security.md)

### 合并检查与主干复验

`Skeleton check` 对目标为 `main` 的 PR、`change/**` 推送及 `main` 推送均运行 `make check`。[骨架复验 PR #5](https://github.com/WafoeX/CampusClaw-Team/pull/5) 已合入，[合并前检查](https://github.com/WafoeX/CampusClaw-Team/actions/runs/41778385185) 已通过。主干 CI 已通过。既有规则阻断记录和其他课程事项见[验收收尾](docs/lesson-07/acceptance.md)。

### 骨架冷启动

1. 从干净克隆检出全组约定的同一源码提交，记录 `git rev-parse HEAD`；不要将未提交的源码改动与该提交号混用。在含骨架代码的提交上将 `.env.example` 复制为 `.env`，填写本机私有的 MySQL 库名、应用账号、应用口令、管理口令和 Qdrant 密钥。应用账号使用普通账号，管理口令只供 MySQL 容器使用。应用宿主端口默认 `8000`，如被占用可填写 `APP_HOST_PORT`。Compose 注入容器内地址 `mysql:3306` 和 `http://qdrant:6333`。
2. 确认工作区对应要验证的源码提交，执行 `export APP_BUILD_REVISION=$(git rev-parse HEAD)`，再运行 `docker compose up --build -d`。镜像写入该版本；应用缺少必需配置时在监听前退出。
3. 执行 `curl -fsS http://127.0.0.1:8000/health`，使用自定义端口时替换端口。确认返回版本和 MySQL 状态。仅 Qdrant 不可用时为 200 且 `status=degraded`，MySQL 不可用时为 503。独立的 `/live` 用于确认进程仍可响应。
   Compose 等待 MySQL 健康和 Qdrant 容器启动，再启动应用。应用容器用 `/health` 报告健康状态，`/live` 用于独立检查进程。`docker compose up -d` 返回后，仍须确认运行版本匹配且两个依赖均为 `ready`。Qdrant 不可用时允许 `degraded`，可继续使用确定性教学功能。
4. 执行 `docker compose logs app` 查看单行 JSON 请求标识日志，使用 `docker compose down` 停止当前项目并保留本机卷。

### 成员冷启动记录

任务 3.4 的三名成员须各自在自己的干净克隆上启动全组约定的同一提交。服务就绪后执行以下命令；端口应与本人 `APP_HOST_PORT` 一致，输出文件名可换为成员标识：

```bash
uv run --locked python scripts/verify_runtime.py --port 8000 --output reports/cold-start-member-a.json
```

命令核对干净工作区、运行版本与当前提交一致、MySQL/Qdrant 均就绪、双探针的 GET/HEAD 及请求标识，记录系统与 Docker/Compose 版本。失败非零退出，不生成通过记录或覆盖旧报告；仅请求本机回环探针，不读取环境文件、口令、主机名或完整容器配置。`degraded` 可用于运行降级，但不满足完整冷启动验收。

将生成的脱敏记录连同成员姓名、实际启动命令、遇阻/复测说明和另一成员的实名交叉评审汇总到课程证据。该命令只提供机器检查结果；每人的独立运行、V2 会话和人工评审仍须实际发生。

### 课内回滚复现

1. 从[骨架验证记录](docs/changes/2026-11-04-add-skeleton.md)取得 A/B 的提交和镜像 ID。用 `docker image inspect --format '{{.Id}}' campusclaw-skeleton:<提交>` 核对本机保留的制品。需要重建时，在各自对应的源码提交上设置 `APP_BUILD_REVISION` 并执行 `docker compose build app`，另行登记新制品 ID。
2. 准备 `.env.drill-a` 和 `.env.drill-b`，按冷启动填写合成配置，分别设定 A/B 的 `APP_BUILD_REVISION` 及不同的 `APP_HOST_PORT`，例如 18081 和 18082。在没有同名项目的情况下，分别用 `docker compose -p campusclaw-drill-a --env-file .env.drill-a up --no-build -d` 和 B 对应命令启动，两侧均等待 `/health` 返回 200 且版本匹配。
3. 用只绑定回环地址的代理建立一个固定入口，转发当前侧的 `/health`，仅在该侧就绪时转发 `/live`。先指向 A 并确认版本，再指向已就绪的 B 并确认版本。执行 `docker compose -p campusclaw-drill-b --env-file .env.drill-b stop mysql`，检查固定入口返回 503，直连 B 的 `/live` 仍为 200。确认 A 就绪后将代理指回 A，从同一入口验证 200、A 版本和请求标识，并用 A 的应用日志匹配。记录故障检测、切换、复核及总耗时。
4. 启动 B 的 MySQL，验证 B 可重新就绪。关闭临时代理，使用上面两个项目及各自配置运行 `down --volumes` 回收演练专用容器和卷，保留 A/B 镜像。

## 第 10 课交付与最终人工评测

首次冻结前完成必做功能和自动化交付验证，再对同一候选开展技能、H5、跨功能和安全实操。当前冻结候选是 Tencent 的 `827a6ff`，组员可在该版本线上实操，负责人一次汇总日期、版本、覆盖范围和结果或异常。第 8 课 SEC-08 仅选做准备素材；第 9 课按清单执行必做四步。[第 10 课验收规约](openspec/changes/2026-11-04-define-lesson-10-acceptance/specs/lesson-10-acceptance/spec.md) · [项目业务走查](openspec/changes/2026-11-04-project-final-acceptance/design.md) · [当前候选](reports/candidate-checklist.md#827a6ff-已冻结) · [剩余事项](reports/final-acceptance-readiness.md#剩余事项的取证入口)

第 10 课开始执行技术交付。面向 `main` 的 PR 以及向 `main`、`change/**` 的推送，会在同一工作流内分别运行 `make check` 和 `make check-security`。安全检查先用隔离合成数据跑预检并采集对应提交的资产，然后扫描本地可达历史、候选资产和锁定依赖。两条命令已于 2026-11-19 在候选 `d7ac3d1` 按实际判据本地复核退出 0，证据见[第 10 课变更记录](docs/changes/2026-11-04-define-lesson-10-acceptance.md#2026-11-19-双门禁实际判据复核21-部分l10-03)。两项均已为主干准入条件：仓库管理员于 2026-11-19 将 `make check-security` 加入 `main` 必需状态检查，与既有 `make check` 并列，PR 合并须两项全部通过（见[准入设置记录](docs/changes/2026-11-04-define-lesson-10-acceptance.md#2026-11-19-双门禁准入设置完成21-收尾l10-03l10-f03)）。教师改分和作业提交 `202` 已按上游场景实现；同源 Cookie 与 Bearer Swagger、评分写入入口等差异已按 1.5 的汇总确认归档。验收结论和证据见报告。[逐项确认](reports/final-acceptance-readiness.md#课程差异逐项判定) · [证据清单和任务](openspec/changes/2026-11-04-define-lesson-10-acceptance/design.md)

运行 `uv run --locked python scripts/check_pytest.py -q tests/browser/test_teaching.py` 可在隔离 Chromium、HTTPS 和 MySQL 环境实测 390px H5 登录、正式交卷 `202`、`pending → running → succeeded`、失败重试、刷新恢复、来源限制、七列审计关联和换班隔离。候选题使用固定模型；正式交卷使用文件闸门控制真实 MySQL worker 推进，并核对重复点击、成功停询、唯一结果及跨班审计空结果。测试使用合成账号并清理临时容器和数据卷。H5 审计关联的课程差异已由 1.5 汇总确认，真人试用由最终验收 4.5 记录。[逐项确认](reports/final-acceptance-readiness.md#课程差异逐项判定) · [试用反馈](reports/feedback.md)

两项 CI 门禁通过后，`Build candidate images` 用同一提交构建应用和 MCP 镜像，再以 `docker compose up --no-build` 在隔离项目中启动成品。作业输出记录提交、镜像标签和摘要、容器镜像身份及实际就绪版本。按同一方式本地复跑可用 `uv run --locked python -m scripts.build_candidate "$(git rev-parse HEAD)"`；依赖仓库不可达时追加 `--mirror-host=<镜像仓库主机名>`，工具只替换已知依赖来源并保留完整 SHA-256。已验证的本地与 CI 候选见[制品运行报告](reports/delivery-runtime.md)。

应用和 MCP 运行镜像复制构建阶段生成的 Python 3.13 字节码及必要模板，保留现有启动、迁移与管理命令。候选构建会逐层检查项目源码和构建工具，避免文件从镜像的旧层恢复。运行口令仍从环境注入。

验收矩阵记录各命令的最近可核对版本、异步三判据、逐场景用例与待补证据。冻结前按责任变更处理缺项，并在正式候选上复核适用结果。[验收矩阵](reports/acceptance-matrix.md)

技能会话在数据库确认终态后，通过应用的结构化日志记录 `skill_execution`。运维可用 `docker compose logs --no-log-prefix app` 查看，按技能 ID、状态和完成时间汇总。成功记录可用请求 ID 与第 9 课操作审计对照。分类规则、可复跑用例和面板、告警进度见[技能观测记录](reports/delivery-runtime.md#第-10-课技能观测数据源41-部分)。

运维可用 `uv run --locked python -m scripts.observability_dashboard` 从当前候选的应用与教学投递器日志生成本地 HTML，查看分技能调用量、错误率以及并排的接口 P95 和待处理队列深度。按[面板生成步骤](reports/delivery-runtime.md#第-10-课运行观测面板41-部分)传入候选、技能和时间窗。

同一份日志可交给 `uv run --locked python -m scripts.evaluate_skill_alerts`，使用相同的候选、技能及起止时间参数，离线核对持续失败告警。输出记录触发、恢复或样本不足的状态，取证方式见[告警规则评估](reports/delivery-runtime.md#第-10-课告警规则评估41-部分)。

通知投递入口为 `uv run --locked python -m scripts.deliver_skill_alerts`，从标准输入读取告警报告。部署负责人先通过环境配置接收端、令牌与面板链接，按[通知回执契约](reports/delivery-runtime.md#第-10-课通知投递与回执41-部分)核对实际收件与时限。

可用 `uv run --locked python scripts/check_pytest.py -q tests/integration/test_alert_https.py` 独立复跑本地 TLS 接收端和真实投递命令，覆盖证书拒绝、主机名不匹配、503、错误令牌及触发／恢复回执去重。临时证书在测试目录内生成并随夹具清理。

持续演练可用 `uv run --locked python -m scripts.watch_skill_alerts` 轮询完整候选日志，每 15 秒衔接评估与投递。按[轮询入口](reports/delivery-runtime.md#第-10-课告警轮询入口41-部分)设置固定起点、结束时间和追加中的日志文件。

运行 `uv run --locked python scripts/check_pytest.py -q -s tests/drills/test_skill_alert_drill.py` 可在一次性 Compose 中执行约十三分钟的实际时间演练，使用固定模型故障替身、真实 MySQL 和临时 TLS 收件端。该命令独立于常规门禁，完整经过五分钟持续条件、拒收重试和恢复窗口，脱敏产物写入本机 `reports/observability/drill-*`。

2026-12-01 用户已明确承担告警责任，并授权建立本机接收端与面板。新增服务的面板为 `https://localhost:9443`，收件入口为 `https://localhost:9443/api/v1/alerts`；接收令牌和独立面板口令已生成到 Git 忽略的私有配置。启动、证书信任、登录、采样和发送方法见[本机告警服务](docs/operations/alert-console.md)，实际进度见[告警交接](reports/delivery-runtime.md#2026-12-01-本机告警服务交接)。该地址仅本机可用，配置与接口测试不等于完整的 4.1 连续失败演练；4.1 已完成，候选已于 2026-12-01 冻结为 `040f079`。

教学压测复用隔离 Compose，可用环境配置控制并发、样本数和合成数据量。复跑参数、分页索引效果及回退验证见[压测报告](reports/bench.md)。

## 小组协作与增量流程

每组实现以[可运行交接](docs/standards/08-评审与完成定义规范.md#分阶段完成定义)为退出条件。实现人在隔离环境验证启动、就绪和本组关键路径，通过后可继续依赖该能力的开发。实现变更收尾完成自动化运行与错误回归。独立安全测试/审计归安全预检和修复，全部真人测试统一由项目最终验收执行；合并前代码评审独立保留。

### 规约依赖与验收交接

下表的「实施输入」指实际可启动、契约已明确且对应自动化回归通过的基线，可以是记录了版本的开发候选。合并到受保护主干仍须通过必需门禁并获同伴代码评审。涉及 OpenSpec `MODIFIED` 增量时，归档前还须把上游完整条款同步到主规格并复验，不能用独立开发候选代替归档前置。

| 变更 | 实施输入或验收前置 | 验证与评审归属 |
| --- | --- | --- |
| [工程规范](openspec/changes/establish-project-standards/tasks.md)与[开发骨架](openspec/changes/archive/2026-11-04-add-skeleton/tasks.md) | 工程规则提供约束，骨架提供应用工厂、默认拒绝、就绪与门禁 | 骨架 3.2、4 组实现与自动化验证已完成，人工复核交最终验收 1.3；[第 7 课收尾](docs/lesson-07/acceptance.md)承担相应复验、回滚和课程交付 |
| [认证与资料](openspec/changes/archive/2026-11-04-add-class-auth-material-ingest/tasks.md) | 骨架运行基线 | 4.3 实现与完整自动化回归已完成；人工代码复核交项目最终验收 1.3，功能走查交 2.6–2.8，合并前仍须评审。下游复用 Cookie 会话、同源写入防护、当前班级身份、资料版本和撤销 |
| [检索与问答](openspec/changes/archive/2026-11-04-add-traceable-retrieval/tasks.md) | 可运行的认证与资料，重点是原文读取、撤销和班级隔离 | 第 5 组承担自动化效果与真实依赖回归，人工标注及效果裁决交最终验收 2.4。CA-04 与检索相关主规格已按依赖顺序同步 |
| [流式助手](openspec/changes/archive/2026-11-04-add-streaming-ai-assistant/tasks.md) | 认证、资料和检索的可运行契约，含有限证据、出处与 QA-01 | 第 5 组完成自动化门禁及 AI 回归，四项真人复验交最终验收 2.9。反馈契约交异步教学看板 |
| [受控 MCP](openspec/changes/archive/2026-11-04-add-controlled-mcp-tools/tasks.md) | 独立服务可先实现，宿主接入依赖助手的技能、SSE 和私有记录 | 第 4 组完成真实 Compose 自动化互操作，真人复验交最终验收 2.10。人工教学闭环、AI 候选题与安全预检可独立于 MCP |
| [异步教学](openspec/changes/2026-11-04-add-async-teaching-workflows/tasks.md) | 人工建题、测验、规则评分依赖骨架与认证。候选题另需 Kafka、检索证据与固定提示配置。看板未解决数接流式助手反馈。后台索引选做，要求核心闭环自动化验证通过及已同步的 IX-01 | 第 5 组验证闭环和异步三判据，7.4 完成实现交付。课末专项复验由安全预检执行 |
| [课末安全预检](openspec/changes/archive/2026-11-04-add-post-async-security-precheck/tasks.md) | 异步教学 7.4 的可运行候选、5.2 并发与事务证据，以及认证、检索、配置和技能调用 | 本变更执行课程 SEC-01–07 自动化技术自查并建立 `make check-security`；真人独立复验交最终验收 4.1。异步原 7.1–7.3 已移交，不回流阻断实现 |
| [安全修复](openspec/changes/archive/2026-11-04-remediate-security-findings/tasks.md) | 安全预检的版本、报告和实际复现结果 | 修复并复测实际发现，复用预检安全入口。SEC-08 按第 9 课必做四步，真人观察交最终验收 4.3 |
| [第 10 课交付](openspec/changes/2026-11-04-define-lesson-10-acceptance/tasks.md)与[项目最终验收](openspec/changes/2026-11-04-project-final-acceptance/tasks.md) | 第 10 课 1–4 组完成交付验证，且纳入交付的必做能力和证据齐备后，由 5.1 冻结候选 | 项目最终验收用同一候选执行跨功能卡，结果回到第 10 课 5.2–5.4。正式人工走查只安排一轮，换候选后复验受影响场景 |

课程等价由对应任务记录。正式交卷 `202` 和教师改分已经实现；第 5 课 Bearer Swagger、独立评分写入路径、JSON 技能字段、MCP 目录及去内容审计映射等差异在确认前保留为验收缺项。只暂停依赖未决契约的任务，已明确契约的独立组可以继续。

- 使用 `main` 为主干、`change/<变更名>` 为后续短分支。首次建仓按用户明确指令初始化和推送 `main`；常规后续变更禁止直接推送主干，先自检和评审再合并。历史文档直推按当时的[单次例外](docs/standards/08-评审与完成定义规范.md)执行，不推广到后续变更。GitHub 已确认远程 `main` 启用保护，复测见[骨架证据](docs/changes/2026-11-04-add-skeleton.md)。
- 每次先明确边界，建立 proposal、design、specs、tasks；场景采用“前置条件→操作→可观测结果”。本次纯文档的 `skip_specs: true` 不适用于业务行为变更。
- 在同一仓库提变更→校验→实施→自检→人工评审→归档→按需打标签，不在每课另建一套实现。骨架建成后主干必须持续可启动。
- 后续新变更采用课程约定 `YYYY-MM-DD-短横小写英文名`，例如 `2026-10-28-add-skeleton`；当前 `establish-project-standards` 是已指定且已执行的首个变更，保留原名便于追溯，不追溯重命名。
- 提交说明写清行为与对应规约，不能只有 `update` 或 `fix`。归档时将已验收业务增量合入主规格，下一轮先读既有约定。涉及 `MODIFIED` 的资料与索引条款按「认证与资料 → 检索与索引 → 异步索引」顺序归档，每次以上游已发布条款复验完整增量；纯文档跳过业务规格的原因仍须可查。
- 三名成员分别使用有写权限的账号在短分支提交并发起 PR。每个 PR 由另一名成员评审，提交和 PR 直接用作协作证据，运维动作记录实际执行者。评审一个工作日内响应，超期交组内协调。
- 业务实现按任务清单逐组交付。跨变更整理规约时说明涉及范围；规约、测试、README、页面清单及必要数据字典随改动同步。变更证据见 `docs/changes/<变更名>.md`，本课交付汇总到 [docs/lesson-07/](docs/lesson-07/README.md)；批准和发布是独立事实。
- 编码前确认主干保护已启用。首份代码合并前复核真实直推拒绝并将 CI 的 `make check` 设为必需。课程任课教师直接查看公开仓库内容，无需邀请或单独访问确认；三名成员按 README 独立冷启动的记录在课程交付前补齐。

## 许可状态

**未选择项目开源许可，未创建 LICENSE。** 原因：小组尚未决定公开复用范围和第三方素材授权边界。由组长在首次公开发布前组织确认并同步 README/许可证文件；依赖许可准入不能替代本项目许可选择。

完成判定与受保护文件范围以[评审规范](docs/standards/08-评审与完成定义规范.md)为准；不得删断言、弱化门禁或跳过已有钩子换取通过。

## 机密泄露处置

运维责任人执行轮换，实施人定位影响，评审人核对闭环。发现后立即停止继续传播，并：

1. 撤销泄露凭据和相关会话；记录受影响系统与时间，不复制秘密原值到证据。
2. 在提供方生成新凭据，通过私有环境注入；同时检查所有环境和受控工具配置。
3. 用新凭据重新部署受影响服务，验证旧凭据失效、新凭据可用且日志/响应无泄露。
4. 在已有仓库历史、镜像层、报告与备份中排查副本，按权限协调清理；删除文件不替代撤销和轮换。
5. 将脱敏后的原因、处置人、验证和防再发措施归档到变更记录，提交人工复核。

目前运行记录来自本机及 CI 隔离验证，发布环境按实际授权建立。

### 2026-11-05 功能推进与测试分工

功能实现 change 的退出条件是功能正常运行、自动化错误/边界回归及实际交接。独立攻击测试、资产扫描取证、安全审计及修复由两安全 change 负责，所有真人测试、课程确认和用户试用统一在最终验收。已有门禁、业务授权与错误断言保留，合并前代码评审独立执行。各功能任务末尾「推进依赖」列出直接输入、输出、并行关系和阻塞边界；归档或最终人工结果不作为下游开发前置。

本轮跨变更核对见[OpenSpec 推进与课程对照审计](docs/changes/2026-11-05-audit-openspec-workflow.md)。

### 班级应用与模板（Task 2.1 开发候选）

先使用新镜像执行 `python -m app.auth_admin upgrade` 应用0009（模板逻辑删除与配置创建幂等），保留已有0001–0008数据。教师在 `/console/templates` 创建、预览所需班级模板，在 `/console` 配置助手提示词及同班材料/技能绑定；学生与教师从 `/apps` 使用润色、学习规划、练习生成，资料问答仍进入 `/ask`。`/runs` 和详情仅执行者本人可读，教师不能查看他人私人记录。

同步应用复用现有 `CHAT_*`、每账号6次/分钟与并发1、全局长请求4和35秒总预算。运维还须通过私有环境显式填写 `AI_DATA_EXPIRES_AT`，格式为UTC ISO 8601时间（例如采用 `Z` 后缀），实际值由小组按学期结束后30天以内登记，不使用示例日期作为真实期限。缺失或已到期时，模板管理/预览仍可用，同步持久执行返回503。运行和重放读取都遵守原到期时间，配置变化不会延期；失败不保留模型原始输出。

`python -m app.ai_admin cleanup` 每批清理最多100个已过期同步操作及其记录、100条过期配置创建幂等。恢复接流量前按实际UTC时间执行到返回的清理数量均为0，原备份到期值不得延长；来源、会话及隐私删除治理仍由后续组接入。应用回退保留0009扩展结构，物理降级仅允许合成隔离库。同步接口与配置修改使用同源Cookie、写入头和幂等/期望修订，不接受客户端角色或班级。

固定工程评测：`uv run --locked python -m scripts.evaluate_ai_apps`；显式最小真实网关烟测可用同一命令加 `--real`，只读取本机被忽略的私有配置、发送三条合成输入，不输出密钥或模型正文。前者不能当作真实教学质量结果，后者也不代替全量人工效果验收。详见[本组交付证据](docs/changes/2026-11-04-add-streaming-ai-assistant.md)和[应用评测](docs/eval/2026-11-08-class-apps.md)。技能、本人会话与教学反馈进度见下方。

### 技能管理与会话执行（Task 2.2 开发候选）

教师可从 `/console/skills` 显式添加两项内置技能、按班启停，或导入不超过8 KiB的UTF-8 JSON清单。上传字段为 `name/conditions/enabled/tools/steps`，步骤只接受 `type: model` 与 `instruction`，支持1–3步、1–16个条件词；工具仅允许空清单或 `knowledge_search`。保存后在 `/console` 绑定本班助手。名称按Unicode NFKC及大小写折叠唯一，更新与删除携带期望修订；内置定义只读。学生直接请求管理入口会被拒绝。

`uv run --locked python -m scripts.evaluate_skills` 执行20条固定槽位工程检查；技能模型只可选择服务端审核的提示，不允许返回最终答案自由文本。管理入口、技能会话执行及本人步骤记录已通过真实MySQL/HTTP与浏览器主路径回归；真实课程网关固定工程集与正式代理取证已完成，真人教学效果仍待最终验收。配置与表结构复用0008/0009，不新增迁移。证据见[流式助手变更](docs/changes/2026-11-04-add-streaming-ai-assistant.md)。

### 本人会话（Task 3.1/3.2 开发候选）

在 `/sessions` 选择本班启用助手及资料问答/解题引导模式后新建。提问可选章节与检索方式，只在当前绑定材料交集中检索。会话、消息和 `/runs` 中的步骤记录仅本人可读；助手停用后，既有会话用默认角色与空绑定，新会话拒绝该助手。流中内容是未完成预览，失败/取消会清除；可重新读取确认是否已提交成功。同键重放返回原成功记录，失败后同键最多累计尝试3次，不新增重复用户消息。

创建和消息POST均使用 `Idempotency-Key`，同源Cookie写入头沿用认证约定。启用前须配置真实 `AI_DATA_EXPIRES_AT`。`python -m app.ai_admin cleanup` 现在另清理每批最多100个到期会话及其消息、出处和执行副本；返回 `sessions` 数量，恢复接流量前按原期限清理到零。无新迁移，保留0008/0009结构供应用回退。当前已验证数据库一致性、页面主路径及真实NGINX/Gunicorn代理的分段、取消、撤权、容量和排空；合成模型时延记录见变更证据。整体13/13实现任务完成，同源OpenAPI与试调、一键接口用例、四项契约回归、固定工程评测及自动化收尾已通过；人工评审和课程真人验收另行执行。

会话传输回归可复跑 `uv run --locked pytest -q tests/integration/test_compose.py`；其中使用真实MySQL/Qdrant、TLS NGINX、生产WSGI配置与可控HTTP模型替身。`node tests/browser/session_frames.mjs` 执行实际页面脚本的UTF-8分包和异常清屏矩阵，也纳入pytest门禁。回退应用可保留0008/0009结构，本轮不新增迁移。

### 同源接口试调与第5组评测（开发候选）

登录后从导航进入 `/swagger`，读取同源 `/api/v1/openapi.json`，选择路径/方法，填写参数及JSON。该入口是项目原生 OpenAPI 控制台，浏览器自动携带 HttpOnly Cookie 和实际 Origin，控制台补写入头；SSE 显示原始帧。试调会操作当前账号有权访问的数据，请使用合成测试账号。课件 Bearer Swagger 与项目 Cookie 的差异已按最终验收 1.5 汇总确认。[逐项确认](reports/final-acceptance-readiness.md#课程差异逐项判定)

教师页面和 `/swagger` 会在每次创建、修改或删除受支持的技能、提示模板、助手配置之前自动获取一次性 CSRF 令牌。直接调用 API 时，同一会话先向 `POST /api/v1/auth/csrf-tokens` 发送 `{"action":"<目标接口的 operationId>"}`，再将返回的 `data.token` 放入本次请求的 `X-CampusClaw-CSRF`。签发和目标请求均沿用 Origin 与 `X-CampusClaw-Request: same-origin`，目标请求仍须通过角色和资源校验。每次重试重新获取令牌。上线前先应用 0014 数据库迁移，再同步切换模板与 API 客户端。

`uv run --locked python apitest/run_all.py` 按 `apitest/cases/` 的路径/方法清单运行共享 pytest（包含隔离 MySQL/Qdrant），任一失败、跳过或零用例非零退出，本地HTML为 `reports/2026-11-04-add-streaming-ai-assistant/apitest/index.html`，不提交报告。`uv run --locked python -m scripts.evaluate_assistant` 执行固定10条可答/10条拒答的生产流宿主替身评测，加 `--real` 使用真实课程网关。模型、存储替身及零调用项在报告中分别标注，不把合成存储当真实授权证据。首轮真实结果18/20已保留，补充诊断及修正评测器后两次全量真实复测20/20；最初两条失败原因未能确认，不承诺模型输出始终稳定。最终门禁和浏览器通过，5.2及5.4已完成；详见[固定评测记录](docs/eval/2026-11-08-assistant-regression.md)。

### 历史出处与教学反馈（Task 4.1/4.2 开发候选）

本人会话成功回复可查看按编号保存的历史出处，资料重建后展示旧版本、标题及原文区间，不跳转新切片。资料删除后，出处标题/摘录与关联消息、执行正文、重放均不可读；删除同事务清除数据库副本，Qdrant清理按既有凭证重试。恢复前必须重放删除及到期清单，原期限不得延长；本轮仅验证隔离行级恢复，不代表生产备份演练。

学生可对成功助手消息评价，包含无证据固定回复；“未解决”须主动填写1–500字符的卡点说明，“有帮助”可省略。先预览教师可见内容，再确认分享。教师从 `/console/feedback` 按待处理/已处理筛选本班未解决反馈，只看主动分享的说明、允许公开的章节及处理元数据；不能访问私人会话、身份、问题、回答或出处。评价和处理采用期望修订，重复不新增，实质改为未解决后重新待处理。既有 `AI_DATA_EXPIRES_AT` 及清理命令同时覆盖反馈，无新迁移。

验证：真实MySQL/Qdrant与NGINX/Gunicorn回归、学生/教师浏览器键盘主路径、四态和390/1440宽度均已通过。接口字段及失败复测见[第4组证据](docs/changes/2026-11-04-add-streaming-ai-assistant.md)。真人测试与合并前评审仍待实际执行。


### 受控 MCP 教学工具

在私有部署环境设置 `MCP_SERVICE_TOKEN`，宿主和独立教学服务使用同一机器令牌。以新应用镜像执行 `docker compose exec app python -m app.auth_admin upgrade` 应用 0011，保留既有 0001–0010 数据。启动内网服务可运行 `docker compose --profile tools up --build -d mcp-server`。独立探针为容器内 `http://127.0.0.1:8090/health`，端口不发布。通过 Docker 网络检查取得该服务与宿主共用的 Compose 网络 IPv4 CIDR，把它设置为 `MCP_SERVICE_NETWORK`，再运行 `docker compose up -d --no-deps app` 重新装配部署目录。容器网络改变后重新核对 CIDR。工具服务故障时主应用探针继续按原有核心依赖判定。

教师从 `/console/connectors` 选择“本地教学工具”，登记班级别名、连接发现、审阅后启用。技能 JSON 的 `tools` 接受 `formula_hint@别名`、`unit_convert@别名` 及原有 `knowledge_search`。把启用技能绑定到当前助手后，师生在本人会话选择本轮工具。换算须设置独立的 `TOOL_PRACTICE_SIGNING_KEY`（至少 32 字节），再在资料问答会话领取服务端生成的题面，使用相同幂等键提交。上下文五分钟内首次有效，换算只发送签发的参数，资料出处仍按原流程校验。私有工具结果随本人执行记录到期清理，教师只读本班工具运行元数据。

可通过私有 `TOOL_CONNECTOR_DIRECTORY` JSON 数组登记其他部署批准的 HTTPS 服务。每项定义 `key/label/protocol/url/tools`，可选 `credential` 指向仅向 app 注入的 `TOOL_TOKEN_*` 环境键；使用 Compose 覆盖文件可注入这些键。每个工具定义 `description/modes/parameters/result`，HTTP 另要求固定 `path`，仅发 GET。参数只允许封闭枚举和有界数值，结果按部署字段校验。内网例外仅用于固定的 `mcp-server:8090/mcp`。教师页面显示批准选项、审核内容和凭据配置标记。

回退前先断开本班连接、停止新外部调用并等待在途请求结束，再清空宿主的工具目录相关配置、停止 `mcp-server` 并恢复上一宿主镜像。保留 0011 表；物理降级只允许合成隔离库。恢复前按[数据字典](docs/data-dictionary.md#受控-mcp-工具0011)执行撤销清单和到期清理，运行 `python -m app.ai_admin cleanup` 直到到期批次为空。审计只增恢复不会重发工具请求。协议、隔离 Compose、真实网关与代理分开取证，见[变更证据](docs/changes/2026-11-04-add-controlled-mcp-tools.md)。

## 异步教学

教师在 `/console/questions` 建题、审核，组卷后同步发布。学生在 `/quizzes` 恢复草稿并正式交卷；接口持久受理后返回 `202` 和任务地址，独立 MySQL worker 在一个事务中写入唯一正式提交、规则评分和审计。页面显示待处理、处理中、成功或失败，并在刷新后恢复。本班教师可在测验详情按提交填写最终分和改分理由；规则分保持不可变，学生答案开放后的本人成绩、教师提交列表和平均分采用最新教师覆盖分，逐题正误仍显示规则结果。改分使用修订号防并发覆盖，跨班与不存在同形，历史只增。答案开放后可进入 `/mistakes`，教师从 `/console/dashboard` 查看冻结名单、提交率、平均分、逐题正确率和章节未解决反馈。资料重建后仍可查看有权限的历史出处。资料删除会清除出处，评分保持原值。

AI 候选题使用 Compose 的 `teaching` 扩展。先按本页认证配置准备私有 `.env`，在应用镜像中执行 0012 迁移，再启动 Kafka、投递器和 worker。课程聊天网关通过私有 `CHAT_BASE_URL`、`CHAT_MODEL`、`CHAT_API_KEY` 配置。

```sh
export APP_BUILD_REVISION="$(git rev-parse HEAD)"
docker compose build app
docker compose up -d --wait mysql qdrant
docker compose run --rm --no-deps app python -m app.auth_admin upgrade
docker compose -f docker-compose.yml -f docker-compose.teaching.yml --profile teaching up -d
```

在题库选择本班资料或章节并提交 1–10 道候选题。受理返回 202 和任务地址，页面轮询至终态。成功的草稿须经教师审核才能发布。Kafka 单节点使用持久卷，broker 不发布宿主端口。候选与死信 topic 各 3 分区、单副本，broker 容器上限 1 GiB、JVM 堆 512 MiB，每班最多 20 个在途候选任务。候选用已发布的关系证据，最多 8 片。人工建题和作答草稿使用 MySQL；正式交卷由 `submission-worker` 扫描 MySQL 任务表完成，不依赖 Kafka、Qdrant 或课程模型。

暂停新候选受理时设置 `TEACHING_JOBS_ENABLED=0` 并重新创建应用，保留投递器与 worker 排空已受理任务。检查 `teaching_backlog`、`teaching_lag` 和死信后按数据字典回退。后台索引继续走同步构建接口。

运行 `make check` 执行合成资料和替身模型的真实 Kafka/MySQL 回归。将三项课程聊天配置填入工作树的私有 `.env`，或一次性通过当前进程环境提供，再运行 `CAMPUSCLAW_REAL_CANDIDATES=1 uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k real_kafka`。隔离测试额外请求一次真实模型，核对保存的待审草稿和出处，仅记录脱敏的模型配置、耗时和可用的 token 用量。工程证据见[变更记录](docs/changes/2026-11-04-add-async-teaching-workflows.md)和[数据字典](docs/data-dictionary.md#异步教学出处和实时指标0012)。

## 课末安全预检

先用本机 Docker Desktop、Python 3.13、uv 和完整 Git 克隆，在隔离项目中收集候选资产。运行命令前将待查的应用源码、依赖和 Compose 文件检出到同一提交。环境使用两班合成数据，模型请求由测试替身处理。每轮选择一个尚未创建的报告目录。

```bash
CAMPUSCLAW_SECURITY_ASSETS=reports/security-assets \
  uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k security_precheck
make check-security SECURITY_ASSETS=reports/security-assets SECURITY_CANDIDATE="$(git rev-parse HEAD)"
```

第一条命令验证冷启动、五个受保护接口、两班检索、学生写入前后的记录和技能调用。输出目录内含页面、OpenAPI、隔离日志、应用与 MCP 镜像归档。第二条命令用固定镜像扫描本地引用可达历史、工作区候选文件、页面、日志、镜像文件和镜像配置，并用 Trivy 审计候选的 `uv.lock`。漏洞库更新使用固定版本 Trivy 自带的来源顺序，先访问 Google Container Registry 镜像，符合回退条件时尝试 GHCR。每个范围独立报告，`0` 为通过，`1` 为命中阻断项，`2` 为缺少输入或扫描工具故障。任一分项未通过时 Make 非零退出。若在同一工作区换了预检工具提交，传入资产采集时的候选提交号。原始文件保留在本地报告目录。

要复跑教学事务与 Kafka 恢复，用 `uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k 'real_kafka or transactions_without_broker'`。课程等价、红项和独立人工复验状态见[预检报告](reports/security-precheck.md)。

注入三件套可用 `make check-injection` 单独复跑。入口从 `apitest/cases/` 的 SR-F07–09 三段式清单选择共享 pytest，覆盖真实 SQL 参数绑定与非法排序、Chromium 中的脚本标题纯文本、同源缺令牌/重放及跨来源 CSRF 拒绝。Docker 会构建隔离 Chromium 镜像，使用一次性合成环境并清理容器和卷；结果 HTML 在本机 `reports/2026-11-04-add-streaming-ai-assistant/apitest/injection/`。`make check` 的静态阶段核对三份清单完整性，集成阶段同时收集 SQL、防伪和标题浏览器回归。任何失败、跳过或空套件均非零退出。

上述命令同时运行第 9 课的四步安全走查。`security_normal_delivery` 记录登录、任务受理、三态查询和跨班访问结果。已复验项目、对应提交和待补证据见[安全修复索引](reports/security-fix-log.md)及[返工记录](reports/security-rework.md)。

采集候选资产后，以 `uv run --locked python scripts/check_security_control.py reports/security-assets` 复验资产门禁。命令只在临时产物副本中写入不可用的扫描占位标记。第一轮须命中 1 项且 Make 非零，移除标记后须退出 0。两轮都核对锁定依赖、候选镜像与其他范围，使用同一版本的未过期漏洞库。输出只保留分项计数和退出码。

### 班级操作审计

启用安全修复候选前，用 `docker compose exec app python -m app.auth_admin upgrade` 应用 0013。教师使用本班会话访问 `GET /api/v1/operation-audits`，可按 `actor_id`、`skill_id`、候选任务 `job_id` 和 UTC 时间窗口筛选；`job_id` 只匹配 `teaching_job` 对象且始终与当前班级和 90 天有效期条件同时生效。默认读取最近 7 天，`days` 接受 1–7，`end` 可指定过去 90 天内的 UTC 秒级时刻。窗口包含开始时刻、排除结束时刻。按返回的 ID 调用 `GET /api/v1/operation-audits/{event_id}` 读取本班审计元数据。列表和详情均禁止缓存，学生读取返回 403，跨班和不存在的审计详情均返回 404。

记录覆盖技能成功执行、技能/助手/模板的配置变更及学生同源配置写拒绝。用量为模型适配器可计量的总 tokens。字段、留存、清理和回退见[数据字典](docs/data-dictionary.md#班级操作审计0013)。隔离回归可运行 `uv run --locked python scripts/check_pytest.py -q tests/integration/test_compose.py -k 'security_precheck or controlled_tool_dialogue'`。

### 拒绝配置写入的审计预算

学生同源越权写入仍返回 `403/1200`。为避免拒绝处理放大数据库写入，审计事务前使用独立的进程内预算：每 60 秒每主体默认最多 60 次、进程总计最多 600 次写尝试。需要调整时，在私有环境设置 `AUDIT_DENIED_SUBJECT_LIMIT`、`AUDIT_DENIED_GLOBAL_LIMIT`，两者为 1–10000 的十进制整数，主体不得超过总量，显式空值会使启动失败。省略时使用默认值，不能用空值关闭保护。

超过预算后不再开拒绝审计事务；同一窗口只记录一次 `operation_audit/denied_budget_exhausted` 告警，每个请求仍保留现有 HTTP 403、路由模板与 request_id 日志。数据库故障的写尝试也占预算，不因失败反复开事务。预算内事件保持原 90 天留存。成功业务、技能、候选题任务审计不受该预算影响。

该保护对应当前固定 1 worker、8 threads 的部署，每个进程分别计数，重启会重置预算；它限制拒绝审计写放大，不限制所有认证查询或网络请求，也不代表完整抗拒绝服务能力。扩容前应重新评审共享预算与入口限流。复验命令为 `uv run --locked python scripts/check_pytest.py -q -s tests/integration/test_compose.py -k denied_audit_budget`，仅使用隔离合成环境。实际证据见[审计预算与安全复验](docs/changes/2026-11-25-bound-denied-audit.md)。

若本机无法访问 Docker Hub，隔离 Compose 测试可显式设置 `CAMPUSCLAW_TEST_DOCKER_MIRROR=<镜像仓库主机名>`。此选项仅调整 MySQL/Qdrant 的依赖来源，保留仓库锁定的完整 SHA-256；不会修改生产配置、应用镜像、端口或测试断言。默认 CI 使用原来源。来源不支持该摘要时仍应失败，不能换版本或省略摘要。

### 完整预验收环境

在干净提交上运行 `uv run --locked python -m scripts.start_acceptance start`，可用本克隆独立的 Compose 项目、合成数据库和回环端口启动 app、HTTPS 网关、MySQL、Qdrant、MCP、Kafka、relay 与 worker。依赖仓库不可达时可追加 `--mirror-host=<镜像仓库主机名>`；工具只转换已知依赖并保留完整 SHA-256。`status` 核对九项服务、双探针和实际提交版本，`smoke` 通过真实 HTTPS 和数据库验证三种合成身份、跨班隐藏、答案开放边界、草稿、交卷幂等及教师汇总，`stop` 只停止本克隆服务并保留数据卷和私有配置。

需要走查私人会话、教学反馈等持久 AI 功能时，验收负责人先按学期登记 UTC 截止时间，在克隆的私有 `.env` 或启动进程环境填写 `AI_DATA_EXPIRES_AT`。首次设置时进程环境优先。启动脚本将已登记的值保存在本克隆的私有配置；后续启动没有新值时沿用已保存期限。负责人显式换学期后，新写入使用新期限，已有记录保留创建时的期限。缺失或过期的环境仍可验证其他业务，创建私人会话返回 503。

切换源码候选时，先运行 `uv run --locked python -m scripts.start_acceptance stop`，检出目标完整提交后再执行 `start`、`smoke`。该入口按冷启动取证；仅替换运行中的应用容器可能使旧网关继续使用先前上游地址并返回502。保留首次失败日志后，用上述停启流程复验，不删除数据卷。2026-12-01从29f7ff7切至029a848的实际失败及恢复见[候选复测](reports/delivery-runtime.md#029a848-后继候选与冷启动复验)。

私有状态位于忽略目录 `runtime/acceptance/`。合成账号为 `demo_a_teacher`、`demo_a_student`、`demo_b_teacher`、`demo_b_student`，口令只从 `runtime/acceptance/config.json` 的 `CAMPUSCLAW_SEED_PASSWORD` 在本机读取，不输出到终端或提交。HTTPS 地址为 `https://localhost:8444`，证书只用于该隔离环境。根目录私有 `.env` 可提供 `CHAT_*`、`EMBEDDING_*` 和 `RETRIEVAL_MIN_SCORE`；缺少时状态明确为未配置，确定性烟测不能替代真实模型或真人最终验收。真实运行证据见[完整隔离预验收环境](docs/changes/2026-11-25-acceptance-environment.md)。

第 11 课的必需 CI 沿用 `make check`。其中 `make check-coverage` 运行断网单元/API 套件，分别检查公共授权、资料切片、限流模块的语句覆盖率 ≥ 90%；`make check-bench` 运行真实依赖教学压测，核对错误数、固定样本、列表 API 的 P95 和成功吞吐。[阈值与负载](reports/bench.md#第-11-课合并门禁)

# 第 10 课交付运行证据

2026-12-02 更新：PR #83 修补共享镜像的 OpenSSL 高危命中。本文 `040f079` 及更早的摘要、扫描与运行结果仅对应各自历史制品；修复不会修改这些不可变镜像。新的镜像及候选适用性见[修复证据](../docs/changes/2026-11-04-define-lesson-10-acceptance.md#2026-12-02-pr83-镜像漏洞修复)，不得以旧摘要代表补丁已部署。

## 本地候选构建与启动

2026-11-16，对源码 `a0c2a5afd5869ee19127392c294f32669d726e9c` 的 Dockerfile、应用、MCP 和锁文件运行 `uv run --locked python -m scripts.build_candidate "$(git rev-parse HEAD)"`，退出 0。使用本地 Docker Desktop 与 Buildx，Compose 从本次构建的标签加载，两个运行容器的镜像 ID 均和构建结果相同。

| 服务 | 镜像标签 | Buildx 输出摘要 |
| --- | --- | --- |
| 应用 | `campusclaw-skeleton:a0c2a5afd5869ee19127392c294f32669d726e9c` | `sha256:6f733c70d5add479eecb589e8f0af780d90dc3dd95e7cf46c6f9065d80abc0b5` |
| MCP | `campusclaw-mcp:a0c2a5afd5869ee19127392c294f32669d726e9c` | `sha256:1749150486fd70d8813b574e6b0b3a17a5898a2f2dae92eaa60ac88c4e40c8df` |

`/live` 和 `/health` 的 GET、HEAD 均为 200。`/health` 的 MySQL、Qdrant 均为 `ready`，运行版本为上述完整提交。独立 MCP 的容器健康探针通过。隔离容器和卷清理完成。

首次以宿主 Python 3.9 直接运行时，探针辅助模块所用的 `datetime.UTC` 无法导入，复跑改用仓库锁定的 Python 3.13。Buildx 首轮构建成功，但 Docker Desktop 的容器存储返回 OCI 索引摘要，缺少独立的镜像配置摘要字段。根据实际 Buildx 元数据和已加载镜像 ID 校验 OCI 摘要或配置摘要，复跑通过。摘要语义见 [Docker Buildx 元数据说明](https://docs.docker.com/reference/cli/docker/buildx/build/#metadata-file)。

## 首轮 CI 与依赖仓库限流

2026-11-16，推送候选 `13d6a3452301182128009459e0dbd166a7d00815` 的 `make check` 和 `make check-security` 均通过，随后构建和启动通过。应用镜像 `campusclaw-skeleton:13d6a3452301182128009459e0dbd166a7d00815` 的 OCI 摘要为 `sha256:4c2f975828faa9bb0613042715f55f426e22dbe2fa27984b717e2b4d94c0a30d`，MCP 镜像 `campusclaw-mcp:13d6a3452301182128009459e0dbd166a7d00815` 为 `sha256:5ac326732e36d568ee67f8c1c5567a37ae8b1d17cfd872f79ce8f9f02fe69944`。`/live` 和 `/health` 返回 200，运行版本与源码一致。[推送构建 43822312011](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43822312011/job/133150295337)

同一分支的 PR 合并候选 `6f507db51dec20b124215cc0fad434fa7f5f9bf2` 两项门禁通过，应用与 MCP 构建成功，隔离启动拉取依赖时镜像仓库返回 `toomanyrequests: Rate exceeded`，构建作业退出 1。[首轮 PR 构建 43822443769](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43822443769/job/133150766376)

修复后逐一预拉取 Compose 固定摘要的 MySQL、Qdrant 镜像。仅明确限流时在 10 秒及 30 秒后重试，重试耗尽或其他错误仍失败。启动使用本地已取得的镜像。限流后成功、持续限流、非限流错误 3 项断网回归通过。基于 `13d6a34` 的构建输入，按新脚本在本地实际构建、启动并复核版本，双探针为 200，临时容器和数据卷正常清理。

## 修复后推送取证（3.2）

2026-11-16，推送 `eb740998083c2c9186d3452404d6493a20aa92ec` 自动触发流水线 `43860255221`。`make check` 通过，12 项 OpenSpec、470 项单元/API、4 项启动和 8 项集成通过。`make check-security` 通过，两项完成后构建作业退出 0。[推送流水线](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43860255221)

| 服务 | 镜像标签 | Buildx 输出摘要 |
| --- | --- | --- |
| 应用 | `campusclaw-skeleton:eb740998083c2c9186d3452404d6493a20aa92ec` | `sha256:7b82600984231ccd1edc1801ec7d5f48c41a6574538df6a9c0387a8dd1f47d25` |
| MCP | `campusclaw-mcp:eb740998083c2c9186d3452404d6493a20aa92ec` | `sha256:3a1c8511db6d53c3dff9304489d2f5c0f90729e73a8141a6f22389f0fe46c4a5` |

两个容器的镜像 ID 与构建结果一致。`/live` 和 `/health` 通过，`/health` 报告运行版本为 `eb740998083c2c9186d3452404d6493a20aa92ec`，MySQL 和 Qdrant 均为 `ready`。此次 CI 未出现限流重试，重试行为由断网用例验证。此组为流水线编排及成品验证，数据库结构与索引无改动，扩迁和物理回退不适用。[构建实测](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43860255221/job/133277811400)

## 2026-11-17 运行镜像源码剥离（3.1 部分）

以 `bf854f9` 加运行镜像改动为构建输入，用随机测试标识 `d33db579107ef3b2b95a0c46b46dd62c38f04244` 构建隔离镜像。应用归档 5 层、MCP 归档 4 层，逐层扫描确认无项目 `.py` 和受检工具路径，两个字节码入口均存在。应用和 MCP 容器采用刚构建的镜像，`/live`、`/health` 的 GET 和 HEAD 均为 200，`/health` 版本和测试标识一致。正常运行后回收容器、网络和卷。

`uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_build_candidate.py` 7 项通过，包含早期层写入源码、uv 或 ensurepip 后在后一层隐藏时仍失败的对照。扫描检查 Docker 导出归档而非容器合并视图。固定安全门禁另行检查同一候选资产中的凭据和依赖漏洞。

本地真实集成 8 项通过，311.93 秒，覆盖字节码镜像中的 0001–0014 迁移和旧库回退重升、MCP 与 Kafka。PR #41 的干净检出候选 `80e8f8cabfd3b8713c955fb660024936ba09fc3a` 两项门禁和构建作业均通过。应用镜像摘要为 `sha256:425d8a46c87a685e2743ee0265ff59c3f37749cf2e975d25361812bfac290c7f`，MCP 为 `sha256:b9e0a9e29ff6f217ae388a05452e417face3c8fa4444fefb3065ffd0102f9a66`。构建作业再次检查应用 5 层和 MCP 4 层，`/live`、`/health` 均为 200，运行版本与候选一致。[CI 构建日志](https://github.com/WafoeX/CampusClaw-Team/actions/runs/43914670990/job/133470099552)

## 2026-11-17 Compose 就绪与依赖故障（3.1 部分）

以 `05e4926` 加 Compose 改动执行 `uv run --locked python scripts/check_pytest.py -q --tb=short tests/integration/test_compose.py -k cold_start_and_recovery`。Compose 等待 MySQL 健康才启动应用，Qdrant 保留启动依赖和运行降级契约。应用容器探针使用 `/health`，`/live` 单独确认进程还在服务。

| 场景 | 隔离环境实测 |
| --- | --- |
| 冷启动 | MySQL 容器健康后启动应用，`/live`、`/health` 返回 200，运行版本和两项依赖状态通过核对。 |
| 运行镜像缺配置 | 将一次性应用容器的 `MYSQL_PASSWORD` 留空，进程退出 1，结构化诊断定位该配置键。 |
| MySQL 停止和恢复 | `/health` 返回 503、`/live` 返回 200，容器由 `healthy` 变为 `unhealthy`。恢复 MySQL 后 `/health` 为 200，容器重新 `healthy`。 |
| Qdrant 停止 | `/health` 返回 200 和 `degraded`，确定性教学流程继续通过。 |

首轮上述就绪与恢复断言已执行，后续已有 SSE 取消用例在终态前断开，测试退出 1。保持同一 Compose 和断言复跑，1 项通过、171.30 秒。原始结果保留在本机临时日志。入口运行中按就绪状态撤流仍需独立实证，3.1 保持待验收。

## 2026-11-17 HTTPS 入口撤流与恢复（3.1）

以 `8dcd9f0` 的运行制品为基线，在隔离 MySQL、Gunicorn 和仓库锁定的真实 NGINX 容器中执行 `uv run --locked python scripts/check_pytest.py -q --tb=short tests/integration/test_compose.py -k cold_start_and_recovery`。网关后台独立探测 `/health`，请求仅检查本地就绪标记。

| 检查 | HTTPS 实际结果 |
| --- | --- |
| 正常启动 | `/health` 为 `ready`，登录页返回 `200` 并带有应用的 `X-Request-ID`。 |
| 停止 MySQL | `/health` 返回 `503`，`/live` 返回 `200`。网关临时撤流，登录页返回 `503`，响应没有应用的 `X-Request-ID`。 |
| 恢复 MySQL | `/health` 回到 `ready`，登录页重新返回 `200` 并恢复应用请求标识。 |

首轮夹具在已挂载的只读目录内再挂载脚本，容器启动退出 `125`。修正为复制脚本至已有夹具目录。临时克隆保留旧 NGINX 配置时，新断言在登录页撤流处失败，退出 `1`，137.21 秒。当前网关配置通过全部冷启动、撤流、恢复及后续 SSE 回归，退出 `0`，1 项通过、147.99 秒。Compose 演示配置语法校验通过。原始日志仅保存在本机临时目录。

## 第 10 课技能观测数据源（4.1 部分）

候选基线为 `8b8a676`。应用日志中的 `skill_execution` 由本人会话的实际技能执行产生，按 `skill_id`、`status` 聚合，以 `completed_at` 进入时间窗。成功记录的请求 ID、技能 ID、完成时间及耗时与同一事务写入的第 9 课技能审计一致。操作审计继续走原有权限接口。

| 状态 | 触发条件 |
| --- | --- |
| `succeeded` | 技能结果及消息提交成功。 |
| `failed` | 流终帧为 1500 或 1501，且该尝试的终态已落库。 |
| `interrupted` | 客户端断开或其他未完成的流在终态落库时记录。 |

同一已完成请求的幂等重放不增加技能执行计数；未选中技能的会话不产生该事件。日志只记录运行元数据。数据库未确认终态、进程退出遗漏和日志采集故障可能缺样，缺样不能作为错误率为零的证据。

本轮交付数据源。三张面板、错误率时间窗与阈值、收件端、送达时限和恢复演练留待 4.1 后续取证。候选冻结和最终验收状态沿用任务清单。

## 第 10 课运行观测面板（4.1 部分）

运维在部署工作目录生成本地报告。沿用教学 Compose 扩展和环境配置，取同一候选的完整 `APP_BUILD_REVISION`，填写三个已登记的技能 ID。样本窗口使用带时区的 `OBS_START`、`OBS_END`，采用左闭右开区间，最长 24 小时。

```sh
set -o pipefail
mkdir -p reports/observability
docker compose -f docker-compose.yml -f docker-compose.teaching.yml --profile teaching \
  logs --no-log-prefix --since "$OBS_START" --until "$OBS_END" app teaching-relay |
  uv run --locked python -m scripts.observability_dashboard \
    --version "$APP_BUILD_REVISION" --start "$OBS_START" --end "$OBS_END" \
    --skill "$SKILL_ID_A" --skill "$SKILL_ID_B" --skill "$SKILL_ID_C" \
    > reports/observability/panel.html
```

成功后在本地浏览器打开 `reports/observability/panel.html`。面板按起始时刻每五分钟分桶，时间以 UTC 显示。

| 面板 | 采样与判据 |
| --- | --- |
| 技能调用量 | 按 `completed_at` 归属窗口。每条分线为一个已登记技能，成功、失败及中断均计入观测次数。 |
| 技能错误率 | 每个技能用该窗口 `failed / calls × 100%`。观测次数为零时标记无样本。 |
| 接口 P95 与待处理队列 | 接口采用已登记 `/api/v1/` 路由的响应准备耗时，按最近秩计算 P95。SSE 时长以技能事件单列。队列取每个窗口内最近一条投递器观测的 `pending` 数。已观测到空队列显示为 0，缺采样保留为空。 |

报告只含候选、技能 ID、时间窗与聚合数值，可展开数据表核对。生成文件沿用报告目录忽略规则。告警采用独立的滚动窗口和通知流程，阈值、收件端及送达恢复证据待后续验收。

### 2026-11-18 隔离面板实测

源码基线为 `5f3d99a`。用同一个隔离 Compose 候选 `00000000a0a24dff2a864d0986fb8a057f99c08d` 的技能终态、实际 Flask 接口日志和 Kafka 教学投递器日志生成报告。采用合成班级及固定模型替身。样本时间为 2026-11-18 00:11:01 至 00:11:22（Asia/Shanghai），落在一个不足五分钟的窗口内。

| 观测 | 实际值 |
| --- | --- |
| 三种技能调用量 | 3、1、1 次，其中第一种有 1 次失败、1 次中断。 |
| 三种技能错误率 | 33.33%、0%、0%。 |
| 接口 P95 | 8 条接口样本，25.29 ms。 |
| 教学队列 | 投递器实际观测到 20 项待处理。 |

在断网 Chromium 中核对图例切换、数值表和 1120／390px 两种布局。宽屏并排显示 P95 和队列，窄屏按同一顺序堆叠。脱敏报告和截图留在本机忽略目录 `reports/observability/`。

## 第 10 课告警规则评估（4.1 部分）

源码基线为 `fd42a9f`。离线命令 `uv run --locked python -m scripts.evaluate_skill_alerts` 接受面板命令相同的 `--version`、可重复 `--skill`、`--start` 与 `--end` 参数，从标准输入读取完整结构化日志。输出到运维控制的忽略目录，例如 `reports/observability/alerts.json`。

采用设计中初拟规则，每 15 秒评估一次此前五分钟的技能完成记录，窗口为左开右闭。至少 20 次调用且失败率严格大于 1% 时进入 `pending`；连续满足五分钟后进入 `firing` 并标记 `notification=required`。失败率回落进入 `normal`；不足 20 次调用进入 `no_data`，重置持续计时。样本不足单独记录，通知流程应继续核对告警的收件状态。相同候选、输入与时间范围可重复计算相同转换，调用者应保留转换时间作为后续投递幂等依据。

规则沿用技能完成时间与结果分类，输出只有候选、技能 ID、窗口口径、状态和计数。验证使用合成日志与注入时间，覆盖触发、恢复、缺样和阈值边界。初拟阈值与接收端配置待评审，真实连续失败、通知送达和恢复演练待执行，4.1 保持未完成。

## 第 10 课通知投递与回执（4.1 部分）

源码基线为 `9821161`。部署负责人登记收件端与负责人后，通过环境设置 `ALERT_RECEIVER_URL`、`ALERT_RECEIVER_TOKEN`、`ALERT_PANEL_URL`。两个地址采用 HTTPS，排除地址内凭据、查询和片段。令牌仅通过 Authorization 发送至配置的收件端。投递采用标准库 HTTPS，核验证书，每次请求超时五秒，重定向作为失败处理。

```sh
uv run --locked python -m scripts.deliver_skill_alerts \
  < reports/observability/alerts.json \
  > reports/observability/deliveries.json
```

每个触发事件及后继恢复事件通过候选、技能 ID、转换时间与状态生成稳定的 `event_id`，请求头 `Idempotency-Key` 使用该值。请求正文仅包含这些字段及面板链接。接收端须保存事件、按该键去重，并在重复请求时返回首次收件的同一回执。

接收端确认格式为 `{"event_id":"匹配请求","delivered":true,"received_at":"带时区的首次收件时间"}`，HTTP 为 200 或 201，正文至多 8 KiB。时间不得早于触发时间或晚于本机确认时间五秒以上。首次收件在触发后两分钟内记为 `delivered`，超过时限记为 `late`。网络故障、缺回执、错误标识或重定向记为 `failed`。命令逐项处理，任一失败或迟到均非零退出，输出仅含事件 ID、状态与已确认时间。失败后可使用同一报告重跑，最终结论结合接收端留存记录复核。

样本不足的转换保持待核对收件状态；恢复通知须在曾触发后出现 `normal` 才生成。本次使用环回 HTTP 合成接收端测试标准库传输，生产命令仅接受 HTTPS 配置。实名负责人、正式收件端、阈值确认及真实连续故障和送达演练仍待完成。

### 2026-11-18 本地 HTTPS 命令行复验

基于 `4f22f2b`，运行 `uv run --locked python scripts/check_pytest.py -q tests/integration/test_alert_https.py`。用临时生成的 localhost 证书、环回 TLS 接收端和独立命令进程验证真实 HTTPS；仅对子进程设置 `SSL_CERT_FILE` 指向本次临时证书，沿用证书和主机名校验。

| 检查 | 实际结果 |
| --- | --- |
| 未信任证书与主机名不匹配 | 命令退出 1、每项投递为 failed，接收端未收到 HTTP 请求。 |
| 正确信任与接收端 503 | 命令退出 1，保留失败且没有收件记录。 |
| 可信 TLS 但令牌错误 | 命令退出 1，接收端没有确认记录。 |
| 触发与恢复、重放 | 两轮命令都退出 0，回执相同，接收端仅留两条唯一事件。 |

日志样本由注入时间生成，实际 TLS 传输使用当前时间。恢复转换是合成夹具的显式输入。首次 1 项通过、1.22 秒；临时将成功退出码期望改成 1 时，测试退出 1，恢复后退出 0、1 项通过、1.27 秒。真实模型持续故障及正式负责人收件仍待 4.1 验收。

## 第 10 课告警轮询入口（4.1 部分）

基于 `c9c1b69`，轮询入口每 15 秒读取一次候选日志，复用既有五分钟窗口与投递回执契约。部署负责人配置通知环境后，先将同一候选的应用日志持续追加到本地受控文件，再运行下列命令。保持 `OBS_START` 固定且保留此前五分钟的样本，`OBS_UNTIL` 指定停止发起新轮询的时间，两者跨度至多 24 小时；在途投递按既有请求超时处理。

```sh
uv run --locked python -m scripts.watch_skill_alerts \
  --log reports/observability/events.jsonl \
  --version "$APP_BUILD_REVISION" \
  --skill "$SKILL_ID_A" --skill "$SKILL_ID_B" --skill "$SKILL_ID_C" \
  --start "$OBS_START" --until "$OBS_UNTIL" \
  > reports/observability/watch.jsonl
```

每轮输出评估时刻、逐技能状态和本轮回执，省略令牌、收件地址及正文。失败事件在下一轮继续使用相同幂等标识；已确认或已迟到的事件停止重复发送。某技能的触发事件失败时，该技能后续恢复通知等待确认，其余技能可继续投递。到期仍有未确认或迟到事件时非零退出。

进程重启时使用相同起点、完整日志和收件端首次回执重建状态。日志截短时明确报错，运维恢复完整输入后重启。输入缺样会显示 `no_data`，进程正常结束的退出码不代表课程告警验收通过。

自动化验证采用注入时间覆盖重试、去重、顺序、缺样相关状态和截止；实际 TLS 子进程验证一轮轮询、回执复用及接收端去重。真实持续故障、正式接收端与负责人确认仍待 4.1 验收。

## 第 10 课实际时间故障演练（4.1 部分）

演练入口为 `uv run --locked python scripts/check_pytest.py -q -s tests/drills/test_skill_alert_drill.py`。复用独立 Compose、合成两班数据和三技能准备，用真实应用会话入口与 MySQL 产生终态。模型替身持续返回不合格输出，由原有校验拒绝。先满足 20 次样本，再每十秒发起请求，按实际时间等待五分钟持续条件；恢复合法输出后继续发起请求，等旧失败移出窗口。轮询、HTTPS 收件及首次 503 拒收重试均在同一隔离候选上运行。

测试证书只供临时接收端，通知携带固定测试面板地址；相同样本的实际 HTML 面板在演练结束后写入本机报告目录。该技术演练与正式负责人收件记录分别登记。

启动过程保留三次失败。首次 Docker 未运行，退出 1，1.31 秒；启动 Docker 后，夹具缺少数据库迁移初始化，退出 1，24.43 秒；补迁移后，临时私钥在容器内归 root，应用用户读取失败，退出 1，29.37 秒。随后补齐迁移及临时私钥归属，保持私钥权限 0600 重跑。

### 2026-11-18 实际结果

基线为 `807ee59`，隔离运行版本为 `000000000854f1ac87414ae3b30fdaf85a26372b`。命令退出 0，1 项通过，总耗时 721.28 秒；其中故障及恢复阶段实际运行 690.43 秒。以下时间均为 Asia/Shanghai。

| 记录 | 实际结果 |
| --- | --- |
| 开始 | 15:23:38.750488。三种技能的既有实际成功样本进入同一日志源。 |
| 故障与恢复请求 | 主动发起 53 次失败请求，均走原有 1501 校验终态；切换合法输出后 33 次请求成功。 |
| 首次告警投递 | 15:28:53.823243，临时接收端返回 503，轮询记录 failed。 |
| 同事件重试确认 | 15:29:08.842871，接收端保存首次回执，比首次投递晚约 15.02 秒。 |
| 恢复确认 | 15:34:24.005827，恢复通知收到独立回执。 |
| 收尾 | 通知状态依次为 firing、resolved，保留 1 次投递失败；轮询最终退出 0。完整回归后回收隔离容器、卷与测试镜像。 |

同一批实际日志生成 HTML 面板和逐轮记录，分别在本机 `reports/observability/drill-panel.html`、`drill-watch.jsonl` 及 `drill-report.json`。原始产物继续忽略，脱敏摘要在本页保存。测试收件端为临时 HTTPS 服务，模型故障来自固定替身；正式阈值、负责人和正式收件通道仍待确认，4.1 保持未完成。

## 2026-12-01 告警交接与定向复验

以下为当日首轮的历史状态。随后用户明确接手并授权新建服务，当前配置见文末“2026-12-01 本机告警服务交接”；保留先前环境失败和未确定输入，不将后续结果倒填为先前成功。

本轮源码为 `a33c2c9d95bd44767eb9f0733717b31f635ab2a3`，仅整理第 10 课 4.1 的交接材料，不修改告警实现或阈值。用户明确答复正式告警负责人和收件通道“没有确定”。因此以下是已实现规则的核对稿，尚不是正式配置批准；4.1 和候选冻结继续保持未完成。

### 已实现规则与待确认输入

| 项目 | 当前实现及判据 | 来源或状态 |
| --- | --- | --- |
| 技能与候选 | 同一完整候选提交、至少三个互不重复的技能 ID；只统计该候选的 `skill_execution` 终态 | `observability_dashboard.py`、`evaluate_skill_alerts.py`；正式技能名单待登记 |
| 错误率 | `failed / (succeeded + failed + interrupted)`；零样本不记为零错误率 | 实现已核对；未确认终态和日志缺失不能补成成功 |
| 窗口与样本 | 五分钟滚动窗口，左开右闭；至少 20 次调用，每 15 秒评估 | 现有实现值，正式阈值确认待完成 |
| 触发 | 错误率严格大于 1%，连续满足五分钟后触发；恰好 1% 不触发 | 与第 10 课设计的初拟技能规则一致，未调整通用运维规范的其他指标 |
| 缺样与恢复 | 样本不足转 `no_data` 并重置持续计时；曾触发后回到 `normal` 才产生恢复通知 | 缺样不能当作恢复；恢复通知等待该技能的触发通知确认 |
| 送达 | 触发或恢复后 120 秒内取得匹配事件的首次回执；单次连接超时 5 秒 | 迟到、缺回执、错误标识、重定向和网络失败均不能判通过 |
| 正式责任人 | 负责接收告警、按候选和技能定位面板、记录处置与恢复 | 待指定；收尾统筹人不自动成为告警责任人 |
| 正式收件端 | `ALERT_RECEIVER_URL`：HTTPS，无 URL 内凭据、查询或片段 | 待指定；须支持下文回执及幂等契约 |
| 面板地址 | `ALERT_PANEL_URL`：接收人可打开的 HTTPS 面板，能对应同候选、技能和时间窗 | 待指定；临时演练的 `panel.test` 不是真实面板 |
| 收件凭据 | `ALERT_RECEIVER_TOKEN` 只从运行进程环境注入 | 本轮未配置；不写入文档、版本或聊天 |

正式接收端须满足本页“通知投递与回执”中的请求、去重和首次收件时间契约。普通 webhook 的 HTTP 200 不足以证明送达，不能直接把不带匹配 `event_id`、`delivered` 和 `received_at` 的响应当作成功。现有命令不会自动读取根目录 `.env`，运行者须向进程提供三个 `ALERT_*` 环境变量。

### 接手与验收步骤

1. 运维负责人确认上表规则，登记实际责任人、三个技能、获准收件端和面板。阈值如果改变，先修订设计和实现并复验边界；本轮没有代填批准。
2. 在隔离合成环境核对源码提交、`/live` 和 `/health`、三种技能的成功样本以及面板中的逐技能调用量、错误率、接口 P95 和队列深度。保留完整日志和固定起点，按本页轮询入口执行。
3. 按已获准的故障演练范围产生持续失败，再恢复合法输出。记录实际开始、触发、首次收件、恢复和首次恢复收件时间，核对 120 秒时限、通知中的面板链接和接收端留存记录。发送外部通知前须明确具体接收端和演练授权。
4. 拒收后保留同一事件重试，未确认或迟到仍判失败；故障恢复后复跑并保留原失败。既有 `tests/drills/test_skill_alert_drill.py` 只验证临时本地接收端，不会替运维人向正式通道发消息。
5. 将脱敏结果追加到本页和对应变更证据，具备正式规则确认、负责人及实际送达记录后再勾选 4.1。随后由 5.1 核对全部前置并决定冻结。

### 本轮实际检查

| 命令或检查 | 实际结果 |
| --- | --- |
| `openspec validate 2026-11-04-define-lesson-10-acceptance --strict` | 退出 0，规约有效。 |
| `uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_observability_dashboard.py tests/unit/test_skill_alerts.py tests/unit/test_alert_delivery.py tests/unit/test_alert_watcher.py` | 退出 0，22 项通过，0.03 秒；覆盖面板、严格阈值、缺样、回执、去重和恢复顺序。 |
| `uv run --locked python scripts/check_pytest.py -q tests/integration/test_alert_receiver.py tests/integration/test_alert_https.py` | 退出 0，2 项通过，3.92 秒；使用本机临时 HTTP/TLS 接收端和合成日志，不是正式收件记录。 |
| Docker 前提检查 | 沙箱首次拒绝 socket 访问；获准访问后 `docker info` 仍退出 1，daemon 不可连接。`open -a Docker` 已执行，`docker desktop start` 报告应用已运行，但 daemon 复核仍失败。未重置 Docker、停止或清理其他项目。 |
| 当前版本实际时间演练 | 未执行：Docker 前提未满足，未进入 Compose 或业务断言。2026-11-18 的历史成功仍只代表其原候选。 |
| 正式收件与阈值确认 | 未执行：负责人、通道和面板未确定，本轮未发送外部通知。 |

告警定向回归通过不等于完整 `make check`、`make check-security`、正式告警验收或候选冻结。本轮完整门禁、真实模型、真人试用和独立复验未执行。

## 2026-12-01 本机告警服务交接

用户随后明确由本人负责告警，并授权助手选择 HTTPS 接口、从零完成面板及生成填写接收令牌。此次新增实现位于 `2026-12-01-add-alert-console`，基线为 `a33c2c9d95bd44767eb9f0733717b31f635ab2a3`，源码尚在当前工作区，未冻结新候选。

| 项目 | 已落实内容与实际边界 |
| --- | --- |
| 负责人 | 用户本人（本会话明确），负责检查告警、定位同候选技能、记录处置和恢复；未虚构实名签署。 |
| HTTPS 收件端 | `https://localhost:9443/api/v1/alerts`，独立写令牌、8 KiB 上限、持久幂等首次回执，已在本机启动。仅本机可达，不是公网通知通道。 |
| 面板 | `https://localhost:9443`，独立运维登录，告警/恢复、候选筛选、三技能调用/错误率、P95/队列、采样截止与四态；1440/390px 真实浏览器通过。 |
| 凭据 | 生成到 Git 忽略且 0600 的 `runtime/alerts/config.json`；接收三键同步根 `.env`。面板用 `ALERT_PANEL_PASSWORD`，发送器用 `ALERT_RECEIVER_TOKEN`，不可互换；不在文档或聊天记录实际值。 |
| TLS | 本机 SAN localhost/127.0.0.1 证书；客户端显式信任 `runtime/alerts/server.pem`，不关闭校验。浏览器首次信任由用户本机管理，不自动修改系统钥匙串。 |
| 数据与运行 | schema=1 文件，回执90天/10000条，最小指标14天/4MiB。只导入运维主动提交的真实日志快照；正式目录没有放入合成演示样本。服务后台运行，没有开机自启。 |
| 规则 | 保留先前五分钟窗口、20次、严格大于1%、持续五分钟、15秒轮询、120秒回执门限；未调整已有设计或代填实施前人工评审。 |
| Docker | 后续检查已恢复连接，版本29.4.2；全仓库集成在独立项目及合成库中执行，先前不可连接为已保留历史失败。 |

实际已通过新增17项单元/API与2项真实TLS/浏览器回归，涵盖并发/重启去重、存储失败、角色隔离、会话撤销、三技能精确聚合、四态和两档宽度；既有619项单元/API和4项启动回归通过。完整 `make check` 复测通过（619项单元/API、4项启动、19项集成），`make check-security` 通过且秘密/High/Critical均0。首次门禁失败及修复仍保留。全门禁结果及发现/修复详见[新增变更档案](../docs/changes/2026-12-01-add-alert-console.md)。使用入口与本机凭据读取方法见[操作手册](../docs/operations/alert-console.md)。

此次完成收件能力与在线面板实现，未把短时接口测试当作 L10-N05 的实际业务连续失败演练。4.1 仍需对最终候选登记三个真实技能，按现有持续条件完成触发/送达/恢复并核对正式面板；实施前门限评审按设计如实补记录。第10课暂维持9/14，5.1尚未冻结，真人及独立评审未执行。

## 2026-12-01 连续告警与候选复验

本节更新上节后续状态。源码已固定并推送常规交付分支，完整提交为 `29f7ff75e6a317a8b4ed77954dc0423ed9168798`，基础主干仍为 `a33c2c9`。用户已授权本人负责告警和本机收件实现，并明确继续推进；本次只在独立Compose、合成两班与固定故障模型替身中演练。实际业务路由、MySQL、时间流逝、HTTPS及持久回执真实执行。模型质量和真人试用不由此证明。

复跑命令见[操作手册](../docs/operations/alert-console.md#接入本机收件端的实际时间演练)。显式设置 `CAMPUSCLAW_ALERT_CONSOLE_DRILL=1` 和夹具候选标识变量后运行 `tests/drills/test_skill_alert_drill.py`，退出0，1 passed，719.06秒；其中持续采样690.31秒，53次故障请求和33次恢复后成功请求。三个技能分别为：

| 技能 | 本次实际ID | 终态调用数 |
| --- | --- | --- |
| 解题引导 | `9af853aa-b0e1-56f2-875f-deace12f7bd7` | 89 |
| 学习计划 | `a7322c72-1150-56b7-afd5-3ec8d3bd73ff` | 1 |
| 合成观测技能 | `2e07ed86-800c-4f16-a185-64300b3067b9` | 1 |

总数包含演练前置的3次成功、1次失败和1次中断。重放不重复记录技能终态；HTTP请求数按实际请求计，不能与技能去重后的调用数混淆。面板三个有数据窗口的接口P95为34.88、38.88、39.99ms，真实数据库待处理积压均为0；主技能错误率为29/31、25/30、0/28，其他技能有样本的窗口为0/1，后续无样本窗口为null。上述值仅为此次演练观测，不替代4.2的同口径性能验收。

所有时间为北京时间（Asia/Shanghai）：

| 动作 | 触发/开始 | 本机首次回执 | 时差 |
| --- | --- | --- | --- |
| 开始 | 2026-12-01 21:02:30.523161 | 不适用 | 实际时钟，无缩短持续条件 |
| firing | 21:07:45.523161 | 21:07:45.800901 | 0.277740秒 |
| resolved | 21:13:15.523161 | 21:13:15.923801 | 0.400640秒 |
| 采样结束 | 21:14:00.523161 | 不适用 | watcher退出0 |

本机收件为 `https://localhost:9443/api/v1/alerts`，两条持久事件均带真实面板 `https://localhost:9443`，事件ID分别为 `bfde6e338b9b2f9aa5cafec6ac50f8f669178a9d3cc1b0c558efb9b954f6edd1` 和 `c7498bc1c2bdf4f7ab4587315f40b4d93ecaae0a90d1a4a64a99d5a5538d1f4a`。面板登录后API确认两条回执、三技能指标和活动告警0；测试会话随后注销。本机目录现有这轮合成业务演练的真实采样及回执，上节“目录空白”仅代表当时状态。

L10-F05反例另由同次运行的一次性HTTPS接收器执行：首次503不算成功，下轮同事件重试于21:08:00.588826确认，恢复通知于21:13:15.656385确认，失败次数1、最终watcher退出0。该反例回执与上述本机收件分列，不能用一次性接收器的时间替代正式本机回执。

原始证据：`reports/alert-console-real-drill-29f7ff7.log`、`reports/observability/console-drill-report.json`、`console-drill-watch.jsonl`、`drill-report.json`、`drill-watch.jsonl`；均在忽略目录。脱敏结论和必要数值已入本节。规则仍为五分钟窗口至少20次、错误率严格大于1%持续五分钟、十五秒轮询、120秒送达；正式规则确认与候选冻结状态以[候选清单](candidate-checklist.md)为准，不代填批准。

本候选 `make check` 退出0：31项OpenSpec、264文件格式、分层/追溯/13接口清单，621项单元/API、4项启动、19项集成（503.66秒）全部通过。独立安全资产采集1 passed/13 deselected，24.00秒；`make check-security SECURITY_ASSETS=reports/security-assets-alert-candidate-29f7ff7` 退出0，414个可达提交、工作区、前端、日志及两镜像秘密命中0，High/Critical为0。漏洞库更新时间为2026-12-01T07:10:20.651039486Z。新面板4份实际页面/资源与自身服务日志纳入扫描，源码10文件清单指纹为 `25ae16f135fc67e77aade71c76f4350ba62f43512a0175e9adb4b00bbb91c288`。

`scripts.build_candidate` 同提交构建及启动退出0，应用5层、MCP4层检查通过，无原始源码或构建工具，`/live`与`/health`均200。本机macOS26.7/arm64、Docker29.4.2的镜像摘要：

- `campusclaw-skeleton:29f7ff75e6a317a8b4ed77954dc0423ed9168798`：`sha256:f9458c7096b51336e1b9408cd63f5788efaadf80aad16fa0f41601578aae4f70`。
- `campusclaw-mcp:29f7ff75e6a317a8b4ed77954dc0423ed9168798`：`sha256:d6b9f58561320f9439a18f7c785aa6385b8fe29165847bfc036e36c309b0bbc0`。

现有预验收入口随后同提交启动九服务，HTTPS入口为 `https://localhost:8444`，MySQL/Qdrant就绪，探针版本匹配；烟测19请求通过，真实MySQL持久平均分5。模型配置存在，真实模型效果评测与人工验收仍为未执行。私有演示账号配置位于 `runtime/acceptance/config.json`，不得入库。持续演练的独立容器/卷已清理，保留用户本机告警服务和预验收环境供后续检查。

正式规则确认补记：用户在本轮技术结果可审阅后明确“确认沿用现有规则”，对应2026-12-01本机正式运营参数已写回设计，未改代码或阈值。第10课4.1据此完成、进度10/14；5.1尚待验收负责人冻结决定，5.2–5.4人工部分未执行。

## 029a848 后继候选与冷启动复验

首轮远端CI 46653078857的安全任务成功，常规门禁因Linux宿主浏览器未生成DevToolsActivePort而失败（18集成通过/1失败），构建依赖被阻断。保留失败，修复仅触及测试浏览器启动器：Linux使用既有浏览器容器与宿主UID/GID，保留页面断言、TLS固定公钥和等待预算，增加启动日志。后继完整源码为 `029a8485bcfb6dd0ae41c90596c592816f2c997b`；与29f7ff7相比，应用、MCP、接收端、告警规则、锁依赖及Dockerfile均无差异，但后继候选仍重新取得实际版本证据。

本机 `scripts.build_candidate` 退出0，镜像层检查5/4、双探针200、源码与运行修订一致。macOS26.7/arm64、Docker29.4.2下的两个摘要：

- `campusclaw-skeleton:029a8485bcfb6dd0ae41c90596c592816f2c997b`：`sha256:f459c57c60a2fa76d8b7165ac2668308a439b58c50d3e3aa957fd538c99ac52c`。
- `campusclaw-mcp:029a8485bcfb6dd0ae41c90596c592816f2c997b`：`sha256:7f3c53e1d4b139b8c4a823039d760905048ff414a09bb4fbef4f38b06c8848f8`。

复用上一轮在线环境直接start首次退出1，实际 `/live` 与 `/health` 均502；原输出为 `reports/alert-console-candidate-acceptance-start-029a848.log`，启动细节另存 `reports/alert-console-acceptance-switch-first.log`。配置为静态 `proxy_pass http://app:8080`，本轮应用被替换而原网关保留，据此判断是旧上游解析未刷新；不是证书或新源码门禁通过的证据。

随后按冷启动契约执行本克隆 `stop → start → smoke`，三条均退出0，保留数据卷与私有配置。九服务运行，新版本双探针通过，19请求烟测及持久平均分5通过。日志分别为 `reports/alert-console-candidate-acceptance-cold-stop-029a848.log`、`cold-start-029a848.log`、`cold-smoke-029a848.log`（后三者与前者同名前缀）。README补充该实际换候选流程，没有修改网关安全或放宽就绪判据。

旧版完整演练原始文件归档到 `reports/observability/29f7ff7/`，避免默认输出被后继演练覆盖后失去来源。正式规则确认保持有效，操作人与责任人沿用本轮指定人员；后继演练与远端CI的最终结果继续记在本节。

029a848的同版本连续演练已实际完成：退出0，1 passed/717.64秒，实际持续690.37秒，53次故障、33次恢复成功请求。三个实际技能为 `41aa3f2c-adf3-525e-bf19-550e8990c9ed`、`8af969fb-3cd4-5975-925c-701ce07311a1`、`aef321dd-7835-4201-8e2b-a41e3d7cf4d1`，终态调用89/1/1；面板有数据窗口P95为31.72/39.05/41.62ms，真实pending均0，主技能失败占比29/31、25/30、0/28。

| 动作（北京时间） | 触发/开始 | 本机首次回执 | 时差 |
| --- | --- | --- | --- |
| 开始 | 2026-12-01 21:31:20.798390 | 不适用 | 实际时钟 |
| firing | 21:36:35.798390 | 21:36:36.777821 | 0.979431秒 |
| resolved | 21:42:05.798390 | 21:42:06.908617 | 1.110227秒 |
| 采样结束 | 21:42:50.798390 | 不适用 | watcher退出0 |

本机事件ID依次为 `91f7eff4c6801916849c7971ae76a477c2e48facf3f86f849ce74743cbb57263` 和 `bbbe059d968ab3e0ecce19767ed5f7ba918a8aaee1d26d99783dd67bd2de7e10`，面板按版本筛选确认两条回执、活动0。一次性HTTPS反例仍首次503，触发重试21:36:50.874696确认、恢复21:42:05.961258确认，投递失败1、最终退出0。原始输出为 `reports/alert-console-real-drill-029a848.log`，该版完整演练文件另存 `reports/observability/029a848/`。

本机运行成功不能替代远端门禁：CI 46656944690两次attempt均因告警浏览器启动失败而阻断构建，attempt 1集成17通过/2失败，attempt 2为18通过/1失败。后续诊断修订8e102b5输出脱敏浏览器日志并在CI提前验证原用例；全部断言和完整门禁保留。远端已出现[PR #81](https://github.com/WafoeX/CampusClaw-Team/pull/81)，由账号WafoeX创建；本会话没有将提交或PR存在冒充人工批准。

## 040f079 浏览器修复后的交付候选

本轮最终修复源码为 `040f079c824d2da65312fee4f8e7139c39e59588`，改动限浏览器启动器及证据；相对29f7ff7的应用、MCP、告警服务/规则、依赖锁与Dockerfile均无差异。新候选仍单列取证，不挪用先前修订的成功。远端定位及修复详见[变更档案](../docs/changes/2026-12-01-add-alert-console.md#linux持续失败的诊断补齐)。

本机不可变镜像构建退出0，应用5层、MCP4层，源码/运行修订均040f079，双探针200；日志 `reports/alert-console-candidate-build-040f079.log`。macOS26.7/arm64、Docker29.4.2的摘要如下，远端Linux制品另列：

- `campusclaw-skeleton:040f079c824d2da65312fee4f8e7139c39e59588`：`sha256:51981242ccdb979b87b45e3087fc9ed99b27933e45701f79428e05cea17cdb06`。
- `campusclaw-mcp:040f079c824d2da65312fee4f8e7139c39e59588`：`sha256:bc435266113ba8acba91d9c0f5dd6085fee13e34657e0e22e2cf9cd2f992a382`。

首次cold-stop成功，但start被既有干净源码判据拒绝（退出1/ValueError）：三份待归档文档尚有改动，未进入容器启动。将这三份本轮文档以0600补丁保存，临时恢复至提交并核对干净，再执行start、smoke，均退出0，九服务运行、双探针版本匹配、19请求及持久平均分5通过；finally原样恢复文档。没有绕过干净检查、修改生产配置或删除数据卷。保留首次失败及后续 `reports/alert-console-candidate-acceptance-clean-start-040f079.log`、`clean-smoke-040f079.log`。入口仍为 `https://localhost:8444`，真人结果未执行。

同源码实际时间演练退出0，1 passed/713.07秒；实际持续690.36秒，53次故障、33次恢复成功请求。三个实际技能为 `a584d563-4b51-5e0b-a752-f1a622ed15ce`、`8b761c48-d03a-5f06-961a-922f9680b567`、`3f7b6a44-5eb7-43e6-9185-0bc9fa2e3e63`，终态调用89/1/1；三个有数据窗口P95为34.71/40.08/39.90ms，真实pending均0，主技能失败占比29/31、25/30、0/28。面板按040f079筛选确认两个回执及活动告警0。

| 动作（北京时间） | 触发/开始 | 本机首次回执 | 时差 |
| --- | --- | --- | --- |
| 开始 | 2026-12-01 22:07:22.956332 | 不适用 | 实际时钟 |
| firing | 22:12:37.956332 | 22:12:38.539047 | 0.582715秒 |
| resolved | 22:18:07.956332 | 22:18:08.674978 | 0.718646秒 |
| 采样结束 | 22:18:52.956332 | 不适用 | watcher退出0 |

本机事件ID为 `6ef87c95c30a2490b13b78353e5467a94e0a108f1f2cffb0a9d5e18d191ca3a5`、`8e55b935d6f64c1f863a5fa6fef19381a73196d9626f1d93ece5ca9cf36b72f6`。一次性HTTPS反例首次503后，同事件于22:12:53.038916重试确认，恢复于22:18:08.125494确认；失败1次、最终退出0。原始日志 `reports/alert-console-real-drill-040f079.log`，完整五份演练文件独立保留在 `reports/observability/040f079/`，不覆盖前两版来源。

同提交安全资产定向采集1 passed/13 deselected，24.77秒；追加实际4份告警前端资源和自身服务日志后，`make check-security SECURITY_ASSETS=reports/security-assets-alert-candidate-040f079`退出0。417个可达提交及工作区、前端、日志、两镜像秘密均0，High/Critical均0，本机漏洞库更新时间2026-12-01T07:10:20.651039486Z；告警10文件指纹仍为 `25ae16f135fc67e77aade71c76f4350ba62f43512a0175e9adb4b00bbb91c288`。原始输出为 `reports/alert-console-candidate-security-capture-040f079.log` 和 `reports/alert-console-candidate-security-040f079.log`。

分支推送运行[46663445395](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663445395)三任务全部成功：HTTPS/浏览器2项（35.15秒）；完整make check含31项规约、264文件格式、621单元/API（7.76秒）、4启动（3.24秒）、19集成（751.06秒）；安全门禁417个可达提交及各资产秘密0、High/Critical0，远端漏洞库更新时间2026-12-01T13:06:31.321709952Z。构建JSON的source_revision/running_revision均为完整040f079，ci_run_id为46663445395，层检查5/4、双探针200。Linux amd64制品：

- app：`sha256:de77e7dec16e437e8e67f1ef244670eb53cd0032745c642f0b876f92889e1c55`。
- MCP：`sha256:92edfc531dcc651f025dd4b2938383d27f8a9e096fc05d08220a5cebcdc68bdf`。

原始摘要与构建JSON保留于 `reports/alert-console-ci-46663445395-summary.log`、`reports/alert-console-ci-46663445395-build.json`。它们与上文本机arm64制品分别标识，不混用摘要。

[PR #81运行46663457863](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663457863)也全部成功：HTTPS/浏览器2项（32.38秒），完整make check为621单元/API、4启动、19集成（819.38秒），独立安全门禁与自动构建均通过。PR构建实际验证临时合并修订 `9694080178e51703856ef6b7a6fd8f4915e8b2b2`，双探针200；该修订不是分支040f079，也不表示PR已合并。当前技术候选固定为040f079，后续仅归档证据的文档提交不替换该运行候选。5.1仍待ricemin0216的冻结决定，人工验收与独立复验未执行。

## 773be98 主干补丁候选复验

2026-12-02 在本机 arm64、Docker 29.4.2 和干净源码 `773be98e25d51a18bb9ae1f83cbd63293536dfa3` 执行。主干 push CI 的 `make check`、`make check-security`、自动镜像构建均成功。构建输出中的源提交和运行修订均与上述 SHA 一致。Linux 应用摘要为 `sha256:8e08d4889da5d531145e07ee04169dda48498c463a6195d387414f65956532bb`，MCP 为 `sha256:91e223e8b2f3c41e5af58da8a76fd102da7ff165bd35053d0f47aab8b8db58f6`。[主干 CI 46814335851](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46814335851)

本机先运行 `scripts.build_candidate`，退出 0，双探针均 200。按 README 保卷停止旧环境，再在新提交启动九服务，三身份 HTTPS 烟测完成 19 个请求，持久平均分 5。单独构建、预验收启动器和告警夹具会各自生成镜像。按容器 ID 核对时，首轮预验收应用已无可查询的本地镜像标签。随后保留告警夹具实际使用的应用镜像与预验收 MCP 镜像，导出本地 tar，以固定制品复验。

| 本机 arm64 制品 | Docker 镜像 ID | 导出 tar 的 SHA-256 |
| --- | --- | --- |
| 应用及三个后台进程 | `sha256:a5a0e24fa63270ede88590df1b921d84d94eb34966214a2d685c017b63a59c17` | `9c8385c86ba28fcda39724b40a13aed463ece2f0cd84d2d01ae1f846699cf3c6` |
| MCP 服务 | `sha256:aea4a2699cb794443d392d5aa0f51f3c03d3d0aafeaf2a7a3a02539aa18bf5c3` | `9eaa578e8ece9ff7d5e1d996bfe71765116e7f81026447b6c1b7dae3c57af56f` |

- 逐份核对 OCI 修订、应用 5 层/MCP 4 层及运行入口。仓库固定版本 Trivy 对两份 tar 执行漏洞扫描，`HIGH,CRITICAL` 各 0 项，退出 0。数据库更新于 2026-12-02 01:05:16 UTC。两个实际运行容器的 Python ssl 均报告 OpenSSL 3.5.10。
- 保留网络、数据卷及私有配置，停止本克隆九服务后执行 Compose `up --no-build --pull never --force-recreate --wait -d`。逐一读取 app、submission-worker、teaching-relay、teaching-worker 和 mcp-server 的实际镜像 ID，全部匹配上表。九服务运行，HTTPS 双探针通过，MySQL、Qdrant 就绪，版本匹配。再次执行 `scripts.start_acceptance smoke` 退出 0，18 请求，持久平均分 5。请求总数含等待正式交卷完成的轮询，随任务完成时间变化。
- 镜像 tar 位于本机忽略目录 `reports/freeze-773be98/{app,mcp}.tar`，可用上表校验。固定副本的标签分别是 `campusclaw-skeleton:acceptance-773be98e25d51a18bb9ae1f83cbd63293536dfa3` 和同后缀的 `campusclaw-mcp`。恢复这两份制品时先核对 tar 校验和，加载后核对镜像 ID，沿用本克隆预验收配置以禁止构建的方式启动，再核对实际容器 ID 和烟测。常规源码启动会重新构建。
- 原始构建与首轮停启烟测见本机 `reports/candidate-{build,stop,start,smoke}-773be98.log`。固定制品运行和扫描见 `reports/freeze-773be98/` 的 `pin.log`、`smoke.log` 和两份扫描 JSON。私有配置、证书、合成账号和数据卷继续留在原隔离环境。

同一应用镜像的隔离技能演练通过，1 项，耗时 714.59 秒，实际采样 690.27 秒，53 次故障请求、33 次恢复成功请求。本机告警首次回执在北京时间 13:20:08.738203，距触发 0.504804 秒；恢复回执在 13:25:38.866684，距恢复 0.633285 秒。面板最终活动告警 0。一次性接收器故障路径出现 1 次投递失败，重试后 watcher 退出 0。固定副本在本机 `reports/observability/773be98/`，原始执行日志为 `reports/candidate-drill-773be98.log`。

## 6503c13 主干候选复验

2026-12-03 在本机 Apple Silicon、Docker 29.4.2 上验收 [PR #85](https://github.com/WafoeX/CampusClaw-Team/pull/85) 合入后的主干 `6503c138d4c28fb5bc522129bbc2fe189c0d89f0`。`scripts.build_candidate` 从干净源码构建应用和 MCP，核验镜像层并在独立 Compose 项目启动，源码与运行修订相符，两个探针均为 HTTP 200。独立构建输出在本机 `reports/freeze-6503c13/build.log`。

经用户确认，原九服务环境保留数据卷并切换至候选，首次三身份 HTTPS 烟测为 19 个请求。随后将告警演练实际应用镜像与验收 MCP 镜像固定为下列制品，以 `--no-build --pull never` 重建运行容器。逐一核对应用、submission-worker、teaching-relay、teaching-worker 和 MCP 容器的镜像 ID。固定制品烟测为 18 个请求，两轮持久平均分均为 5。九个服务运行中，HTTPS 存活和就绪均正常，MySQL 和 Qdrant 就绪。

| 固定 arm64 制品 | 实际 Docker 镜像 ID | 导出 tar 的 SHA-256 | 逐层检查 |
| --- | --- | --- | --- |
| 应用及三个后台进程 | `sha256:dc316eca14ad24360f81639f0d2a04a1c168143d21b5934129da9b0098379379` | `32b1c6f286ea3a545c86ab723194ffb56a447394c9478f6376a95ac2637ae4e4` | 5 层 |
| MCP | `sha256:e89402902e8d194268a65d89f96476b037955401e58cd167e74df483eb2a9c25` | `a91e95a7ccda48d0a49d2ecfd5c587e704cae19012152b5b9b4edb3c41a50f65` | 4 层 |

固定 Trivy 扫描两份实际 tar，数据库更新时间为 2026-12-02 19:16:36 UTC，两份 High/Critical 均为 0。归档、扫描 JSON、容器比对、首次及固定制品烟测均在本机忽略目录 `reports/freeze-6503c13/`。验收入口为 `https://localhost:8444`。

[6503c13 主干 CI](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552) 已完成，`make check`、`make check-security` 及候选镜像构建均成功。

固定应用镜像的三技能告警演练退出 0，1 项通过，耗时 710.09 秒。实际采样 690.30 秒，故障请求 53 次，恢复后成功 33 次。三个技能调用量为 89、1、1。本机 HTTPS 面板接收触发与恢复，首次回执分别距事件 0.445889 秒、0.566615 秒，结束时活动告警为 0。一次性接收器出现 1 次预期投递失败并成功重试，watcher 退出 0。原始报告和日志已留存于本机 `reports/freeze-6503c13/`。

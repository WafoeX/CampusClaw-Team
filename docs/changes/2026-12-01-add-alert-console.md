# 本机告警接收与面板交付

## 变更说明

2026-12-01 用户在本会话明确：“这个由我来负责，HTTPs接口你来确定，面板从0完成一个，接收令牌你来生成并填写”。因此负责人登记为用户本人；助手选定本机 `https://localhost:9443/api/v1/alerts` 和同源首页，生成私有接收令牌及独立面板口令并填写配置。没有捏造姓名、第三方通知渠道或人工批准。

分支为 `change/2026-12-01-lesson10-alert-handoff`，基线为 `a33c2c9d95bd44767eb9f0733717b31f635ab2a3`；本轮新增源码处于工作区，不把基线提交当作包含新增实现的冻结候选。已有六份告警交接文档变动继续保留并更新状态。新 OpenSpec 变更为 `2026-12-01-add-alert-console`，完整 proposal/design/spec/tasks 在编码前通过严格校验。

实现含独立 Flask/Gunicorn 接收服务、原子文件回执、可撤销运维 Cookie、白名单采样、中文原生页面和私有配置启动器。原离线观测脚本保留。页面复用 `_page_styles.html`，新入口不改变课堂路由、师生权限和 MySQL 数据。接收成功使用既有平铺回执协议；错误/面板 JSON 使用统一业务结构。使用方法见[运行手册](../operations/alert-console.md)。

### 实际技能调用与读取

| 技能 | 输入与读取 | 实际动作及结果 |
| --- | --- | --- |
| `openspec-propose` | 用户告警交付授权；磁盘 AGENTS、README、OpenSpec config、既有 L10-05、发送/评估/观测脚本 | 新建完整规划，严格校验通过。技能中“提案后停止”与本轮明确实现授权冲突，按用户授权继续 apply，未改技能文件。 |
| `openspec-apply-change` | 新变更四类规划与 CLI apply 上下文 | 按任务实现，完成项依实际回归勾选；最终门禁未结束前不勾交付收尾。 |
| `project-add-tests` | AC 全部 11 条场景；测试/安全规范、既有 HTTPS 和浏览器回归入口 | 增加单元、真实 TLS 与浏览器断言，绑定 scenario-map；执行幂等核心规则红绿验证。 |
| `project-data-change` | 事件/采样/秘密副本；数据字典及数据、后端、安全、运维规范 | 明确文件 schema=1 与容量/留存，验证并发唯一、原子失败、旧副本到期清理和保留未到期事件；无业务库迁移。 |
| `sites` | 仓库内面板需求；Sites 本地工作流与 local preview 说明，现有共用样式 | 按本机已有 Flask 实现，使用真实 Chrome 检查布局、交互及截图；不注册或发布云端站点。 |
| `project-review` | 全部改动及规划；评审规范、产品01/后端02/安全03/测试04/运维05/数据07 | 核对七类、约束文件与真实证据，人工评审保持待执行。AI 提示词/模型未改变，AI 回归不适用。 |

主干保护编码前已核验：匿名 GitHub API 查询因限流返回 403；改用已连接 GitHub `GET /repos/WafoeX/CampusClaw-Team/branches/main`，返回 protected=true、protection.enabled=true，必需状态为 `make check`、`make check-security`。未直接推主干或改变保护。

## 验证记录

环境为本机 macOS、锁定 Python 3.13/Flask/Gunicorn、Chrome 及 Docker Desktop 29.4.2。测试使用独立临时目录、合成秘密/技能和可控时钟；浏览器使用一次性配置及对应隔离证书公钥，不改变系统信任。正式配置秘密未进入任何聊天、日志、页面或版本文件。

| 命令/检查 | 真实结果 |
| --- | --- |
| `openspec validate 2026-12-01-add-alert-console --strict` | 退出 0；编码前完整规约有效。 |
| `uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_alert_console.py` | 首轮 17 项通过，0.14 秒；红绿恢复复测 17 项通过，0.12 秒。 |
| 初版真实 TLS 回归 | 1 项通过，0.81 秒；验证初始化不覆盖、HTTPS 信任/拒绝、localhost 与 IP SAN、首次回执、停止/重启重放。 |
| `ALERT_BROWSER_ARTIFACTS=reports/alert-console-browser uv run --locked python tests/browser/run_alert_console.py` | 退出 0，`ALERT_CONSOLE_BROWSER_OK`。三技能 20/21/22 次调用各一次失败；API 1–100 ms 的 P95=95；队列=7；登录/四态/筛选/退出/1440与390px/键盘通过。 |
| 加入端口占用识别后的 `uv run --locked python scripts/check_pytest.py -q tests/integration/test_alert_console.py` | 2 项通过，8.81 秒；另一同类实例占端口也明确失败，原服务仍就绪。 |
| `make check-static check-test CHANGE=2026-12-01-add-alert-console` | 退出 0；31 项 OpenSpec，262 文件格式检查，Ruff、分层、场景映射与13入口清单通过；619 项单元/API，4项启动通过。 |
| 真实本机 `init --write-env`、`start` | 私有配置已生成，接收三键已写入根 `.env`；`ready=true`。正式收件目录保持空白，没有导入合成截图数据。 |
| 秘密精确比对 | 574 个可入库文件中，生成接收令牌和面板口令匹配数均为 0；专用配置模式 0600。扫描只输出计数，不打印秘密。 |
| 截图核对 | 已实际查看 desktop/mobile 图，内容和窄屏无页面横向溢出；图片仅为隔离合成样本，位于忽略目录。 |

### 实际失败及修复

1. 初版启动器执行后 Gunicorn 实际已监听，但其 PID 文件被 Gunicorn 强制改为 0644，启动器严格权限核对因此退出 1。检查安装包源码确认后，启动器设置子进程 umask，显式收紧自身 PID；日志保持私有，并禁用 Gunicorn 默认的用户级全局控制套接字。只重启本服务，TLS 生命周期复测通过。
2. 核心幂等红绿：临时将 `Store.accept` 的已有事件查询改为 None，使并发重复写入不再返回首次创建结果。`test_AC_N01_concurrent_replay_survives_restart` 实际退出 1；在 finally 恢复原文件后 17 项通过。原始红/绿输出分别为忽略目录 `reports/alert-console-red.log`、`reports/alert-console-green.log`。没有删断言或保留坏实现。
3. 自审发现仅按固定服务名识别就绪，可能将占用同一端口的另一目录实例当作成功。加入不含秘密的目录实例标识，客户端比对，并实际占端口验证拒绝、保留原服务。该项有新增失败断言及真实 TLS 复测。
4. 登录边界复现：JSON 中未配对 Unicode 代理字符曾触发编码异常，错误返回503/1500。先新增断言取得退出1（`reports/alert-console-input-red.log`），随后在口令比较前拒绝非ASCII输入，恢复为401/1101；17项复测通过，0.09秒。
5. 自审发现 `ingest` 为批量快照导入，不能将 `docker logs --follow` 作为已完成的持续采集能力。运行手册明确按不重叠区间导入和采样截止时间；面板自动刷新不伪称自动收集应用日志。

### 完整门禁首轮与处置

首轮 `CAMPUSCLAW_SECURITY_ASSETS=reports/security-assets-alert-console-20261201 make check` 退出2，静态、619+4、秘密和依赖检查通过，集成16通过/3失败（965.64秒）。不能写作全门禁成功。

- 两项失败来自本轮调用方式错误：安全资产专用变量改变测试镜像标签，令MCP扫描找不到预期标签；随机顺序先执行SEC-08会提前创建资产目录，令定向收集用例遇到已有目录。已按磁盘CI工作流分开执行普通 `make check` 与单独的 `-k security_precheck` 采集，没有修改原断言或放宽资产约束。
- 第三项在既有 `ai_apps_runtime.py` 的禁用技能后 `done` 断言失败。前一错题讲解故障用例收到error终帧后立即继续，而生产者释放资源异步完成。补与脚本既有 `invalid-turn` 一致的最多1秒等待并断言活动数归零，原None技能与done判据不变；这是测试夹具同步，不修改业务、模型或提示词。
- 新目录 `reports/security-assets-alert-console-final` 通过CI相同定向入口采集：1 passed、13 deselected、23.93秒，退出0。原失败目录和输出保留，未清空后冒充首轮成功。

### 数据变更与恢复

- 只新增运维文件，不适用业务 MySQL 迁移、外键、班级级联或答案开放迁移；本轮没有以 SQLite 代替真实依赖验收。
- 20 次并发同事件只首次创建一次；重启再次发送取得原 `received_at`；firing/resolved 各保留一条。
- 注入 `os.replace` 失败时，接收 503/1500、无完整事件文件、无 `.pending-*` 残留；恢复后重试 201，再重放 200。损坏 schema 导致就绪 503，恢复可信副本后就绪200，存活始终200。
- 89 天事件与新事件同时存在，达到 90 天只清旧事件；恢复旧副本再次清理而不延长期限。容量满时明确 429，不丢未到期回执；2000 行采样按缩小的隔离容量保留最新数据且不越界。
- 秘密副本：专用 JSON 与根 `.env` 的写令牌，专用 JSON 的面板口令，TLS 私钥；均在 Git 忽略的私有位置。事件/采样没有秘密、原始路径、学生身份或课堂正文；合成哨兵字段证明投影已去除。
- 生产自动备份、加密恢复和 RPO/RTO 未演练，不能用临时文件恢复测试替代。

### Harness 七类自审

| 类别 | 手段、对象与判据 | 结果及证据 |
| --- | --- | --- |
| 接口入口 | AI核对固定路由/输入/协议例外；脚本实际请求 400/401/403/404/405/409/413/429/503 | 通过；AC-F01–F06，明确成功与业务错误均被断言。 |
| 业务逻辑 | AI核对事件ID、首次回执、最新状态、缺样；并发、重启、firing→resolved、三技能计算 | 通过；AC-N01/N02、B01，原告警阈值未改；真人教学意图不由此批准。 |
| 数据库/持久化 | 无业务库变化；文件锁/原子替换/容量/90天和14天留存/恢复 | 通过；AC-F04/B02；生产备份未执行。 |
| 公共函数 | 复用发送器、观测聚合和统一页面样式；既有全量单元/API 回归 | 619 项及新增精确数值断言通过。 |
| 错误处理 | 原子失败和坏文件保持503、存活独立；浏览器503后重试、缺样及错误参数 | 通过；错误无原始异常、凭据或堆栈。 |
| 安全 | 写令牌与面板身份隔离，Secure/HttpOnly/Strict、Origin、CSP、请求体/存储界限、未知Host、秘密精确比对 | 定向与浏览器通过；完整独立安全门禁结果另记。 |
| 性能 | 低频本机服务单worker/4线程，最多8KiB/10000事件/4MiB采样/100条页面历史；登录10次、接收60次每分钟 | 边界和并发测试通过；未做新服务的生产容量压测，不沿用历史教学压测为本服务证据。 |

## 评审结论

本机接收与面板五项任务已全部完成技术交付，完整门禁及适用自动化回归通过，见下方收尾记录；本档案不构成冻结、发布、合并或人工签署。配置/脚本/OpenSpec/场景映射/产品清单属于需人工复核的约束范围，本轮理由为新增已授权运维入口，未放宽原业务安全或门禁。

第 10 课 4.1 的正式业务连续失败、实际技能名单和同候选送达/恢复记录需要单独收口；本轮接口回归不是实际时间业务演练。5.1 未冻结、真人试用和独立评审未执行，均保留原任务状态。

### 收尾复测与运行状态

- 普通 `make check` 复测退出0（`reports/alert-console-make-check-retest.log`）：31项OpenSpec、262文件格式、Ruff、分层、场景映射和13入口清单通过；619项单元/API、4项启动、19项真实依赖/浏览器集成通过，集成耗时511.88秒。未跳过必需测试。原有流式夹具同步修复保留全部业务断言。
- `make check-security SECURITY_ASSETS=reports/security-assets-alert-console-final` 退出0。额外从运行中的新服务读取4份页面/脚本/样式以及1份自身服务日志加入同一安全目录，再次运行该命令仍退出0（`reports/alert-console-make-check-security-final.log`）：413个可达提交历史、工作区、前端、日志、app.tar及mcp-server.tar的秘密命中均0；依赖High=0、Critical=0，数据库更新时间2026-12-01T07:10:20.651039486Z。
- 镜像和课堂运行资产仍是未改变的应用基线 `a33c2c9d95bd44767eb9f0733717b31f635ab2a3`。新增本机服务源码为10个文件，`alert-console-source.json` 指纹 `74b7b24274e41801ac8501cac9da9e97ea7015618538e6db43f1bb4af82e8388`，与本轮运行服务对应；该指纹不是提交号，也不冒充新候选冻结。
- 后续收尾定向复验39项通过（0.15秒），覆盖新增17项及既有面板、阈值、发送与轮询22项；最终 `make check-static CHANGE=2026-12-01-add-alert-console` 退出0。没有在已通过后无理由扩大测试范围。
- 本机服务加载最终实现后为 ready=true。实际HTTPS检查：`/health`、首页及共用CSS均200；匿名面板API401；有效接收身份但空告警请求400且事件数仍0。正式目录保持空白，短时TLS/浏览器样本留在一次性目录及忽略报告中。
- 新增及变动Markdown最终198个本地文件链接核对无缺失，`git diff --check` 通过。最终576个可入库文件的生成凭据精确命中为0，接收三键与根.env一致，配置/证书/原始报告的Git忽略检查通过。本轮隔离测试容器已收尾，保留用户所需的本机告警服务运行。源码、约束及证据待人工复核；未提交、推送或合并本轮代码，未改主干保护。

运维负责人可按[手册](../operations/alert-console.md)打开本机HTTPS面板，用私有配置的 `ALERT_PANEL_PASSWORD` 登录；接收令牌已填入环境配置且不在聊天展示。浏览器首次证书信任仍由本机用户完成，不把该操作记为已由用户执行。

### 后续推进：实际日志桥接与零积压修复

用户继续推进第10课后，按 L10-N05/F05 为现有十三分钟隔离演练新增显式本机接入选项。宿主机读取固定容器路径，只累计新完整行，令牌不进入容器；实际调用仍由旧演练生成，原首次503及恢复断言保留。新增元数据记录起止、版本和三个技能，队列通过真实隔离MySQL的 `TeachingJobs.metrics` 查询，既有 watcher 与发送器规则不变。

规则自审发现实际空队列返回 `states={}`，原新面板投影要求存在pending键而丢弃该样本。新增AC-B01回归先红（1 failed/1 passed，退出1，`reports/alert-console-backlog-red.log`），按既有聚合器口径修复为已采样但无pending分组时计0，非法states仍拒绝；复测19 passed/0.08秒，退出0。日志桥接单元断言半行延迟、重复快照不重复累计，以及截短/替换必须失败。无数据仍为暂无，不伪造指标。

`project-add-tests`、`project-review`及`openspec-apply-change`继续用于第10课4.1；读取原变更四件、测试/安全/运维/完成规范和实际夹具，严格校验通过。当前静态门禁通过；真实时间演练与候选全门禁在固定源码后另记，不提前判通过。首次定向命令误写两个测试文件名而退出4（未执行测试，原日志保留）；按实际路径复测，不修改测试判据。

### 固定源码后的完整交付验证

固定并推送源码 `29f7ff75e6a317a8b4ed77954dc0423ed9168798` 后，41项相关回归和2项TLS/浏览器通过；实际时间演练1 passed/719.06秒，持续690.31秒，53次故障与33次恢复请求。本机接收器确认firing和resolved，时差0.277740/0.400640秒，面板API三技能调用89/1/1、真实队列0和P95均有数据。原一次性接收器首次503与后续重试保留，通道分列。全部细节见[运行证据](../../reports/delivery-runtime.md#2026-12-01-连续告警与候选复验)。

- `make check` 退出0：31项规约、264文件格式与其余静态项，621项单元/API、4项启动、19项真实集成（503.66秒）；`reports/alert-console-candidate-make-check-29f7ff7.log`。
- 同提交独立采集安全资产1 passed/13 deselected，24.00秒；加入实际新面板资源和自身服务日志后 `make check-security SECURITY_ASSETS=reports/security-assets-alert-candidate-29f7ff7` 退出0。414个可达提交及其余全部资产秘密0、High/Critical0；数据库更新时间2026-12-01T07:10:20.651039486Z。
- `uv run --locked python -m scripts.build_candidate 29f7ff75e6a317a8b4ed77954dc0423ed9168798` 退出0，源码/镜像/运行版本一致，应用5层、MCP4层，双探针200；本地无CI运行号，不冒充远端构建。
- `scripts.start_acceptance start`、`smoke` 均退出0，九服务启动、19请求、持久平均分5，真实模型评测和人工验收明确未执行。保留本机预验收环境，演练专用容器与卷已正常收尾。
- 新增[review-02](../../reports/review-02.md)与[review-03](../../reports/review-03.md)分别记录真实零积压和非ASCII口令问题，`.gitignore`只精确放行这两份脱敏Markdown，原始产物继续忽略。该约束文件变化为了落实L10-08证据索引，未放宽扫描或批准门禁，仍须人工复核。

用户本轮指定最终验收负责人lezhonglezhong、独立复验为用户本人。助手只记录授权与已完成技术验证，没有代填两人的观察或签署。正式告警规则确认及冻结决定以[候选清单](../../reports/candidate-checklist.md)记录为准。

运营规则确认：用户后续明确“确认沿用现有规则”，实际确认已同步第10课设计和4.1勾选，课程进度10/14。该答复只确认既定告警规则，没有冒充代码合并批准、冻结决定或真人测试通过。

### 首轮远端门禁失败与浏览器启动修复

源码29f7ff7的[CI 46653078857](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46653078857)安全任务通过，但常规门禁退出2：621+4通过、集成18通过/1失败（770.03秒），构建按门禁依赖跳过。失败为Linux宿主浏览器未生成DevToolsActivePort，AC-N02/AC-B01等待超时，原输出保留于 `reports/alert-console-ci-46653078857-failure.log`。不能以本机通过代替远端成功，也不重跑碰运气掩盖平台问题。

修复限测试启动器：Linux复用仓库已有的Chromium容器与锁定Node基础镜像，容器使用宿主UID/GID，保持私有采样副本的所有者与0600权限；macOS继续本机独立profile。两条路径均保留浏览器日志，宿主提前退出时直接报错。没有放宽页面断言、等待预算、TLS公钥固定或运行服务安全约束；既有容器测试所用的Chromium启动参数未改变。修复后的macOS真实TLS/浏览器2 passed/8.72秒，Linux远端复测待后继源码CI确认。

本次修复不改变应用、接收服务、告警规则或数据结构，原29f7ff7的实际演练保留版本边界。29f7ff7不能作为远端门禁成功候选；后继候选重新取同版本制品、演练和CI证据，再交5.1冻结。

### 后继候选的运行与文档修正

修复提交为 `029a8485bcfb6dd0ae41c90596c592816f2c997b`。本机不可变镜像构建及启动通过。预验收第一次在旧服务在线时直接切换，出现真实502，命令退出1；保留日志后按本克隆stop/start冷启动恢复，19请求烟测通过。README明确换候选须先停止旧环境并保留数据卷；当前九服务清单也修正原文遗留的“八项”计数。网关仍使用原安全配置，未将一次冷启动入口扩展为热更新机制。

原29f7ff7全套演练文件按版本归档，后继取证单列于[运行证据](../../reports/delivery-runtime.md#029a848-后继候选与冷启动复验)。既有正式规则和实际人员授权保持有效，不重复询问。

### Linux持续失败的诊断补齐

029a848远端CI的attempt 1为17项集成通过、2项失败（639.68秒）：告警浏览器等待DevTools文件失败，原冷启动用例的streaming-proxy容器启动退出125。GitHub随后出现同提交attempt 2（非本会话发起），安全通过、621+4通过，集成18通过/1失败（878.50秒），剩余同一浏览器启动失败；构建阻断。两次失败摘录分别保留于 `reports/alert-console-ci-46656944690-attempt1-failure.log`、`reports/alert-console-ci-46656944690-attempt2-failure.log`，不将重跑覆盖为首轮成功。

本机同版本Chromium158在Linux arm64、UID1001及Linux amd64/UID1001启动探针均取得DevTools端口，尚不能从这些结果确定远端原因。现有测试仅保留browser.log在临时runner，错误未进入CI日志；补齐失败时最多8192字符的脱敏输出，接收令牌和面板口令均先替换。CI提前执行同一HTTPS/浏览器用例，以便先获得平台失败原因，后续完整make check仍保留全部原检查。此CI约束变化为故障诊断和提前反馈，未降低断言、超时、身份或TLS约束，仍待人工复核。

新增诊断后本机2项HTTPS/浏览器回归通过（8.58秒），`make check-static CHANGE=2026-12-01-add-alert-console`退出0。远端根因及修复另行如实记录，当前不能宣布029a848可冻结。

诊断修订8e102b5的[CI 46662785185](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46662785185)在40.80秒内实际得到1 failed/1 passed。Chromium自身输出 `chrome_crashpad_handler: --database is required` 及 `recvmsg: Connection reset by peer`，见 `reports/alert-console-ci-46662785185-diagnostic.log`。容器沿用宿主UID1001而没有相应用户配置目录，先前仅设置profile不足以满足Crashpad配置路径。

修复在隔离临时根目录创建0700的browser-config/browser-cache，向本次浏览器子进程显式传入 `XDG_CONFIG_HOME`、`XDG_CACHE_HOME`，两平台均与开发者的配置隔离；不修改系统HOME，不改变宿主UID/私有样本权限。Linux amd64/UID1001实际启动探针通过且原Crashpad数据库错误消失，本机HTTPS/浏览器2 passed/8.60秒，静态门禁通过；原页面/安全/TLS断言及超时均保留。远端完整结果仍须修复提交的CI验证。

### 040f079最终技术复验与交接

修复提交 `040f079c824d2da65312fee4f8e7139c39e59588` 的[分支CI 46663445395](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663445395)及[PR #81 CI 46663457863](https://github.com/WafoeX/CampusClaw-Team/actions/runs/46663457863)均完成完整make check、make check-security和自动构建。两边均为621单元/API、4启动、19集成通过；集成耗时分别751.06秒、819.38秒。原Linux失败真正恢复为绿，未跳过测试、放宽断言或改正式阈值；PR仍未合并。

同一040f079本机制品构建、九服务冷启动、19请求烟测及实际690.36秒演练通过，触发/恢复回执0.582715/0.718646秒，三技能89/1/1次、P95/真实pending有数据，活动告警0。一次性收件端首次503和重试继续通过。额外采集并扫描该源码的应用资产、4份实际告警前端和自身日志，417个可达提交及全部资产秘密0、High/Critical0。版本、各平台镜像摘要、失败/恢复和原始报告位置统一见[最终运行证据](../../reports/delivery-runtime.md#040f079-浏览器修复后的交付候选)。

最终增量自审：接口、业务、数据库、公共函数和性能无新增运行行为；错误处理新增限长脱敏浏览器诊断，安全保持宿主UID、临时0700目录、固定证书公钥和私有数据权限。脚本门禁和真实浏览器证明修复；没有将AI自审写作独立人工评审。CI新增提前执行原HTTPS/浏览器用例是为及时暴露平台失败，完整原门禁仍在后续执行；该约束改动待人工复核。四份主交接入口已统一040f079候选，早先失败按版本保留。

用户确认的负责人、正式规则和评测人员继续有效；技术项已齐备，后继纯证据归档提交不改变040f079的候选身份。冻结、真人试用及独立复验仍由实际人员完成，不自填5.1–5.4或最终验收结果。

最终文档归档核验：`make check-static CHANGE=2026-11-04-define-lesson-10-acceptance`及`git diff --check`退出0；212个本地链接无缺失，580个可入库文件与两份私有配置中的实际凭据逐字节比对命中0；私有配置和原始演练产物继续忽略，review-02/03可跟踪。技术候选040f079的完整门禁已如上实测，后继证据提交仅同步文档，不新增业务或声称人工批准。

2026-12-01后续负责人更新：用户已将验收及候选冻结确认负责人由lezhonglezhong改为ricemin0216，最新登记见[候选清单](../../reports/candidate-checklist.md)。前述任命保留为当时记录；此次更名不表示冻结决定、真人复验或签署已发生，告警及独立复验仍由用户本人负责。

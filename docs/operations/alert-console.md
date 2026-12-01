# 本机告警接收与面板

负责人：用户本人（2026-12-01 在本会话确认）。本机收件地址为 `https://localhost:9443/api/v1/alerts`，面板为 `https://localhost:9443`。仅监听 127.0.0.1；本机休眠、关机或服务停止时无法收件，不是公网地址。

## 已准备的私有配置

`runtime/alerts/config.json` 保存接收令牌、独立面板口令、地址和证书路径；目录 0700、文件 0600，已被 Git 忽略。面板登录使用其中的 `ALERT_PANEL_PASSWORD`。`ALERT_RECEIVER_TOKEN` 已同步填写到根 `.env`，供既有发送器注入环境；两个凭据不可互换，不在聊天或证据中粘贴实际值。

本机证书为 `runtime/alerts/server.pem`，私钥为 `runtime/alerts/server.key`。首次浏览器访问需由本机用户信任这张证书；启动器不修改系统钥匙串或关闭证书校验。程序客户端必须显式使用该证书，例如 `curl --cacert runtime/alerts/server.pem https://localhost:9443/health`，不得使用 `-k`。证书仅含 localhost/127.0.0.1，默认有效期一年。

## 启动、停止与检查

在仓库根目录执行：

```sh
uv run --locked python -m scripts.alert_console init --write-env
uv run --locked python -m scripts.alert_console start
uv run --locked python -m scripts.alert_console status
```

初始化可重跑，不覆盖已有秘密、负责人或数据。`start` 后进程在后台运行，重复启动只核验现有服务；没有设置系统开机自启。`status` 的 `ready=true` 表示 HTTPS、存储和采样文件均可用，不代表业务指标已经采集。`/live` 单独表达进程存活。

```sh
uv run --locked python -m scripts.alert_console stop
```

停止命令核对本目录 PID 对应的 Gunicorn 命令，只发送 SIGTERM 给自身服务，最多等待 18 秒，不按端口杀进程，不删除数据、卷或其他项目。修改代码后按 stop/start 重启加载。失败查看 `runtime/alerts/service.log`；不要把配置文件或环境变量输出到日志。

隔离目录可用全局 `--directory /绝对路径`，初始化 `--port` 选 1024–65535 的空闲端口。它不修改根 `.env`，除非显式加 `--write-env`。现有本机目录的位置不可直接搬动，迁移时停服务并保持证书、目录和地址配置一致。

## 导入实际指标

面板不自动读取其他容器或历史报告。运行中的应用和教学投递器日志可按部署自己的 Compose 项目参数导入：

```sh
docker compose logs --no-color --no-log-prefix app teaching-relay \
  | uv run --locked python -m scripts.alert_console ingest
```

命令需要带上该部署实际使用的 Compose 文件/项目参数。按不重叠的时间段导入快照；重复导入相同日志会重复计数，因为相同字段可能代表不同真实调用。当前入口读取至标准输入结束后完成导入，不把 `logs --follow` 当持续采集服务。导入器分批最多 500 行、单行 8 KiB，只保留指标白名单；采样文件最多 4 MiB/14 天，容量达到后保留最新数据。面板显示采样截止时刻；超过五分钟明确显示过期。页面每 15 秒刷新收件与已导入数据，不表示会自动采集应用日志。

图表取所选候选近一小时，按五分钟窗口分线显示已采样技能；接口 P95 与待处理队列并排。没有采样时显示“暂无”，不填造演示曲线。事件历史最近 90 天、最多显示最近 100 条，按候选及告警/恢复筛选。告警状态由同一技能最新事件确定，缺样不能当作恢复。

## 发送告警与连续评估

既有评估器输出的报告可直接交给私有配置包装入口。它自动读取私有配置、显式信任本机证书、调用原发送器并核对回执：

```sh
uv run --locked python -m scripts.evaluate_skill_alerts \
  --version "$CANDIDATE" --skill "$SKILL_A" --skill "$SKILL_B" --skill "$SKILL_C" \
  --start "$START_UTC" --end "$END_UTC" < runtime/candidate-events.jsonl \
  | uv run --locked python -m scripts.alert_console send
```

候选完整提交、三个技能 ID、UTC 起止时间由真实部署登记，不能用占位值冒充。持续 watcher 仍使用既有 `scripts.watch_skill_alerts`；其运行进程需要 `ALERT_RECEIVER_URL`、`ALERT_PANEL_URL`、`ALERT_RECEIVER_TOKEN` 和指向本机证书的 `SSL_CERT_FILE`。根 `.env` 不是自动导出的 shell 环境，禁止直接打印它获取令牌。

接收接口只接受发送器的固定六字段事件和 `Idempotency-Key`，Bearer 写令牌通过请求头发送；首次持久成功 HTTP 201，重复同事件 HTTP 200 且首次时间不变。事件/幂等冲突 HTTP 409；身份无效 401；坏参数 400；正文超过 8 KiB 为 413；容量或每分钟 60 次上限为 429；存储故障为 503。成功回执沿用已有平铺协议，错误及面板 API 使用统一 JSON 业务码。

既有规则保持：五分钟内至少 20 次调用，`failed / (succeeded + failed + interrupted)` 严格大于 1%，持续五分钟，每 15 秒评估，触发/恢复后 120 秒内取得首次回执。门限未降低。接收端配置完成不等于第 10 课实际连续失败演练完成；同候选业务触发、送达与恢复证据仍按 [4.1 交接](../../reports/delivery-runtime.md#2026-12-01-本机告警服务交接)登记。

## 接入本机收件端的实际时间演练

负责人授权后，在本机服务已就绪且 Docker 可用时执行：

```sh
CAMPUSCLAW_ALERT_CONSOLE_DRILL=1 \
CAMPUSCLAW_SECURITY_ASSETS=reports/alert-console-drill-candidate \
uv run --locked python scripts/check_pytest.py -q -s --tb=short \
  tests/drills/test_skill_alert_drill.py
```

该显式入口耗时约十三分钟：创建独立 Compose 项目和合成两班数据，调用三个真实技能入口；模型故障使用可控替身，持续条件使用实际时间。宿主机每三秒读取固定演练日志，完整行增量导入面板，原 watcher 每十五秒评估并通过验证证书的 HTTPS 投递。队列数据由与教学投递器相同的仓储查询取得，空队列显示 0；未采样仍显示暂无。

这里的 `CAMPUSCLAW_SECURITY_ASSETS` 仅用于复用隔离夹具的完整 HEAD 版本标识，不表示此命令已生成安全资产。不要把该变量加到普通 `make check`。令牌只由宿主机私有配置加载，不传入容器。该命令会在本机面板留下本轮合成业务演练的真实指标和回执；结束后销毁本轮容器及测试卷，保留运维事件。默认不加 `CAMPUSCLAW_ALERT_CONSOLE_DRILL` 的旧演练仍只使用一次性接收器。

原始结果保存到忽略目录 `reports/observability/console-drill-report.json`、`console-drill-watch.jsonl` 和原有 `drill-*`；包含版本、三个技能、触发/送达/恢复时间与面板 API 快照，不含口令。一次性收件器保留首次 503 后恢复的反例；本机收件与该反例分列，不能互相冒充。没有收到确认、超时、日志被替换/截短或缺少任一图表数据，命令必须失败。

## 留存、恢复与回退

回执存 `events.json`，采样存 `samples.jsonl`，配置/证书独立。事件 schema=1、最多 10000 条/16 MiB；90 天到期后读取即清理，首次回执时间不因重试延长。磁盘损坏或权限不符时拒绝接流量，不能直接删空文件把故障变成健康。

负责人恢复副本前先停服务，保留坏副本供排查；将可信 schema=1 副本放回私有目录并保持 0600，启动后先通过就绪与到期清理再接入发送器。文件替换前失败无半笔事件，替换后响应丢失用原事件重试确认。应用回退只停本服务并保留文件，不触及教学 MySQL。自动备份/公网部署本轮未建立，合成文件恢复测试不代表生产加密备份演练。

## 复验

```sh
uv run --locked python scripts/check_pytest.py -q --disable-socket tests/unit/test_alert_console.py
uv run --locked python scripts/check_pytest.py -q tests/integration/test_alert_console.py
```

第二条会生成一次性证书、私有目录及合成样本，执行真实 HTTPS 与 Chromium，结束停止自身测试服务。浏览器仅在临时配置中信任该次隔离证书公钥，不更改系统信任；截图为合成数据，位于被忽略的 `reports/alert-console-browser/`。完整交付证据见[变更档案](../changes/2026-12-01-add-alert-console.md)。

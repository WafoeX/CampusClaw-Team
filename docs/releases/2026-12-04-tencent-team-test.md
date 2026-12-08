# 2026-12-04 Tencent 小组测试环境

## 环境与制品

- 用户授权在腾讯云小组测试服务器部署，供组员访问测试，并授权该环境使用现有课程聊天和嵌入模型密钥。两项密钥经 SSH 写入服务私有配置，权限为 `0600`。
- 测试环境使用合并后的 `main` 提交 `827a6ff44cc9b7f90796b5280cc7b4e3932753a1`，Compose 项目为 `campusclaw-team-test`。数据库和消息队列使用新建独立卷，配置两班五个合成账号。
- 该提交的 `make check`、`make check-security` 和候选镜像构建均通过。[GitHub Actions 运行记录](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47269601157)
- Tencent 直拉 GHCR 未完成，改用同一提交的源码归档在本机构建 `linux/amd64` 镜像，经 SSH 导入。应用镜像 ID 为 `sha256:bdca08097b98c24edddd1cf967eecdff36d03484ddabd0a07445c0ceda9006ab`，MCP 镜像 ID 为 `sha256:65343f18125d54d87c57f29c3ddb11eb33e7ca4ebc72904f267bdbd3205b35fb`。两镜像的 Trivy 高危与严重漏洞扫描及秘密扫描均退出 `0`。MySQL、Qdrant、Kafka 和 Nginx 延用仓库锁定的镜像摘要。

## 实际验证

- 新数据库执行 `app.auth_admin upgrade` 到迁移 `0014`。应用、网关、MySQL、Qdrant、Kafka、MCP 和交卷 Worker 健康，教学 Relay 与 Worker 运行，Kafka Topic 初始化退出 `0`。
- 接公网流量前，服务器内通过 HTTPS 执行 19 请求冒烟。覆盖登录、资料写读、跨班与不存在返回一致、出题审核、测验发布、同键重试交卷和教师汇总。教师侧读到的平均分为 `5`。首次运行遇到主机 Python 3.10 缺少 `datetime.UTC`，适配后以原断言复跑通过。
- 课程嵌入建索引、混合检索和真实问答通过。合成测试问题返回 `24` 伏及对应资料出处。允许列表内的教学 MCP 握手并发现 `formula_hint`。首次验证脚本对工具注册误加了 CSRF 令牌签发请求，按实际接口契约修正后通过。
- 教师上传 UTF-8 TXT 文件，学生成功查看及下载，下载内容与上传字节一致。
- 从服务器外部使用系统信任链验证 HTTPS。`/live` 可用，`/health` 返回正确提交与 MySQL、Qdrant 就绪状态。合成学生成功登录并持有安全 Cookie，当前会话和资料页可访问。
- 使用已有公网 TCP `443` 提供 HTTPS，TCP `80` 由 Certbot 验证时临时监听。应用及其他组件的端口仅在容器网络使用。当时签发的 IP 证书于 2026-12-11 11:35:19（北京时间）到期。`campusclaw-team-tls.timer` 已启用，每天检查两次。`certbot renew --dry-run` 退出 `0`，网关 `nginx -t`、热加载及热加载后的公网就绪探针均成功。
- 异步 AI 出题未通过。真实请求返回 `202`，消息投递并被 Worker 领取，任务在验证窗口内停留在 `running`。Worker 调用模型时出现 `AttributeError: 'UsageCapture' object has no attribute 'on_cancel'` 并重启。只读核对显示任务与 Worker 的模型版本匹配，同一合成资料直接调用课程模型可返回一条符合结构的候选题。现有问题发生在 Worker 的调用上下文，异步任务尚未确认能完成。

## 撤回与验收归属

- 首次隔离部署，可通过停止网关撤回入口并保留独立数据卷，重新启动网关后可恢复服务。本次实际从回环监听切换到公网监听，未执行撤回演练。
- 本次使用 `project-release`，核对了 AGENTS、README、安全开发、部署运维、数据与评审规范、最终验收记录，并执行制品扫描、兼容迁移、探针及部署冒烟。当前验证由合成账号执行。课程候选和正式验收状态见原记录。[项目最终验收记录](../changes/2026-11-04-project-final-acceptance.md)

12 月 6 日，后续候选在腾讯云隔离环境完成同一路径的复验。[异步出题复验记录](2026-12-06-tencent-lesson11-test.md)

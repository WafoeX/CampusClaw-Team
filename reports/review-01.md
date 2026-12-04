# 安全预检独立复验交接

待最终验收 4.1 的另一位成员在另一台机器执行并署名。候选源码为 `4aa4953`，技术基线见[预检实测](security-precheck.md)。当前已有实施人自动化结果，独立复验尚未执行。

收尾检查代码为 `1110729`。复核课程差异时另见最终验收 1.5。需要核对的原始红项和专项缺口在[预检报告](security-precheck.md)登记。

按 [README](../README.md#课末安全预检)运行隔离权限对照和 `make check-security`。权限对照可复验匿名五接口 `401/1100`、跨班讲义与缺失同构、B 班检索 A 班关键词为 0 条。扫描复验核对各资产范围、漏洞库时间、退出状态和实际计数。每条复验记录执行者、机器环境、候选版本、手段、对象、判据、实际结果和与原结论的差异。

## 冻结制品的本机复查

2026-12-03，使用冻结候选 `6503c13` 的两份 arm64 归档，在禁用网络的扫描容器中对每个制品重新检查漏洞与秘密。分别核对归档内 OCI 索引摘要（应用 `dc316eca…79379`、MCP `e8940290…a9c25`）、配置摘要与镜像修订标签，三者均对应[冻结清单](candidate-checklist.md#6503c13-已冻结)。沿用仓库固定的 Trivy 镜像，漏洞库更新于 2026-12-02 19:16:36 UTC。

| 制品 | 结果 | 本机 JSON 报告 SHA-256 |
| --- | --- | --- |
| 应用 | High 0、Critical 0、秘密 0；Medium 1 | `3265c99ca571f1dc54bb4eecd5ff5c4dd7a494a34abb580b25b99e3a2cf62e43` |
| MCP | High 0、Critical 0、秘密 0；Medium 1 | `221ab80da649b433c729c4b3fec325e7016eec4b85d594bc7c1451ca0f076f70` |

两个 Medium 均为扫描器报告的 zlib 1.3.2-r1（CVE-2026-4738），其修复版本列为 1.4-r0。按现行 High/Critical 与秘密判据，两制品通过。运维在下次基础镜像更新时核对 zlib 并重新扫描。原始结果位于本机 `reports/freeze-6503c13/review-assets/`。本轮在已有验收主机扫描归档，4.1 要求的另一成员在其机器上的冷启动仍待执行。

## 冻结提交在 GitHub 托管 Linux 上的冷启动与防御检查

2026-12-03，独立 AI 验收员 A 只读核对 GitHub Actions 的 push 运行、作业步骤、原始日志及冻结提交内的测试。运行 #444 对应主干 `6503c138d4c28fb5bc522129bbc2fe189c0d89f0`。设置作业日志显示 Hosted Compute Agent、Ubuntu 24.04.5、镜像 ubuntu-24.04；uv 与 Python 选择 x86_64 Linux。这台远端托管运行器提供了独立于本机 Apple Silicon 的机器和架构证据。[主干工作流](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552) · [冻结工作流定义](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/.github/workflows/skeleton-check.yml)

| 检查 | 远端作业、步骤与实际结果 | 本机 arm64 对照 |
| --- | --- | --- |
| 冷启动及源码身份 | `Build candidate images` 第 4 步从冻结提交构建应用和 MCP。日志在 01:56:49 UTC 记录新建 MySQL、Qdrant 数据卷，在 01:57:10 UTC 输出 source_revision、running_revision 均为完整冻结提交，/live、/health 均为 200。Linux 的应用镜像 ID 为 `47d4f4fd…32149c0`，MCP 为 `fa624e62…9cc3fd5`。步骤和作业均成功。[候选构建日志](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552/job/143944160880#step:4:1) | 本机同提交、另外构建的 arm64 应用 `dc316eca…79379` 和 MCP `e8940290…a9c25`。正式九服务和双探针实测见[本机冻结记录](delivery-runtime.md#6503c13-主干候选复验)。 |
| 正常登录的 Cookie 属性 | `make check` 第 7 步运行仓库门禁，集成及教学浏览器合计 19 项通过，耗时 685.43 秒。冻结提交的冷启动用例调用认证回归，正常登录响应 200，断言 Set-Cookie 含 Secure、HttpOnly、SameSite=Strict、Path=/ 且无 Domain。[仓库门禁日志](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552/job/143938279105#step:7:1) · [认证断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/auth_runtime.py#L182-L190) | 隔离空卷上的正常教师 HTTP 登录 200。实际响应满足全部属性及 __Host- 前缀。 |
| 合法配置动作的令牌与更新 | `make check-security` 第 4 步限定 security_precheck，实际结果 1 项通过，13 项未选择，耗时 63.66 秒。冻结脚本核对正常签发 200、Cache-Control 为 no-store、令牌未进入响应头；同一脚本还核对教师正常更新模板后修订为 2。第 5 步的独立安全门禁另记录日志与两份镜像归档秘密命中均为 0。[安全作业日志](https://github.com/WafoeX/CampusClaw-Team/actions/runs/47013855552/job/143938278800#step:4:1) · [模板更新断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/security_precheck_runtime.py#L235-L251) · [令牌签发断言](https://github.com/WafoeX/CampusClaw-Team/blob/6503c138d4c28fb5bc522129bbc2fe189c0d89f0/tests/integration/security_precheck_runtime.py#L320-L324) | 合成教师取得令牌 200，响应头不含令牌且禁用缓存。执行模板创建 201，专用数据库中的令牌数为 0 → 1 → 0；同轮 app 日志中四项已知敏感值命中为 0。[本机原始操作与范围](review-04.md) |

**技术结论。** 同一冻结源码已在另一台 x86_64 Linux 托管运行器冷启动；两种架构的正常登录 Cookie 属性、配置令牌响应均符合原判据。远端 pytest 的安静模式只输出用例合计，子断言由已执行用例与该提交源码对应；远端构建和集成检查使用不同作业。此记录不能证明 GitHub 运行了本机 arm64 镜像、复现了本机单次 SQL 或令牌行数观测，也没有第二位成员的课堂走查及签名。2026-12-03 本次核对没有重新触发 CI 或运行攻击测试。早期 `4aa4953`、`1110729` 的预检和收尾结论保持各自版本归属。

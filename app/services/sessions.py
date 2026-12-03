"""私有会话与轮次事务契约；受理、证据和条件提交可由SSE宿主复用。"""

import re
import time
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid4, uuid5

from app.services.ai_contracts import (
    DEFAULT_ROLE,
    bad,
    clean_text,
    conflict,
    fingerprint,
    identifier,
)
from app.services.answer_validation import (
    NO_EVIDENCE,
    assemble_evidence,
    validate_claims,
)
from app.services.materials import missing, unavailable
from app.services.operation_audit import append_audit
from app.services.skills import NO_EVIDENCE as NO_GUIDANCE_EVIDENCE
from app.services.skills import hint_catalog, render_selection, select_skill
from app.services.tool_connectors import references

KEY = re.compile(rb"[A-Za-z0-9_-]{1,64}")


def request_input(payload):
    if (
        not isinstance(payload, dict)
        or payload.keys()
        - {
            "question",
            "chapter_scope",
            "retrieval_mode",
            "selected_tools",
            "practice_context",
        }
        or "question" not in payload
    ):
        raise bad()
    question = clean_text(payload["question"], 500)
    if len(question) < 2:
        raise bad("请输入2至500个码点的问题")
    chapter = payload.get("chapter_scope")
    if "chapter_scope" in payload and chapter != "uncategorized":
        identifier(chapter)
    mode = payload.get("retrieval_mode", "keyword")
    if not isinstance(mode, str) or mode not in ("keyword", "vector", "hybrid"):
        raise bad()
    normalized = {
        "question": question,
        "chapter_scope": chapter,
        "retrieval_mode": mode,
    }
    selected = references(payload.get("selected_tools", []))
    if len(selected) > 3:
        raise bad("本轮最多选择三个工具")
    if selected:
        normalized["selected_tools"] = selected
    return normalized


def session_view(row):
    return {key: row[key] for key in ("id", "assistant_id", "mode")} | {
        key: row[key].isoformat() + "Z"
        for key in ("created_at", "updated_at", "expires_at")
    }


def valid_key(key):
    if not isinstance(key, bytes) or not KEY.fullmatch(key):
        raise bad("请使用有效的幂等标识")


class SessionService:
    def __init__(
        self,
        ai_apps,
        retrieval,
        tool_connectors=None,
        unit_practice=None,
        *,
        on_skill_result=None,
    ):
        self.ai = ai_apps
        self.repository = ai_apps.repository
        self.retrieval = retrieval
        self.tool_connectors = tool_connectors
        self.unit_practice = unit_practice
        self.on_skill_result = on_skill_result

    def _observe_skill(self, ticket, request_id, status, now, duration_ms):
        skill = ticket["selected_skill"]
        if skill is None or request_id is None or self.on_skill_result is None:
            return
        self.on_skill_result(
            skill_id=skill["id"],
            request_id=request_id,
            status=status,
            completed_at=now.isoformat() + "Z",
            duration_ms=duration_ms,
        )

    def issue_practice(self, identity, cookie, session_id, key):
        valid_key(key)
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                session = self._session(connection, identity, session_id)
                if session["mode"] != "material_qa":
                    raise bad("当前会话模式不支持单位练习")
                if self.unit_practice is None:
                    raise unavailable()
                return self.unit_practice.issue(identity, session_id, key)
        except self.ai.database_error:
            raise unavailable() from None

    def _session(self, connection, identity, session_id):
        row = self.repository.lock_session(connection, identity, session_id)
        if row is None or row["expires_at"] <= self.ai.clock():
            raise missing()
        return row

    def _expiry(self):
        if self.ai.expires_at is None or self.ai.expires_at <= self.ai.clock():
            raise unavailable()
        return self.ai.expires_at

    def create(self, identity, cookie, payload, key):
        valid_key(key)
        if not isinstance(payload, dict) or payload.keys() != {"assistant_id", "mode"}:
            raise bad()
        identifier(payload["assistant_id"])
        if not isinstance(payload["mode"], str) or payload["mode"] not in (
            "material_qa",
            "problem_guidance",
        ):
            raise bad()
        resource_id = str(
            uuid5(
                NAMESPACE_URL,
                "campusclaw-session:"
                + identity.class_id
                + ":"
                + identity.subject_id
                + ":"
                + key.decode(),
            )
        )
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                prior = self.repository.lock_session(connection, identity, resource_id)
                if prior is not None:
                    if prior["expires_at"] <= self.ai.clock() or any(
                        prior[k] != payload[k] for k in payload
                    ):
                        raise conflict()
                    return session_view(prior), True
                expires = self._expiry()
                self.ai._configuration(
                    connection,
                    identity,
                    "assistant",
                    payload["assistant_id"],
                    teacher=False,
                )
                now = self.ai.clock()
                row = dict(
                    id=resource_id,
                    class_id=identity.class_id,
                    owner_id=identity.subject_id,
                    assistant_id=payload["assistant_id"],
                    mode=payload["mode"],
                    created_at=now,
                    updated_at=now,
                    expires_at=expires,
                )
                self.repository.insert_session(connection, row)
                return session_view(row), False
        except self.ai.database_error:
            raise unavailable() from None

    def create_for_builtin(self, identity, cookie, builtin_key, key):
        """为专用内置技能选择只绑定该技能的当前助手，避免后续追问改变选路。"""
        valid_key(key)
        if builtin_key != "mistake_explanation":
            raise bad()
        resource_id = str(
            uuid5(
                NAMESPACE_URL,
                "campusclaw-session:"
                + identity.class_id
                + ":"
                + identity.subject_id
                + ":"
                + key.decode(),
            )
        )
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                prior = self.repository.lock_session(connection, identity, resource_id)
                if prior is not None:
                    if (
                        prior["expires_at"] <= self.ai.clock()
                        or prior["mode"] != "problem_guidance"
                    ):
                        raise conflict()
                    _, _, skills = self._configuration(connection, identity, prior)
                    if len(skills) != 1 or skills[0]["builtin_key"] != builtin_key:
                        raise conflict("讲解助手配置已变化，请重新发起")
                    return session_view(prior), True
                expires = self._expiry()
                assistant_id = None
                for candidate in self.repository.enabled_assistant_ids(
                    connection, identity.class_id
                ):
                    provisional = {
                        "assistant_id": candidate,
                        "mode": "problem_guidance",
                    }
                    _, _, skills = self._configuration(
                        connection, identity, provisional
                    )
                    if len(skills) == 1 and skills[0]["builtin_key"] == builtin_key:
                        assistant_id = candidate
                        break
                if assistant_id is None:
                    raise conflict("尚未配置可用的错题讲解助手")
                now = self.ai.clock()
                row = dict(
                    id=resource_id,
                    class_id=identity.class_id,
                    owner_id=identity.subject_id,
                    assistant_id=assistant_id,
                    mode="problem_guidance",
                    created_at=now,
                    updated_at=now,
                    expires_at=expires,
                )
                self.repository.insert_session(connection, row)
                return session_view(row), False
        except self.ai.database_error:
            raise unavailable() from None

    def list(self, identity, cookie, page, size):
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                rows, total = self.repository.list_sessions(
                    connection, identity, self.ai.clock(), page, size
                )
                return {
                    "items": [session_view(row) for row in rows],
                    "total": total,
                    "page": page,
                    "page_size": size,
                }
        except self.ai.database_error:
            raise unavailable() from None

    def _sources(self, connection, identity, message_id):
        rows = self.repository.message_sources(connection, identity, message_id)
        safe = all(
            row["status"] == "available"
            and row["current_material_id"]
            and row["expires_at"] > self.ai.clock()
            for row in rows
        )
        return rows, safe

    def _message_available(self, connection, identity, message):
        if message["content_state"] != "available":
            return False
        target = (
            message
            if message["role"] == "assistant"
            else self.repository.completed_message(connection, message["operation_id"])
        )
        return target is None or self._sources(connection, identity, target["id"])[1]

    def read(self, identity, cookie, session_id, page=1, size=20):
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                session = self._session(connection, identity, session_id)
                rows, total = self.repository.session_messages(
                    connection, identity, session_id, self.ai.clock(), page, size
                )
                items = []
                for row in rows:
                    refs, safe = self._sources(connection, identity, row["id"])
                    safe = safe and self._message_available(connection, identity, row)
                    state = row["content_state"] if safe else "revoked"
                    own_feedback = (
                        self.repository.message_feedback(connection, row["id"])
                        if row["role"] == "assistant"
                        else None
                    )
                    from app.services.feedback import feedback_view

                    items.append(
                        dict(
                            id=row["id"],
                            role=row["role"],
                            content=row["content"] if state == "available" else None,
                            content_state=state,
                            operation_id=row["operation_id"],
                            feedback_chapter=self.repository.feedback_chapter(
                                connection, row["operation_id"], identity.class_id
                            )
                            if row["role"] == "assistant"
                            else None,
                            feedback=feedback_view(own_feedback)
                            if own_feedback is not None
                            and own_feedback["expires_at"] > self.ai.clock()
                            and safe
                            else None,
                            citations=[
                                {
                                    "number": ref["ordinal"],
                                    "status": ref["status"]
                                    if ref["current_material_id"]
                                    else "deleted",
                                }
                                for ref in refs
                            ],
                            created_at=row["created_at"].isoformat() + "Z",
                        )
                    )
                response = session_view(session) | {
                    "messages": items,
                    "total": total,
                    "page": page,
                    "page_size": size,
                }
                if self.tool_connectors is not None and self.tool_connectors.directory:
                    _, _, skills = self._configuration(connection, identity, session)
                    refs = sorted(
                        {
                            ref
                            for skill in skills
                            if skill["enabled"]
                            for ref in skill["definition"]["tools"]
                            if ref != "knowledge_search"
                        }
                    )
                    options = self.tool_connectors.candidates(
                        connection,
                        identity,
                        refs,
                        session["mode"],
                        practice=self.unit_practice,
                    )
                    if options:
                        response["tool_options"] = [
                            {
                                "ref": ref,
                                "label": item["policy"].definition["description"],
                                "requires_practice": item["row"]["name"]
                                == "unit_convert",
                            }
                            for ref, item in options.items()
                        ]
                return response
        except self.ai.database_error:
            raise unavailable() from None

    def _configuration(self, connection, identity, session):
        row = self.ai._configuration(
            connection, identity, "assistant", session["assistant_id"], teacher=True
        )
        enabled = row["enabled"]
        skills = (
            self.repository.bound_skills(
                connection, identity.class_id, row["id"], row["revision"]
            )
            if enabled
            else []
        )
        configuration = self.ai.model_configuration | {
            "app_key": session["mode"],
            "assistant_id": row["id"],
            "assistant_revision": row["revision"],
            "assistant_enabled": enabled,
            "material_ids": row["material_ids"] if enabled else [],
            "skills": [
                {
                    "id": skill["id"],
                    "revision": skill["revision"],
                    "builtin_key": skill["builtin_key"],
                }
                for skill in skills
            ],
            "prompt_version": "private-sessions-v2",
        }
        return (
            configuration,
            row["prompt"] or DEFAULT_ROLE if enabled else DEFAULT_ROLE,
            skills,
        )

    def _prior(self, connection, identity, session, key, normalized):
        now = self.ai.clock()
        prior = self.repository.lock_session_operation(
            connection, identity, session["id"], key=key
        )
        if prior is not None:
            if (
                prior["fingerprint"] != fingerprint(normalized)
                or prior["expires_at"] <= now
            ):
                raise conflict()
            if prior["status"] == "succeeded":
                message = self.repository.completed_message(connection, prior["id"])
                if (
                    message is None
                    or message["content_state"] != "available"
                    or not self._sources(connection, identity, message["id"])[1]
                ):
                    raise conflict("历史来源已变化，请查看脱敏历史")
                run = self.repository.current_attempt(
                    connection, prior["id"], prior["attempt_count"]
                )
                refs, _ = self._sources(connection, identity, message["id"])
                return prior, {
                    "replayed": True,
                    "message_id": message["id"],
                    "text": message["content"],
                    "citations": [ref["ordinal"] for ref in refs],
                    "run_id": run["id"],
                }
            if prior["status"] == "revoked" or prior["attempt_count"] >= 3:
                raise conflict("已达尝试上限或来源不可用，请查看本人记录")
        for active in self.repository.active_session_operations(
            connection, identity, session["id"]
        ):
            if active["lease_expires_at"] > now:
                raise conflict("本会话仍在执行，请稍后回读")
            run = self.repository.current_attempt(
                connection, active["id"], active["attempt_count"]
            )
            self.repository.finish_attempt(
                connection,
                {"operation_id": active["id"], "run_id": run["id"]},
                status="interrupted",
                error_code=1500,
                now=now,
            )
        return prior, None

    def prepare(self, identity, cookie, session_id, key, payload, *, deadline=None):
        """内部宿主入口，检索前由宿主申请容量；不向HTTP暴露未经校验的成功写入。"""
        valid_key(key)
        normalized = request_input(payload)
        identifier(session_id)
        if "practice_context" in payload:
            if self.unit_practice is None:
                raise bad("当前环境未启用单位练习")
            normalized["unit_practice"] = self.unit_practice.verify(
                identity,
                session_id,
                key,
                normalized["question"],
                payload["practice_context"],
            )
        deadline = deadline or time.monotonic() + 35
        try:
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                session = self._session(connection, identity, session_id)
                _, replay = self._prior(connection, identity, session, key, normalized)
                if replay:
                    return replay
                if "unit_practice" in normalized:
                    if session["mode"] != "material_qa":
                        raise bad("当前会话模式不支持单位练习")
                    self.unit_practice.check_expiry(normalized["unit_practice"])
                self._expiry()
                configuration, prompt, skills = self._configuration(
                    connection, identity, session
                )
            scoped = self.retrieval.for_materials(configuration["material_ids"])
            # 空绑定仍校验身份和章节，不请求向量或模型，也不退化至全班。
            if configuration["material_ids"]:
                result = scoped.search(
                    identity,
                    cookie,
                    normalized["question"],
                    normalized["retrieval_mode"],
                    normalized["chapter_scope"],
                    deadline=deadline,
                )
                evidence = assemble_evidence(result["items"][:4])
            else:
                scoped.identity(identity, cookie)
                scoped.scope(identity, normalized["chapter_scope"])
                evidence = []
            if time.monotonic() >= deadline:
                raise unavailable()
            with self.repository.transaction() as connection:
                self.ai._actor(connection, identity, cookie)
                session = self._session(connection, identity, session_id)
                prior, replay = self._prior(
                    connection, identity, session, key, normalized
                )
                if replay:
                    return replay
                current, _, _ = self._configuration(connection, identity, session)
                if current != configuration or not self.repository.lock_evidence(
                    connection, identity.class_id, evidence
                ):
                    raise conflict()
                selected = (
                    skills[0]
                    if len(skills) == 1
                    and skills[0]["builtin_key"] == "mistake_explanation"
                    else select_skill(normalized["question"], skills)
                )
                requested_tools = normalized.get("selected_tools", [])
                bound = selected["definition"]["tools"] if selected else []
                candidates = (
                    self.tool_connectors.candidates(
                        connection,
                        identity,
                        [ref for ref in requested_tools if ref in bound],
                        session["mode"],
                        practice=normalized.get("unit_practice"),
                    )
                    if self.tool_connectors and evidence and requested_tools
                    else {}
                )
                now = self.ai.clock()
                expiry = min(
                    session["expires_at"],
                    self._expiry(),
                    prior["expires_at"] if prior else session["expires_at"],
                )
                operation_id = prior["id"] if prior else str(uuid4())
                attempt = prior["attempt_count"] + 1 if prior else 1
                token, run_id, message_id = str(uuid4()), str(uuid4()), str(uuid4())
                used = configuration | {
                    "skill": {"id": selected["id"], "revision": selected["revision"]}
                    if selected
                    else None
                }
                operation = dict(
                    id=operation_id,
                    class_id=identity.class_id,
                    owner_id=identity.subject_id,
                    session_id=session_id,
                    app_key=session["mode"],
                    operation_scope=session_id.encode(),
                    request_key=key,
                    fingerprint=fingerprint(normalized),
                    input_payload=normalized,
                    status="running",
                    attempt_count=attempt,
                    lease_token=token,
                    lease_expires_at=now + timedelta(seconds=35),
                    created_at=prior["created_at"] if prior else now,
                    updated_at=now,
                    expires_at=expiry,
                )
                run = dict(
                    id=run_id,
                    class_id=identity.class_id,
                    owner_id=identity.subject_id,
                    operation_id=operation_id,
                    attempt=attempt,
                    status="running",
                    configuration=used,
                    details=None,
                    created_at=now,
                    updated_at=now,
                    expires_at=expiry,
                )
                history = []
                for message in reversed(
                    self.repository.history(connection, identity, session_id, now)
                ):
                    if self._message_available(connection, identity, message):
                        history.append(
                            {
                                "role": message["role"],
                                "content": message["content"][:500],
                            }
                        )
                self.repository.insert_attempt(
                    connection, operation, run, new=prior is None
                )
                if prior is None:
                    self.repository.insert_user_message(
                        connection, operation, normalized["question"], str(uuid4())
                    )
                return dict(
                    replayed=False,
                    session_id=session_id,
                    operation_id=operation_id,
                    run_id=run_id,
                    message_id=message_id,
                    token=token,
                    expires_at=expiry,
                    configuration=configuration,
                    effective_prompt=prompt,
                    selected_skill=selected,
                    tool_candidates=candidates,
                    evidence=evidence,
                    history=history,
                    normalized=normalized,
                    attempt=attempt,
                    started=time.monotonic(),
                )
        except self.ai.database_error:
            raise unavailable() from None

    def _ticket(self, connection, identity, cookie, ticket):
        self.ai._actor(connection, identity, cookie)
        session = self._session(connection, identity, ticket["session_id"])
        row = self.repository.lock_session_operation(
            connection, identity, session["id"], operation_id=ticket["operation_id"]
        )
        if (
            row is None
            or row["status"] != "running"
            or row["lease_token"] != ticket["token"]
            or row["lease_expires_at"] <= self.ai.clock()
            or row["expires_at"] <= self.ai.clock()
        ):
            raise conflict()
        current, _, _ = self._configuration(connection, identity, session)
        if current != ticket["configuration"] or not self.repository.lock_evidence(
            connection, identity.class_id, ticket["evidence"]
        ):
            raise conflict()
        return row

    def recheck(self, identity, cookie, ticket):
        try:
            with self.repository.transaction() as connection:
                self._ticket(connection, identity, cookie, ticket)
            self.retrieval.for_materials(
                ticket["configuration"]["material_ids"]
            ).recheck(
                identity,
                cookie,
                ticket["evidence"],
                ticket["normalized"]["chapter_scope"],
            )
        except self.ai.database_error:
            raise unavailable() from None

    def finish(
        self,
        identity,
        cookie,
        ticket,
        payload,
        *,
        segments=None,
        tools=None,
        request_id=None,
        model_usage=(None, "unavailable"),
    ):
        """持久成功必须由本服务重验模型结构，不能相信调用方传入自由正文。"""
        steps = []
        if ticket["configuration"]["app_key"] == "problem_guidance":
            catalog = hint_catalog(
                ticket["selected_skill"],
                question=ticket["normalized"]["question"] if ticket["evidence"] else "",
                history=ticket.get("history", ()),
            )
            if not ticket["evidence"]:
                if payload is not None:
                    raise bad()
                text, cited = (
                    NO_GUIDANCE_EVIDENCE + "\n" + "\n".join(catalog.values()),
                    [],
                )
            else:
                expected = (
                    len(ticket["selected_skill"]["definition"]["steps"])
                    if ticket["selected_skill"]
                    else 1
                )
                if not isinstance(payload, list) or len(payload) != expected:
                    raise bad()
                used_hints = set()
                for index, value in enumerate(payload, 1):
                    step_text = render_selection(
                        value,
                        ticket["selected_skill"],
                        used=used_hints,
                        remaining_steps=expected - index,
                        catalog=catalog,
                    )
                    steps.append({"ordinal": index, "text": step_text})
                text, cited = "\n".join(step["text"] for step in steps), []
        elif ticket["evidence"]:
            text, cited = validate_claims(payload, ticket["evidence"])
            text = text or NO_EVIDENCE
        else:
            if payload is not None:
                raise bad()
            text, cited = NO_EVIDENCE, []
        if (
            segments is not None
            and ticket["evidence"]
            and ticket["configuration"]["app_key"] == "material_qa"
        ):
            if not isinstance(segments, list) or not 1 <= len(segments) <= 3:
                raise bad()
            steps = []
            for index, segment in enumerate(segments, 1):
                if not isinstance(segment, dict) or segment.keys() != {
                    "insufficient",
                    "claims",
                    "more",
                }:
                    raise bad()
                step_text, _ = validate_claims(
                    {
                        "insufficient": segment["insufficient"],
                        "claims": segment["claims"],
                    },
                    ticket["evidence"],
                )
                steps.append({"ordinal": index, "text": step_text or NO_EVIDENCE})
            if "\n".join(step["text"] for step in steps) != text:
                raise conflict()
        try:
            self.recheck(identity, cookie, ticket)
            with self.repository.transaction() as connection:
                row = self._ticket(connection, identity, cookie, ticket)
                now = self.ai.clock()
                self.repository.commit_message(
                    connection, identity, ticket, text, cited, now
                )
                duration_ms = round((time.monotonic() - ticket["started"]) * 1000)
                self.repository.finish_attempt(
                    connection,
                    ticket,
                    status="succeeded",
                    details={"text": text, "steps": steps}
                    | ({"tools": tools} if tools else {}),
                    duration_ms=duration_ms,
                    now=now,
                )
                skill = ticket["selected_skill"]
                if skill is not None:
                    tokens, usage_status = model_usage
                    if ticket["evidence"] and usage_status == "not_applicable":
                        usage_status = "unavailable"
                    append_audit(
                        self.repository,
                        connection,
                        identity,
                        now,
                        request_id,
                        "skill_execute",
                        "skill",
                        resource_id=skill["id"],
                        skill_id=skill["id"],
                        total_tokens=tokens,
                        usage_status=usage_status,
                        duration_ms=duration_ms,
                    )
                operation_id = row["id"]
        except self.ai.database_error:
            raise unavailable() from None
        self._observe_skill(ticket, request_id, "succeeded", now, duration_ms)
        return {
            "message_id": ticket["message_id"],
            "run_id": ticket["run_id"],
            "citations": cited,
            "operation_id": operation_id,
        }

    def abort(self, identity, ticket, *, code=1500, request_id=None, failed=False):
        if code not in (1000, 1100, 1200, 1300, 1400, 1500, 1501, 1600):
            code = 1500
        try:
            with self.repository.transaction() as connection:
                row = self.repository.lock_session_operation(
                    connection,
                    identity,
                    ticket["session_id"],
                    operation_id=ticket["operation_id"],
                )
                if (
                    row is None
                    or row["status"] != "running"
                    or row["lease_token"] != ticket["token"]
                ):
                    return
                now = self.ai.clock()
                duration_ms = round((time.monotonic() - ticket["started"]) * 1000)
                self.repository.finish_attempt(
                    connection,
                    ticket,
                    status="interrupted",
                    error_code=code,
                    duration_ms=duration_ms,
                    now=now,
                )
        except self.ai.database_error:
            raise unavailable() from None
        self._observe_skill(
            ticket, request_id, "failed" if failed else "interrupted", now, duration_ms
        )

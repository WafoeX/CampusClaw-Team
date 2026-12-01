"""严格读取环境配置，不提供隐式秘密或公网绑定。"""

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit


def private_path(path, *, directory=False):
    path = Path(path)
    info = path.lstat()
    if (
        path.is_symlink()
        or (not path.is_dir() if directory else not path.is_file())
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
    ):
        raise ValueError("私有文件或目录权限不符合要求")
    return path


@dataclass(frozen=True)
class Config:
    origin: str
    directory: Path
    owner: str
    receiver_token: str = field(repr=False)
    panel_password: str = field(repr=False)

    @property
    def instance(self):
        # 非秘密实例标识，避免端口已被另一目录的同类服务占用时误报启动成功。
        return hashlib.sha256(str(self.directory.resolve()).encode()).hexdigest()[:16]

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        try:
            origin = env["ALERT_PANEL_URL"]
            parts = urlsplit(origin)
            if (
                parts.scheme != "https"
                or parts.hostname not in {"localhost", "127.0.0.1"}
                or parts.username
                or parts.password
                or parts.path
                or parts.query
                or parts.fragment
                or not parts.port
            ):
                raise ValueError
            token = env["ALERT_RECEIVER_TOKEN"]
            password = env["ALERT_PANEL_PASSWORD"]
            if (
                any(
                    not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", secret)
                    for secret in (token, password)
                )
                or token == password
            ):
                raise ValueError
            owner = env["ALERT_OWNER"]
            if not owner.strip() or len(owner) > 80 or any(ord(c) < 32 for c in owner):
                raise ValueError
            directory = private_path(env["ALERT_DATA_DIR"], directory=True)
            return cls(origin, directory, owner, token, password)
        except (KeyError, ValueError, OSError):
            raise ValueError("告警服务配置缺失或无效，请核对私有配置") from None

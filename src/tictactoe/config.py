from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None


@dataclass(frozen=True)
class VerifyConfig:
    size: int = 15
    win_length: int = 5
    seed: int = 7
    games: int = 4
    minimax_depth: int = 2
    guarded_depth: int = 1
    candidate_limit: int = 10
    random_games: int = 4
    output: Path = Path("results/raw/stage1/verify_3x3.json")


# Ep chuoi gia tri trong TOML sang str, bool, int hoac float
def _parse_toml_scalar(raw: str) -> Any:
    value = raw.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    lower = value.lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    if re.fullmatch(r"[+-]?\d+\.\d*", value):
        return float(value)
    raise ValueError(f"Gia tri TOML khong hop le: {raw!r}")


# Doc noi dung TOML don gian thanh dict khi khong co tomllib
def _parse_simple_toml(text: str) -> dict[str, Any]:
    root: dict[str, Any] = {}
    current = root
    for line in text.splitlines():
        cleaned = line.split("#", 1)[0].strip()
        if not cleaned:
            continue
        if cleaned.startswith("[") and cleaned.endswith("]"):
            section = cleaned[1:-1].strip()
            current = root.setdefault(section, {})
            continue
        if "=" not in cleaned:
            raise ValueError(f"Dong TOML khong hop le: {line!r}")
        key, raw_value = cleaned.split("=", 1)
        current[key.strip()] = _parse_toml_scalar(raw_value)
    return root


# Doc file TOML tu duong dan va tra ve dict
def load_toml(path: Path | str) -> dict[str, Any]:
    file_path = Path(path)
    raw_bytes = file_path.read_bytes()
    if tomllib is not None:
        return tomllib.loads(raw_bytes.decode("utf-8"))
    return _parse_simple_toml(raw_bytes.decode("utf-8"))


# Tao VerifyConfig tu file TOML hoac dung mac dinh neu path la None
def load_verify_config(path: Path | str | None = None) -> VerifyConfig:
    if path is None:
        return VerifyConfig()
    data = load_toml(path)
    rules = data.get("rules", {})
    verify = data.get("verify", {})
    defaults = VerifyConfig()
    return VerifyConfig(
        size=int(rules.get("size", defaults.size)),
        win_length=int(rules.get("win_length", defaults.win_length)),
        seed=int(verify.get("seed", defaults.seed)),
        games=int(verify.get("games", defaults.games)),
        minimax_depth=int(verify.get("minimax_depth", defaults.minimax_depth)),
        guarded_depth=int(verify.get("guarded_depth", defaults.guarded_depth)),
        candidate_limit=int(verify.get("candidate_limit", defaults.candidate_limit)),
        random_games=int(verify.get("random_games", defaults.random_games)),
        output=Path(verify.get("output", str(defaults.output))),
    )

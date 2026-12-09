import json
import threading
from pathlib import Path
from typing import Any

_LOCK = threading.Lock()


def carregar_estado(caminho: Path) -> dict[str, Any]:
    if not caminho.exists():
        return {"erp": {}, "portal": {}}
    with caminho.open("r", encoding="utf-8") as f:
        return json.load(f)


def salvar_estado(caminho: Path, estado: dict[str, Any]) -> None:
    with _LOCK:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with caminho.open("w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=2)


def limpar_estado(caminho: Path) -> None:
    if caminho.exists():
        caminho.unlink()
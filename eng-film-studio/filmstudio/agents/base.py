"""Agent base class. Every agent reads JSON inputs from the project and writes one JSON output."""
from __future__ import annotations

from ..project import Project


class Agent:
    name = "agent"
    stage = ""          # project stage key
    output = ""         # JSON file name written into project/work/

    def __init__(self, project: Project):
        self.p = project
        self.brief = project.brief

    def run(self) -> dict:  # pragma: no cover - interface
        raise NotImplementedError

    def execute(self, force: bool = False) -> dict:
        if not force and self.p.stage_done(self.stage):
            data = self.p.read_json(self.output) if self.output else {}
            self.p.log(f"{self.name}: önceki sonuç kullanılıyor (resume)")
            return data or {}
        self.p.stage(self.stage, "running")
        self.p.log(f"{self.name} çalışıyor…")
        try:
            data = self.run()
        except Exception as e:  # noqa: BLE001 - recorded and re-raised for the orchestrator
            self.p.stage(self.stage, "failed", str(e)[:500])
            self.p.log(f"{self.name} hata: {e}", "error")
            raise
        if self.output:
            data = {"agent": self.name, **data}
            self.p.write_json(self.output, data)
        self.p.stage(self.stage, "done")
        return data

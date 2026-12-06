"""Orchestrator: runs the agents in order, resumable from the first unfinished stage."""
from __future__ import annotations

import traceback

from .agents.planning import (CreativeDirectorAgent, HardwareAgent, PromptDesignerAgent, ResearchAgent,
                              ScreenwriterAgent, StoryboardAgent, VisualIdentityAgent)
from .agents.production import (AudioAgent, EditorAgent, FinalQCAgent, ReportsAgent, SceneQCAgent,
                                SocialMediaAgent, VideoGenerationAgent)
from .config import ensure_dirs
from .project import STAGES, Brief, Project, create_project

AGENTS = [HardwareAgent, ResearchAgent, CreativeDirectorAgent, ScreenwriterAgent, StoryboardAgent,
          VisualIdentityAgent, PromptDesignerAgent, VideoGenerationAgent, SceneQCAgent, AudioAgent, EditorAgent,
          FinalQCAgent, SocialMediaAgent, ReportsAgent]
assert [a.stage for a in AGENTS] == [k for k, _ in STAGES]


def run(project: Project, redo_from: str | None = None) -> str:
    """Run (or resume) a project. `redo_from` re-runs that stage and everything after it."""
    ensure_dirs()
    force = False
    project.state["status"] = "running"
    project.save()
    try:
        for cls in AGENTS:
            if redo_from and cls.stage == redo_from:
                force = True
            cls(project).execute(force=force)
    except Exception as e:  # noqa: BLE001
        project.state["status"] = "failed"
        project.state["error"] = f"{type(e).__name__}: {e}"
        project.log(traceback.format_exc()[-1500:], "error")
        project.save()
        return "failed"
    q = project.read_json("final_qc") or {}
    project.state["status"] = "done"
    project.state["quality_status"] = q.get("status")
    project.save()
    project.log(f"TAMAMLANDI - kalite durumu: {q.get('status')} - çıktı: {project.out}")
    return "done"


def create_and_run(brief: Brief) -> Project:
    ensure_dirs()
    p = create_project(brief)
    run(p)
    return p

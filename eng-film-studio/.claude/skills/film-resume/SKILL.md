---
name: film-resume
description: Resume a failed or interrupted ENG AI Film Studio project from its first unfinished stage.
---
# /film-resume
Run `filmstudio list` to find the project, then `filmstudio resume <project_id>`. Read the error in state.json if it fails
again, fix the cause (missing FFmpeg, voice download, provider), and resume. Never loop more than twice on the same error.

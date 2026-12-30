#!/bin/bash
# agent.sh WORKDIR "TASK": let a coding agent write or change a Blender scene with the nano-code2video skill.
# Codex reads the key from the environment (CODEX_API_KEY, or the env_key of your own provider). MODEL and EFFORT choose the model.
set -e; ROOT="$(cd "$(dirname "$0")/.." && pwd)"; W=${1:?usage: agent.sh WORKDIR TASK}; TASK=${2:?usage: agent.sh WORKDIR TASK}
[ -d "$ROOT/third_party/nanolize" ] || git clone -q --depth 1 https://github.com/NVlabs/nanolize "$ROOT/third_party/nanolize"
mkdir -p "$W"; cd "$W"; [ -d skill ] || cp -R "$ROOT/third_party/nanolize/nano-code2video/skill" skill
exec codex exec --skip-git-repo-check -s "${SANDBOX:-workspace-write}" -m "${MODEL:-gpt-6.3-astra}" -c model_reasoning_effort="\"${EFFORT:-xhigh}\"" "$TASK"

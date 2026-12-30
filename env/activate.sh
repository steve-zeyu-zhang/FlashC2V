# source env/activate.sh: put Blender and the base environment on the PATH.
FLASHC2V_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export FLASHC2V_ROOT PATH="$FLASHC2V_ROOT/envs/base/bin:$FLASHC2V_ROOT/tools/blender:$PATH"
export PYTORCH_ALLOC_CONF=expandable_segments:True

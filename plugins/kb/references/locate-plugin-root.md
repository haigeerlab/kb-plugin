# 定位插件根目录

依次使用 `CLAUDE_PLUGIN_ROOT`、`PLUGIN_ROOT`，再查询 Codex 或 Antigravity（`agy plugin list --json`）已安装且已启用的 `kb`，最后回退到 `~/.gemini/config/plugins/kb`。
以下片段可直接在 bash 中执行，成功后使用 `$ROOT`；不按当前目录或缓存版本猜测路径。
失败时原样转述中文原因。

```bash
ROOT="${CLAUDE_PLUGIN_ROOT}"
if [ -z "$ROOT" ] && [ -n "${PLUGIN_ROOT:-}" ] && [ -f "${PLUGIN_ROOT}/scripts/kb.py" ]; then
  ROOT="${PLUGIN_ROOT}"
fi
WHY="宿主没有把插件根目录代入命令，环境里也没有 CLAUDE_PLUGIN_ROOT 或 PLUGIN_ROOT"
AGY_DISABLED=0
AGY_CHECKED=0
_query_agy_kb() {
  AGY_CHECKED=1
  if ! command -v agy >/dev/null 2>&1; then
    WHY="${WHY}；也没有 agy 可查询"
  else
    LIST="$(agy plugin list --json 2>/dev/null)"; RC=$?
    ROOT="$(printf '%s' "$LIST" | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin)
except (TypeError, ValueError):
    sys.exit(3)
if not isinstance(plugins, list):
    sys.exit(3)
for plugin in plugins:
    if isinstance(plugin, dict) and plugin.get("name") == "kb":
        if plugin.get("enabled") is False:
            sys.exit(5)
        path = plugin.get("path")
        if plugin.get("enabled") and isinstance(path, str) and path:
            print(path)
            sys.exit(0)
sys.exit(4)
')"
    case $? in
      0) ;;
      4) WHY="${WHY}；agy plugin list 没有列出已启用且带路径的 kb" ;;
      5) WHY="${WHY}；agy 中 kb 已禁用"; AGY_DISABLED=1 ;;
      *) WHY="${WHY}；agy plugin list 查询失败（退出码 ${RC}）或输出无法解析" ;;
    esac
  fi
  if [ -z "$ROOT" ] && [ "$AGY_DISABLED" -eq 0 ]; then
    AGY_DEFAULT="${HOME:-}/.gemini/config/plugins/kb"
    if [ -n "${HOME:-}" ] && [ -f "$AGY_DEFAULT/scripts/kb.py" ]; then
      ROOT="$AGY_DEFAULT"
    else
      WHY="${WHY}；也未找到 ~/.gemini/config/plugins/kb/scripts/kb.py"
    fi
  fi
}
if [ -z "$ROOT" ] && [ -n "${ANTIGRAVITY_CONVERSATION_ID:-}${ANTIGRAVITY_LS_ADDRESS:-}" ]; then
  _query_agy_kb
fi
if [ -z "$ROOT" ] && [ "$AGY_DISABLED" -eq 0 ]; then
  if ! command -v codex >/dev/null 2>&1; then
    WHY="${WHY}；也没有 codex 可查询"
  else
    LIST="$(codex plugin list --available --json 2>/dev/null)"; RC=$?
    ROOT="$(printf '%s' "$LIST" | python3 -c '
import json, sys
try:
    plugins = json.load(sys.stdin).get("installed", [])
except (AttributeError, TypeError, ValueError):
    sys.exit(3)
for plugin in plugins:
    if isinstance(plugin, dict) and plugin.get("name") == "kb" and plugin.get("installed") and plugin.get("enabled"):
        source = plugin.get("source")
        path = source.get("path") if isinstance(source, dict) else None
        if isinstance(path, str) and path:
            print(path)
            sys.exit(0)
sys.exit(4)
')"
    case $? in
      0) ;;
      4) WHY="${WHY}；codex plugin list 没有列出已启用且带路径的 kb" ;;
      *) WHY="${WHY}；codex plugin list 查询失败（退出码 ${RC}）或输出无法解析" ;;
    esac
  fi
fi
if [ -z "$ROOT" ] && [ "$AGY_CHECKED" -eq 0 ] && [ "$AGY_DISABLED" -eq 0 ]; then
  _query_agy_kb
fi
[ -n "$ROOT" ] || { echo "kb 无法定位插件根目录：${WHY}。这是定位失败，不代表插件未安装。" >&2; exit 2; }
[ -d "$ROOT" ] || { echo "kb 插件根目录不存在：${ROOT}（插件可能刚更新或被移除，重开会话后再试）。" >&2; exit 2; }
```

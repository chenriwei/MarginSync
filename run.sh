#!/usr/bin/env bash
# 默认只按书聚合笔记。需要同时导出思维导图时加 --with-mindmaps。
# 路径里 "Mobile Documents" 含空格、且 iCloud 容器名是 "iCloud~md~obsidian"，
# 必须整段用双引号包起来，否则 shell 会按空格拆 token，argparse 会报
# `unrecognized arguments: Documents/...`。
set -euo pipefail

OUT_DIR="/Users/bytedance/Library/Mobile Documents/iCloud~md~obsidian/Documents/陈日伟/09-MarginNote"

python3 mn_export_tool.py --by-book --out "$OUT_DIR" "$@"

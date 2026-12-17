#!/usr/bin/env bash
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/ofa"
cp ofa/tools.py "$work/ofa/"
(cd "$work" && graphify update .)
python -m ofa.graph "$work/graphify-out/graph.json"
python -c "from ofa.graph import route; assert route('озу') == (['calculator', 'get_server_status'], 'graph')"

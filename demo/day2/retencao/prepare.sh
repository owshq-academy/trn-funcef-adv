#!/bin/sh
# Copy the agent package into this project. `agentbricks deploy` uploads this folder only,
# so the code in demo/agent has to be inside it. Run this before `dev` and before `deploy`.
set -e
cd "$(dirname "$0")"
rm -rf agent
cp -R ../../agent agent
find agent -name __pycache__ -type d -prune -exec rm -rf {} +
echo "agent/ copied from demo/agent: $(ls agent/*.py | wc -l | tr -d ' ') files"

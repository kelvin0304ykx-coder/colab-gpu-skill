#!/usr/bin/env bash
# 在 WSL Ubuntu-24.04 里装或重装官方 Colab 命令行（带文件钥匙串）。只装本机工具，不开运行时、不花单元。
#   wsl -d Ubuntu-24.04 -- bash /mnt/c/path/to/colab-gpu-skill/skills/google-colab/scripts/install.sh
set -euo pipefail
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
if ! command -v uv >/dev/null 2>&1; then
  echo "[install.sh] WSL 里没有 uv。先问用户再装：curl -LsSf https://astral.sh/uv/install.sh | sh" >&2
  exit 1
fi
uv tool install --force --with keyrings.alt google-colab-cli 2>&1 | tail -5
echo "--- 版本"
PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring colab version
echo "--- 钥匙串（应为 PlaintextKeyring）"
PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring \
  "$HOME/.local/share/uv/tools/google-colab-cli/bin/python" -c "import keyring; print(keyring.get_keyring())"

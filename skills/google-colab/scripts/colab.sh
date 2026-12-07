#!/usr/bin/env bash
# 在 WSL 里跑官方 Colab 命令行。WSL 没有系统钥匙串，改用文件钥匙串，登录令牌才留得住。
# Windows 上一般不直接调它，用同目录的 colab.ps1；第一次登录或令牌失效时，请用户在终端里直接跑（路径换成你放这个仓库的位置）：
#   wsl -d Ubuntu-24.04 -- bash /mnt/c/path/to/colab-gpu-skill/skills/google-colab/scripts/colab.sh usage
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
export PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring
if ! command -v colab >/dev/null 2>&1; then
  echo "[colab.sh] WSL 里没有 colab 命令，先跑同目录的 install.sh" >&2
  exit 127
fi
exec colab "$@"

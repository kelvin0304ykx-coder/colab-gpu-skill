<#
从 PowerShell 调 WSL 里的官方 Colab 命令行。

  & .\skills\google-colab\scripts\colab.ps1 usage
  & ...\colab.ps1 new -s h3test --gpu A100 --high-mem
  & ...\colab.ps1 exec -s h3test -f C:\work\job.py --timeout 0
  & ...\colab.ps1 download -s h3test /content/out.mp4 C:\work\out.mp4

它做四件事：
  1. 带上文件钥匙串环境变量，在 Ubuntu-24.04 里跑 colab；
  2. 把参数里的 Windows 路径（C:\... E:\...）换成 /mnt/c/... /mnt/e/...，upload/download/exec -f 可以直接写 Windows 路径；
  3. 去掉每次都有的两行 WSL 提示（localhost 代理、fstab），按 UTF-8 读输出，退出码照原样返回；
  4. 参数原样传进 WSL（用 wsl --exec），带空格、中文、$ 的都不会被拆开或展开。

登录要在终端里交互，别用它：第一次登录请用户在终端里直接跑 colab.sh（见 colab.sh 开头的注释）。
不支持往 exec 里管道喂代码，写成 .py 文件用 -f。
#>
$ErrorActionPreference = 'Continue'

function ConvertTo-WslPath([string]$p) {
    if ($p -match '^([A-Za-z]):[\\/](.*)$') {
        return '/mnt/' + $Matches[1].ToLower() + '/' + ($Matches[2] -replace '\\', '/')
    }
    return $p
}

$wrapper = ConvertTo-WslPath (Join-Path $PSScriptRoot 'colab.sh')
$converted = @($args | ForEach-Object { ConvertTo-WslPath ([string]$_) })

$oldEnc = [Console]::OutputEncoding
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:WSL_UTF8 = '1'
# WSL prints a localhost-proxy warning and an fstab warning on every call; drop those lines only.
$noise = '^wsl: |/etc/fstab|l o c a l h o s t|^N/ec '
try {
    # --exec：参数原样交给 bash，不经过 WSL 的默认 shell。写成 -- 的话，参数里的 $HOME 之类会被展开（实测）。
    wsl.exe -d Ubuntu-24.04 --exec bash $wrapper @converted 2>&1 | ForEach-Object {
        $line = [string]$_
        if ($line -notmatch $noise) { $line }
    }
    $code = $LASTEXITCODE
} finally {
    [Console]::OutputEncoding = $oldEnc
}
exit $code

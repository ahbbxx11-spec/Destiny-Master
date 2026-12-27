#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if [[ ! -x ./venv/bin/python3 ]]; then
  print '请先按 README.md 创建项目虚拟环境并安装依赖。'
  read -r "?按回车键退出"
  exit 1
fi
if /usr/bin/curl --noproxy '*' --silent --fail --max-time 2 http://127.0.0.1:8716/api/health | /usr/bin/grep -q 'destiny-master'; then
  /usr/bin/open http://127.0.0.1:8716/
  exit 0
fi
print '正在启动本机工作台，请保持此窗口打开。'
exec ./venv/bin/python3 -B webapp/server.py --open

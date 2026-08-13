#!/bin/bash
# ============================================
# 🎭 AI 交互式戏剧 — 一键启动脚本
# 用法: ./start.sh
# ============================================

# 进入项目根目录
cd "$(dirname "$0")"

echo "🎭 AI 交互式戏剧启动中..."
echo ""

# 检查 .venv 是否存在，不存在则创建
if [ ! -d ".venv" ]; then
  echo "📦 首次运行，正在创建虚拟环境..."
  python3 -m venv .venv
fi

# 激活虚拟环境
source .venv/bin/activate

# 检查依赖是否安装
if ! python -c "import flask, flask_cors, requests, PIL" 2>/dev/null; then
  echo "📦 正在安装依赖..."
  pip install -q flask flask-cors requests pillow
fi

# 检查端口 5050 是否已被占用（说明服务器已在运行）
if lsof -i :5050 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "⚠️  端口 5050 已被占用，服务器可能已在运行！"
  echo "   直接打开浏览器访问: http://localhost:5050"
  open "http://localhost:5050"
  exit 0
fi

# 启动后端服务器（后台）
echo "🚀 正在启动后端服务器..."
cd backend
python server.py &
SERVER_PID=$!
cd ..

# 等待服务器就绪
echo "⏳ 等待服务器启动..."
for i in $(seq 1 15); do
  if curl -s -o /dev/null http://localhost:5050/ 2>/dev/null; then
    break
  fi
  sleep 1
done

# 打开浏览器
echo "🌐 正在打开浏览器..."
open "http://localhost:5050"

echo ""
echo "✅ 游戏已启动！"
echo "   地址: http://localhost:5050"
echo "   按 Ctrl+C 停止服务器"
echo ""

# 等待服务器进程（保持前台运行，Ctrl+C 可停止）
wait $SERVER_PID

#!/bin/bash
# ============================================
# 🎭 AI 交互式戏剧 — 一键启动（双击运行）
# macOS 双击 .command 文件会在终端中执行
# ============================================

# 进入项目根目录
cd "$(dirname "$0")"

echo ""
echo "🎭 =========================================="
echo "🎭   AI 交互式戏剧 — 启动中..."
echo "🎭 =========================================="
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
  echo "⚠️  服务器已在运行！"
  echo "   正在打开浏览器..."
  sleep 1
  open "http://localhost:5050"
  echo ""
  echo "✅ 游戏已就绪！关闭此窗口不会影响游戏。"
  read -n 1 -s -r -p "按任意键关闭窗口..."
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
for i in $(seq 1 20); do
  if curl -s -o /dev/null http://localhost:5050/ 2>/dev/null; then
    break
  fi
  sleep 1
done

# 打开浏览器
echo "🌐 正在打开浏览器..."
sleep 1
open "http://localhost:5050"

echo ""
echo "✅ 游戏已启动！"
echo "   地址: http://localhost:5050"
echo ""
echo "⚠️  重要：此窗口保持打开即可，关闭窗口会停止游戏。"
echo "   停止游戏：关闭此窗口，或运行 ./stop.sh"
echo ""
echo "（服务器日志如下：）"
echo "----------------------------------------------"
wait $SERVER_PID

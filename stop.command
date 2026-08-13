#!/bin/bash
# ============================================
# 🎭 AI 交互式戏剧 — 停止游戏（双击运行）
# ============================================

echo ""
echo "🛑 正在停止 AI 交互式戏剧服务器..."

# 找到并杀掉后端服务器进程
if lsof -i :5050 -sTCP:LISTEN >/dev/null 2>&1; then
  PID=$(lsof -ti :5050 -sTCP:LISTEN)
  kill $PID 2>/dev/null
  sleep 1
  echo "✅ 已停止服务器 (PID: $PID)"
else
  echo "ℹ️  服务器未在运行"
fi

echo ""
read -n 1 -s -r -p "按任意键关闭窗口..."

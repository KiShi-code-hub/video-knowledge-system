echo off
chcp 65001 >nul
title ===== 视频知识库 ===== 请勿关闭此窗口 =====
cls
echo.
echo    🎬 视频知识库
echo    ════════════════════════════════════════
echo.
echo    ⚠️  保持本窗口打开，服务持续运行
echo    🌐 浏览器访问: http://localhost:9000
echo    🛑 按 Ctrl+C 或关闭窗口停止服务
echo.
echo    ════════════════════════════════════════
echo    正在启动...
echo.

cd /d "%~dp0"
python -m streamlit run "%~dp0main_app.py" --server.port 9000 --server.headless true

pause
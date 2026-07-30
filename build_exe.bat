@echo off
chcp 65001 >nul
title 打包 VideoKnowledgeBase.exe
cls
echo.
echo  ========================================
echo   VideoKnowledgeBase 打包脚本
echo  ========================================
echo.
echo  打包需要 3-10 分钟，请耐心等待...
echo  输出目录: dist\VideoKnowledgeBase\
echo.

cd /d "%~dp0"

pyinstaller build.spec --clean --noconfirm

if exist "dist\VideoKnowledgeBase" (
    echo.
    echo  ========================================
    echo   打包成功！
    echo   输出: dist\VideoKnowledgeBase\
    echo.
    echo   使用方法:
    echo   1. 复制 dist\VideoKnowledgeBase 整个文件夹到任意电脑
    echo   2. 编辑其中 .env 填入你的 DeepSeek API Key  
    echo   3. 双击 VideoKnowledgeBase.exe
    echo   4. 浏览器会自动打开 http://localhost:9000
    echo  ========================================
) else (
    echo.
    echo  打包失败，请检查错误信息
)
echo.
pause
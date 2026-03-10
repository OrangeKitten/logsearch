@echo off
echo ========================================
echo Android Audio Log 分析系统
echo 添加防火墙规则
echo ========================================
echo.
echo 正在添加防火墙规则，允许端口 8000...
echo.

netsh advfirewall firewall add rule name="Android Audio Log Analyzer" dir=in action=allow protocol=TCP localport=8000

if %errorlevel% == 0 (
    echo.
    echo ✓ 防火墙规则添加成功！
    echo.
    echo 端口 8000 现在可以被局域网内的其他设备访问。
) else (
    echo.
    echo ✗ 添加防火墙规则失败！
    echo.
    echo 请确保：
    echo 1. 以管理员身份运行此脚本
    echo 2. Windows 防火墙已启用
)

echo.
echo 按任意键退出...
pause >nul

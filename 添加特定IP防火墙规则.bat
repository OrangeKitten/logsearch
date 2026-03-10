@echo off
echo ========================================
echo Android Audio Log 分析系统
echo 添加特定 IP 的防火墙规则
echo ========================================
echo.
echo 这个规则只允许特定的同事 IP 访问，而不是整个局域网。
echo.
echo 当前要添加的 IP: 10.41.236.8
echo.

REM 删除旧规则（如果存在）
netsh advfirewall firewall delete rule name="Android Audio Log Analyzer - Specific IP" >nul 2>&1

REM 添加新规则，只允许特定 IP
netsh advfirewall firewall add rule name="Android Audio Log Analyzer - Specific IP" dir=in action=allow protocol=TCP localport=8000 remoteip=10.41.236.8

if %errorlevel% == 0 (
    echo.
    echo ✓ 防火墙规则添加成功！
    echo.
    echo 只有 10.41.236.8 可以访问端口 8000
    echo 其他 IP 将被防火墙阻止
    echo.
    echo 如需添加更多 IP，请编辑此脚本，在 remoteip= 后添加，用逗号分隔
    echo 例如: remoteip=10.41.236.8,10.41.236.9,10.41.236.10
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

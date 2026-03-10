@echo off
echo ========================================
echo Android Audio Log 分析系统
echo 删除防火墙规则
echo ========================================
echo.
echo 正在删除防火墙规则...
echo.

REM 删除特定 IP 规则
netsh advfirewall firewall delete rule name="Android Audio Log Analyzer - Specific IP"

REM 删除全局规则（如果之前添加过）
netsh advfirewall firewall delete rule name="Android Audio Log Analyzer"

echo.
echo ✓ 防火墙规则已删除
echo.
echo 现在端口 8000 已被防火墙保护，外部无法访问
echo.
echo 按任意键退出...
pause >nul

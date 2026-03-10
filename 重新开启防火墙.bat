@echo off
echo ========================================
echo 重新开启 Windows 防火墙
echo ========================================
echo.

netsh advfirewall set allprofiles state on

if %errorlevel% == 0 (
    echo.
    echo ✓ 防火墙已重新开启
    echo.
    echo 系统安全性已恢复
) else (
    echo.
    echo ✗ 开启防火墙失败！
    echo 请以管理员身份运行此脚本
)

echo.
pause

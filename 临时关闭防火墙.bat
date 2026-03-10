@echo off
echo ========================================
echo 临时关闭 Windows 防火墙
echo （仅用于测试，记得测试完重新开启！）
echo ========================================
echo.
echo ⚠️  警告：关闭防火墙会降低系统安全性
echo     请仅在测试期间使用，完成后立即重新开启
echo.
pause
echo.

netsh advfirewall set allprofiles state off

if %errorlevel% == 0 (
    echo.
    echo ✓ 防火墙已关闭
    echo.
    echo 现在局域网内所有人都可以访问 http://10.41.233.9:8000
    echo.
    echo ⚠️  请记住：测试完后运行"重新开启防火墙.bat"
) else (
    echo.
    echo ✗ 关闭防火墙失败！
    echo 请以管理员身份运行此脚本
)

echo.
pause

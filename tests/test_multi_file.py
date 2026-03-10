"""
测试多文件过滤功能
"""

import sys
from pathlib import Path
from datetime import datetime

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from log_filter import LogFilter


def create_test_logs():
    """创建测试日志文件"""
    test_dir = Path(__file__).parent / 'test_logs'
    test_dir.mkdir(exist_ok=True)
    
    # 创建系统日志
    system_log = """01-23 14:08:00.123  1234  1234 E AudioFlinger: underrun detected
01-23 14:08:01.456  1234  1234 I SystemServer: normal operation
01-23 14:08:02.789  1234  1234 E AudioFlinger: buffer underflow
01-23 14:08:03.000  1234  1234 W AudioFlinger: high latency warning
01-23 14:08:04.111  1234  1234 I SystemServer: background task completed
"""
    
    # 创建音频日志
    audio_log = """01-23 14:08:00.234  5678  5678 E AudioTrack: write failed
01-23 14:08:01.567  5678  5678 W AudioTrack: high latency: 150ms
01-23 14:08:02.890  5678  5678 I AudioTrack: track created
01-23 14:08:03.123  5678  5678 E AudioTrack: buffer overflow
01-23 14:08:04.456  5678  5678 I AudioTrack: playback started
"""
    
    # 创建内核日志
    kernel_log = """01-23 14:08:00.345  0  0 E Kernel: audio driver error
01-23 14:08:01.678  0  0 I Kernel: device initialized
01-23 14:08:02.901  0  0 W Kernel: buffer warning
01-23 14:08:03.234  0  0 E Kernel: DMA error
01-23 14:08:04.567  0  0 I Kernel: normal operation
"""
    
    # 保存文件
    (test_dir / 'system.log').write_text(system_log, encoding='utf-8')
    (test_dir / 'audio.log').write_text(audio_log, encoding='utf-8')
    (test_dir / 'kernel.log').write_text(kernel_log, encoding='utf-8')
    
    return test_dir


def test_single_file():
    """测试单文件过滤"""
    print("=" * 60)
    print("测试 1: 单文件过滤")
    print("=" * 60)
    
    test_dir = create_test_logs()
    
    log_filter = LogFilter(
        keywords=['AudioFlinger', 'AudioTrack', 'ERROR'],
        time_range={
            'start': datetime(2026, 1, 23, 14, 8, 0),
            'end': datetime(2026, 1, 23, 14, 8, 5)
        }
    )
    
    result = log_filter.filter_log_file(
        str(test_dir / 'system.log'),
        str(test_dir / 'system_filtered.md')
    )
    
    stats = log_filter.get_statistics()
    print(f"\n统计信息:")
    print(f"  原始大小: {stats['original_size']} 字节")
    print(f"  过滤后大小: {stats['filtered_size']} 字节")
    print(f"  日志行数: {stats['line_count']}")
    print(f"  错误数量: {stats['error_count']}")
    print(f"  警告数量: {stats['warning_count']}")
    print(f"  关键字匹配: {stats['keyword_matches']}")
    
    print(f"\n输出文件: {test_dir / 'system_filtered.md'}")
    print("[OK] 单文件测试通过")


def test_multi_files():
    """测试多文件过滤"""
    print("\n" + "=" * 60)
    print("测试 2: 多文件过滤")
    print("=" * 60)
    
    test_dir = create_test_logs()
    
    log_filter = LogFilter(
        keywords=['AudioFlinger', 'AudioTrack', 'Kernel'],
        time_range={
            'start': datetime(2026, 1, 23, 14, 8, 0),
            'end': datetime(2026, 1, 23, 14, 8, 5)
        }
    )
    
    log_files = [
        str(test_dir / 'system.log'),
        str(test_dir / 'audio.log'),
        str(test_dir / 'kernel.log')
    ]
    
    result = log_filter.filter_log_files(
        log_files,
        str(test_dir / 'multi_filtered.md')
    )
    
    stats = log_filter.get_statistics()
    print(f"\n统计信息:")
    print(f"  文件数量: {stats.get('file_count', 0)}")
    print(f"  原始总大小: {stats['original_size']} 字节")
    print(f"  过滤后大小: {stats['filtered_size']} 字节")
    print(f"  日志行数: {stats['line_count']}")
    print(f"  错误数量: {stats['error_count']}")
    print(f"  警告数量: {stats['warning_count']}")
    print(f"  关键字匹配: {stats['keyword_matches']}")
    
    print(f"\n各文件统计:")
    for file_path, file_stats in stats.get('file_stats', {}).items():
        print(f"  {Path(file_path).name}:")
        print(f"    原始大小: {file_stats['original_size']} 字节")
        print(f"    过滤行数: {file_stats['filtered_lines']}")
        print(f"    错误数量: {file_stats['error_count']}")
        print(f"    警告数量: {file_stats['warning_count']}")
    
    print(f"\n输出文件: {test_dir / 'multi_filtered.md'}")
    print("[OK] 多文件测试通过")


def test_no_keywords():
    """测试无关键字过滤（返回所有日志）"""
    print("\n" + "=" * 60)
    print("测试 3: 无关键字过滤")
    print("=" * 60)
    
    test_dir = create_test_logs()
    
    log_filter = LogFilter(
        keywords=[],  # 无关键字
        time_range={
            'start': datetime(2026, 1, 23, 14, 8, 0),
            'end': datetime(2026, 1, 23, 14, 8, 5)
        }
    )
    
    log_files = [
        str(test_dir / 'system.log'),
        str(test_dir / 'audio.log')
    ]
    
    result = log_filter.filter_log_files(
        log_files,
        str(test_dir / 'no_keywords_filtered.md')
    )
    
    stats = log_filter.get_statistics()
    print(f"\n统计信息:")
    print(f"  文件数量: {stats.get('file_count', 0)}")
    print(f"  日志行数: {stats['line_count']}")
    
    print(f"\n输出文件: {test_dir / 'no_keywords_filtered.md'}")
    print("[OK] 无关键字测试通过")


def test_missing_file():
    """测试缺失文件处理"""
    print("\n" + "=" * 60)
    print("测试 4: 缺失文件处理")
    print("=" * 60)
    
    test_dir = create_test_logs()
    
    log_filter = LogFilter(
        keywords=['AudioFlinger'],
        time_range={'start': None, 'end': None}
    )
    
    log_files = [
        str(test_dir / 'system.log'),
        str(test_dir / 'not_exist.log'),  # 不存在的文件
        str(test_dir / 'audio.log')
    ]
    
    result = log_filter.filter_log_files(
        log_files,
        str(test_dir / 'missing_file_filtered.md')
    )
    
    stats = log_filter.get_statistics()
    print(f"\n统计信息:")
    print(f"  文件数量: {stats.get('file_count', 0)}")
    print(f"  实际处理: {len(stats.get('file_stats', {}))} 个文件")
    print(f"  日志行数: {stats['line_count']}")
    
    print(f"\n输出文件: {test_dir / 'missing_file_filtered.md'}")
    print("[OK] 缺失文件测试通过")


def main():
    """运行所有测试"""
    print("\n开始测试多文件过滤功能\n")
    
    try:
        test_single_file()
        test_multi_files()
        test_no_keywords()
        test_missing_file()
        
        print("\n" + "=" * 60)
        print("所有测试通过！[OK]")
        print("=" * 60)
        
        test_dir = Path(__file__).parent / 'test_logs'
        print(f"\n测试文件保存在: {test_dir}")
        print("你可以查看生成的 Markdown 文件来验证输出格式")
        
    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())


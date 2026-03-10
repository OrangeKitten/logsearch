"""
测试 API 端点脚本
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """测试健康检查"""
    print("=" * 60)
    print("测试 1: 健康检查")
    print("=" * 60)
    response = requests.get(f"{BASE_URL}/health")
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.json()}")
    print()

def test_templates():
    """测试模板列表"""
    print("=" * 60)
    print("测试 2: 获取模板列表")
    print("=" * 60)
    response = requests.get(f"{BASE_URL}/api/templates")
    print(f"状态码: {response.status_code}")
    data = response.json()
    print(f"模板数量: {len(data.get('templates', []))}")
    for tpl in data.get('templates', []):
        print(f"  - {tpl['display_name']}")
    print()

def test_analyze():
    """测试分析任务"""
    print("=" * 60)
    print("测试 3: 创建分析任务")
    print("=" * 60)

    # 准备测试数据
    files = {
        'log_files': ('test_log.txt', open('../test_log.txt', 'rb'), 'text/plain')
    }

    data = {
        'bug_id': 'TEST-API-001',
        'description': '音频播放时出现卡顿和爆音',
        'keywords': 'AudioFlinger, underrun',
        'template': '',
        'use_rag': 'false'
    }

    try:
        response = requests.post(f"{BASE_URL}/api/analyze", files=files, data=data)
        print(f"状态码: {response.status_code}")

        if response.status_code == 200:
            result = response.json()
            print(f"任务 ID: {result['task_id']}")
            print(f"状态: {result['status']}")
            print(f"消息: {result['message']}")

            # 获取任务详情
            print("\n获取任务详情...")
            task_response = requests.get(f"{BASE_URL}/api/tasks/{result['task_id']}")
            if task_response.status_code == 200:
                task = task_response.json()
                print(f"Bug ID: {task['bug_id']}")
                print(f"状态: {task['status']}")
                print(f"进度: {task['progress']}%")

                if task['status'] == 'completed':
                    print("\n✅ 分析成功完成！")
                    print(f"过滤日志: {task.get('filtered_log', 'N/A')}")
                    print(f"结果文件: {task.get('result_file', 'N/A')}")
                    if task.get('result'):
                        print(f"\n分析结果预览（前 200 字符）:")
                        print(task['result'][:200] + "...")
                elif task['status'] == 'failed':
                    print("\n❌ 分析失败！")
                    print(f"错误: {task.get('error', 'Unknown error')}")
                    if task.get('error_detail'):
                        print("\n详细错误:")
                        print(task['error_detail'])
        else:
            print(f"错误响应: {response.text}")

    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")

    finally:
        # 关闭文件
        files['log_files'][1].close()

    print()

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Android Audio Log 分析系统 - API 测试")
    print("=" * 60)
    print()

    test_health()
    test_templates()
    test_analyze()

    print("=" * 60)
    print("测试完成！")
    print("=" * 60)

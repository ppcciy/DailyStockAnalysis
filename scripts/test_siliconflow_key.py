# -*- coding: utf-8 -*-
"""
===================================
硅基流动 (SiliconFlow) API Key 测试脚本
===================================

用于测试硅基流动 API key 是否可用。

使用方法：
    python scripts/test_siliconflow_key.py                    # 使用默认配置测试
    python scripts/test_siliconflow_key.py --key sk-xxx       # 指定 API key
    python scripts/test_siliconflow_key.py --key-file path    # 从文件读取 key
    python scripts/test_siliconflow_key.py --model model-name # 指定测试模型

默认行为：
    - 优先从 key.txt 读取 API key
    - 其次从环境变量 LLM_SILICONFLOW_API_KEY 读取
    - 默认测试模型: deepseek-ai/DeepSeek-V3.2

"""
import os
import sys
import argparse
import time
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

if os.getenv("GITHUB_ACTIONS") != "true" and os.getenv("USE_PROXY", "false").lower() == "true":
    proxy_host = os.getenv("PROXY_HOST", "127.0.0.1")
    proxy_port = os.getenv("PROXY_PORT", "10809")
    proxy_url = f"http://{proxy_host}:{proxy_port}"
    os.environ["http_proxy"] = proxy_url
    os.environ["https_proxy"] = proxy_url


def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def print_section(title: str):
    print(f"\n--- {title} ---")


def load_api_key(args) -> str:
    if args.key:
        return args.key.strip()
    
    if args.key_file:
        key_path = Path(args.key_file)
        if key_path.exists():
            return key_path.read_text(encoding="utf-8").strip()
        print(f"  ✗ 密钥文件不存在: {key_path}")
        sys.exit(1)
    
    default_key_file = REPO_ROOT / "key.txt"
    if default_key_file.exists():
        return default_key_file.read_text(encoding="utf-8").strip()
    
    env_key = os.getenv("LLM_SILICONFLOW_API_KEY")
    if env_key:
        return env_key.strip()
    
    print("  ✗ 未找到 API key")
    print("    请通过以下方式之一提供：")
    print("      - 放在项目根目录 key.txt 文件中")
    print("      - 设置环境变量 LLM_SILICONFLOW_API_KEY")
    print("      - 使用 --key 参数指定")
    print("      - 使用 --key-file 参数指定文件路径")
    sys.exit(1)


def test_siliconflow_api(api_key: str, model: str, base_url: str):
    print_header("硅基流动 (SiliconFlow) API Key 测试")
    
    print_section("配置信息")
    print(f"  API Key: {api_key[:8]}...")
    print(f"  Base URL: {base_url}")
    print(f"  测试模型: {model}")
    
    print_section("网络连接测试")
    try:
        import socket
        socket.setdefaulttimeout(10)
        parsed = base_url.replace("https://", "").replace("http://", "").split("/")[0]
        host, _, port = parsed.partition(":")
        port = int(port) if port else 443
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        print(f"  ✓ 可以连接到 {host}:{port}")
    except Exception as e:
        print(f"  ✗ 网络连接失败: {e}")
        print(f"  提示: 如果在中国大陆，请检查网络连接或配置代理")
        return False
    
    print_section("requests 库检查")
    try:
        import requests
        print(f"  ✓ requests 已安装")
    except ImportError:
        print(f"  ✗ requests 未安装，正在尝试安装...")
        try:
            import subprocess
            subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "-q"])
            import requests
            print(f"  ✓ requests 安装成功")
        except Exception as e:
            print(f"  ✗ requests 安装失败: {e}")
            return False
    
    print_section("API 调用测试")
    print(f"  正在发送测试请求（超时: 60秒）...")
    
    start_time = time.time()
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是一个股票分析助手，回答简洁明了。"},
            {"role": "user", "content": "请用一个词回答：今天是星期几？"}
        ],
        "max_tokens": 10,
        "temperature": 0.7,
    }
    
    chat_url = f"{base_url}/chat/completions"
    
    try:
        response = requests.post(chat_url, headers=headers, json=payload, timeout=60)
        
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            try:
                data = response.json()
                
                if data.get("choices"):
                    message = data["choices"][0].get("message", {})
                    content = message.get("content", "").strip()
                    
                    print(f"\n  ✓ API 调用成功 (耗时: {elapsed:.2f}秒)")
                    print(f"  返回内容: {content}")
                    
                    if data.get("usage"):
                        usage = data["usage"]
                        print(f"  Token 用量:")
                        print(f"    Prompt: {usage.get('prompt_tokens', 'N/A')}")
                        print(f"    Completion: {usage.get('completion_tokens', 'N/A')}")
                        print(f"    Total: {usage.get('total_tokens', 'N/A')}")
                    
                    return True
                else:
                    print(f"\n  ✗ API 返回格式异常")
                    print(f"    响应: {json.dumps(data, indent=2, ensure_ascii=False)[:500]}...")
                    return False
            except json.JSONDecodeError as e:
                print(f"\n  ✗ 响应解析失败: {e}")
                print(f"    原始响应: {response.text[:300]}")
                return False
        else:
            print(f"\n  ✗ API 调用失败 (HTTP {response.status_code})")
            try:
                error_data = response.json()
                error_message = error_data.get("error", {}).get("message", str(error_data))
                print(f"  错误信息: {error_message}")
            except json.JSONDecodeError:
                print(f"  错误信息: {response.text[:300]}")
            
            if response.status_code == 401 or response.status_code == 403:
                print(f"\n  诊断: API Key 无效或已过期")
                print(f"    请检查 key 是否正确")
            elif response.status_code == 429:
                print(f"\n  诊断: 调用次数超限")
                print(f"    请稍后再试或检查配额")
            elif response.status_code == 500:
                print(f"\n  诊断: 服务器内部错误")
                print(f"    请稍后再试")
            
            return False
            
    except requests.exceptions.Timeout:
        elapsed = time.time() - start_time
        print(f"\n  ✗ 请求超时 (耗时: {elapsed:.2f}秒)")
        print(f"\n  诊断: 网络超时")
        print(f"    1. 检查网络连接")
        print(f"    2. 检查代理配置")
        print(f"    3. API 服务可能暂时不可用")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"\n  ✗ 连接错误: {e}")
        return False
    except Exception as e:
        elapsed = time.time() - start_time
        print(f"\n  ✗ API 调用失败 (耗时: {elapsed:.2f}秒)")
        print(f"  错误: {e}")
        return False


def list_available_models(api_key: str, base_url: str):
    print_section("获取可用模型列表")
    
    try:
        import requests
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        
        models_url = f"{base_url}/models"
        response = requests.get(models_url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            models = data.get("data", [])
            
            if models:
                print(f"  ✓ 获取到 {len(models)} 个模型")
                print(f"\n  可用模型列表（前20个）:")
                for i, m in enumerate(models[:20], 1):
                    name = m.get("id", str(m))
                    print(f"    {i}. {name}")
                if len(models) > 20:
                    print(f"    ... 还有 {len(models) - 20} 个模型")
            else:
                print(f"  ✗ 未获取到模型列表")
        else:
            print(f"  ✗ 获取模型列表失败 (HTTP {response.status_code})")
            
    except Exception as e:
        print(f"  ✗ 获取模型列表失败: {e}")


def main():
    parser = argparse.ArgumentParser(
        description='硅基流动 (SiliconFlow) API Key 测试脚本',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument('--key', type=str, help='API key')
    parser.add_argument('--key-file', type=str, help='API key 文件路径')
    parser.add_argument('--model', type=str, default='deepseek-ai/DeepSeek-V3.2',
                        help='测试模型，默认 deepseek-ai/DeepSeek-V3.2')
    parser.add_argument('--base-url', type=str, default='https://api.siliconflow.cn/v1',
                        help='API base URL，默认 https://api.siliconflow.cn/v1')
    parser.add_argument('--list-models', action='store_true',
                        help='列出可用模型')
    
    args = parser.parse_args()
    
    api_key = load_api_key(args)
    
    print(f"\n{'🚀' * 20}")
    print("  硅基流动 API Key 测试")
    print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'🚀' * 20}")
    
    if args.list_models:
        list_available_models(api_key, args.base_url)
    
    success = test_siliconflow_api(api_key, args.model, args.base_url)
    
    print_header("测试结果")
    if success:
        print(f"  ✓ 硅基流动 API Key 可用！")
        print(f"\n  配置建议（添加到 .env 文件）:")
        print(f"    LLM_CHANNELS=siliconflow")
        print(f"    LLM_SILICONFLOW_PROTOCOL=openai")
        print(f"    LLM_SILICONFLOW_BASE_URL={args.base_url}")
        print(f"    LLM_SILICONFLOW_API_KEY={api_key}")
        print(f"    LLM_SILICONFLOW_MODELS={args.model}")
        print(f"    LITELLM_MODEL=openai/{args.model}")
        return 0
    else:
        print(f"  ✗ 硅基流动 API Key 测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
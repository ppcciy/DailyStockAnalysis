# -*- coding: utf-8 -*-
"""
测试 LLM 实际调用，验证配置是否正确工作
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Config
from src.services.generation_backend_status_service import GenerationBackendStatusService


def main():
    print("=" * 80)
    print("  LLM 实际调用测试")
    print("=" * 80)
    
    try:
        config = Config.get_instance()
        
        print(f"\n--- 测试模型 ---")
        print(f"  模型: {config.litellm_model}")
        
        status_service = GenerationBackendStatusService()
        
        print(f"\n--- 开始测试 ---")
        start_time = time.time()
        
        result = status_service.test_litellm_connection(
            model=config.litellm_model,
            model_list=config.llm_model_list,
            timeout=60
        )
        
        elapsed_time = time.time() - start_time
        
        print(f"\n--- 测试结果 ---")
        print(f"  耗时: {elapsed_time:.2f}秒")
        
        if result.get("success"):
            print("  ✓ LLM 调用成功")
            print(f"  返回内容: {result.get('response', '')[:100]}...")
            if 'usage' in result:
                usage = result['usage']
                print(f"  Token 用量:")
                print(f"    Prompt: {usage.get('prompt_tokens', 0)}")
                print(f"    Completion: {usage.get('completion_tokens', 0)}")
                print(f"    Total: {usage.get('total_tokens', 0)}")
        else:
            print("  ✗ LLM 调用失败")
            print(f"  错误: {result.get('error', '未知错误')}")
            return 1
        
        print("\n" + "=" * 80)
        print("  LLM 调用测试完成")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n  ✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

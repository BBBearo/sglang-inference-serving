import httpx
import json

SGLANG_URL = "http://localhost:30000/v1/chat/completions"

# 定义一个"函数调用决策"的schema：模型要输出该调用哪个函数、参数是什么
function_call_schema = {
    "type": "object",
    "properties": {
        "function_name": {
            "type": "string",
            "enum": ["get_weather", "search_restaurant", "none"]
        },
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "cuisine": {"type": "string"}
            }
        },
        "reasoning": {"type": "string"}
    },
    "required": ["function_name", "parameters", "reasoning"]
}

def ask(user_question):
    payload = {
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "messages": [
            {"role": "system", "content": "你是一个助手，需要判断用户的问题应该调用哪个工具函数。可用函数：get_weather(location) 查天气，search_restaurant(location, cuisine) 找餐厅。如果都不需要，function_name填none。"},
            {"role": "user", "content": user_question}
        ],
        "max_tokens": 150,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "function_call", "schema": function_call_schema}
        }
    }
    resp = httpx.post(SGLANG_URL, json=payload, timeout=60)
    content = resp.json()["choices"][0]["message"]["content"]
    parsed = json.loads(content)

    print(f"用户问题: {user_question}")
    print(f"  → 决定调用: {parsed['function_name']}")
    print(f"  → 参数: {parsed['parameters']}")
    print(f"  → 推理: {parsed['reasoning']}")
    print()

if __name__ == "__main__":
    ask("北京今天天气怎么样？")
    ask("推荐一家上海的川菜馆")
    ask("你好，今天心情怎么样？")

import httpx
import json

SGLANG_URL = "http://localhost:30000/v1/chat/completions"

person_schema = {
    "type": "object",
    "properties": {
        "name": {"type": "string"},
        "age": {"type": "integer"},
        "occupation": {"type": "string"},
        "skills": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": ["name", "age", "occupation", "skills"]
}

def test_structured_output():
    payload = {
        "model": "Qwen/Qwen2.5-1.5B-Instruct",
        "messages": [
            {"role": "user", "content": "生成一个虚构的软件工程师的信息"}
        ],
        "max_tokens": 200,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "person",
                "schema": person_schema
            }
        }
    }

    resp = httpx.post(SGLANG_URL, json=payload, timeout=60)
    result = resp.json()

    if "choices" not in result:
        print("请求出错，服务器返回：")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    content = result["choices"][0]["message"]["content"]

    print("===== 模型原始输出 =====")
    print(content)
    print()

    parsed = json.loads(content)
    print("===== 解析后的结构化数据 =====")
    print(f"姓名: {parsed['name']}")
    print(f"年龄: {parsed['age']}")
    print(f"职业: {parsed['occupation']}")
    print(f"技能: {', '.join(parsed['skills'])}")

if __name__ == "__main__":
    test_structured_output()

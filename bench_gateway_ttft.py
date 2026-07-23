import asyncio
import time
import httpx
import statistics

GATEWAY_URL = "http://localhost:9000/v1/chat"
NUM_REQUESTS = 30
CONCURRENCY = 4

QUESTIONS = [
    "什么是Python装饰器？", "解释一下Java的垃圾回收机制", "什么是微服务架构？",
    "如何实现一个LRU缓存？", "解释一下什么是死锁", "什么是数据库索引？",
]

async def single_request(client, question, ttfts):
    payload = {
        "messages": [
            {"role": "system", "content": "你是一个专业的编程助手，回答简洁清晰。"},
            {"role": "user", "content": question}
        ],
        "max_tokens": 100,
        "stream": True,
    }
    start = time.perf_counter()
    first_chunk_time = None
    try:
        async with client.stream("POST", GATEWAY_URL, json=payload, timeout=60) as resp:
            async for chunk in resp.aiter_bytes():
                if first_chunk_time is None:
                    first_chunk_time = time.perf_counter()
                    ttft_ms = (first_chunk_time - start) * 1000
                    ttfts.append(ttft_ms)
    except Exception as e:
        print(f"请求失败: {type(e).__name__}: {repr(e)}")

async def worker(client, queue, ttfts):
    while not queue.empty():
        question = await queue.get()
        await single_request(client, question, ttfts)

async def main():
    queue = asyncio.Queue()
    for i in range(NUM_REQUESTS):
        queue.put_nowait(QUESTIONS[i % len(QUESTIONS)])

    ttfts = []
    async with httpx.AsyncClient() as client:
        start = time.perf_counter()
        workers = [asyncio.create_task(worker(client, queue, ttfts)) for _ in range(CONCURRENCY)]
        await asyncio.gather(*workers)
        total_time = time.perf_counter() - start

    if not ttfts:
        print("没有成功的请求，无法统计")
        return

    ttfts.sort()
    n = len(ttfts)
    print(f"\n===== 网关 TTFT 压测结果 =====")
    print(f"成功请求数: {n}")
    print(f"总耗时: {total_time:.2f}s")
    print(f"平均TTFT: {statistics.mean(ttfts):.2f} ms")
    print(f"P50 TTFT: {ttfts[int(n*0.5)]:.2f} ms")
    print(f"P90 TTFT: {ttfts[int(n*0.9)]:.2f} ms")
    print(f"P99 TTFT: {ttfts[min(int(n*0.99), n-1)]:.2f} ms")
    print(f"最大TTFT: {max(ttfts):.2f} ms")

if __name__ == "__main__":
    asyncio.run(main())

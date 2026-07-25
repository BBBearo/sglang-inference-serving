FROM nvcr.io/nvidia/pytorch:24.10-py3

RUN pip install --no-cache-dir "sglang[all]"

WORKDIR /app

EXPOSE 30000

CMD ["python3", "-m", "sglang.launch_server", \
     "--model-path", "Qwen/Qwen2.5-1.5B-Instruct", \
     "--host", "0.0.0.0", \
     "--port", "30000", \
     "--mem-fraction-static", "0.7", \
     "--enable-metrics"]

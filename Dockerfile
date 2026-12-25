# The online app. The first steps build the engine, shrink the model and make the library; the last keeps only what is needed to run.
FROM python:3.12-slim AS engine
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /build
RUN pip download --no-cache-dir --no-deps --no-binary llama-cpp-python llama-cpp-python==0.3.38 \
 && mkdir engine && tar xzf llama_cpp_python-*.tar.gz -C engine --strip-components=1
# No -march=native: the server that runs this may have a different processor than the one that builds it.
RUN CMAKE_ARGS="-DGGML_NATIVE=OFF -DLLAVA_BUILD=OFF" pip install --no-cache-dir --prefix=/engine ./engine requests==2.34.2 tzdata pywhispercpp==1.5.1

FROM engine AS model
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir "transformers>=5.0" "peft>=0.18" sentencepiece ./engine/vendor/llama.cpp/gguf-py
COPY infinity_bot infinity_bot
COPY model model
COPY deploy/shrink.py deploy/shrink.py
RUN python deploy/shrink.py engine/vendor/llama.cpp /build/infi.gguf \
 && for v in model/older/*/; do python deploy/shrink.py engine/vendor/llama.cpp "/build/infi-$(basename "$v").gguf" --adapter "$v"; done

FROM python:3.12-slim AS library
RUN pip install --no-cache-dir pyarrow requests
WORKDIR /build
COPY infinity_bot infinity_bot
COPY deploy/fetch.py deploy/fetch.py
RUN python deploy/fetch.py

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=engine /engine /usr/local
WORKDIR /app
COPY --from=model /build/infi*.gguf ./
COPY --from=library /build/library.db /build/listen.bin ./
COPY infinity_bot infinity_bot
COPY infinity_app infinity_app
COPY data data
COPY deploy deploy
COPY model/older model/older
COPY evaluate.py ./
COPY web web
ENV MODEL_FILE=/app/infi.gguf PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-m", "infinity_app.online"]

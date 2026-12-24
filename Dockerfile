# The online app. Step 1 builds the engine and shrinks the model, step 2 keeps only what is needed to run.
FROM python:3.12-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /build
RUN pip download --no-cache-dir --no-deps --no-binary llama-cpp-python llama-cpp-python==0.3.38 \
 && mkdir engine && tar xzf llama_cpp_python-*.tar.gz -C engine --strip-components=1
# No -march=native: the server that runs this may have a different processor than the one that builds it.
RUN CMAKE_ARGS="-DGGML_NATIVE=OFF -DLLAVA_BUILD=OFF" pip install --no-cache-dir --prefix=/engine ./engine requests==2.34.2 tzdata
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir "transformers>=5.0" "peft>=0.18" sentencepiece ./engine/vendor/llama.cpp/gguf-py
COPY infinity_bot infinity_bot
COPY model model
COPY deploy/shrink.py deploy/shrink.py
RUN python deploy/shrink.py engine/vendor/llama.cpp /build/infi.gguf

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=build /engine /usr/local
WORKDIR /app
COPY --from=build /build/infi.gguf infi.gguf
COPY infinity_bot infinity_bot
COPY infinity_app infinity_app
COPY data data
COPY deploy deploy
COPY evaluate.py ./
COPY web web
ENV MODEL_FILE=/app/infi.gguf PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-m", "infinity_app.online"]

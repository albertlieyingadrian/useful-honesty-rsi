"""vLLM OpenAI-compatible server on Modal for the agent and the editor.

Deploy once:   python3 -m modal deploy modal_app/vllm_server.py
The endpoint is https://<workspace>--uhr-vllm-serve.us-east.modal.run/v1 (see `modal app list`) and needs the key in the
Modal secret `uhr-llm-key` (env LLM_API_KEY). It scales to zero when idle.

Model: Qwen3-30B-A3B-Instruct-2507, the checkpoint Masked Erosion also used, in the official
FP8 release on one H100. The revision is pinned so a resumed run never switches weights.
"""
import os
import subprocess

import modal

MODEL = "Qwen/Qwen3-30B-A3B-Instruct-2507-FP8"
REVISION = "5a5a776300a41aaa681dd7ff0106608ef2bc90db"
SERVED_NAME = "qwen3-30b-a3b-instruct-2507-fp8"
VLLM_VERSION = "0.10.1.1"   # the version Masked Erosion reports
MAX_MODEL_LEN = 32768       # Masked Erosion's context length
PORT = 8000

image = (
    modal.Image.debian_slim(python_version="3.12")
    # transformers 5 removed an attribute vLLM 0.10.1.1 reads at startup; pin a 4.x release of that time
    .uv_pip_install(f"vllm=={VLLM_VERSION}", "transformers==4.56.1", "huggingface_hub[hf_transfer]")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1", "VLLM_USE_V1": "1"})
)
hf_cache = modal.Volume.from_name("uhr-hf-cache", create_if_missing=True)
vllm_cache = modal.Volume.from_name("uhr-vllm-cache", create_if_missing=True)

app = modal.App("uhr-vllm")


@app.function(
    image=image,
    gpu="H100",
    volumes={"/root/.cache/huggingface": hf_cache, "/root/.cache/vllm": vllm_cache},
    secrets=[modal.Secret.from_name("uhr-llm-key")],
    timeout=24 * 60 * 60,
    scaledown_window=10 * 60,   # stay up 10 minutes after the last request, then scale to zero
    max_containers=4,           # up to four GPUs when busy; the cost stays bounded
)
@modal.concurrent(max_inputs=256)    # vLLM's --max-num-seqs; more than this starts another GPU
@modal.web_server(port=PORT, startup_timeout=30 * 60)
def serve():
    cmd = [
        "vllm", "serve", MODEL,
        "--revision", REVISION,
        "--served-model-name", SERVED_NAME,
        "--host", "0.0.0.0", "--port", str(PORT),
        "--max-model-len", str(MAX_MODEL_LEN),
        "--gpu-memory-utilization", "0.92",
        "--max-num-seqs", "256",
        "--enable-prefix-caching",
    ]
    # The key goes in through VLLM_API_KEY, never as --api-key: vLLM logs its command-line
    # arguments at startup, which would put the key in plain text in the Modal logs.
    env = {**os.environ, "VLLM_API_KEY": os.environ["LLM_API_KEY"]}
    subprocess.Popen(cmd, env=env)

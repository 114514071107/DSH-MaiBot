"""Install and test the local CPU embedding server for MaiBot."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import shutil
import subprocess
import time
import tomlkit
import urllib.request
import zipfile

MODEL = "Qwen3-Embedding-0.6B-Q8_0"
PROVIDER = "DSH-local-CPU"
URL = "http://127.0.0.1:8091/v1"
SERVER_HASH = "70a96c31253011ed1950834ecb530e59a69054539a57d09ac87f83ca1ceea9a4"
MODEL_HASH = "06507c7b42688469c4e7298b0a1e16deff06caf291cf0a5b278c308249c3e439"


def fetch(path, url, digest):
    if not path.exists():
        tmp = path.with_suffix(".part")
        subprocess.run(["curl.exe", "-fL", "--retry", "3", url, "-o", str(tmp)], check=True)
    else:
        tmp = path
    with tmp.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != digest:
            raise ValueError(f"Unexpected checksum: {tmp}")
    if tmp != path:
        tmp.replace(path)


def install(folder):
    folder.mkdir(exist_ok=True, parents=True)
    name = MODEL + ".gguf"
    fetch(folder / name, "https://modelscope.cn/models/Qwen/Qwen3-Embedding-0.6B-GGUF/resolve/master/" + name, MODEL_HASH)
    archive = folder / "cpu.zip"
    fetch(archive, "https://github.com/ggml-org/llama.cpp/releases/download/b13721/llama-b13721-bin-win-cpu-x64.zip", SERVER_HASH)
    with zipfile.ZipFile(archive) as package:
        package.extractall(folder / "bin")


def configure(instance):
    config = instance / "config"
    catalog = instance / "host/model_catalog.toml"
    tasks = config / "model_config.toml"
    if not catalog.exists():
        catalog = tasks  # Before MaiBot first starts, the catalog is still in model_config.
    files = {f: tomlkit.loads(f.read_text("utf-8")) for f in {tasks, catalog}}
    models = files[catalog]
    assignment = files[tasks]["model_task_config"]["embedding"]
    if list(assignment["model_list"]) not in ([], [MODEL]):
        raise ValueError("Existing embedding model: review index migration before changing it.")
    settings = tomlkit.loads((config / "bot_config.toml").read_text("utf-8"))
    if settings["a_memorix"]["embedding"]["dimension"] != 1024:
        raise ValueError("Expected a 1024-dimensional A-Memorix instance")
    for section, entry in [
        ("api_providers", dict(name=PROVIDER, base_url=URL, client_type="openai", auth_type="none",
                               api_key="", timeout=60, max_retry=1, retry_interval=1)),
        ("models", dict(name=MODEL, model_identifier=MODEL, api_provider=PROVIDER,
                        model_type="embedding", price_in=0.0, price_out=0.0)),
    ]:
        old = next((item for item in models[section] if item["name"] == entry["name"]), None)
        if old is None:
            models[section].append(entry)
        elif any(old[k] != entry[k] for k in entry):
            raise ValueError("Conflicting local provider or model definition")
    assignment["model_list"] = [MODEL]
    backup = instance / "local-backups" / time.strftime("before-embedding-%Y%m%d-%H%M%S")
    backup.mkdir(parents=True)
    for path in files:
        shutil.copy2(path, backup / path.name)
    for path in dict.fromkeys((catalog, tasks)):
        tmp = path.with_suffix(".new")
        tmp.write_text(tomlkit.dumps(files[path]), encoding="utf-8")
        tmp.replace(path)


def check():
    texts = ["我有什么不吃的东西？", "他讨厌香菜，点菜时总要提前说。", "周末约朋友一起去打篮球。"]
    data = json.dumps(dict(model=MODEL, input=texts, encoding_format="float")).encode()
    req = urllib.request.Request(URL + "/embeddings", data, {"Content-Type": "application/json"})
    start = time.perf_counter()
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=45) as response:
        result = json.load(response)
    vectors = [item["embedding"] for item in sorted(result["data"], key=lambda x: x["index"])]
    if len(vectors) != 3 or any(len(v) != 1024 or not math.isfinite(math.hypot(*v)) or not math.hypot(*v) for v in vectors):
        raise ValueError("Expected three nonzero finite 1024-dimensional vectors")
    q, pos, neg = vectors
    def cosine(v):
        return sum(a*b for a,b in zip(q,v)) / (math.hypot(*q) * math.hypot(*v))
    print(f"1024 dimensions, positive={cosine(pos):.4f}, negative={cosine(neg):.4f}, batch={time.perf_counter()-start:.3f}s")
    if cosine(pos) <= cosine(neg):
        raise ValueError("Chinese retrieval smoke test failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "configure", "check"])
    parser.add_argument("--root", type=Path, default=Path("D:/MaiBot"))
    args = parser.parse_args()
    if args.action == "install":
        install(args.root / "embedding")
    elif args.action == "configure":
        check()
        configure(args.root / "instance")
    else:
        check()

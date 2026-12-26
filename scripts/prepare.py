"""One-time setup for an initialized, stopped MaiBot 1.5 instance."""
from pathlib import Path
import argparse
import ast
import json
import re
import shutil
import tomlkit

ROOT = Path(__file__).resolve().parents[1]


def read_json(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def owner_id(old):
    source = old / "data/plugins/astrbot_plugin_dsh_soul/main.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    owner, = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
              and getattr(n.targets[0], "id", "") == "MASTER_OPENID"]
    if not re.fullmatch("[0-9a-zA-Z_-]{24,80}", owner):
        raise ValueError("未找到有效的主人 OpenID")
    return owner


def save(file, doc):
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_suffix(".new")
    tmp.write_text(tomlkit.dumps(doc), encoding="utf-8")
    tmp.replace(file)


def prepare(instance, old):
    config = instance / "config"
    policy = config / "adapter_policy.toml"
    qq = config / "builtin_plugins/qq_official_adapter/config.toml"
    if policy.exists() or qq.exists() or instance.is_relative_to(ROOT):
        raise SystemExit("仅用于仓库外全新实例")
    owner = owner_id(old)
    d = read_json(old / "data/cmd_config.json")
    account, = [p for p in d["platform"] if p["type"] == "qq_official" and p["enable"]]
    if account["id"] != read_json(old / "deployment-config/runtime.json")["OwnerPlatformId"]:
        raise ValueError("主人绑定与 QQ 实例不一致")
    source, = [p for p in d["provider_sources"] if p["enable"] and
               p["api_base"].rstrip("/") in ("https://api.deepseek.com", "https://api.deepseek.com/v1")]
    key = source["key"][0] if isinstance(source["key"], list) else source["key"]
    if not all((key, account["appid"], account["secret"])):
        raise ValueError("配置不完整")
    bot = config / "bot_config.toml"
    model = config / "model_config.toml"
    b = tomlkit.parse(bot.read_text(encoding="utf-8"))
    m = tomlkit.parse(model.read_text(encoding="utf-8"))
    p = b["personality"]
    ds = read_json(ROOT / "personas/deepseek.json")
    style = b["chat"]["reply_style"]
    original = {"name": "麦麦"}
    for field, value in ds.items():
        if field == "name":
            continue
        target = p if field in p else style
        original[field] = target[field].unwrap()
        target[field] = value
    p["profiles"] = [original, ds]
    p["selected_profile"] = ds["name"]
    b["bot"]["nickname"] = "DS娘"
    b["bot"]["alias_names"] = ["麦麦", "deepseek娘"]
    b["plugin"]["permission"] = ["qq:" + owner]
    b["telemetry"]["enable"] = False
    m["api_providers"][0]["api_key"] = key
    flash, = [model for model in m["models"] if model["name"] == "deepseek-v4-flash"]
    flash["model_identifier"] = "deepseek-flash"
    flash["visual"] = True
    for role in ("planner", "replyer", "utils", "learner", "fast_model", "memory", "vlm"):
        m["model_task_config"][role]["model_list"] = ["deepseek-v4-flash"]
    dest = instance / "plugins/dsh_persona"
    shutil.copytree(ROOT / "plugins/dsh_persona", dest, ignore=shutil.ignore_patterns("__pycache__"))
    save(policy, {"defaults": {"group": {"default_action": "block"},
                               "private": {"default_action": "block", "allow_ids": [owner]}}})
    save(model, m)
    save(bot, b)
    save(qq, {"plugin": {"enabled": False, "config_version": "0.5.5"},
              "qq_official": {"app_id": str(account["appid"]), "app_secret": account["secret"],
                              "enable_mapping": False, "silent_user_sync": False},
              "mute": {"enabled": False}, "kick": {"enabled": False}, "recall": {"enabled": False}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", type=Path)
    parser.add_argument("old", type=Path)
    args = parser.parse_args()
    prepare(args.instance.resolve(), args.old.resolve())

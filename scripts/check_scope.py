"""Run with the same interpreter as MaiBot, before enabling the QQ adapter."""
from pathlib import Path
import os
import sys
import tomllib

instance = Path(sys.argv[1]).resolve()
os.environ["MAIBOT_INSTANCE_DIR"] = str(instance)
from src.platform_io.adapter_policy import AdapterIdentity, AdapterPolicyManager

cfg = instance / "config"
policy = AdapterPolicyManager(cfg / "adapter_policy.toml")
owner, = tomllib.loads((cfg / "bot_config.toml").read_text("utf-8"))["plugin"]["permission"]
platform, uid = owner.split(":", 1)
if platform != "qq" or len(uid) < 24:
    raise SystemExit("Invalid owner")
rules = tomllib.loads((cfg / "adapter_policy.toml").read_text("utf-8"))
if rules != {"defaults": {"group": {"default_action": "block"},
                          "private": {"default_action": "block", "allow_ids": [uid]}}}:
    raise SystemExit("Unexpected policy overrides. Review the pilot scope before starting.")
identity = AdapterIdentity(plugin_id="Mai-with-u.qq-adapter", platform="qq")
for chat, target, expected in [
    ("private", uid, True), ("private", "another-user", False),
    ("group", uid, False), ("group", "another-group", False)
]:
    result = policy.evaluate(identity, chat_type=chat, target_id=target)
    if result.allowed != expected:
        raise SystemExit(f"Unexpected {chat} rule: {result.reason}")
print("Owner-only policy OK")

from pathlib import Path
from tempfile import TemporaryDirectory
import tomllib
import unittest

from scripts.embedding import MODEL, URL, configure


class LocalEmbedding(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.instance = Path(temp.name)
        cfg = self.instance / "config"
        cfg.mkdir()
        (cfg / "bot_config.toml").write_text("[a_memorix.embedding]\ndimension = 1024\n")
        self.tasks = cfg / "model_config.toml"
        self.tasks.write_text('[model_task_config.embedding]\nmodel_list = []\n')
        self.catalog = self.instance / "host/model_catalog.toml"
        self.catalog.parent.mkdir()
        self.catalog.write_text('[[api_providers]]\nname="existing"\n[[models]]\nname="chat"\n')

    def test_split_catalog_and_backup(self):
        old = self.catalog.read_bytes()
        configure(self.instance)
        catalog = tomllib.loads(self.catalog.read_text())
        self.assertEqual(catalog["models"][0]["name"], "chat")
        self.assertEqual(catalog["models"][1]["model_type"], "embedding")
        self.assertEqual(catalog["api_providers"][1]["base_url"], URL)
        self.assertEqual(tomllib.loads(self.tasks.read_text())["model_task_config"]["embedding"]["model_list"], [MODEL])
        backup, = (self.instance / "local-backups").glob("*/model_catalog.toml")
        self.assertEqual(backup.read_bytes(), old)

    def test_refuses_to_replace_other_model(self):
        self.tasks.write_text('[model_task_config.embedding]\nmodel_list=["other"]\n')
        old = self.catalog.read_bytes()
        with self.assertRaises(ValueError):
            configure(self.instance)
        self.assertEqual(self.catalog.read_bytes(), old)

    def test_before_catalog_migration(self):
        self.tasks.write_bytes(self.catalog.read_bytes() + self.tasks.read_bytes())
        self.catalog.unlink()
        configure(self.instance)
        self.assertEqual(tomllib.loads(self.tasks.read_text())["models"][-1]["name"], MODEL)

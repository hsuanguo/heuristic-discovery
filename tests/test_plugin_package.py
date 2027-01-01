"""Verify plugin metadata and keep all distribution routes in sync."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class PluginPackageTests(unittest.TestCase):
    def test_shared_identity(self):
        portable = read_json("plugin.json")
        compat = read_json(".codex-plugin/plugin.json")
        npm = read_json("package.json")
        market = read_json(".agents/plugins/marketplace.json")
        self.assertEqual(portable["name"], compat["name"])
        self.assertEqual(portable["version"], compat["version"])
        self.assertEqual(portable["version"], npm["version"])
        skill = (ROOT / "skills/heuristic-discovery/SKILL.md").read_text(encoding="utf-8")
        frontmatter = skill.split("---", 2)[1]
        self.assertIn(f'version: "{portable["version"]}"', frontmatter)
        self.assertEqual(npm["name"], "@hsuanguo/" + portable["name"])
        self.assertEqual(market["plugins"][0]["name"], portable["name"])
        self.assertEqual(
            portable["extensions"]["com.openai"]["interface"],
            compat["interface"],
        )

    def test_marketplace_resolves_the_canonical_skill(self):
        entry = read_json(".agents/plugins/marketplace.json")["plugins"][0]
        plugin = (ROOT / entry["source"]["path"]).resolve()
        self.assertEqual(plugin, ROOT)
        compat = read_json(".codex-plugin/plugin.json")
        skills = (plugin / compat["skills"]).resolve()
        self.assertEqual(skills, ROOT / "skills")
        self.assertTrue((skills / "heuristic-discovery" / "SKILL.md").is_file())

    def test_skill_resources_resolve_without_a_repository_checkout(self):
        skill = (ROOT / "skills/heuristic-discovery").resolve()
        for source in skill.rglob("*.md"):
            # Examples in inline code or fenced blocks refer to future task files.
            prose = re.sub(r"```.*?```|`[^`]*`", "", source.read_text(encoding="utf-8"), flags=re.S)
            for url in re.findall(r"\]\(([^)]+)\)", prose):
                if url.startswith(("http://", "https://", "#")):
                    continue
                target = (source.parent / url.partition("#")[0]).resolve()
                with self.subTest(source=source.name, link=url):
                    self.assertTrue(target.is_relative_to(skill))
                    self.assertTrue(target.exists(), str(target))

    def test_npm_is_data_only_and_includes_manifests(self):
        package = read_json("package.json")
        self.assertTrue(package["private"])
        for key in ("scripts", "dependencies", "devDependencies", "bin"):
            self.assertNotIn(key, package)
        for path in ("plugin.json", ".codex-plugin/plugin.json",
                     ".agents/plugins/marketplace.json", "skills/"):
            self.assertIn(path, package["files"])
            self.assertTrue((ROOT / path).exists())


if __name__ == "__main__":
    unittest.main()

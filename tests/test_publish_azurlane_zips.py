import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".github" / "scripts"))

from publish_azurlane_zips import FULL_ASSET, PORTRAITS_ASSET, build_downloads, build_portraits_zip


class AzurLaneDownloadsTests(unittest.TestCase):
    def test_variants_use_the_same_role_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            work = root / "碧蓝航线"
            work.mkdir()
            role_list = (
                "作品别名：碧蓝航线、Azur Lane\n"
                "- [x] [宁海](<宁海.webp>) 别名：宁海号\n"
                "- [x] [企业（META）](%E4%BC%81%E4%B8%9A%EF%BC%88META%EF%BC%89.webp)\n"
                "- [ ] 待收集\n"
            )
            (work / "00-角色清单.md").write_text(role_list, encoding="utf-8")
            (work / "01-皮肤清单.md").write_text(
                "- [x] [宁海（食欲之夏）](<宁海（食欲之夏）.webp>)\n", encoding="utf-8"
            )
            for name in ("宁海.webp", "企业（META）.webp", "宁海（食欲之夏）.webp"):
                (work / name).write_bytes(b"image fixture")

            out = root / "out"
            summaries = build_downloads(work, out)
            self.assertEqual([(item["name"], item["images"]) for item in summaries], [
                (PORTRAITS_ASSET, 2),
                (FULL_ASSET, 3),
            ])
            with zipfile.ZipFile(out / PORTRAITS_ASSET) as portraits, zipfile.ZipFile(out / FULL_ASSET) as full:
                self.assertEqual(set(portraits.namelist()), {
                    "碧蓝航线/00-角色清单.md", "碧蓝航线/宁海.webp", "碧蓝航线/企业（META）.webp",
                })
                self.assertEqual(portraits.read("碧蓝航线/00-角色清单.md").decode("utf-8"), role_list)
                self.assertEqual(set(full.namelist()) - set(portraits.namelist()), {
                    "碧蓝航线/01-皮肤清单.md", "碧蓝航线/宁海（食欲之夏）.webp",
                })

    def test_checked_portrait_must_exist(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            (work / "00-角色清单.md").write_text("- [x] [宁海](宁海.webp)\n", encoding="utf-8")
            dest = work / PORTRAITS_ASSET
            with self.assertRaisesRegex(ValueError, "宁海.webp"):
                build_portraits_zip(work, dest)
            self.assertFalse(dest.exists())

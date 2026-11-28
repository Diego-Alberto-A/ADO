"""Check Crosswalker's Android manifest and backup policy with Python's standard library."""

import argparse
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = ROOT / "app/src/main/AndroidManifest.xml"
BACKUP_RESOURCES = ROOT / "assets/game/res/xml"
ANDROID = "{http://schemas.android.com/apk/res/android}"
PACKAGE = "com.crosswalker.game"
LAUNCHER = "com.example.crosswalker.MainActivity"
INTERNAL_PERMISSION = f"{PACKAGE}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"
PROFILE_INSTALLER = "androidx.profileinstaller.ProfileInstallReceiver"


def android(element, attribute):
    return element.get(ANDROID + attribute)


class ReleaseSecurityTest(unittest.TestCase):
    release_manifest = None

    def manifests(self):
        for path in (SOURCE_MANIFEST, self.release_manifest):
            if path is not None:
                yield path, ET.parse(path).getroot()

    def test_release_has_no_public_permissions(self):
        for path, manifest in self.manifests():
            with self.subTest(manifest=path):
                for permission in manifest:
                    if not permission.tag.startswith("uses-permission"):
                        continue
                    self.assertEqual(android(permission, "name"), INTERNAL_PERMISSION)
                    declaration = manifest.find(f"permission[@{ANDROID}name='{INTERNAL_PERMISSION}']")
                    self.assertIsNotNone(declaration)
                    self.assertEqual(android(declaration, "protectionLevel"), "signature")

    def test_disallows_cleartext_and_debugging(self):
        for path, manifest in self.manifests():
            with self.subTest(manifest=path):
                application = manifest.find("application")
                self.assertEqual(android(application, "usesCleartextTraffic"), "false")
                self.assertIsNone(android(application, "networkSecurityConfig"))
                self.assertIn(android(application, "debuggable"), (None, "false"))
                self.assertIn(android(application, "testOnly"), (None, "false"))
                self.assertIn(android(application, "profileableByShell"), (None, "false"))
                self.assertIsNone(application.find("profileable"))

    def test_only_launcher_is_public(self):
        for path, manifest in self.manifests():
            with self.subTest(manifest=path):
                application = manifest.find("application")
                public = []
                for component in application:
                    if component.tag not in {"activity", "activity-alias", "service", "receiver", "provider"}:
                        continue
                    name = android(component, "name")
                    exported = android(component, "exported")
                    self.assertIn(exported, ("true", "false"), name)
                    if exported == "false":
                        continue
                    if component.tag == "receiver" and name == PROFILE_INSTALLER:
                        self.assertEqual(android(component, "permission"), "android.permission.DUMP")
                        continue
                    public.append((component.tag, name))
                    self.assertEqual(
                        [[(node.tag, android(node, "name")) for node in intent]
                         for intent in component.findall("intent-filter")],
                        [[("action", "android.intent.action.MAIN"), ("category", "android.intent.category.LAUNCHER")]],
                    )
                self.assertEqual(public, [("activity", LAUNCHER)])

    def test_backup_is_limited_to_game_preferences(self):
        for path, manifest in self.manifests():
            with self.subTest(manifest=path):
                application = manifest.find("application")
                self.assertEqual(android(application, "fullBackupContent"), "@xml/backup_rules")
                self.assertEqual(android(application, "dataExtractionRules"), "@xml/data_extraction_rules")

        preferences = [("include", {"domain": "sharedpref", "path": "crosswalker.xml"})]
        legacy = ET.parse(BACKUP_RESOURCES / "backup_rules.xml").getroot()
        self.assertEqual(legacy.tag, "full-backup-content")
        self.assertEqual([(entry.tag, entry.attrib) for entry in legacy], preferences)

        modern = ET.parse(BACKUP_RESOURCES / "data_extraction_rules.xml").getroot()
        self.assertEqual(modern.tag, "data-extraction-rules")
        self.assertCountEqual([section.tag for section in modern], ["cloud-backup", "device-transfer"])
        self.assertEqual(modern.find("cloud-backup").get("disableIfNoEncryptionCapabilities"), "true")
        for section in modern:
            with self.subTest(backup=section.tag):
                self.assertEqual([(entry.tag, entry.attrib) for entry in section], preferences)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-manifest", type=Path, help="Merged release AndroidManifest.xml")
    args, unittest_args = parser.parse_known_args()
    ReleaseSecurityTest.release_manifest = args.release_manifest
    unittest.main(argv=[__file__, *unittest_args])

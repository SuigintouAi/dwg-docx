"""Exercise the source tree's distribution checks without building or publishing."""

import re
import runpy
import tarfile
import tempfile
import unittest
import zipfile
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
audit = runpy.run_path(str(ROOT / "scripts/check_distribution.py"))


class DistributionTests(unittest.TestCase):
    def test_unlisted_classifier_is_rejected_before_building(self):
        invalid = [*audit["PROJECT"]["classifiers"], "Topic :: Scientific/Engineering :: CAD"]
        with patch.dict(audit["PROJECT"], classifiers=invalid):
            with self.assertRaisesRegex(ValueError, "classifiers"):
                audit["public_files"]()

    def test_reviewed_project_urls(self):
        check = audit["_project_url_metadata"]
        links = audit["PROJECT"]["urls"]
        self.assertEqual(set(links), {"Homepage", "Issues", "Source"})
        info = EmailMessage()
        for key, url in reversed(links.items()):
            info["Project-URL"] = f"{key}, {url}"
        check(info)
        info["Project-URL"] = "Issues, " + links["Issues"]
        with self.assertRaises(ValueError):
            check(info)
        with self.assertRaises(ValueError):
            check(EmailMessage())

    def test_reject_replaced_project_link(self):
        links = dict(audit["PROJECT_URLS"], Issues="https://example.org/issues")
        info = EmailMessage()
        for key, url in links.items():
            info["Project-URL"] = f"{key}, {url}"
        with self.assertRaises(ValueError):
            audit["_project_url_metadata"](info)
        with patch.dict(audit["PROJECT"], urls=links), self.assertRaises(ValueError):
            audit["public_files"]()

    def test_public_description_links(self):
        check = audit["_check_links"]
        page = audit["PROJECT"]["readme"]
        prefix = audit["REPOSITORY"] + "/blob/main/"
        valid = f"[license]({prefix}LICENSE)".encode()
        check(page, valid, {"LICENSE": b""})
        for link in (prefix + "absent.md", "https://example.org/", prefix + "LICENSE?extra=1"):
            with self.subTest(link=link), self.assertRaises(ValueError):
                check(page, f"[link]({link})".encode(), {"LICENSE": b""})

    def test_file_guide_covers_each_public_path_once(self):
        files = audit["public_files"]()
        guide = files["docs/files.md"].decode()
        rows = re.findall(r"^\| \[`([^`]+)`\]\(([^)]+)\)", guide, re.MULTILINE)
        prefix = audit["REPOSITORY"] + "/blob/main/"
        expected = [(name, "../" + name) for name in files]
        expected.extend((name, prefix + name) for name in audit["REPOSITORY_ONLY"])
        self.assertCountEqual(rows, expected)

    def test_file_guide_links_do_not_expand_package_links(self):
        check = audit["_check_links"]
        repo = audit["REPOSITORY"]
        for name, path in (
            ("docs/files.md", "/blob/main/" + audit["PUBLISH_WORKFLOW"]),
            ("README.md", "/releases/tag/v0.1.0"),
        ):
            link = f"[link]({repo}{path})".encode()
            check(name, link, {})
            with self.assertRaises(ValueError):
                check(audit["PROJECT"]["readme"], link, {})

    def test_readme_lists_each_root_entry_once(self):
        files = audit["public_files"]()
        names = set(files) | set(audit["REPOSITORY_ONLY"])
        expected = {name.partition("/")[0] + ("/" if "/" in name else "") for name in names}
        table = files["README.md"].decode().split("<details>", 1)[1].split("</details>", 1)[0]
        rows = re.findall(r"^\| \[?`([^`]+)`", table, re.MULTILINE)
        self.assertCountEqual(rows, expected)

    def test_feedback_and_credits(self):
        files = audit["public_files"]()
        template = ".github/ISSUE_TEMPLATE/usage.md"
        self.assertNotIn(template, files)
        self.assertIn(template, audit["REPOSITORY_ONLY"])
        for name in ("README.md", "README.en.md", "README.zh-CN.md", audit["PROJECT"]["readme"]):
            with self.subTest(page=name):
                self.assertIn(audit["PROJECT_URLS"]["Issues"].encode(), files[name])
                for link in audit["UPSTREAM_URLS"]:
                    self.assertIn(link.encode(), files[name])

    def test_private_locations(self):
        for data in (
            b"Z:" + b"/work/example",
            b"\\\\" + b"fileserver" + b"\\share",
            b"file:" + b"///tmp/example",
            b"disk." + b"qcow2",
            b"local." + b"dpapi",
        ):
            with self.subTest(path=data), self.assertRaises(ValueError):
                audit["_text"]("sample.md", data)

    def test_additional_credential_formats(self):
        for data in (
            b"Authorization: " + b"Basic " + b"synthetic123",
            b"service_secret" + b"=synthetic_value",
            b"https:" + b"//synthetic" + b"@example.org",
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                audit["_text"]("sample.md", data)

    def test_credentials_are_not_echoed(self):
        for prefix in (
            b"api_key",
            b"X-API-Key",
            b"client_secret",
            b"access_token",
            b"password",
        ):
            data = prefix + b"=" + b"synthetic_value"
            with self.subTest(field=prefix), self.assertRaises(ValueError) as caught:
                audit["_text"]("sample.txt", data)
            self.assertNotIn("synthetic_value", str(caught.exception))
        with self.assertRaises(ValueError):
            audit["_text"]("sample.txt", b"Bearer " + b"x" * 24)

    def test_runtime_network_review(self):
        name = "src/dwg_docx/example.py"
        for code in (
            b"from urllib import request",
            b"import socket as net",
            b"from http.server import HTTPServer",
            b'url = "https:" "//example.invalid/"',
            b'url = b"ws:" b"//example.invalid/"',
            b'value = "api_" "key=" "synthetic_value"',
        ):
            with self.subTest(code=code), self.assertRaises(ValueError):
                audit["_text"](name, code)
        audit["_text"](name, b"from urllib.parse import unquote")
        audit["_text"](name, (ROOT / "src/dwg_docx/_template.py").read_bytes())

    def test_wheel_comment_review(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.whl"
            with zipfile.ZipFile(path, "w") as archive:
                archive.comment = b"unexpected metadata"
            with self.assertRaisesRegex(ValueError, "comments"):
                audit["check"](path, {})

    def test_source_owner_review(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                entry = tarfile.TarInfo(audit["STEM"] + "/README.md")
                entry.uname = "local-account"
                archive.addfile(entry)
            with self.assertRaisesRegex(ValueError, "archive identity"):
                audit["_read_tar"](path, {"README.md"})

    def test_public_author_and_license(self):
        check = audit["_check_attribution"]
        data = (ROOT / "LICENSE").read_bytes()
        authors = audit["PROJECT"]["authors"]
        check(data, authors)
        self.assertIn(authors[0]["name"].encode(), data)
        for unexpected in ([{"name": "someone"}], [dict(authors[0], email="contact")]):
            with self.assertRaises(ValueError):
                check(data, unexpected)
        with self.assertRaises(ValueError):
            check(data + b"edited", authors)

    def test_private_text_rejected(self):
        for data in (
            b"account" + b"@example.org",
            b"github_pat_" + b"a" * 30,
            b"/home" + b"/someone/work",
            b"X:" + b"\\projects\\data",
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                audit["_text"]("sample.md", data)

    def test_only_reviewed_preview_is_permitted(self):
        self.assertIn(audit["SAMPLE"], audit["public_files"]())
        with self.assertRaises(ValueError):
            audit["_source_name"]("include docs/other.png")
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            path = source / audit["SAMPLE"]
            path.parent.mkdir()
            path.write_bytes(b"changed image")
            read = audit["_reviewed_file"]
            with patch.dict(read.__globals__, ROOT=source), self.assertRaises(ValueError):
                read(audit["SAMPLE"])

    def test_repository_templates_stay_out_of_packages(self):
        files = audit["public_files"]()
        self.assertTrue(files.keys().isdisjoint(audit["REPOSITORY_ONLY"]))
        self.assertIn(".github/workflows/publish-pypi.yml", audit["REPOSITORY_ONLY"])
        self.assertIn("CONTRIBUTING.md", files)
        self.assertIn("README.en.md", files)
        self.assertIn("SECURITY.md", files)

    def test_only_the_exact_workflow_permission_is_exempt(self):
        name = audit["PUBLISH_WORKFLOW"]
        permission = b"      id-token:" + b" write\n"
        check = audit["_text"]
        self.assertEqual(check(name, permission), permission.decode())
        for path, data in (
            ("other.yml", permission),
            (name, permission.replace(b"write", b"synthetic")),
            (name, permission + b"api_key" + b"=synthetic"),
            (name, permission + permission),
        ):
            with self.subTest(path=path, data=data), self.assertRaises(ValueError):
                check(path, data)

    def test_reviewed_source_and_install_instructions(self):
        files = audit["public_files"]()
        self.assertIn("scripts/check_distribution.py", files)
        self.assertIn(audit["PROJECT"]["readme"], files)
        self.assertIn(audit["STEM"].encode() + b"-py3-none-any.whl", files["README.md"])
        self.assertIn(audit["STEM"].encode() + b".tar.gz", files["README.md"])

    def test_manifest_paths(self):
        for name in ("_private/log.md", "../file.py", "src/*.py", "LICENSE.exe", "sample.dwg"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                audit["_source_name"]("include " + name)
        self.assertEqual(audit["_source_name"]("include LICENSE"), "LICENSE")

    def test_standalone_description(self):
        current = b"example-1-py3-none-any.whl"
        check = audit["_check_description"]
        check(current + b" [help](https://example.org/)", "example-1")
        with self.assertRaises(ValueError):
            check(current + b" [help](docs/help.md)", "example-1")
        with self.assertRaises(ValueError):
            check(current, "example-2")

    def test_license_manifest_matches_declaration(self):
        check = audit["_check_license_files"]
        files = {"LICENSE": b"test data"}
        declaration = {"file": "LICENSE"}
        check({}, None)
        check(files, declaration)
        for source, field in ((files, None), ({}, declaration), ({"LICENSE": b" "}, declaration)):
            with self.subTest(source=source, field=field), self.assertRaises(ValueError):
                check(source, field)

    def test_development_metadata_without_license(self):
        check = audit["_license_metadata"]
        check(EmailMessage(), None)
        for field in ("License", "License-File", "License-Expression"):
            info = EmailMessage()
            info[field] = "test data"
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(info, None)

    def test_packaged_text_must_match(self):
        check = audit["_license_metadata"]
        info = EmailMessage()
        info["License"] = "first second"
        info["License-File"] = "LICENSE"
        check(info, b"first\nsecond")
        with self.assertRaises(ValueError):
            check(info, b"different")
        info["License-File"] = "extra.txt"
        with self.assertRaises(ValueError):
            check(info, b"first second")

"""Evidence-wrapper boundary checks; no network or native dispatch."""
from pathlib import Path
import importlib.util
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('v10_reproduce', HERE / 'reproduce.py')
wrapper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wrapper)


class EvidenceBoundaryTests(unittest.TestCase):
    def test_untrusted_archive_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / 'wrong.zip'
            archive.write_bytes(b'untrusted bytes')
            with self.assertRaises(ValueError):
                wrapper.verified_extract(archive, root / 'extract')
            self.assertFalse((root / 'extract').exists())

    def test_traversal_and_drive_paths_rejected(self):
        for name in ('../outside', '/absolute', 'C:/outside', 'a/../outside', 'a\\outside'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                wrapper.safe_member(zipfile.ZipInfo(name))

    def test_link_member_rejected(self):
        member = zipfile.ZipInfo('safe-looking')
        member.external_attr = 0o120777 << 16
        with self.assertRaises(ValueError):
            wrapper.safe_member(member)

    def test_valid_relative_member_preserves_path(self):
        self.assertEqual(wrapper.safe_member(zipfile.ZipInfo('experiment/runs/record.json')).as_posix(),
                         'experiment/runs/record.json')


if __name__ == '__main__': unittest.main()

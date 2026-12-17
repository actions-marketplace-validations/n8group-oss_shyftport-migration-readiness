import io
import unittest
from unittest.mock import patch
from assess import summarize, report


class Assessment(unittest.TestCase):
    def read(self, csv):
        with patch("builtins.open", return_value=io.StringIO(csv)):
            return summarize("input.csv")

    def test_deep(self):
        c = summarize("sample.csv")
        self.assertEqual(c["Projects"], 3)
        self.assertEqual(c["Projects with open merge requests"], 1)
        self.assertEqual(c["LFS size unconfirmed"], 2)
        self.assertNotIn("demo/", report(c))

    def test_discovery(self):
        c = self.read("archived,empty_repo,repo_size_bytes,lfs_objects_size_bytes\nFalse,False,1073741824,2\nTrue,True,,0\n")
        self.assertEqual(c["Repository at least 1 GiB"], 1)
        self.assertEqual(c["LFS data reported"], 1)
        self.assertEqual(c["Repository size unconfirmed"], 1)
        self.assertEqual(c["Archived"], 1)

    def test_invalid(self):
        for data in ["", "name\na\n", "archived,empty_repo,repo_MB\n", "archived,empty_repo,repo_MB\nno,no\n"]:
            with self.assertRaises(ValueError):
                self.read(data)

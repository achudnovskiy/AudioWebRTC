from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import toolchain


class SliceToolchainTests(unittest.TestCase):
    def test_reuse_requires_matching_versions(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            tools = {"clang": "A", "sdks": {"xros": "B"}}
            with self.assertRaises(RuntimeError):
                toolchain.verify(path, tools)
            toolchain.record(path, tools)
            toolchain.verify(path, tools)
            for changed in ({"clang": "C"}, {"sdks": {"xros": "D"}}):
                with self.assertRaises(RuntimeError):
                    toolchain.verify(path, {**tools, **changed})


if __name__ == "__main__":
    unittest.main()

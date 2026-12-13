"""Build support for the existing module layout and bundled browser assets."""
from pathlib import Path
import shutil
from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithAssets(build_py):
    def run(self):
        super().run()
        source = Path(__file__).parent / "assets"
        target = Path(self.build_lib) / "openbsa" / "assets"
        shutil.copytree(source, target, dirs_exist_ok=True)


setup(cmdclass={"build_py": BuildWithAssets})

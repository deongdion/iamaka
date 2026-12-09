import os

from setuptools import setup

PLAT = os.environ.get("IAMAKA_WHEEL_PLATFORM")

cmdclass = {}

if PLAT:
    try:
        from wheel.bdist_wheel import bdist_wheel
    except ImportError:
        from setuptools.command.bdist_wheel import bdist_wheel

    class PlatformWheel(bdist_wheel):
        def finalize_options(self):
            bdist_wheel.finalize_options(self)
            self.root_is_pure = False

        def get_tag(self):
            return ("py3", "none", PLAT)

    cmdclass["bdist_wheel"] = PlatformWheel

setup(
    packages=["iamaka", "iamaka._runtime"],
    package_data={"iamaka": ["py.typed", "bin/*/*", "_workspace/profiles/*"], "iamaka._runtime": ["py.typed"]},
    cmdclass=cmdclass,
)

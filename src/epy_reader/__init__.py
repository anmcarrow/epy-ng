from importlib.metadata import PackageNotFoundError, distribution

__version__ = "2026.12.18.1"
__license__ = "GPL-3.0"
__author__ = "Benawi Adha"
__email__ = "benawiadha@gmail.com"
__url__ = "https://github.com/anmcarrow/epy-ng"

try:
    distribution("epy-reader")
except PackageNotFoundError:
    pass
else:
    raise ImportError(
        "epy-ng-reader cannot be used alongside the legacy epy-reader distribution; "
        "uninstall epy-reader first."
    )

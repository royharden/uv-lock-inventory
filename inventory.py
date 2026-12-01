"""Version 1 inventory projection for synthetic, owned lock fixtures."""
from pathlib import Path
import re
import stat
import tempfile
import tomllib


class InventoryError(ValueError):
    """Only a fixed code is exposed; input and parser diagnostics stay private."""


def _project(raw: bytes) -> list[dict[str, str]]:
    try:
        lock = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeError, tomllib.TOMLDecodeError):
        raise InventoryError("INVALID_LOCK") from None
    if type(lock.get("version")) is not int or lock["version"] != 1:
        raise InventoryError("UNSUPPORTED_LOCK_VERSION")
    packages = lock.get("package")
    if not isinstance(packages, list):
        raise InventoryError("INVALID_LOCK")
    seen = set()
    for package in packages:
        if not isinstance(package, dict):
            raise InventoryError("INVALID_LOCK")
        name, version = package.get("name"), package.get("version")
        if not isinstance(name, str) or not isinstance(version, str):
            raise InventoryError("INVALID_LOCK")
        name, version = name.strip(), version.strip()
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name) or not version:
            raise InventoryError("INVALID_LOCK")
        pair = (re.sub(r"[-_.]+", "-", name).lower(), version)
        if pair in seen:
            raise InventoryError("DUPLICATE_PACKAGE")
        seen.add(pair)
    return [{"name": name, "version": version} for name, version in sorted(seen)]


def _plain(path: Path) -> bool:
    info = path.lstat()
    return not (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


class OwnedFixtures:
    """Create a fresh root and read only fixtures written through this instance.

    No arbitrary filesystem-root parameter or external-input CLI is provided.
    Caller must keep this owned root free of concurrent filesystem mutation.
    """

    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="inventory-", dir=Path(__file__).resolve().parent))
        self._owned = set()

    def write(self, filename: str, content: bytes) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.lock", filename):
            raise InventoryError("INVALID_PATH")
        path = self.root / filename
        try:
            if not _plain(self.root) or self.root.resolve(strict=True) != self.root:
                raise InventoryError("INVALID_PATH")
            with path.open("xb") as handle:
                handle.write(content)
        except OSError:
            raise InventoryError("INVALID_PATH") from None
        self._owned.add(path)
        return path

    def read(self, path: Path) -> list[dict[str, str]]:
        path = Path(path)
        try:
            if (path not in self._owned or not _plain(self.root) or not _plain(path)
                    or self.root.resolve(strict=True) != self.root
                    or path.resolve(strict=True).parent != self.root
                    or not stat.S_ISREG(path.lstat().st_mode)):
                raise InventoryError("INVALID_PATH")
            raw = path.read_bytes()
        except (OSError, RuntimeError):
            raise InventoryError("INVALID_PATH") from None
        return _project(raw)

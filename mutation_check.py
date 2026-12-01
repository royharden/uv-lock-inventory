"""Run the duplicate regression against an in-memory duplicate-suppression mutant."""
import io
from pathlib import Path
import types
import unittest

import test_inventory

source = Path("inventory.py").read_text(encoding="utf-8")
needle = 'if pair in seen:'
assert source.count(needle) == 1
mutant = types.ModuleType("inventory_mutant")
mutant.__file__ = str(Path("inventory.py").resolve())
exec(compile(source.replace(needle, 'if False:'), mutant.__file__, "exec"), mutant.__dict__)
test_inventory.OwnedFixtures = mutant.OwnedFixtures
test_inventory.InventoryError = mutant.InventoryError
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream).run(
    unittest.TestSuite([test_inventory.InventoryTests("test_duplicate")]))
print(stream.getvalue())
if len(result.failures) != 1 or result.errors:
    raise SystemExit("MUTATION_NOT_CAUGHT")
print("MUTATION_CAUGHT: duplicate regression fails when detection is suppressed")

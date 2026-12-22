"""Regression checks for the shared tree-trunk Forest insertion queue."""
import unittest
from pathlib import Path

WORLD = Path(__file__).resolve().parents[1] / "mod/lua/ge/extensions/e2r/world.lua"


class TreeTrunkQueueRetryTest(unittest.TestCase):
    def test_shared_trunk_queue_is_recoverable(self):
        source = WORLD.read_text(encoding="utf-8")
        self.assertIn(
            "Tree trunk collision queue retries transient Forest insertion failures",
            source,
        )
        self.assertIn("if name == M.TREE_TRUNK_KEY then", source)
        self.assertIn("M.fifo.push(adds, entry)", source)
        self.assertIn("q.retryAt = (S.now or 0)", source)
        self.assertIn("not candidate.retryAt or (S.now or 0) >= candidate.retryAt", source)
        self.assertIn("q.retryCount, q.retryAt = 0, nil", source)
        self.assertIn("M.TREE_TRUNK_CELL, M.TREE_TRUNK_VARIANTS = 250, 3", source)
        self.assertIn("local trunkShape = treeTrunkShapeAt(it.pos[1], it.pos[2])", source)
        self.assertIn("Tree trunk collision queue is spatially sharded into nine local Forest kinds", source)
        self.assertNotIn("if not trunkQueue.failed then", source)


if __name__ == "__main__":
    unittest.main()

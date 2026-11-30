"""Memory preflight checks without allocating benchmark-sized buffers."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from artifact import resources


class MemoryPreflightTests(unittest.TestCase):
    def test_linux_container_remaining_memory_caps_host_available_memory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proc = root / 'meminfo'
            proc.write_text('MemTotal: 33554432 kB\nMemAvailable: 26214400 kB\nMemFree: 1048576 kB\n')
            (root / 'memory.max').write_text(str(16 * resources.GIB))
            (root / 'memory.current').write_text(str(4 * resources.GIB))
            info = resources._linux_memory(proc, root)
            self.assertEqual(info['total_bytes'], 32 * resources.GIB)
            self.assertEqual(info['available_bytes'], 12 * resources.GIB)
            (root / 'memory.max').write_text('max')
            self.assertEqual(resources._linux_memory(proc, root)['available_bytes'],
                             25 * resources.GIB)

    def test_macos_does_not_add_overlapping_purgeable_pages_or_swap(self):
        vm_stat = ('Mach Virtual Memory Statistics: (page size of 16384 bytes)\n'
                   'Pages free: 100.\nPages inactive: 200.\nPages speculative: 50.\n'
                   'Pages purgeable: 9999.\nSwapouts: 9999.\n')
        with patch.object(resources.subprocess, 'check_output',
                          side_effect=['34359738368\n', vm_stat]):
            self.assertEqual(resources._darwin_memory()['available_bytes'], 350 * 16384)

    def test_selected_peak_is_checked_against_available_memory(self):
        memory = {'available_bytes': 4 * resources.GIB, 'available_gib': 4,
                  'source': 'test available physical memory'}
        with patch.object(resources, 'memory_info', return_value=memory):
            self.assertEqual(resources.preflight(3 * resources.GIB)['required_gib'], 3)
            with self.assertRaisesRegex(RuntimeError, 'insufficient available RAM'):
                resources.preflight(5 * resources.GIB)

    def test_unavailable_detection_returns_none(self):
        with patch.object(resources, 'memory_info', side_effect=RuntimeError('unavailable')):
            self.assertIsNone(resources.available_memory_bytes())


if __name__ == '__main__':
    unittest.main()

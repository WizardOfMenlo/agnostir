#!/usr/bin/env python3
"""Portable, conservative memory preflight for sequential artifact runs.

Reports currently available bytes, rather than treating installed RAM as free.
Linux cgroup limits are included when visible. macOS reclaimable inactive pages
are an estimate; the check cannot reserve memory or guarantee a future peak.
"""

import argparse
import ctypes
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

GIB = 1 << 30


def _linux_memory(proc=Path('/proc/meminfo'), cgroup=Path('/sys/fs/cgroup')):
    values = {line.split(':', 1)[0]: int(line.split()[1]) * 1024
              for line in proc.read_text().splitlines() if len(line.split()) >= 2}
    available = values.get('MemAvailable', values['MemFree'])
    source = '/proc/meminfo MemAvailable'
    limits = []
    # cgroup v2; for v1 the memory controller is conventionally under memory/.
    for limit_file, used_file in [(cgroup / 'memory.max', cgroup / 'memory.current'),
                                 (cgroup / 'memory/memory.limit_in_bytes',
                                  cgroup / 'memory/memory.usage_in_bytes')]:
        try:
            raw_limit = limit_file.read_text().strip()
            if raw_limit == 'max':
                continue
            limit, used = int(raw_limit), int(used_file.read_text().strip())
            if 0 < limit < values['MemTotal']:
                available = min(available, max(0, limit - used))
                limits.append({'limit_bytes': limit, 'used_bytes': used, 'source': str(limit_file)})
        except (FileNotFoundError, PermissionError, ValueError):
            continue
    if limits:
        source += ' capped by visible cgroup remaining memory'
    return {'total_bytes': values['MemTotal'], 'available_bytes': available,
            'source': source, 'cgroup_limits': limits}


def _darwin_memory():
    try:
        total = int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'], text=True,
                                            stderr=subprocess.PIPE))
        output = subprocess.check_output(['vm_stat'], text=True, stderr=subprocess.PIPE)
    except (OSError, subprocess.SubprocessError) as error:
        raise RuntimeError('could not read macOS memory; run outside a restricted sandbox '
                           'with access to sysctl and vm_stat') from error
    match = re.search(r'page size of (\d+) bytes', output)
    if match is None:
        raise RuntimeError('could not parse vm_stat page size')
    counters = {}
    for line in output.splitlines()[1:]:
        match_counter = re.match(r'([^:]+):\s*(\d+)\.?$', line.strip())
        if match_counter:
            counters[match_counter[1]] = int(match_counter[2])
    if not all(name in counters for name in ('Pages free', 'Pages inactive')):
        raise RuntimeError('could not parse vm_stat free/inactive pages')
    pages = sum(counters.get(name, 0) for name in ('Pages free', 'Pages inactive', 'Pages speculative'))
    return {'total_bytes': total, 'available_bytes': min(total, pages * int(match[1])),
            'source': 'vm_stat free + inactive + speculative pages; reclaimability estimate'}


def _windows_memory():
    class Status(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                    *[(name, ctypes.c_ulonglong) for name in
                      ('total_phys', 'available_phys', 'total_pagefile', 'available_pagefile',
                       'total_virtual', 'available_virtual', 'available_extended')]]
    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise RuntimeError('GlobalMemoryStatusEx failed')
    return {'total_bytes': status.total_phys, 'available_bytes': status.available_phys,
            'source': 'Windows GlobalMemoryStatusEx available physical memory'}


def memory_info():
    """Return total/available physical memory and the measurement method."""
    if sys.platform == 'linux':
        result = _linux_memory()
    elif sys.platform == 'darwin':
        result = _darwin_memory()
    elif sys.platform == 'win32':
        result = _windows_memory()
    else:
        try:
            page = os.sysconf('SC_PAGE_SIZE')
            result = {'total_bytes': page * os.sysconf('SC_PHYS_PAGES'),
                      'available_bytes': page * os.sysconf('SC_AVPHYS_PAGES'),
                      'source': 'POSIX sysconf available physical pages'}
        except (ValueError, OSError) as error:
            raise RuntimeError(f'available memory detection is unsupported on {sys.platform}') from error
    return {'platform': sys.platform, **result,
            'total_gib': result['total_bytes'] / GIB,
            'available_gib': result['available_bytes'] / GIB}


def require_memory(required_bytes):
    """Check a selected model peak, including its margin, against available RAM."""
    if not math.isfinite(required_bytes) or required_bytes < 0:
        raise ValueError('required memory must be finite and nonnegative')
    result = memory_info()
    result.update(required_bytes=required_bytes, required_gib=required_bytes / GIB)
    if required_bytes > result['available_bytes']:
        raise RuntimeError(f"insufficient available RAM: need {required_bytes / GIB:.3f} GiB "
                           f"for the selected cases, detected {result['available_gib']:.3f} GiB "
                           f"({result['source']})")
    return result


def available_memory_bytes():
    """Return available physical bytes, or None when detection is unavailable."""
    try:
        return memory_info()['available_bytes']
    except (RuntimeError, OSError, ValueError):
        return None


def preflight(required_bytes):
    """Reusable alias for the checked, JSON-serializable preflight receipt."""
    return require_memory(required_bytes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--required-gib', type=float, default=0)
    args = parser.parse_args()
    if not math.isfinite(args.required_gib) or args.required_gib < 0:
        parser.error('required-gib must be finite and nonnegative')
    try:
        print(json.dumps(require_memory(round(args.required_gib * GIB)), indent=2))
    except (RuntimeError, OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')

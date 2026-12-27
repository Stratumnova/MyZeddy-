"""Process matching for the owner tools (Zeddybase Batch 01 remediation R6). A process counts as THIS repo's trainer (or exam
watcher) only if its command line runs that script as the script itself (python3 <flags> SCRIPT ..., bash SCRIPT ...; never
python -c / -m, never a script name that is just some later argument) and the script resolves, against the process's own
working folder, to this repo's file. Another repo's copy with the same relative name never matches.
Batch 03: the script is matched by what it resolves to, not by how it is written: bare (`python3 r12_launch.py` from
z111/engine), relative and absolute forms all count when their real path is this repo's file; a symlink to this repo's
file counts, a copy elsewhere never does. With an unreadable working folder a relative script is ambiguous only if its
file name is the target's; otherwise it is not this trainer. A reused PID is caught by the start-time recheck.
  confirmed - certainly this repo's script;
  ambiguous - the command line looks right but the working folder cannot be read.
Owner tools treat both as "busy" (start and settings refuse), but only CONFIRMED processes may ever be signalled, and only
after the same PID is checked again (same command, same folder, same start time) just before the signal."""
import os
from pathlib import Path

ROOTFS = '/data/local/pit/rootfs'   # how Android shows paths inside the Pit
PY_VALUE_FLAGS = ('-X', '-W', '-Q')


def _strip(p): return (p[len(ROOTFS):] or '/') if p.startswith(ROOTFS) else p


def script_arg(argv, kind):
    """The script a python3 or bash command line runs, or None."""
    if not argv: return None
    exe = os.path.basename(argv[0]); i = 1
    if kind == 'python':
        if not exe.startswith('python'): return None
        while i < len(argv) and argv[i].startswith('-') and argv[i] != '-':
            a = argv[i]
            if a.startswith('-c') or a.startswith('-m'): return None
            i += 2 if a in PY_VALUE_FLAGS else 1
    elif kind == 'bash':
        if exe not in ('bash', 'sh'): return None
        while i < len(argv) and argv[i].startswith('-'):
            if 'c' in argv[i][1:] and not argv[i].startswith('--'): return None
            i += 1
    else:
        raise ValueError(kind)
    return argv[i] if i < len(argv) else None


def start_time(pid, proc='/proc'):
    try: return (Path(proc) / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()[19]
    except (OSError, IndexError): return None


def classify(repo, what, kind, pid, proc='/proc'):
    d = Path(proc) / str(pid)
    try: argv = [x.decode(errors='replace') for x in (d / 'cmdline').read_bytes().split(b'\0') if x]
    except OSError: return None
    s = script_arg(argv, kind)
    if s is None: return None
    want = os.path.realpath(Path(repo) / what)
    if s.startswith('/'): full = _strip(s)
    else:
        try: cwd = _strip(os.readlink(d / 'cwd'))
        except OSError: return 'ambiguous' if os.path.basename(s) == os.path.basename(what) else None
        full = os.path.join(cwd, s)
    return 'confirmed' if os.path.realpath(full) == want else None


def scan(repo, what, kind, proc='/proc'):
    """(confirmed PIDs with their start times, ambiguous PIDs)."""
    confirmed, ambiguous = {}, []
    for p in Path(proc).iterdir():
        if not p.name.isdigit(): continue
        r = classify(repo, what, kind, int(p.name), proc)
        if r == 'confirmed': confirmed[int(p.name)] = start_time(int(p.name), proc)
        elif r == 'ambiguous': ambiguous.append(int(p.name))
    return confirmed, sorted(ambiguous)


def still_same(repo, what, kind, pid, started, proc='/proc'):
    """True only if this PID is still the same confirmed process (checked again just before a signal)."""
    return started is not None and classify(repo, what, kind, pid, proc) == 'confirmed' and start_time(pid, proc) == started

"""Replace only the coordinator, leaving active method/evaluation workers alive."""
from pathlib import Path
from datetime import datetime
import json
import os
import signal
import time

ROOT = Path(__file__).resolve().parent


def process(pid):
    root = Path('/proc') / str(pid)
    fields = (root / 'stat').read_text().split(') ', 1)[1].split()
    args = [v.decode() for v in (root / 'cmdline').read_bytes().split(b'\0') if v]
    return fields, args


def main():
    state = json.loads((ROOT / 'full/status.json').read_text())
    pid = int(state['pid'])
    _, args = process(pid)
    assert str(ROOT / 'run_queue.py') in args and '--mode' in args
    os.kill(pid, signal.SIGSTOP)
    handed_off = False
    try:
        for _ in range(100):
            if process(pid)[0][0] == 'T':
                break
            time.sleep(.02)
        else:
            raise RuntimeError('Coordinator did not stop')
        records = {}
        for entry in Path('/proc').iterdir():
            if not entry.name.isdigit():
                continue
            try:
                fields, command = process(entry.name)
            except (FileNotFoundError, PermissionError, ProcessLookupError):
                continue
            if int(fields[1]) != pid or fields[0] == 'Z':
                continue
            assert '--output' in command and '--input' in command, command
            output = Path(command[command.index('--output')+1])
            relative = output.relative_to(ROOT / 'full')
            assert len(relative.parts) == 3 and relative.parts[1] == 'methods'
            scenario, _, method = relative.parts
            stage = 'evaluation' if str(ROOT / 'evaluate_method.py') in command else 'embedding'
            records[f'{scenario}/{method}'] = {'pid': int(entry.name), 'start_ticks': fields[19],
                                               'stage': stage, 'command': command}
        handoff = {'previous_coordinator': pid, 'created': datetime.now().isoformat(), 'workers': records}
        marker = ROOT / 'full/worker_handoff.json'
        temporary = marker.with_suffix('.tmp')
        temporary.write_text(json.dumps(handoff, indent=2)); temporary.replace(marker)
        # SIGTERM targets only the old coordinator. Its children continue writing their own logs.
        os.kill(pid, signal.SIGTERM)
        os.kill(pid, signal.SIGCONT)
        handed_off = True
        print(json.dumps(handoff, indent=2))
    finally:
        if not handed_off:
            os.kill(pid, signal.SIGCONT)


if __name__ == '__main__':
    main()

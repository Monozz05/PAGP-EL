"""Actual CUDA recordings plus independent analytical checks. Never a mock run."""
import json
import math
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from wave_twin.dynamic_storage import create_run, read_run, read_frame, save_scenario, RUNS
from wave_twin.dynamic_scenes import demos
from wave_twin.motion import segment_hits_vehicle
from wave_twin.numerics import free_space_coefficient, SPEED_OF_LIGHT_M_S


def validate(run, frames):
    checks = {'frame_count': len(frames), 'geometry_maximum_error_m': max(f.geometry_maximum_error_m for f in frames)}
    scenario = run.scenario
    if scenario.id == 'free-space-motion':
        amp, coeff, delay = [], [], []
        for frame in frames:
            assert len(frame.frame.paths) == 2
            entities = {e.id: e for e in frame.frame.entities}
            for path in frame.frame.paths:
                distance = math.dist(entities[path.transmitter_id].position_m, entities[path.receiver_id].position_m)
                expected = free_space_coefficient(distance, scenario.solver.frequency_hz)
                actual = complex(path.coefficient_real, path.coefficient_imag)
                amp.append(abs(abs(actual) / abs(expected) - 1))
                coeff.append(abs(actual - expected) / abs(expected))
                delay.append(abs(path.delay_s - distance / SPEED_OF_LIGHT_M_S))
        assert max(amp) < 2e-5 and max(coeff) < .002 and max(delay) < 1e-12
        checks.update(max_amplitude_relative_error=max(amp), max_complex_relative_error=max(coeff), max_delay_error_s=max(delay))
    if scenario.id in ('controlled-obstruction', 'urban-obstruction'):
        observed, expected = [], []
        for frame in frames:
            tx, rx = frame.frame.entities
            clear = not segment_hits_vehicle(tx.position_m, rx.position_m, scenario.vehicles[0], frame.vehicle_poses[0])
            los = any(p.kind == 'los' for p in frame.frame.paths)
            observed.append(los); expected.append(clear)
        assert observed == expected and observed[0] and not all(observed) and observed[-1]
        checks.update(observed_los=observed, cpu_vehicle_intersection_los=expected)
    if scenario.id == 'controlled-reflection':
        residuals, lengths, valid = [], [], []
        for frame in frames:
            tx, rx = [np.asarray(e.position_m) for e in frame.frame.entities]
            image = tx.copy(); image[1] *= -1
            fraction = -image[1] / (rx[1] - image[1])
            point = image + fraction * (rx - image)
            inside = bool(-20 < point[0] < 20 and 0 < point[2] < 15)
            paths = [p for p in frame.frame.paths if p.kind == 'specular']
            valid.append(inside)
            assert len(paths) == int(inside)
            for p in paths:
                residuals.append(float(np.linalg.norm(np.asarray(p.vertices_m[1]) - point)))
                lengths.append(abs(p.delay_s * SPEED_OF_LIGHT_M_S - float(np.linalg.norm(rx - image))))
        assert max(residuals) < .001 and max(lengths) < .001 and any(valid) and not all(valid)
        checks.update(valid_finite_reflection=valid, max_image_point_error_m=max(residuals), max_reflection_delay_length_error_m=max(lengths))
    checks['path_counts'] = [len(f.frame.paths) for f in frames]
    checks['status'] = 'passed'
    return checks


def main():
    stamp = sys.argv[1] if len(sys.argv) > 1 else datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    evidence = ROOT / 'docs/phase2' / ('validation-' + stamp)
    evidence.mkdir(parents=True, exist_ok=True)
    report = {'captured_at': datetime.now(timezone.utc).isoformat(), 'purpose': 'controlled numerical validation and short urban demonstrations, not field measurements', 'runs': []}
    for scenario in demos():
        save_scenario(scenario)
        identity = 'phase2-' + scenario.id + '-' + stamp
        run = read_run(identity) if (RUNS / identity).exists() else create_run(identity, scenario)
        command = [sys.executable, '-m', 'wave_twin.dynamic_worker', '--root', str(RUNS), '--run-id', identity]
        child = subprocess.CompletedProcess(command, 0, "", "") if run.state == "completed" else subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=240)
        if child.stdout or child.stderr:
            (evidence / (scenario.id + '.log')).write_text(child.stdout + child.stderr, encoding='utf-8')
        run = read_run(identity)
        assert child.returncode == 0 and run.state == 'completed', run.error
        frames = [read_frame(identity, i) for i in range(run.expected_frames)]
        checks = validate(run, frames)
        report['runs'].append({'id': identity, 'scenario_id': scenario.id, 'command': command, 'exit_code': child.returncode, 'checks': checks, 'timings_s': run.timings_s, 'frame_timings': [f.timings_s for f in run.frames], 'packages': run.packages, 'gpu_memory': run.gpu_memory, 'bytes': sum(f.bytes for f in run.frames)})
        (evidence / 'validation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(scenario.id, checks, flush=True)
    report['status'] = 'passed'
    (evidence / 'validation.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(evidence, flush=True)


if __name__ == '__main__':
    main()

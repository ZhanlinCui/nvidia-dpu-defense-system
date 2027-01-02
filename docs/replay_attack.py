#!/usr/bin/env python3
"""
Replay the simulated attacks against the detector and defence controller in this repository.

    python3 docs/replay_attack.py [runs per attack]

The app samples once a second, so the result depends on where an attack starts between two
samples. Each run picks that moment at random. The clock is simulated: 20,000 runs of each
attack take about a minute and need nothing beyond the standard library.
"""
import contextlib
import io
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import anomaly_detector
import defense_controller
import telemetry_simulator

ATTACKS = {"ddos": "ddos_attack", "resource_exhaustion": "resource_exhaustion", "packet_loss": "packet_loss"}


class Clock:
    """Stands in for the time module, so a minute of traffic takes no time at all."""
    now = 1e9

    def time(self):
        return self.now


clock = Clock()
for module in (anomaly_detector, defense_controller, telemetry_simulator):
    module.time = clock


def run(attack, respond):
    """Six quiet samples, then the attack. Returns (seconds until it acts or names it, packets/s, highest quiet score)."""
    simulator = telemetry_simulator.TelemetrySimulator()
    detector = anomaly_detector.AnomalyDetector()
    controller = defense_controller.DefenseController(simulator)
    first, start = clock.now, clock.now + 5 + random.random()
    quiet = 0.0
    for second in range(20):
        clock.now = first + second
        if clock.now >= start and not simulator.anomaly_mode:
            simulator.anomaly_mode, simulator.anomaly_type, simulator.anomaly_start_time = True, attack, start
        sample = simulator.get_metrics()
        result = detector.detect_anomaly(sample, controller)
        if clock.now < start:
            quiet = max(quiet, result["risk_score"])
        elif respond and result["is_anomaly"]:
            controller.trigger_defense(result["risk_score"], result["anomaly_type"])
            return clock.now - start, sample["packets_per_sec"], quiet
        elif not respond and result["anomaly_type"] == ATTACKS[attack]:
            return clock.now - start, sample["packets_per_sec"], quiet
    return None, None, quiet


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    random.seed(7)
    highest_quiet = 0.0
    print(f"{runs:,} runs per attack\n")
    print(f"{'attack':<22}{'acts: median':>13}{'worst':>8}{'never':>7}    {'named: earliest':>15}{'median':>8}{'never':>8}")
    for attack in ATTACKS:
        acted, named, missed, unnamed = [], [], 0, 0
        for _ in range(runs):
            for respond in (True, False):
                clock.now += 600 + random.random() * 600
                with contextlib.redirect_stdout(io.StringIO()):
                    seconds, packets, quiet = run(attack, respond)
                highest_quiet = max(highest_quiet, quiet)
                if respond:
                    acted.append((seconds, packets)) if seconds is not None else None
                    missed += seconds is None
                else:
                    named.append(seconds) if seconds is not None else None
                    unnamed += seconds is None
        times = [seconds for seconds, _ in acted]
        row = f"{attack:<22}{statistics.median(times):>12.2f}s{max(times):>7.2f}s{missed / runs:>7.0%}    "
        row += f"{min(named):>14.2f}s{statistics.median(named):>7.2f}s{unnamed / runs:>8.0%}" if named else f"{'-':>15}{'-':>8}{unnamed / runs:>8.0%}"
        print(row)
        if attack == "ddos":
            peak = max(packets for _, packets in acted)
    print(f"\nHighest traffic when it acted on a DDoS: {peak:,} packets per second, against a peak of 11,000")
    print(f"Highest score in {runs * 2 * len(ATTACKS) * 6:,} quiet samples: {highest_quiet:.0f}. FengYu acts above {anomaly_detector.AnomalyDetector().anomaly_threshold:.0f}")


if __name__ == "__main__":
    main()

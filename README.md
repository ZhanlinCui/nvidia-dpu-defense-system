<p align="center">
  <img src="./docs/images/readme-cover.webp" alt="FengYu 风御: a folding screen holding back the wind" width="100%">
</p>

# FengYu 风御

**Network defence belongs next to the network card. FengYu detects an attack, picks a playbook and responds, before the traffic reaches the host.**

Champion, 2025 NVIDIA DPU Hackathon, Greater China.

<p align="center">
  <img src="./docs/images/figure-attack-trace.svg" alt="Two runs of the same simulated DDoS. Without a response traffic climbs to 11,000 packets per second and stays there. With automatic defence it is cut off one second after the attack starts, at 3,000 packets per second. The right side lists the four response playbooks." width="100%">
</p>

The attack in the figure ramps for five seconds. With automatic defence on, FengYu catches it in the first. Both curves come from this repository's simulator, rule detector and defence controller, so you can reproduce them on a laptop with no BlueField card.

## Run the attack yourself

```bash
git clone https://github.com/MavCui/nvidia-dpu-cybersec-defense-system.git
cd nvidia-dpu-cybersec-defense-system

pip install -r requirements.txt
pip install -r requirements_ai.txt   # PyTorch and training tools

python3 run.py                       # http://localhost:5002
```

1. Start the simulation and let the baseline settle.
2. Switch to **manual** mode and trigger a DDoS. The score goes to 100 and stays there.
3. Switch back to **automatic** and trigger it again. The defence clears it.

![FengYu dashboard during a simulated DDoS: risk score 100, two critical alerts, packet rate climbing](docs/images/dashboard-ddos-alert.png)

## The design

```mermaid
flowchart LR
    T["Telemetry<br/>9 signals per second"] --> R["Rule detector<br/>answers now"]
    T --> L["LSTM detector<br/>reads the last 10 seconds"]
    R --> D["Defence controller"]
    D --> A["Playbook<br/>2 or 3 actions"]
    A -.->|"state feedback"| T
    R -->|0.3| H["Hybrid score"]
    L -->|0.7| H
    H --> V["Forecast, timeline<br/>and heatmap"]
```

**Fast path and slow path are separate.** Rules can judge a single sample, so they trigger the response. The LSTM needs ten samples of history before it has an opinion, so its hybrid score feeds the analysis views. An attack that peaks in five seconds cannot wait for a ten-second window.

**The playbook depends on the attack.** The controller matches the attack type first. While the type is still unclear, it falls back to the severity of the score. Every playbook carries an expiry, so a defence does not outlive its reason. See [`defense_controller.py`](defense_controller.py).

**An operator can always step in.** Automatic and manual modes switch at runtime, and any active defence can be turned off from the dashboard.

## What is real, and what is simulated

| Part | State |
|---|---|
| Detection, playbooks, feedback loop, dashboard | Runs from this repository |
| LSTM weights and training script | Included in [`models/`](models/) and [`examples/`](examples/) |
| Telemetry and attacks | Simulated |
| Defence actions | Change the simulator's state; they do not program a firewall or a DPU |
| DOCA collector for BlueField | C source in [`src/dpu_apps/`](src/dpu_apps/telemetry/telemetry_collector.c), not called by the demo |
| Accuracy and latency benchmark | Not published |

<details>
<summary><b>Repository map</b></summary>

| Path | Contents |
|---|---|
| [`app.py`](app.py) | Flask API, simulation loop and dashboard server |
| [`anomaly_detector.py`](anomaly_detector.py) | Rule scoring and attack classification |
| [`integrate_ai_detector.py`](integrate_ai_detector.py) | Rule and LSTM fusion, forecasts |
| [`defense_controller.py`](defense_controller.py) | Playbooks, actions and mode switching |
| [`telemetry_simulator.py`](telemetry_simulator.py) | Traffic and attack generation |
| [`src/ai_engine/`](src/ai_engine/) | Model, inference and training |
| [`docs/`](docs/) | Competition notes and [development without hardware](docs/development_without_hardware.md) |

</details>

## Team

**Maverick (Zhanlin) Cui**, project lead and chief architect · **Zeke**, blockchain and AI · **Yan Yang**, AI development

## Licence

Source-available under [PolyForm Noncommercial 1.0.0](LICENSE). Personal, research and educational use is allowed. **Commercial use is not.**

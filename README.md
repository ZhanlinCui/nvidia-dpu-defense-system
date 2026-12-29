<p align="center">
  <img src="./docs/images/readme-cover.webp" alt="FengYu 风御: a folding screen holding back the wind" width="100%">
</p>

# FengYu 风御

**Network defense for the data processing unit: detect, decide and respond beside the network card.**

[![2025 NVIDIA DPU Hackathon champion](https://img.shields.io/badge/NVIDIA_DPU_Hackathon-2025_Champion-76B900?style=flat-square&logo=nvidia&logoColor=white)](#team)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![PyTorch](https://img.shields.io/badge/PyTorch-LSTM-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)](src/ai_engine/models/simple_lstm.py)
[![License: Noncommercial](https://img.shields.io/badge/License-Noncommercial-orange?style=flat-square)](LICENSE)

FengYu scores live traffic with rules and a neural network together, then picks a defense strategy to match. It won the 2025 NVIDIA DPU Hackathon, Greater China. The demo runs on simulated telemetry, so you can try the full loop without a BlueField card.

![FengYu dashboard during a simulated DDoS: risk score 100, two critical alerts, packet rate climbing](docs/images/dashboard-ddos-alert.png)

<sub>Manual mode, seconds after triggering a simulated DDoS. In automatic mode the defense controller responds and the score falls back.</sub>

## Quick Start

```bash
git clone https://github.com/MavCui/nvidia-dpu-cybersec-defense-system.git
cd nvidia-dpu-cybersec-defense-system

pip install -r requirements.txt
pip install -r requirements_ai.txt   # PyTorch and training tools

python3 run.py
```

Open `http://localhost:5002`, start the simulation, then trigger a DDoS or resource-exhaustion event. Switch to manual mode if you want to watch the alert before the defense clears it.

## How It Works

```mermaid
flowchart LR
    T[Telemetry<br/>simulator or DOCA] --> R[Rule detector]
    T --> L[LSTM detector<br/>9 features, 2 layers]
    R -->|0.3| F[Risk score<br/>0 to 100]
    L -->|0.7| F
    F --> D[Defense controller]
    D --> A[Rate limits, throttling,<br/>inspection, retries]
    A -.->|state feedback| T
    F --> W[Dashboard and API]
```

**Two detectors, one score.** Rules are easy to explain; the LSTM reads patterns over time. The hybrid detector weights them 0.3 and 0.7, and both weights can be changed at runtime ([source](integrate_ai_detector.py)).

**The attack type picks the response.** Four strategies cover ten actions ([source](defense_controller.py)):

| Threat | Response | Duration |
|---|---|---|
| DDoS | Rate limit, connection limit, drop suspicious packets | 5 min |
| Resource exhaustion | CPU throttle, memory limit, error monitoring | 3 min |
| Packet loss | Retry mechanism, buffer optimization | 2 min |
| Suspicious behavior | Traffic analysis, encryption monitoring | 4 min |

**An operator stays in control.** The dashboard switches between automatic and manual defense, and any active defense can be disabled.

## Status

| Part | State |
|---|---|
| Simulated telemetry, hybrid detection, defense loop, dashboard | Runs from this repository |
| LSTM weights and training script | Included in [`models/`](models/) and [`examples/`](examples/) |
| DOCA telemetry collector for BlueField | C source in [`src/dpu_apps/`](src/dpu_apps/telemetry/telemetry_collector.c); the demo app does not call it |
| Detection accuracy and latency benchmark | Not published yet |

In the demo, defense actions change the simulator's state. They do not program a real firewall or DPU.

## Repository Map

| Path | Contents |
|---|---|
| [`app.py`](app.py) | Flask API and dashboard server |
| [`integrate_ai_detector.py`](integrate_ai_detector.py) | Rule and LSTM fusion |
| [`anomaly_detector.py`](anomaly_detector.py) | Rule-based scoring and classification |
| [`defense_controller.py`](defense_controller.py) | Strategies, actions and mode switching |
| [`telemetry_simulator.py`](telemetry_simulator.py) | Traffic and attack simulation |
| [`src/ai_engine/`](src/ai_engine/) | Model, inference, forecasting and training |
| [`docs/`](docs/) | Competition notes and hardware-free development |

## Team

- **Maverick (Zhanlin) Cui** · project lead and chief architect
- **Zeke** · blockchain and AI
- **Yan Yang** · AI development

## License

Source-available under [PolyForm Noncommercial 1.0.0](LICENSE). Personal, research and educational use is allowed; **commercial use is not**.

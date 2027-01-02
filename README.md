<p>
<picture>
  <source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="./docs/images/hero-mobile.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="./docs/images/hero.webp">
  <source type="image/avif" media="(max-width: 600px)" srcset="./docs/images/hero-mobile.avif">
  <source type="image/avif" srcset="./docs/images/hero.avif">
  <source media="(max-width: 600px)" srcset="./docs/images/hero-mobile.webp">
  <img src="./docs/images/hero.webp" width="100%" alt="FengYu 风御. Smoke in a wind tunnel meets the two characters, splits around them and leaves a calm pocket behind.">
</picture>
</p>

**English** · [简体中文](README.zh-CN.md)

**Network defence belongs next to the network card.** FengYu scores the traffic every second and responds while an attack is still building, before it reaches the host.

Champion, 2025 NVIDIA DPU Hackathon, Greater China.

## It acts before the attack has a name

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/trace-en-mobile.svg">
  <img src="./docs/images/trace-en.svg" width="100%" alt="Two runs of the same simulated DDoS. With no response, traffic climbs from 1,000 to 11,000 packets per second in five seconds and stays there; the detector only calls it ddos_attack at second three. With FengYu responding, the attack is cut at second one, at 3,000 packets per second.">
</picture>
</p>

In this run the detector needs three seconds to call the attack a DDoS, because the name requires more than 5,000 packets and 500 connections per second.

FengYu doesn't wait for the name. One second in, the sample already scores 80 out of 100, so the defence goes up at 3,000 packets per second instead of 11,000.

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/score-en-mobile.svg">
  <img src="./docs/images/score-en.svg" width="100%" alt="How one sample is scored. Second 0 scores 24. Second 1 scores 80: connections 35, surge 20, drops 15, errors 8, CPU 2. FengYu acts above 40.">
</picture>
</p>

Five signals add up to one score. Four come from the newest sample alone; the fifth checks how sharply traffic rose over the last three. Quiet traffic never scored above 36 in 720,000 samples, so the threshold of 40 stays clear of the noise.

One good run could be luck. The app samples once a second, so a lot depends on when an attack begins. [`docs/replay_attack.py`](docs/replay_attack.py) starts it at every possible moment:

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/replay-en-mobile.svg">
  <img src="./docs/images/replay-en.svg" width="100%" alt="20,000 simulated attacks of each of three kinds. DDoS: FengYu acts after a median of 0.7 seconds, and the name arrives after 2.5. Packet loss: 0.8 and 3.0 seconds. Resource exhaustion: FengYu acts after 2.0 seconds, and the attack never gets a name.">
</picture>
</p>

It acted on a DDoS within 1.3 seconds every time, before traffic passed 3,600 packets per second. Resource exhaustion never crosses a naming limit at all. It was stopped anyway, on its score.

## Four playbooks

A named attack gets the playbook written for it. An unnamed one gets the playbook for its score.

| Playbook | Score above | What it does |
|---|---|---|
| **DDoS** | 90 | Limits rate and connections, drops suspicious traffic for 5 minutes |
| **Resource exhaustion** | 80 | Throttles CPU, caps memory and watches errors for 3 minutes |
| **Packet loss** | 70 | Retries with backoff and resizes buffers for 2 minutes |
| **Suspicious behaviour** | 40 | Inspects traffic and its encryption ratio for 4 minutes |

Limits tighten as the score rises: the packet limit is 800 a second at a score of 40, and 500 at 100. An operator can switch to manual at any time, trigger a defence by hand, or turn one off. See [`defense_controller.py`](defense_controller.py).

## Run the attack yourself

You need Python 3.9 to 3.12. No BlueField card is required.

```bash
git clone https://github.com/MavCui/nvidia-dpu-cybersec-defense-system.git
cd nvidia-dpu-cybersec-defense-system

pip install -r requirements.txt
pip install torch pandas

python3 run.py                       # http://localhost:5002
```

1. Press **启动模拟** to start the simulation, and let the baseline settle.
2. In **自动模式** (automatic), press **触发DDoS**. You see one small bump, then calm.
3. Switch to **手动模式** (manual) and trigger it again. Nobody steps in, and traffic climbs to 11,000.

![The FengYu dashboard during those two runs. The automatic run is a small bump; the manual run climbs to 11,000 packets per second with the risk score at 100.](docs/images/dashboard.webp)

To measure the response times above, run `python3 docs/replay_attack.py`. It needs only the standard library.

## Why the card

A flooded server is the worst place to run the code that is meant to save it.

A BlueField DPU has its own Arm cores on the network card. NVIDIA describes it as [a computer in front of a computer, isolated from the host's CPU](https://networking-docs.nvidia.com/bf3dpu/introduction), and in its default mode [all traffic to the host passes through a switch those cores control](https://networking-docs.nvidia.com/bsp/4.13.4/modes-of-operation). Detection and response there keep their own compute when the host is under load.

That shaped three decisions:

- **Rules respond, the model advises.** Rules can judge one sample. The LSTM needs ten, so it feeds the forecast, timeline and heatmap and never holds up a response.
- **The detector is small.** It adds up five numbers a second, which costs the card's cores next to nothing.
- **Simulator and collector share one vocabulary.** The [DOCA collector](src/dpu_apps/telemetry/telemetry_collector.c) fills the same nine metrics that the simulator produces, ten times a second.

## What is real, and what is simulated

| Part | State |
|---|---|
| Detection, playbooks, feedback loop, dashboard | Run from this repository |
| Telemetry and attacks | Simulated, one sample per second |
| Response times | Measured on those simulated attacks, not on live traffic |
| Defence actions | Change the simulator's state. They don't program a firewall or a DPU |
| DOCA collector for BlueField | C source. The demo doesn't call it |
| LSTM | Network, training script and weights are included. The saved weights don't match the current network's output layer, so the demo runs it untrained |

<details>
<summary><b>Repository map</b></summary>

| Path | Contents |
|---|---|
| [`app.py`](app.py) | Flask API, simulation loop, dashboard server |
| [`anomaly_detector.py`](anomaly_detector.py) | Rule scoring and attack names |
| [`defense_controller.py`](defense_controller.py) | Playbooks, rules, automatic and manual modes |
| [`telemetry_simulator.py`](telemetry_simulator.py) | Traffic and three kinds of attack |
| [`integrate_ai_detector.py`](integrate_ai_detector.py) | Combines rule and LSTM scores, 0.3 to 0.7 |
| [`src/ai_engine/`](src/ai_engine/) | LSTM, forecasts, training data |
| [`src/dpu_apps/`](src/dpu_apps/) | DOCA telemetry collector |
| [`docs/`](docs/) | Attack replay, competition notes, [working without hardware](docs/development_without_hardware.md) |

To retrain the model, install [`requirements_ai.txt`](requirements_ai.txt) and run [`examples/train_ai_model.py`](examples/train_ai_model.py).

</details>

## Team

**Maverick (Zhanlin) Cui**, project lead and chief architect  
**Zeke**, blockchain and AI  
**Yan Yang**, AI development

## Licence

Source-available under [PolyForm Noncommercial 1.0.0](LICENSE). Personal, research and educational use is allowed. **Commercial use is not.**

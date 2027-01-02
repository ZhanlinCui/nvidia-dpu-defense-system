<p>
<picture>
  <source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="./docs/images/hero-zh-mobile.webp">
  <source media="(prefers-reduced-motion: reduce)" srcset="./docs/images/hero-zh.webp">
  <source type="image/avif" media="(max-width: 600px)" srcset="./docs/images/hero-zh-mobile.avif">
  <source type="image/avif" srcset="./docs/images/hero-zh.avif">
  <source media="(max-width: 600px)" srcset="./docs/images/hero-zh-mobile.webp">
  <img src="./docs/images/hero-zh.webp" width="100%" alt="风御 FengYu。风洞里的烟线撞上这两个字，向两侧分开，在字的身后留出一片静止的空间。">
</picture>
</p>

[English](README.md) · **简体中文**

**网络防御，应该紧挨着网卡。** 风御每秒给流量打一次分，在攻击还在爬升、还没打到主机时就出手。

2025 NVIDIA DPU 黑客松大中华区冠军。

## 攻击还没有名字，它已经动手

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/trace-zh-mobile.svg">
  <img src="./docs/images/trace-zh.svg" width="100%" alt="同一次模拟 DDoS 跑两遍。无人响应时，流量五秒内从每秒 1,000 个包涨到 11,000 个并停在那里，检测器到第 3 秒才认出 ddos_attack。风御响应时，第 1 秒就把攻击切断在每秒 3,000 个包。">
</picture>
</p>

在这次运行里，检测器要到第 3 秒才敢叫它 DDoS，因为这个名字要求每秒超过 5,000 个包、500 个连接。

风御不等名字。第 1 秒的采样已经打出 80 分，防御在每秒 3,000 个包时就启动，而不是等到 11,000。

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/score-zh-mobile.svg">
  <img src="./docs/images/score-zh.svg" width="100%" alt="一个采样怎么打分。第 0 秒 24 分。第 1 秒 80 分：连接数 35，突增 20，丢包 15，错误 8，CPU 2。超过 40 分风御就行动。">
</picture>
</p>

五个信号加成一个分数。四个只看最新一次采样，第五个看最近三次里流量涨得有多急。72 万个平静采样里，最高也只有 36 分，所以 40 分这条线不会被噪声碰到。

跑得漂亮一次可能是运气。程序每秒采样一次，攻击从哪一刻开始，结果就会不同。[`docs/replay_attack.py`](docs/replay_attack.py) 把每一种起始时刻都试了一遍：

<p>
<picture>
  <source media="(max-width: 600px)" srcset="./docs/images/replay-zh-mobile.svg">
  <img src="./docs/images/replay-zh.svg" width="100%" alt="三种模拟攻击各 20,000 次。DDoS：风御中位 0.7 秒动手，名字中位 2.5 秒才出现。丢包：0.8 秒和 3.0 秒。资源耗尽：风御中位 2.0 秒动手，攻击始终没有名字。">
</picture>
</p>

面对 DDoS，它每一次都在 1.3 秒内动手，流量从没超过每秒 3,600 个包。资源耗尽从头到尾都没碰到任何一条命名标准，照样凭分数被拦下。

## 四套剧本

认出名字的攻击，用为它写好的剧本；认不出的，按分数选剧本。

| 剧本 | 分数 | 做什么 |
|---|---|---|
| **DDoS** | 90 分以上 | 限速、限连接、丢弃可疑流量，持续 5 分钟 |
| **资源耗尽** | 80 分以上 | 压低 CPU、限制内存、盯住错误，持续 3 分钟 |
| **丢包** | 70 分以上 | 退避重试、调整缓冲区，持续 2 分钟 |
| **可疑行为** | 40 分以上 | 检查流量和加密比例，持续 4 分钟 |

分数越高，限制越紧：40 分时每秒放行 800 个包，100 分时只放行 500 个。运维人员随时可以切到手动模式、亲手触发防御，或者把它关掉。见 [`defense_controller.py`](defense_controller.py)。

## 自己打一次

需要 Python 3.9 到 3.12，不需要 BlueField 网卡。

```bash
git clone https://github.com/MavCui/nvidia-dpu-cybersec-defense-system.git
cd nvidia-dpu-cybersec-defense-system

pip install -r requirements.txt
pip install torch pandas

python3 run.py                       # http://localhost:5002
```

1. 点 **启动模拟**，等基线稳定。
2. 在 **自动模式** 下点 **触发DDoS**：曲线只鼓起一个小包，随后恢复平静。
3. 切到 **手动模式** 再触发一次：没有人出手，流量一路涨到 11,000。

![这两次运行时的风御仪表盘。自动模式只有一个小鼓包；手动模式涨到每秒 11,000 个包，风险分停在 100。](docs/images/dashboard.webp)

想复现上面的响应时间，运行 `python3 docs/replay_attack.py`，只用到标准库。

## 为什么放在网卡上

被流量淹没的服务器，最不适合运行救它的那段代码。

BlueField DPU 在网卡上自带 Arm 核心。NVIDIA 称它为[「计算机前面的计算机」，与主机 CPU 完全隔离](https://networking-docs.nvidia.com/bf3dpu/introduction)；在默认模式下，[进出主机的流量都要经过由这些核心控制的交换机](https://networking-docs.nvidia.com/bsp/4.13.4/modes-of-operation)。检测和响应放在这里，主机再忙，它们也有自己的算力。

由此定下三件事：

- **规则负责出手，模型负责参谋。** 规则看一个采样就能判断；LSTM 要看十个，所以它只供给预测、时间线和热力图，从不拖慢响应。
- **检测器要小。** 每秒只加五个数，几乎不占网卡核心的算力。
- **模拟器和采集器说同一种话。** [DOCA 采集器](src/dpu_apps/telemetry/telemetry_collector.c)每秒十次，填的正是模拟器产生的那九个指标。

## 哪些是真的，哪些是模拟的

| 部分 | 状态 |
|---|---|
| 检测、剧本、反馈闭环、仪表盘 | 由本仓库直接运行 |
| 遥测与攻击 | 模拟，每秒一个采样 |
| 响应时间 | 在上述模拟攻击上测得，不是真实流量 |
| 防御动作 | 改变模拟器的状态，不会下发到防火墙或 DPU |
| BlueField 的 DOCA 采集器 | C 源码，演示不会调用 |
| LSTM | 网络、训练脚本和权重都在仓库里。已保存的权重与当前网络的输出层对不上，所以演示中它是未训练状态 |

<details>
<summary><b>仓库地图</b></summary>

| 路径 | 内容 |
|---|---|
| [`app.py`](app.py) | Flask 接口、模拟循环、仪表盘服务 |
| [`anomaly_detector.py`](anomaly_detector.py) | 规则打分与攻击命名 |
| [`defense_controller.py`](defense_controller.py) | 剧本、规则、自动与手动模式 |
| [`telemetry_simulator.py`](telemetry_simulator.py) | 流量与三种攻击 |
| [`integrate_ai_detector.py`](integrate_ai_detector.py) | 规则分与 LSTM 分按 0.3 比 0.7 合并 |
| [`src/ai_engine/`](src/ai_engine/) | LSTM、预测、训练数据 |
| [`src/dpu_apps/`](src/dpu_apps/) | DOCA 遥测采集器 |
| [`docs/`](docs/) | 攻击重放、参赛笔记、[没有硬件时如何开发](docs/development_without_hardware.md) |

重新训练模型：安装 [`requirements_ai.txt`](requirements_ai.txt)，再运行 [`examples/train_ai_model.py`](examples/train_ai_model.py)。

</details>

## 团队

**崔湛林（Maverick）**，项目负责人、首席架构师  
**Zeke**，区块链与 AI  
**Yan Yang**，AI 开发

## 许可证

源码公开，采用 [PolyForm Noncommercial 1.0.0](LICENSE)。个人、研究和教学可以使用，**禁止商用**。

# Micro-V2P | APEX ALTA

Micro-V2P is a laptop-based **proof of concept**, inspired by pedestrian/motorcycle interactions at Broadway Gate G1 in Chennai. It flags when a detected pedestrian is inside a manually configured crossing and a tracked motorcycle is approaching that zone. It is not a road deployment, proven collision predictor, or a validated safety system.

## Real-life application: a school crossing

![Illustrative school crossing with a blocked view; not a street photo or a surveyed map](docs/scene-schematic.svg)

The scenario is inspired by **Broadway / Prakasam Salai near St Gabriel’s School Gate G1**. Parking or loading can block the view of someone approaching the crossing. This is an original, not-to-scale schematic, not a photograph of Gate G1. See [the Chennai sources and what the prototype can actually show](docs/real-world-application.md).

## Where the data and NVIDIA fit

![Two paths: tested pretrained YOLO inference versus a proposed NVIDIA TAO training experiment](docs/inference-vs-tao.svg)

- **Tested:** The public Hanoi clip and staged laptop webcam fed [COCO-pretrained Ultralytics YOLO26n](https://docs.ultralytics.com/models/yolo26/) without training or changing weights. Python converted detections into zone and approach observations; Rust then chose an alert status. No real-positive alert was verified on the unlabelled clip.
- **Proposed:** Use consented, annotated pedestrian and motorcycle clips to fine-tune a separate model with [NVIDIA TAO](https://docs.nvidia.com/tao/tao-toolkit/latest/text/getting_started.html) on a supported GPU, export ONNX, and compare against YOLO on separate held-out clips. The training footage would have to be sourced and approved; TAO is the toolkit, not the dataset. **No NVIDIA dataset, TAO training, live-road test, or phone validation took place.**

## How it works

| Step | Implementation | Reason |
|---|---|---|
| Capture | OpenCV (Python), local webcam or video | Same camera API for a staged test and repeatable clip playback. |
| Detect and track | Pretrained Ultralytics YOLO26n + ByteTrack (Python) | Reuses detector weights on CPU; track IDs allow comparison across frames. No training required. |
| Extract geometry | Normalized bounding-box feet plus short, bounded lookahead (Python) | Keeps the geometry tied to the video feed without confusing pixels with meters. Inspect the editable zone in zone.json. |
| Decide | Rust process, line-delimited JSON over standard input/output | The policy is deterministic and bounded per observation, independently testable and replayable without the ML stack. |
| Display/evidence | OpenCV overlay, JSONL, summary JSON | Shows what triggered, records results and timing; no server or uploads needed. |

The Rust verdict is alert, no_alert, or unknown. A result of no_alert means the rule did not fire, **not that crossing is safe**. A failed capture read or stale/reordered observation produces unknown when it reaches the app. The demo is not an independent real-time watchdog. Occlusion, dropped detections, track switches, motion of the camera, and bad zone calibration can produce misses or false alerts. Phone vibration and on-road tests are **not implemented or claimed**.

## Launch locally

On Windows, prerequisites are Python 3.11 x64, Rust/Cargo with its Windows build tools, and internet for the first dependency and model download. Existing camera drivers remain unchanged. Windows camera permission must already allow desktop apps to read the webcam. A working clip mode does not depend on camera access.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cargo build --locked
.\scripts\fetch_sample.ps1
.\.venv\Scripts\python.exe app.py --source local-media/hanoi.webm --stride 3 --max-frames 120 --show
```

If the Windows Python alias is unavailable, call your existing Python 3.11 executable directly to create the virtual environment.

In VS Code, open this folder and select **Terminal → Run Task → Micro-V2P: run sample clip** after setup. In the preview window, press Q to stop. To open a brief webcam preview using the same app:

```powershell
.\.venv\Scripts\python.exe app.py --source 0 --show --max-frames 40 --output runs/webcam
```

Use a consented staged clip or keep the webcam pointed at a controlled setup. Local media, model weights and local results are ignored by Git. Webcam mode does not save image frames; recorded observations stay in runs/. Delete or avoid sharing local output when it contains sensitive data. Only metadata/aggregate measurements from non-private tests belong in the public repository.

## Test in layers

```powershell
cargo test --locked
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Get-Content tests/scenarios.jsonl | .\target\debug\micro-v2p.exe
```

Expected verdict sequence for these designed observations: **alert → no_alert → unknown**. These fixtures test policy and image geometry; they are not independent measurements of detector accuracy. The Hanoi clip checks capture, detection, tracking, decision exchange and outputs together but is **not** labelled and is not Chennai footage. To validate alert quality, stage paired cases from a fixed view, label crossing/approach events before running, hold out entire clips, and report missed events, false alerts and median/p95 processing latency.

Sample video: [Hanoi traffic](https://commons.wikimedia.org/wiki/File:Hanoi_traffic.ogv), Nick Nguyen, CC BY-SA 2.0. The fetch script stores it locally, not in this repository. Any local annotated derivative keeps the source attribution and applicable share-alike license. See [Ultralytics tracking](https://docs.ultralytics.com/modes/track/) for the tracking API.

## Phase two: NVIDIA TAO, separate experiment

Only if the baseline has systematic misses: label consented staged footage, split by clip/camera, fine-tune a separate supported detector with a frozen backbone on a compatible NVIDIA GPU, export ONNX, and adapt its detections to the same observation pipeline. Compare on unseen footage with the same Rust policy and target hardware before switching. No TAO training or export is part of the baseline. See [TAO setup](https://docs.nvidia.com/tao/tao-toolkit/latest/text/getting_started.html).

Code: AGPL-3.0-only. Third-party software, weights and footage retain their own license terms.

## Verified laptop run

[See measured timing, detections, and limitations](evidence/windows-smoke.md).

## Real-world application

[See the Chennai school-gate design case, schematic, and evidence limits](docs/real-world-application.md).

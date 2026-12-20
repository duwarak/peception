# Measured laptop smoke test

**Dec 20, 2026 • Windows • CPU • YOLO26n + ByteTrack → Rust JSONL process**

| Test | Inputs | Observed |
|---|---|---|
| Rust rule tests | Four designed cases | 4 passed |
| Python geometry tests | Crossing/approach and receding/bystander | 2 passed |
| Protocol replay | Three fixture observations | alert → no_alert → unknown |
| Hanoi clip | 120 processed frames, stride 3, 416 model input | 16.544 s; 7.25 processed frames/s; 9 person boxes; 2 motorcycle boxes; 120 no_alert |
| Laptop webcam | Five processed frames, stride 1, 416 model input | 0.373 s; 13.41 processed frames/s; five no_alert; no image saved |

![Laptop smoke test summary](./clip-smoke.svg)

Clip median processing latency **113.68 ms**, p95 **147.75 ms**, measured from immediately after frame capture through Python tracking/geometry and the Rust reply. Whole-run FPS includes startup; it is not the inverse of the median. Counts are bounding boxes summed across frames, not distinct people/vehicles. The webcam check is intentionally brief and is not a throughput benchmark. The public traffic clip is unlabelled and does not show a verified conflict for our chosen image-space zone. These runs demonstrate working integration only, not crossing accuracy, crash reduction, or safety performance.

Reproduce the clip run with the setup in [README](../README.md). Inspect runs/latest/events.jsonl and summary.json locally. Hanoi video and derived snapshots are not published with this repo.

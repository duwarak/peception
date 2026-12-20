# Micro‑V2P: real-world application and evidence

## The problem at a Chennai school gate

**Design case:** Broadway / Prakasam Salai near St Gabriel’s Higher Secondary School, Gate G1. The [CAG school-zone report, PDF page 40](https://www.cag.org.in/sites/default/files/database/Safe%20School%20Zones%20Final.pdf#page=40) describes kerbside parking/loading and constrained or obstructed pedestrian space. It is an observational audit from July–September 2024, published in 2025 ([publisher’s report page](https://www.cag.org.in/database/safe-school-zones-enhancing-sustainable-mobility-creating-safe-school-routes-chennai)). The [ITDP Chennai corridor profile, PDF page 89](https://itdp.in/wp-content/uploads/2025/11/Situational-Analysis-Chennai-Final.pdf#page=89) reports a **0.94 km** audited corridor, **9 obstructions per 100 m**, and **42% of recorded obstructions attributed to parking**. The ITDP figures are corridor-level, not counts at Gate G1, live data, percentages of road occupied, or exposure/crash estimates. [Publisher’s corridor study](https://itdp.in/resource/situational-analysis-of-chennai-streets/).

![Illustrative scene: a person at a crossing zone and a motorcycle approaching, with occlusion by a loading vehicle.](scene-schematic.svg)

This original schematic is **not to scale**. It is not a street photograph, survey, field-of-view measurement, or proposed camera location. It shows why a fixed-camera crossing zone must be calibrated and why an obstructed view must not be interpreted as clear.

## What the prototype would do

1. In a controlled pilot, a fixed camera would view a manually marked crossing region. Process video on the laptop, without identifying people or reading plates.
2. The pretrained **YOLO26n** detector and ByteTrack output person/motorcycle box positions, confidence scores, and temporary tracker IDs. IDs associate detections across frames; they do not identify or name anyone. No Chennai footage was used to train or fine-tune the model.
3. Python estimates zone occupancy and motorcycle approach from the image-plane tracks. It sends timestamped observations over local JSONL to a Rust rule process. Rust emits **alert** when the two conditions overlap, **no alert** when the rule does not fire, and **unknown** for missing or stale input as detected by the prototype. A partly hidden pedestrian can still be missed in a fresh image: an unobstructed view is not verified by a no-alert result.
4. Display a local **advisory** for a human reviewer. This is not a traffic signal, stop/go instruction, or substitute for clear footpaths, parking/loading management, crossings, or supervision.

No device has been installed at Gate G1. This is a staged software proof of concept; phone haptics and NVIDIA TAO are not implemented.

## What data was actually used

| Evidence | Use | Observed / limitation |
|---|---|---|
| Chennai CAG and ITDP reports | Explain the problem and choose a design case | Observational context only; not model inputs, training data, or measured project outcomes. |
| [Hanoi traffic clip](https://commons.wikimedia.org/wiki/File:Hanoi_traffic.ogv), Nick Nguyen, CC BY-SA 2.0 | Exercise local pretrained inference and the Python-to-Rust pipeline | First CPU run: 120 processed frames at 7.25 FPS. Two headless repeats: 120 each, median per-frame pipeline processing 15.86 ms and 16.54 ms; zero alerts in both. This clip is unlabelled, not Chennai footage, and no real-clip positive crossing alert was verified. Numbers do not establish live-camera performance or detection accuracy. |
| [Synthetic rule fixtures](../tests/scenarios.jsonl) | Verify outputs for known input flags | Alert, no alert, and unknown returned as expected. Does not test real-world detection accuracy. |
| Local staged webcam | Verify the camera path and generic person detection | The prototype detected the person class, not any individual's identity. No raw webcam photos or footage were saved by the webcam mode or published. |

No raw footage, webcam images, faces, plates, or event logs are included here. [Context data CSV](context-data.csv) contains only three published aggregate corridor figures. Its columns identify location, scope, metric, numeric value, unit, and source. The audit-length unit is km; the obstruction rate denominator is 100 meters; the parking share denominator is recorded obstructions. These different denominators are not interchangeable. See [benchmark details](../evidence/windows-smoke.md) for original test conditions.

## Before anyone relies on it

Start off-road with a fixed camera and consenting adult volunteers. Pre-label separate staged positive and negative cases; include loading/parking occlusion, glare, darkness, weak detections, and deliberate feed failure. Score missed events, false alerts, unknown rate, and latency against those labels on held-out runs. Measure the camera’s usable view and treat blind spots as unvalidated; an explicit occlusion/visibility check would be needed before field use. Any authorized site pilot should begin in shadow mode (silent measurement, no alerts to road users) with the school and relevant road authorities, appropriate privacy controls, and minimal retained aggregate data. No crash-prevention or safety-performance claim is made.

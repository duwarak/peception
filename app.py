"""Read video locally, send normalized observations to Rust, and draw a staged demo."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
import math
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent

def distance(point, zone):
    x, y = point
    l, t, r, b = zone
    return math.hypot(max(l-x, 0, x-r), max(t-y, 0, y-b))

def reaches_zone(start, end, zone, margin=0.02):
    # Clip the predicted segment against the expanded rectangle. Testing only its
    # endpoint would miss a trajectory that enters and exits the crossing.
    entry, exit = 0.0, 1.0
    for a, b, lo, hi in zip(start, end, zone[:2], zone[2:]):
        lo, hi = lo-margin, hi+margin
        delta = b-a
        if abs(delta) < 1e-9:
            if not lo <= a <= hi:
                return False
            continue
        t1, t2 = sorted(((lo-a)/delta, (hi-a)/delta))
        entry, exit = max(entry,t1), min(exit,t2)
        if entry > exit:
            return False
    return True

def read_zone(path):
    z = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    l, t, r, b = (float(z[k]) for k in ("left", "top", "right", "bottom"))
    if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
        raise ValueError("Zone must be a non-empty normalized rectangle.")
    return l, t, r, b

def observe(tracks, prior, zone, time_ms):
    # Footpoint rather than box center approximates contact with the image plane.
    # Pixel paths are an image-space heuristic; no physical speed or time-to-collision claim.
    p, m, current = False, False, {}
    for tr in tracks:
        x1, y1, x2, y2 = tr["box"]
        xy = ((x1+x2)/2, y2)
        d = distance(xy, zone)
        if tr["label"] == "person":
            p |= d == 0
        elif tr["id"] is not None:
            old = prior.get(tr["id"])
            current[tr["id"]] = (xy, d, time_ms)
            if old and 0 < time_ms-old[2] <= 400 and old[1] > d + 0.003:
                ratio = min(3, 400/(time_ms-old[2]))
                forward = (xy[0]+ratio*(xy[0]-old[0][0]), xy[1]+ratio*(xy[1]-old[0][1]))
                m |= d < 0.12 and reaches_zone(xy, forward, zone)
    return p, m, current

def exchange(proc, message):
    proc.stdin.write(json.dumps(message, separators=(",", ":"))+"\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("Rust decision engine closed unexpectedly.")
    return json.loads(line)

def args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", required=True, help="video file or webcam index '0'")
    p.add_argument("--zone", default=str(ROOT/"zone.json"))
    p.add_argument("--model", default="yolo26n.pt")
    p.add_argument("--imgsz", default=416, type=int)
    p.add_argument("--stride", default=1, type=int)
    p.add_argument("--max-frames", default=0, type=int)
    p.add_argument("--show", action="store_true", help="open overlay; press Q to quit")
    p.add_argument("--output", default=str(ROOT/"runs"/"latest"))
    return p.parse_args()

def main():
    a = args()
    if a.stride < 1 or a.imgsz < 32 or a.max_frames < 0:
        raise SystemExit("Use stride >= 1, imgsz >= 32, and max-frames >= 0.")
    import cv2
    from ultralytics import YOLO
    out = Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    zone = read_zone(a.zone)
    camera = a.source.isdecimal()
    if not camera and not Path(a.source).is_file():
        raise SystemExit("Clip not found. See README: download a local sample first.")
    exe = ROOT/"target"/"debug"/("micro-v2p.exe" if os.name=="nt" else "micro-v2p")
    class_names = {"person", "motorcycle"}
    model = YOLO(a.model)
    ids = [i for i,n in model.names.items() if n in class_names]
    if len(ids) != 2:
        raise SystemExit("The checkpoint must provide person and motorcycle classes.")
    stats, prior = Counter(), {}
    with ExitStack() as cleanup:
        proc = cleanup.enter_context(subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1))
        # Close stdin before waiting for process shutdown, including on KeyboardInterrupt.
        cleanup.callback(proc.stdin.close)
        cap = cv2.VideoCapture(int(a.source) if camera else a.source)
        cleanup.callback(cap.release)
        if a.show:
            cleanup.callback(cv2.destroyAllWindows)
        events = cleanup.enter_context((out/"events.jsonl").open("w", encoding="utf-8"))
        fps = cap.get(cv2.CAP_PROP_FPS)
        fps = fps if math.isfinite(fps) and fps > 0 else 25.0
        start = time.perf_counter()
        i = 0
        elapsed_ms = 0
        png_priority = -1
        while True:
            ok, frame = cap.read()
            if not ok:
                if camera or not i:
                    d = exchange(proc, {"timestamp_ms":elapsed_ms+1,"fresh":False,"person_in_zone":False,"motorcycle_approaching":False})
                    stats[d["status"]] += 1
                    events.write(json.dumps(d)+"\n")
                break
            i += 1
            if (i-1)%a.stride:
                continue
            begun = time.perf_counter()
            elapsed_ms = round((begun-start)*1000 if camera else (i-1)*1000/fps)
            h,w = frame.shape[:2]
            result = model.track(frame, persist=True, tracker="bytetrack.yaml", classes=ids,
                                 conf=0.30, imgsz=a.imgsz, device="cpu", verbose=False)[0]
            tracks = []
            for box in result.boxes:
                label=model.names[int(box.cls.item())]
                bbox=[float(v) for v in box.xyxyn[0].tolist()]
                track_id=int(box.id.item()) if box.id is not None else None
                tracks.append({"label":label,"id":track_id,"box":bbox,"confidence":float(box.conf.item())})
                stats[label+"_boxes"] += 1
            p,m,prior=observe(tracks,prior,zone,elapsed_ms)
            obs={"timestamp_ms":elapsed_ms,"fresh":True,"person_in_zone":p,"motorcycle_approaching":m,"tracks":tracks}
            d=exchange(proc,obs)
            # This is capture-to-decision processing latency, not a measured road-safety response time.
            step_ms=(time.perf_counter()-begun)*1000
            events.write(json.dumps({**d, **obs, "processing_ms":round(step_ms,3)})+"\n")
            stats[d["status"]] += 1
            stats["processed_frames"] += 1
            if a.show or (not camera and tracks):
                l,t,r,b=zone
                color = {"alert":(55,55,240),"unknown":(25,150,240),"no_alert":(70,200,70)}[d["status"]]
                cv2.rectangle(frame,(int(l*w),int(t*h)),(int(r*w),int(b*h)),color,2)
                for tr in tracks:
                    x1,y1,x2,y2=tr["box"]
                    cv2.rectangle(frame,(int(x1*w),int(y1*h)),(int(x2*w),int(y2*h)),(255,190,40),2)
                    cv2.putText(frame,tr["label"],(int(x1*w),max(14,int(y1*h))),cv2.FONT_HERSHEY_SIMPLEX,0.42,(255,190,40),1)
                cv2.putText(frame,d["status"].upper()+" / DEMO", (6,20),cv2.FONT_HERSHEY_SIMPLEX,0.55,color,2)
                priority=(100 if d["status"]=="alert" else 0)+min(len(tracks),99)
                if not camera and priority > png_priority:
                    cv2.imwrite(str(out/"annotated-local.png"),frame)
                    png_priority=priority
                if a.show:
                    cv2.imshow("Micro-V2P local prototype. Q to quit.",frame)
                    if cv2.waitKey(1)&0xff==ord("q"):
                        break
            if a.max_frames and stats["processed_frames"] >= a.max_frames:
                break
        duration = time.perf_counter()-start
    summary={"source_type":"webcam" if camera else "file","device":"cpu","imgsz":a.imgsz,"stride":a.stride,**stats,
             "wall_seconds":round(duration,3),"processed_fps":round(stats["processed_frames"]/max(duration,0.001),2)}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))
    return 0 if stats["processed_frames"] else 2

if __name__=="__main__":
    raise SystemExit(main())

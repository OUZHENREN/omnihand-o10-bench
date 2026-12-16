"""用 USB 相机检测 AprilTag，打印 ID / 像素位置 / 位姿；可存一帧图。

依赖：`opencv-python`、`pupil-apriltags`（见 pyproject 的 vision extra）。

用法::

    python3 demos/demo2_vision_grasp/detect_tags.py
    python3 demos/demo2_vision_grasp/detect_tags.py --camera 0 --tag-size 0.04 --save-frame
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from demos.demo2_vision_grasp.select import TagDetection  # noqa: E402

FRAME_DIR = Path(__file__).resolve().parent / "captures"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AprilTag 检测（单帧/连续）")
    parser.add_argument("--camera", type=int, default=0, help="摄像头索引，默认 0")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--tag-size", type=float, default=0.04, help="tag 边长（米），默认 40 mm")
    parser.add_argument("--warmup", type=float, default=1.0, help="打开相机后预热秒数")
    parser.add_argument("--save-frame", action="store_true", help="保存一张带检测框的图")
    return parser.parse_args()


def _require_deps():
    try:
        import cv2  # noqa: F401
    except ImportError as exc:  # pragma: no cover - 取决于环境
        raise SystemExit("缺少 opencv：pip install opencv-python（或 pip install -e '.[vision]'）") from exc

    try:
        from pupil_apriltags import Detector  # noqa: F401
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("缺少 pupil-apriltags：pip install pupil-apriltags（或 pip install -e '.[vision]'）") from exc


def detect_once(
    camera: int = 0,
    width: int = 1280,
    height: int = 720,
    tag_size: float = 0.04,
    warmup: float = 1.0,
) -> tuple[list[TagDetection], object | None]:
    """打开相机拍一帧并检测，返回 (检测结果, 原图)。无相机时抛 RuntimeError。"""
    _require_deps()
    import cv2
    from pupil_apriltags import Detector

    cap = cv2.VideoCapture(camera)
    if not cap.isOpened():
        raise RuntimeError(f"打不开摄像头 index={camera}，检查 USB/权限/是否被其他程序占用")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    time.sleep(max(0.0, warmup))

    ok, frame = cap.read()
    cap.release()
    if not ok or frame is None:
        raise RuntimeError("相机没有返回图像")

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    detector = Detector(families="tag36h11")
    results = detector.detect(gray, estimate_tag_pose=False, tag_size=tag_size)

    detections = [
        TagDetection(
            tag_id=int(r.tag_id),
            center_x=float(r.center[0]),
            center_y=float(r.center[1]),
            size=float(r.corners[:, 0].max() - r.corners[:, 0].min()),
        )
        for r in results
    ]
    return detections, frame


def main() -> int:
    args = parse_args()
    try:
        detections, frame = detect_once(
            camera=args.camera,
            width=args.width,
            height=args.height,
            tag_size=args.tag_size,
            warmup=args.warmup,
        )
    except (RuntimeError, SystemExit) as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1

    if not detections:
        print("没有检测到 tag（检查光照、tag 是否平整、family 是否为 tag36h11）")
        return 0

    print(f"检测到 {len(detections)} 个 tag：")
    for det in detections:
        print(
            json.dumps(
                {
                    "tag_id": det.tag_id,
                    "center": [round(det.center_x, 1), round(det.center_y, 1)],
                    "size_px": round(det.size, 1),
                },
                ensure_ascii=False,
            )
        )

    if args.save_frame and frame is not None:
        import cv2

        annotated = frame.copy()
        for det in detections:
            cx, cy = int(round(det.center_x)), int(round(det.center_y))
            half = max(10, int(round(det.size / 2)))
            cv2.rectangle(annotated, (cx - half, cy - half), (cx + half, cy + half), (0, 255, 0), 2)
            cv2.circle(annotated, (cx, cy), 4, (0, 0, 255), -1)
            cv2.putText(
                annotated,
                f"id={det.tag_id}",
                (cx - half, max(20, cy - half - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 0),
                2,
            )
        FRAME_DIR.mkdir(parents=True, exist_ok=True)
        path = FRAME_DIR / f"detect_{int(time.time())}.png"
        cv2.imwrite(str(path), annotated)
        print(f"[save] {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

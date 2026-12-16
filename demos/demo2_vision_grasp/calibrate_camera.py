"""相机内参标定（棋盘格），结果写到 calib/camera.yaml。

准备：打印 9×6 内角点的棋盘格（默认方格边长 25 mm），贴在硬板上保持平整。

用法::

    python3 demos/demo2_vision_grasp/calibrate_camera.py --camera 0
    # 窗口里：SPACE 采集一帧（建议 12–20 帧，覆盖画面四角与倾斜）
    #        c 标定并保存，ESC 退出

说明：这是**内参**标定（焦距、畸变）。桌面固定场景下，先把相机装稳再标；
手眼外参（相机到手基座）这学期先用"固定工位 + 手工测量"近似，后面要精确再补。
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

CALIB_DIR = Path(__file__).resolve().parent / "calib"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="棋盘格相机内参标定")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--cols", type=int, default=9, help="内角点列数")
    parser.add_argument("--rows", type=int, default=6, help="内角点行数")
    parser.add_argument("--square", type=float, default=0.025, help="方格边长（米）")
    parser.add_argument("--min-frames", type=int, default=12, help="至少采集多少帧")
    parser.add_argument("--out", default=str(CALIB_DIR / "camera.yaml"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        import cv2
        import numpy as np
        import yaml
    except ImportError as exc:  # pragma: no cover
        print(f"缺少依赖：{exc}（pip install -e '.[vision]'）", file=sys.stderr)
        return 1

    pattern = (args.cols, args.rows)
    objp = np.zeros((args.cols * args.rows, 3), np.float32)
    objp[:, :2] = np.mgrid[0 : args.cols, 0 : args.rows].T.reshape(-1, 2) * args.square

    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"❌ 打不开摄像头 index={args.camera}", file=sys.stderr)
        return 1

    obj_points, img_points = [], []
    image_size = None
    find_flags = cv2.CALIB_CB_ADAPTIVE_THRESH | cv2.CALIB_CB_NORMALIZE_IMAGE

    print(f"棋盘格 {args.cols}x{args.rows}，方格 {args.square * 1000:.1f} mm")
    print("SPACE=采集  c=标定并保存  ESC=退出")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("❌ 读取帧失败", file=sys.stderr)
            break
        image_size = (frame.shape[1], frame.shape[0])
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        found, corners = cv2.findChessboardCorners(gray, pattern, find_flags)

        view = frame.copy()
        if found:
            corners = cv2.cornerSubPix(
                gray,
                corners,
                (11, 11),
                (-1, -1),
                (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 1e-3),
            )
            cv2.drawChessboardCorners(view, pattern, corners, found)
        cv2.putText(
            view,
            f"captured {len(obj_points)}/{args.min_frames}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0) if len(obj_points) >= args.min_frames else (0, 200, 255),
            2,
        )
        cv2.imshow("calibrate (SPACE/c/ESC)", view)

        key = cv2.waitKey(1) & 0xFF
        if key == 27:  # ESC
            break
        if key == 32 and found:  # SPACE
            obj_points.append(objp.copy())
            img_points.append(corners.reshape(-1, 2))
            print(f"  已采集 {len(obj_points)} 帧")
            time.sleep(0.1)
        if key == ord("c"):
            if len(obj_points) < 6:
                print(f"❌ 至少需要 6 帧有效数据，当前 {len(obj_points)} 帧")
                continue
            rms, camera_matrix, dist, _rvecs, _tvecs = cv2.calibrateCamera(
                obj_points, img_points, image_size, None, None
            )
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                yaml.safe_dump(
                    {
                        "camera_matrix": camera_matrix.tolist(),
                        "dist_coeffs": dist.tolist(),
                        "image_size": list(image_size),
                        "rms_reprojection_error": float(rms),
                        "pattern_size": list(pattern),
                        "square_size_m": args.square,
                    },
                    f,
                    allow_unicode=True,
                    sort_keys=False,
                )
            print(f"✅ 标定完成，RMS={rms:.3f} px，已写入 {args.out}")
            break

    cap.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

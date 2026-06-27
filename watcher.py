"""
LARPMAX watcher — switch to a cover app when someone walks behind you.

Uses the Mac camera + OpenCV background subtraction. When sustained
motion exceeds a threshold the active app is swapped out via AppleScript.

Run alongside fake_commits.py:
    python watcher.py --cover-app Slack --preview
"""

import argparse
import subprocess
import sys
import time

import cv2
import numpy as np

DEFAULT_COVER_APP = "Cursor"
DEFAULT_SENSITIVITY = 0.08   # fraction of frame pixels that must change
DEFAULT_COOLDOWN = 8.0       # seconds before re-triggering
DEFAULT_CAMERA = 0
WARMUP_FRAMES = 60           # frames to let the background model stabilise


def _activate(app: str) -> None:
    subprocess.run(
        ["osascript", "-e", f'tell application "{app}" to activate'],
        capture_output=True,
    )


def run(
    camera: int = DEFAULT_CAMERA,
    sensitivity: float = DEFAULT_SENSITIVITY,
    cooldown: float = DEFAULT_COOLDOWN,
    cover_app: str = DEFAULT_COVER_APP,
    preview: bool = False,
    quiet: bool = False,
) -> None:
    cap = cv2.VideoCapture(camera)
    if not cap.isOpened():
        print(f"[watcher] Cannot open camera {camera}", file=sys.stderr)
        sys.exit(1)

    subtractor = cv2.createBackgroundSubtractorMOG2(
        history=300, varThreshold=40, detectShadows=False
    )

    frame_count = 0
    last_trigger = 0.0

    if not quiet:
        mode = "preview" if preview else "headless"
        print(
            f"[watcher] Camera {camera} | threshold {sensitivity:.0%} | "
            f"cooldown {cooldown}s | cover '{cover_app}' | {mode}"
        )
        if preview:
            print("[watcher] Keys: Q = quit   S = test switch")
        else:
            print("[watcher] Ctrl-C to stop.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue

            blurred = cv2.GaussianBlur(frame, (21, 21), 0)
            mask = subtractor.apply(blurred)
            frame_count += 1

            warming = frame_count <= WARMUP_FRAMES
            motion_ratio = 0.0 if warming else float(cv2.countNonZero(mask)) / mask.size

            now = time.monotonic()
            triggered = (
                not warming
                and motion_ratio > sensitivity
                and (now - last_trigger) > cooldown
            )

            if triggered:
                if not quiet:
                    print(f"[watcher] Motion {motion_ratio:.1%} → activating '{cover_app}'")
                _activate(cover_app)
                last_trigger = now

            if preview:
                key = _show_preview(frame, mask, motion_ratio, sensitivity, warming, triggered)
                if key == ord("q"):
                    break
                if key == ord("s"):
                    _activate(cover_app)

    except KeyboardInterrupt:
        if not quiet:
            print("\n[watcher] Stopped.")
    finally:
        cap.release()
        if preview:
            cv2.destroyAllWindows()


def _show_preview(
    frame: np.ndarray,
    mask: np.ndarray,
    ratio: float,
    threshold: float,
    warming: bool,
    triggered: bool,
) -> int:
    h, w = frame.shape[:2]
    vis = frame.copy()

    # Motion bar at the bottom
    bar_color = (0, 0, 255) if triggered else (0, 220, 80)
    bar_w = int(w * min(ratio / max(threshold * 2, 1e-6), 1.0))
    cv2.rectangle(vis, (0, h - 20), (bar_w, h), bar_color, -1)
    # Threshold tick
    tick_x = int(w * 0.5)
    cv2.line(vis, (tick_x, h - 20), (tick_x, h), (255, 255, 0), 2)

    label = "WARMING UP..." if warming else f"motion {ratio:.1%}"
    cv2.putText(vis, label, (8, h - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    if triggered:
        cv2.putText(
            vis, "SWITCHING!", (w // 2 - 70, h // 2),
            cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 0, 255), 3,
        )

    combined = np.hstack([vis, cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)])
    cv2.imshow("LARPMAX watcher  [Q quit | S test]", combined)
    return cv2.waitKey(1) & 0xFF


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Switch to a cover app when motion is detected behind you",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--camera", type=int, default=DEFAULT_CAMERA,
                        help="Camera index (0 = built-in, 1+ = external)")
    parser.add_argument("--sensitivity", type=float, default=DEFAULT_SENSITIVITY,
                        help="Motion fraction 0.0-1.0 that triggers switch")
    parser.add_argument("--cooldown", type=float, default=DEFAULT_COOLDOWN,
                        help="Seconds before re-triggering")
    parser.add_argument("--cover-app", default=DEFAULT_COVER_APP, metavar="APP",
                        help="macOS app to activate on detection")
    parser.add_argument("--preview", action="store_true",
                        help="Show camera + motion mask window")
    parser.add_argument("--quiet", action="store_true",
                        help="Suppress log output")
    a = parser.parse_args()

    run(
        camera=a.camera,
        sensitivity=a.sensitivity,
        cooldown=a.cooldown,
        cover_app=a.cover_app,
        preview=a.preview,
        quiet=a.quiet,
    )

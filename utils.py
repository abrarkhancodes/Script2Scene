import json
import re
import subprocess
from pathlib import Path
import datetime


# ==============================
# Save generated script
# ==============================
def save_script_to_file(code: str, filename: str) -> Path:
    """Save generated Manim code to a Python file after cleaning."""
    path = Path(filename).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    cleaned_code = sanitize_manim_code(code)

    with open(path, "w", encoding="utf-8") as f:
        f.write(cleaned_code)
    return path


# ==============================
# Save log / metadata
# ==============================
def save_log(log_data: dict, dir_path: Path, filename: str) -> Path:
    """Save logs or metadata as JSON file."""
    dir_path.mkdir(parents=True, exist_ok=True)
    path = dir_path / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(log_data, f, indent=2)
    return path


# ==============================
# Extract Scene class name
# ==============================
def extract_scene_name(code: str) -> str | None:
    """
    Extract the first Scene class name from the generated code.
    Returns None if not found.
    """
    match = re.search(r"class\s+(\w+)\s*\(\s*Scene\s*\):", code)
    return match.group(1) if match else None


# ==============================
# Render Manim Script
# ==============================
def render_manim_script(script_path: Path, scene_name: str) -> Path | None:
    """
    Run Manim CLI to render the scene.
    Returns path to the latest rendered video if successful, else None.
    """
    try:
        output_dir = script_path.parent / "media"
        output_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            "manim",
            str(script_path),
            scene_name,
            "-ql",  # quick low-quality render
            "--media_dir",
            str(output_dir),
        ]

        print(f"🚀 Running: {' '.join(cmd)}")

        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            # Pick the most recent mp4
            videos = list(output_dir.rglob("*.mp4"))
            if not videos:
                return None
            latest_video = max(videos, key=lambda p: p.stat().st_mtime)
            return latest_video
        else:
            print("❌ Manim error:\n", result.stderr)
            return None

    except Exception as e:
        print(f"⚠️ Render failed: {e}")
        return None


# ==============================
# Code Sanitizer
# ==============================
def sanitize_manim_code(code: str) -> str:
    """
    Fix common LLM mistakes in generated Manim code.
    """
    fixed = code.strip()

    # Remove trailing dots (common LLM error: "self.wait().")
    fixed = re.sub(r"\)\s*\.", ")", fixed)

    # Ensure import exists
    if "from manim import *" not in fixed:
        fixed = "from manim import *\n\n" + fixed

    # Ensure at least one Scene class exists
    if not re.search(r"class\s+\w+\s*\(\s*Scene\s*\):", fixed):
        fixed = (
            "from manim import *\n\n"
            "class AutoScene(Scene):\n"
            "    def construct(self):\n"
            "        self.play(Write(Text('No valid scene provided')))\n"
        )

    return fixed
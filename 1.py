import os
import glob
import time
import re
import subprocess

from llm import generate_manim_code
from utils import save_script_to_file, render_manim_script, extract_scene_name


def try_render(script_path, scene_name, prompt):
    """Try rendering the scene, return (success, video_path or error_message)."""
    try:
        before = set(glob.glob("**/*.mp4", recursive=True))

        # Run manim
        video_path = render_manim_script(script_path, scene_name)

        # Wait briefly in case file writes are delayed
        time.sleep(1)

        after = set(glob.glob("**/*.mp4", recursive=True))
        new_files = list(after - before)

        if not new_files:
            return False, "Unknown rendering failure (no new video file found)."

        # Pick latest file
        latest_file = max(new_files, key=os.path.getctime)

        # Sanitize prompt for filename
        safe_prompt = re.sub(r'[^a-zA-Z0-9_-]+', '_', prompt)[:50]
        new_name = f"{scene_name}_{safe_prompt}.mp4"
        new_path = os.path.join("outputs", new_name)

        os.makedirs("outputs", exist_ok=True)

        # Always overwrite if exists
        if os.path.exists(new_path):
            os.remove(new_path)

        os.rename(latest_file, new_path)

        return True, os.path.abspath(new_path)

    except subprocess.CalledProcessError as e:
        return False, e.stderr.decode() if e.stderr else str(e)

    except Exception as e:
        return False, str(e)


def main():
    prompt = input("🎬 Enter your animation prompt: ")

    code = generate_manim_code(prompt)

    scene_name = extract_scene_name(code)
    if not scene_name:
        print("❌ Could not find a valid Scene class in the generated code.")
        return

    script_path = save_script_to_file(code, "generated_scene.py")
    print(f"📽 Rendering scene '{scene_name}' from {script_path}...")

    max_retries = 3
    for attempt in range(max_retries):
        success, result = try_render(script_path, scene_name, prompt)

        if success:
            msg = "✅ Video saved at:" if attempt == 0 else "✅ Fixed video saved at:"
            print(f"{msg} {result}")
            return

        print(f"⚠️ Rendering failed (attempt {attempt + 1}/{max_retries}).")
        error_message = result

        if attempt < max_retries - 1:
            print("🔄 Sending error back to LLM for fix...")
            code = generate_manim_code(
                f"The following Manim code had an error:\n\n{code}\n\n"
                f"Error:\n{error_message}\n\n"
                f"Please fix the code so it runs successfully."
            )

            scene_name = extract_scene_name(code)
            if not scene_name:
                print("❌ LLM fix did not produce a valid Scene class.")
                return

            script_path = save_script_to_file(code, f"generated_scene_fix{attempt+1}.py")
        else:
            print("❌ Even after retries, rendering failed.")
            print("Error:", result)


if __name__ == "__main__":
    main()
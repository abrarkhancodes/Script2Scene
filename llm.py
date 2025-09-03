import os
import re
import sys
from dotenv import load_dotenv
from openai import OpenAI
import subprocess

# Load environment variables
load_dotenv()
API_KEY = os.getenv("OPENROUTER_API_KEY")

client = OpenAI(
    api_key=API_KEY,
    base_url="https://openrouter.ai/api/v1"
)


def clean_code(raw: str) -> str:
    """
    Cleans the LLM response so it's always valid Manim CE Python code.
    """
    code = raw.strip()

    # Remove markdown fences
    if "```" in code:
        parts = code.split("```")
        code = max(parts, key=len).strip()

    # Drop explanations/comments unrelated to code
    lines = []
    for line in code.splitlines():
        if line.strip().startswith("#") and "manim" not in line.lower():
            continue
        if line.strip().lower().startswith(("note", "explanation")):
            continue
        lines.append(line)
    code = "\n".join(lines).strip()

    # Fix .become() → Transform()
    code = re.sub(r"(\w+)\.become\((.*?)\)", r"Transform(\1, \2)", code)

    # Fix Transform(obj, obj.copy().shift/scale/rotate(...))
    transform_copy_pattern = re.compile(
        r"Transform\(\s*(\w+)\s*,\s*\1\.copy\(\)\.(shift|scale|rotate)\((.*?)\)\s*\)"
    )

    def repl(m):
        obj, action, args = m.groups()
        return f"{obj}.animate.{action}({args})"

    code = transform_copy_pattern.sub(repl, code)

    # Remove unnecessary .copy() in Transform
    code = re.sub(r"Transform\((\w+),\s*\1\.copy\(\)\)", r"\1", code)

    # Ensure construct() ends with self.wait()
    if "def construct" in code and "self.wait()" not in code:
        code += "\n        self.wait()"

    # Ensure exactly one Scene class
    scene_defs = re.findall(r"class\s+\w+\(Scene\):", code)
    if len(scene_defs) > 1:
        code = re.sub(r"(class\s+\w+\(Scene\):)", scene_defs[0], code, count=1)

    return code


def generate_manim_code(prompt: str) -> str:
    """
    Send a natural language prompt to the LLM and get back valid Manim CE Python code.
    """
    print("🧠 Generating Manim code from prompt...")

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI that generates ONLY valid Manim CE Python animation code.\n"
                    "- Output ONLY code, no explanations or text.\n"
                    "- Always start with: from manim import *\n"
                    "- Define exactly ONE Scene class with a construct() method.\n"
                    "- Use `.animate.<action>()` for move/scale/rotate.\n"
                    "- Use Transform(obj, new_obj) only for morphing shapes.\n"
                    "- Never use obj.copy() inside Transform.\n"
                    "- End the construct() method with self.wait().\n"
                    "- DO NOT include markdown fences, comments, or explanations."
                ),
            },
            {
                "role": "user",
                "content": f"Generate Manim CE Python code for this animation:\n{prompt}"
            }
        ],
        max_tokens=600,
    )

    raw_code = response.choices[0].message.content

    # Validate presence of "from manim import *"
    if "from manim import *" not in raw_code:
        raw_code = "from manim import *\n\n" + raw_code

    return clean_code(raw_code)


if __name__ == "__main__":
    # Get prompt from terminal args, else ask interactively
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = input("Enter your animation prompt: ")

    manim_code = generate_manim_code(prompt)
    print("\nGenerated Code:\n")
    print(manim_code)

    # Save the code to a file
    with open("generated_scene.py", "w") as f:
        f.write(manim_code)
    print("\n✅ Code saved to generated_scene.py")

    # Run manim
    try:
        subprocess.run(["manim", "-pql", "generated_scene.py"], check=True)
    except subprocess.CalledProcessError as e:
        print("❌ Error while running manim:", e)

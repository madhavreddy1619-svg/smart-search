import os
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

api_key = os.getenv("ANTHROPIC_API_KEY")
model = os.getenv("ANTHROPIC_MODEL")

if not api_key or not model:
    raise RuntimeError("Anthropic configuration is missing.")

client = Anthropic(
    api_key=api_key,
    timeout=15.0,
    max_retries=0
)

response = client.messages.create(
    model=model,
    max_tokens=1024,
    messages=[
        {
            "role": "user",
            "content": (
                "A customer wants to set up an office "
                "for 20 employees. Identify the shopping "
                "goal, group size, and required product categories."
            )
        }
    ]
)

print("Claude connection successful!")
print("Model:", response.model)

for block in response.content:
    if block.type == "text":
        print(block.text)

print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)
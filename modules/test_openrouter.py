from dotenv import load_dotenv
import os
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url=os.getenv("OPENROUTER_BASE_URL"),
)

print("Sending...")

response = client.chat.completions.create(
    model=os.getenv("MODEL_NAME"),
    messages=[
        {
            "role": "user",
            "content": "Say hello in one sentence."
        }
    ],
    max_tokens=20,
    timeout=30,
    extra_headers={
        "HTTP-Referer": "http://localhost:8501",
        "X-Title": "HireSense AI",
    },
)

print(response.choices[0].message.content)
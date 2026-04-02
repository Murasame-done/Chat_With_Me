import base64
import mimetypes
import os
from pathlib import Path

import pytest
from openai import OpenAI


REPO_ROOT = Path(__file__).resolve().parents[3]
SAMPLE_IMAGE = REPO_ROOT / "assets" / "images" / "community_wechat.png"


def _live_llm_enabled() -> bool:
    return os.getenv("RUN_LLM_INTTEST") == "1" or os.getenv("RUN_LIVE") == "1"


def encode_image(image_path: Path) -> str:
    with image_path.open("rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


@pytest.mark.skipif(
    not _live_llm_enabled(),
    reason="Set RUN_LLM_INTTEST=1 or RUN_LIVE=1 to execute live LLM integration tests.",
)
def test_dashscope_multimodal_completion_smoke():
    if not SAMPLE_IMAGE.is_file():
        pytest.skip(f"Sample image not found: {SAMPLE_IMAGE}")

    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        pytest.skip("DASHSCOPE_API_KEY is required for live LLM integration tests.")

    base64_image = encode_image(SAMPLE_IMAGE)
    mime_type = mimetypes.guess_type(SAMPLE_IMAGE.name)[0] or "image/png"

    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
    )
    completion = client.chat.completions.create(
        model=os.getenv("DASHSCOPE_VLM_MODEL", "qwen-vl-plus"),
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "图里有什么"},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}},
                ],
            }
        ],
    )

    assert completion.choices
    assert completion.choices[0].message.content

import ollama


async def transcribe_audio(audio: bytes, model: str) -> str:
    response = await ollama.AsyncClient().chat(  # type: ignore
        model=model,
        messages=[
            {
                "role": "system",
                "content": "Transcribe this audio accurately, in english. Output only the transcription.",
            },
            {
                "role": "user",
                "images": [audio],
            },
        ],
        think=False,
        keep_alive="30m",
        options={"temperature": 0.0},
    )
    return response["message"]["content"]

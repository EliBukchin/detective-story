import urllib.request

from game.settings import Settings

try:
    print("checking ollama and fetching default model")
    import ollama

    ollama.pull(Settings().preffered_model)
except:
    print("Failed to fetch ollama model, aborting")
    exit(1)

try:
    print("Getting tty models...")
    urls = {
        "en_US-libritts-high.onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/libritts/high/en_US-libritts-high.onnx?download=true",
        "en_US-libritts-high.onnx.json": "https://huggingface.co/rhasspy/piper-voices/raw/main/en/en_US/libritts/high/en_US-libritts-high.onnx.json",
    }
    for f in urls:
        print("> " + f)
        urllib.request.urlretrieve(urls[f],"data/tts/"+f)
except:
    print("Failed to fetch tts model")
    exit(2)



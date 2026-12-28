"""Names the dish in a photo with Google's AIY food model (Apache 2.0). Runs as its own process, see file_worker.py.

Usage: python -I photo_reader.py <model.tflite> <labels.csv>, with the photo on stdin.
"""

import csv
import io
import json
import sys

MAX_PIXELS = 50_000_000
GUESSES = 5


def main() -> dict:
    try:
        import numpy as np
        from ai_edge_litert.interpreter import Interpreter
        from PIL import Image, ImageOps

        model = Interpreter(sys.argv[1], num_threads=2)
        model.allocate_tensors()
        with open(sys.argv[2], encoding="utf8", newline="") as file:
            names = [row["name"].strip('"') for row in csv.DictReader(file)]
    except Exception:
        return {"error": "no_model"}
    with Image.open(io.BytesIO(sys.stdin.buffer.read()), formats=("JPEG", "PNG", "WEBP")) as photo:
        if photo.width * photo.height > MAX_PIXELS:
            return {"error": "too_big"}
        photo = ImageOps.exif_transpose(photo).convert("RGB")
    source, target = model.get_input_details()[0], model.get_output_details()[0]
    _, height, width, _ = source["shape"]
    model.set_tensor(source["index"], np.asarray(ImageOps.fit(photo, (int(width), int(height))), dtype=np.uint8)[None])
    model.invoke()
    scale, zero = target["quantization"]
    scores = (model.get_tensor(target["index"])[0].astype(float) - zero) * scale
    best = [int(i) for i in scores.argsort()[::-1][:GUESSES] if i != 0]  # 0 is the background
    return {"guesses": [[names[i], round(float(scores[i]), 3)] for i in best], "background": round(float(scores[0]), 3)}


if __name__ == "__main__":
    try:
        result = main()
    except Exception:
        result = {"error": "unreadable"}
    print("\n" + json.dumps(result))

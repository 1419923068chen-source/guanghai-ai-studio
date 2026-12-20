import csv
import glob
import os
import sys
import numpy as np
import onnxruntime as ort
from PIL import Image

MODEL_PATH = r"D:\AI\LoRA-Trainer\wd14\model.onnx"
TAGS_CSV = r"D:\AI\LoRA-Trainer\wd14\selected_tags.csv"

def load_tags():
    general_tags = []
    char_tags = []
    with open(TAGS_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            cat = int(row["category"])
            name = row["name"].replace("_", " ")
            if cat == 0:
                general_tags.append((idx, name))
            elif cat == 4:
                char_tags.append((idx, name))
    return general_tags, char_tags

def preprocess(img_path, size=448):
    img = Image.open(img_path).convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    img = Image.alpha_composite(bg, img).convert("RGB")
    w, h = img.size
    m = max(w, h)
    padded = Image.new("RGB", (m, m), (255, 255, 255))
    padded.paste(img, ((m - w) // 2, (m - h) // 2))
    padded = padded.resize((size, size), Image.BICUBIC)
    arr = np.array(padded, dtype=np.float32)
    arr = arr[:, :, ::-1]  # RGB -> BGR
    return np.expand_dims(arr, axis=0)

def tag_folder(folder, trigger_word, threshold=0.35):
    general_tags, _ = load_tags()
    sess = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
    input_name = sess.get_inputs()[0].name
    exts = ("*.png", "*.jpg", "*.jpeg", "*.webp")
    imgs = []
    for e in exts:
        imgs.extend(glob.glob(os.path.join(folder, e)))
    imgs.sort()
    print(f"Tagging {len(imgs)} images in {folder} with trigger '{trigger_word}'...")
    for p in imgs:
        inp = preprocess(p)
        probs = sess.run(None, {input_name: inp})[0][0]
        tags = [name for idx, name in general_tags if probs[idx] >= threshold]
        # Prepend trigger word
        caption = ", ".join([trigger_word] + tags)
        txt_path = os.path.splitext(p)[0] + ".txt"
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(caption)
    print(f"Done tagging {len(imgs)} images!")

if __name__ == "__main__":
    tag_folder(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.35)

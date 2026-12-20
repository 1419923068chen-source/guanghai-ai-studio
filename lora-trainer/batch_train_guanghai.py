import json
import os
import subprocess
import sys
import time
import zipfile

ZIP_PATH = r"c:\Users\cxh\Desktop\广海卡全量插图合集.zip"
CHAR_DB = r"D:\AI\ComfyUI\guanghai_characters.json"
LORA_DIR = r"D:\AI\ComfyUI\models\loras"
DATASET_ROOT = r"D:\AI\datasets\guanghai"
ST2_SETTINGS = r"C:\Users\cxh\SillyTavern2\data\default-user\settings.json"
TRAINER_PY = r"D:\AI\LoRA-Trainer\venv\Scripts\python.exe"
AUTO_TAG_PY = r"D:\AI\LoRA-Trainer\auto_tag.py"
TRAIN_BAT = r"D:\AI\LoRA-Trainer\train_one_char.bat"

# Skip any filename suggesting x-ray / cutaway / internal cumshot overlays
SKIP_NSFW_KEYWORDS = ("neishe", "xray", "x-ray", "toushi", "poumain", "cutaway")
PREFERRED_NSFW = ("chiluo", "ziwei", "qicheng", "zhengchang", "koujiao", "rujiao", "shouli", "zhanli", "houru", "69")


def extract_dataset(char_id, info_obj):
    out_dir = os.path.join(DATASET_ROOT, char_id, f"10_{char_id}_gh")
    os.makedirs(out_dir, exist_ok=True)
    existing_imgs = [f for f in os.listdir(out_dir) if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
    if len(existing_imgs) >= 15:
        print(f"  [Skip extract] {out_dir} already has {len(existing_imgs)} images.")
        return out_dir

    zip_prefix = info_obj["zip_folder"] + "/"
    z = zipfile.ZipFile(ZIP_PATH)
    sfw_infos, nsfw_infos = [], []
    for zi in z.infolist():
        if zi.is_dir():
            continue
        name = zi.filename
        try:
            name = name.encode("cp437").decode("gbk")
        except Exception:
            pass
        if not name.startswith(zip_prefix):
            continue
        low = name.lower()
        if not low.endswith((".png", ".jpg", ".jpeg", ".webp")):
            continue
        if "/sfw/" in low:
            sfw_infos.append((name, zi))
        elif "/nsfw/" in low:
            fn = os.path.basename(low)
            if any(bad in fn for bad in SKIP_NSFW_KEYWORDS):
                continue
            nsfw_infos.append((name, zi))

    # Keep up to 16 SFW + up to 10 diverse clean NSFW (no x-ray/neishe)
    count = 0
    for name, zi in sfw_infos[:16]:
        fn = os.path.basename(name)
        with open(os.path.join(out_dir, "sfw_" + fn), "wb") as f:
            f.write(z.read(zi))
        count += 1

    picked = []
    seen_cat = set()
    for kw in PREFERRED_NSFW:
        for name, zi in nsfw_infos:
            fn = os.path.basename(name).lower()
            if kw in fn and kw not in seen_cat and "neiyi" not in fn:
                picked.append((name, zi))
                seen_cat.add(kw)
                break
    for name, zi in nsfw_infos:
        if len(picked) >= 10:
            break
        fn = os.path.basename(name).lower()
        cat = fn.split("_")[1] if "_" in fn else fn[:6]
        if cat not in seen_cat and not any(x[0] == name for x in picked):
            picked.append((name, zi))
            seen_cat.add(cat)

    for name, zi in picked:
        fn = os.path.basename(name)
        with open(os.path.join(out_dir, "nsfw_" + fn), "wb") as f:
            f.write(z.read(zi))
        count += 1

    print(f"  Extracted {count} clean images ({min(len(sfw_infos),16)} SFW + {len(picked)} NSFW, skipped neishe/x-ray).")
    return out_dir


def sync_character_to_st2(char_db):
    if not os.path.isfile(ST2_SETTINGS):
        return
    data = json.load(open(ST2_SETTINGS, encoding="utf-8"))
    s = data["extension_settings"]["st-chatu8"]

    # Remove 'huge breasts' from global negative so voluptuous characters like 田雨欣 aren't suppressed
    for preset_name in ("广海P1-柔美原画风", "广海P2-高锐厚涂风", "广海V1.6画风"):
        if preset_name in s.get("yushe", {}):
            s["yushe"][preset_name]["negativePrompt"] = s["yushe"][preset_name]["negativePrompt"].replace(", huge breasts", "").replace("huge breasts, ", "")

    base_char = dict(s.get("characterPresets", {}).get("默认角色", {}))
    enable_list = s.setdefault("characterEnablePresets", {}).setdefault("默认启用列表", {"characters": [], "mediaSchemaVersion": 2})
    enabled_chars = enable_list.setdefault("characters", [])
    existing_names = {c.get("characterPresetName") if isinstance(c, dict) else c for c in enabled_chars}

    trained_lines = []
    replace_rules = []
    for cid, info in char_db.items():
        if not info.get("trained"):
            continue
        cn = info["cn"]
        tags = info["tags"]
        lora = info["lora"]
        m_w = __import__("re").search(r"<lora:[^:>]+:([0-9.]+)>", tags)
        w_val = m_w.group(1) if m_w else "0.95"
        replace_rules.append(f"{lora}=前置前|<lora:{lora}:{w_val}>")
        entry = dict(base_char)
        entry.update({
            "nameCN": cn,
            "nameEN": f"<lora:{lora}:{w_val}> {lora}",
            "characterTraits": tags,
            "facialFeatures": tags,
        })
        s.setdefault("characterPresets", {})[cn] = entry
        if cn not in existing_names:
            enabled_chars.append({"characterPresetName": cn, "imageFileId": None, "audioFileId": None, "imageDescription": "", "audioDescription": ""})
            existing_names.add(cn)
        trained_lines.append(f"- 出现「{cn}」时必须在标签开头写入：{tags}")
    s.setdefault("prompt_replace", {}).setdefault("默认", {})["text"] = "\n".join(replace_rules)

    # Update the 【角色专属绑定】 block in LLM system prompt
    sys_txt = s["test_context_profiles"]["默认"]["entries"][0]["content"]
    marker_start = "【角色专属绑定（必须严格遵守）】"
    marker_end = "【Galgame 第一人称视角与五大翻车镜头拯救方案（核心规则）】"
    if marker_start in sys_txt and marker_end in sys_txt:
        before = sys_txt.split(marker_start)[0]
        after = sys_txt.split(marker_end)[1]
        new_block = marker_start + "\n" + "\n".join(trained_lines) + "\n- 若【角色外貌参考】中有其他角色外貌或 LoRA 标签，也请严格保留。\n\n"
        s["test_context_profiles"]["默认"]["entries"][0]["content"] = before + new_block + marker_end + after

    json.dump(data, open(ST2_SETTINGS, "w", encoding="utf-8"), ensure_ascii=False, indent=4)
    print(f"  [ST2 Sync] Updated SillyTavern2 with {len(trained_lines)} trained character LoRAs!")


def main():
    char_db = json.load(open(CHAR_DB, encoding="utf-8"))
    requested = [a.strip() for a in sys.argv[1:] if a.strip() in char_db]
    todo = []
    for cid, info in char_db.items():
        lora_path = os.path.join(LORA_DIR, info["lora"] + ".safetensors")
        if os.path.isfile(lora_path):
            info["trained"] = True
        else:
            info["trained"] = False
            if not requested:
                todo.append(cid)
    if requested:
        todo = [cid for cid in requested if not char_db[cid]["trained"]]

    json.dump(char_db, open(CHAR_DB, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    sync_character_to_st2(char_db)

    print(f"\n============================================================")
    print(f"  Guanghai 19-Character Auto LoRA Trainer (RTX 4060 8GB)")
    print(f"  Already trained: {19 - len(todo)} / 19")
    print(f"  Remaining to train: {len(todo)} -> {[char_db[c]['cn'] for c in todo]}")
    print(f"============================================================\n")

    for idx, cid in enumerate(todo, 1):
        info = char_db[cid]
        cn = info["cn"]
        lora_name = info["lora"]
        t0 = time.time()
        print(f"\n>>> [{idx}/{len(todo)}] Starting: {cn} ({lora_name}) <<<")

        # 1. Extract curated clean dataset
        data_sub = extract_dataset(cid, info)

        # 2. Auto-tag with WD14
        print(f"  Running WD14 auto-tagger for {cn}...")
        r_tag = subprocess.run([TRAINER_PY, AUTO_TAG_PY, data_sub, lora_name, "0.35"])
        if r_tag.returncode != 0:
            print(f"  [ERROR] Tagging failed for {cn}, skipping...")
            continue

        # 3. Train LoRA
        print(f"  Training {lora_name}.safetensors on RTX 4060 (approx 40 min)...")
        r_tr = subprocess.run(["cmd.exe", "/c", TRAIN_BAT, cid, lora_name])
        lora_path = os.path.join(LORA_DIR, lora_name + ".safetensors")
        if r_tr.returncode == 0 and os.path.isfile(lora_path):
            elapsed_min = (time.time() - t0) / 60.0
            print(f"  [SUCCESS] {cn} ({lora_name}.safetensors) finished in {elapsed_min:.1f} min!")
            char_db[cid]["trained"] = True
            json.dump(char_db, open(CHAR_DB, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            sync_character_to_st2(char_db)
        else:
            print(f"  [ERROR] Training failed for {cn} (exit code {r_tr.returncode}). Continuing to next...")

    print("\n============================================================")
    print("  ALL BATCH LORA TRAINING COMPLETED!")
    print("  You can now double-click '启动 ComfyUI' and enjoy SillyTavern2!")
    print("============================================================")


if __name__ == "__main__":
    main()

@echo off
chcp 65001 >nul
set CHAR=%1
set OUTNAME=%2
if "%CHAR%"=="" set CHAR=fuyufei
if "%OUTNAME%"=="" set OUTNAME=%CHAR%_gh

set PYTHON=D:\AI\LoRA-Trainer\venv\Scripts\python.exe
set TRAIN_SCRIPT=D:\AI\LoRA-Trainer\sd-scripts\sdxl_train_network.py
set BASE_MODEL=D:\AI\ComfyUI\models\checkpoints\waiNSFWIllustrious_v14.safetensors
set DATA_DIR=D:\AI\datasets\guanghai\%CHAR%
set OUT_DIR=D:\AI\ComfyUI\models\loras

set HF_ENDPOINT=https://hf-mirror.com
set PYTHONUNBUFFERED=1

echo ============================================================
echo   Training Illustrious XL LoRA: %OUTNAME%
echo   Dataset: %DATA_DIR%
echo   Output:  %OUT_DIR%\%OUTNAME%.safetensors
echo ============================================================

"%PYTHON%" "%TRAIN_SCRIPT%" ^
  --pretrained_model_name_or_path="%BASE_MODEL%" ^
  --train_data_dir="%DATA_DIR%" ^
  --output_dir="%OUT_DIR%" ^
  --output_name="%OUTNAME%" ^
  --save_model_as=safetensors ^
  --resolution="1024,1024" ^
  --enable_bucket ^
  --min_bucket_reso=512 ^
  --max_bucket_reso=1280 ^
  --bucket_reso_steps=64 ^
  --network_module=networks.lora ^
  --network_dim=16 ^
  --network_alpha=8 ^
  --network_train_unet_only ^
  --fp8_base ^
  --mixed_precision=bf16 ^
  --save_precision=fp16 ^
  --gradient_checkpointing ^
  --sdpa ^
  --cache_latents ^
  --cache_latents_to_disk ^
  --cache_text_encoder_outputs ^
  --cache_text_encoder_outputs_to_disk ^
  --optimizer_type=Adafactor ^
  --optimizer_args "scale_parameter=False" "relative_step=False" "warmup_init=False" ^
  --learning_rate=1e-4 ^
  --lr_scheduler=cosine ^
  --lr_warmup_steps=50 ^
  --train_batch_size=1 ^
  --gradient_accumulation_steps=2 ^
  --max_train_steps=700 ^
  --caption_extension=".txt" ^
  --max_data_loader_n_workers=0 ^
  --min_snr_gamma=5 ^
  --seed=42 ^
  --no_half_vae

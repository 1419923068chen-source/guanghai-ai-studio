# Guanghai AI Studio (广海生图悬浮窗 + SillyTavern2 面板 + SDXL LoRA 训练套件)

面向 SillyTavern2（酒馆）与 ComfyUI 的本地动漫插画生成与多角色防串色方案，支持 DeepSeek 中文剧情转 Danbooru 提示词、19 位角色 LoRA 绑定、双人区域 Hook 防串色、SFW/NSFW 隔离控制与自动修手修脸。

## 目录结构

```text
guanghai-ai-studio/
├── guanghai_widget.py               # 悬浮窗 Web 服务 (默认 127.0.0.1:8189)
├── guanghai_characters.json         # 19 位角色外观词与 LoRA 映射表
├── config.example.json              # 配置模板（不含任何真实 API Key）
├── workflows/                       # ComfyUI 工作流 JSON（含 Cutoff 与手脸脚精修）
├── st2-extension/
│   └── guanghai-widget-panel/       # SillyTavern2 内嵌悬浮面板扩展
└── lora-trainer/                    # SDXL LoRA 批量打标与训练脚本 (kohya_ss + WD14)
```

## 快速部署

### 1. 准备 ComfyUI 环境
1. 安装 ComfyUI 及以下常用节点：
   - `ComfyUI_Cutoff`（用于 `1girl` / `1boy` 发色隔离）
   - `ComfyUI-Impact-Pack` & `ComfyUI-Impact-Subpack`（用于自动修手、修脸、修脚）
   - `comfyui_controlnet_aux` / `IPAdapter`（若使用高级工作流）
2. 将底模（推荐 `waiNSFWIllustrious_v14.safetensors`）放入 `ComfyUI/models/checkpoints/`。
3. 将训练好的角色 LoRA（`*_gh.safetensors`）放入 `ComfyUI/models/loras/`。
4. 启动 ComfyUI（开启 CORS 以便面板跨域预览）：
   ```bash
   python main.py --listen 127.0.0.1 --port 8188 --enable-cors-header *
   ```

### 2. 配置 DeepSeek API 与启动悬浮窗
1. 复制 `config.example.json` 为 `config.json`（`config.json` 已加入 `.gitignore`，不会被上传）。
2. 在 `config.json` 中填入你自己的 `api_key`（或设置环境变量 `DEEPSEEK_API_KEY`），并把 `comfy_root` 改为你的 ComfyUI 安装目录：
   ```json
   {
     "api_url": "https://api.deepseek.com/v1",
     "api_key": "你的_DEEPSEEK_API_KEY",
     "model": "deepseek-chat",
     "comfy_url": "http://127.0.0.1:8188",
     "comfy_root": "D:/AI/ComfyUI"
   }
   ```
3. 启动悬浮窗服务：
   ```bash
   python guanghai_widget.py
   ```
   浏览器直接访问 `http://127.0.0.1:8189` 即可使用。

### 3. 安装 SillyTavern2 内嵌面板（可选）
1. 将 `st2-extension/guanghai-widget-panel` 复制到 SillyTavern2 目录：
   `SillyTavern2/public/scripts/extensions/third-party/guanghai-widget-panel/`
2. 重启或按 `F5` 刷新酒馆页面，右下角会出现 **`🎨 广海生图`** 悬浮按钮。

## 核心功能说明
- **绘图模式防污染隔离**：`自动判定` / `🌸 纯 SFW`（自动屏蔽透点词并启用近/中/远景与仰/平/俯视镜头控制）/ `🔥 NSFW`（忽略 SFW 镜头限制）。
- **女性衣物独立控制**：`自定义` / `全裸（不着片缕）` / `内衣` / `穿衣`，仅作用于女性角色。
- **双人防串色**：支持 `Cutoff` 发色隔离（适合拥抱/接吻/抱着插等贴身动作）及 `CreateHookLora` A/B 区域硬隔离（适合双女主同框）。
- **常用 NSFW 体位预设**：在 `🔥 NSFW` 模式下自动展开，内置 17 种标准体位与机位锚点。

## 关于 LoRA 权重与数据集
为遵守 GitHub 单文件 100 MB 限制及开源规范，本仓库仅包含代码、工作流与配置模板，不包含底模、`.safetensors` LoRA 权重及原画训练集。如需训练自己的角色 LoRA，请参考 `lora-trainer/` 中的脚本修改路径后运行。

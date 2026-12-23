# Rebuilding the install

Only needed if `~/ComfyUI-h3` is missing. About 42 GB of disk and 20 to 30 minutes on a fast connection.

## ComfyUI

```sh
cd ~ && git clone https://github.com/comfyanonymous/ComfyUI.git ComfyUI-h3
cd ComfyUI-h3 && git checkout v0.47.3
/opt/homebrew/bin/python3.12 -m venv venv      # system python3 is 3.15, too new for PyTorch
./venv/bin/python -m pip install torch torchvision torchaudio
./venv/bin/python -m pip install -r requirements.txt "gguf==0.18.0" huggingface_hub \
  sentencepiece protobuf "mtlflashattn>=0.1.0" "ninja>=1.11"
```

Installed versions on 2026-12-06: PyTorch 2.15.0, frontend 1.59.15.

## Node packs (into `custom_nodes/`)

| Repo | Pin |
|---|---|
| city96/ComfyUI-GGUF | latest; needs `gguf==0.18.0` |
| pawel-mazurkiewicz/ComfyUI-AppleSilicon-FP8 | latest |
| PlagueKind/ComfyUI-PlagueKind-Nodes | `aaec055cd642b3292df18e69824c012d345ebfe8` |
| obvpm/comfyui-obvpm | `704fe3edea3e69f113219319c87bdf4c74abc5cd` |

These are third-party code that runs inside ComfyUI. The last three were scanned for network and shell calls on 2026-12-06 and only local `sysctl`/`vm_stat` calls were found. Re-check if you update them.

## Models (into `models/`)

| Folder | File | Hugging Face repo | Size |
|---|---|---|---|
| diffusion_models | MiniMax-H3-FL2VA-Pruned-Q5_K_M.gguf | Abiray/MiniMax-H3-Pruned-GGUF | 14.1 GB |
| text_encoders | qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf | realrebelai/MiniMax-H3_GGUFs | 14.6 GB |
| loras | H3-PK-Parasyte-Turbo.safetensors | Plaguekind/H3-Lora | 2.1 GB |
| vae | minimax_h3_video_vae_fp16.safetensors | Comfy-Org/MiniMax-H3 (vae/) | 5.2 GB |
| vae | minimax_h3_audio_vae_fp32.safetensors | Comfy-Org/MiniMax-H3 (vae/) | 0.6 GB |

Download with `./venv/bin/hf download <repo> <file> --local-dir models/<folder>`. Ollama cannot fetch these.

## Launch flags

`ASFP8_INT8_EXT=1 python main.py --port 8288 --reserve-vram 10 --cache-none --disable-smart-memory`

## Source

Workflow and settings come from github.com/Bambushu/minimax-h3-mac (MIT). The GUI workflow is `MacMax_MiniMaxH3_AppleSilicon.json`; `assets/macmax_api.json` is the same graph exported in API format with the default text-to-video path. The licence notices are in `THIRD_PARTY_NOTICES.md` in this skill folder.

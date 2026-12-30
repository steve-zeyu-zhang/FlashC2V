"""download_weights.py NAME [NAME ...]: download weights to ckpt/ (or $FLASHC2V_CKPT).

Names: magi2-bf16  magi2-nvfp4  h3-bf16  h3-nvfp4  ltx-bf16  ltx-nvfp4  sr
Models behind a licence form need `hf auth login` first."""
import os, sys
from pathlib import Path
from huggingface_hub import snapshot_download

CKPT = Path(os.environ.get("FLASHC2V_CKPT", Path(__file__).resolve().parents[1] / "ckpt"))
MAGI2 = [("sand-ai/MAGI-2-TurboVAED", None, "magi2/turbo_vae"), ("Qwen/Qwen3.5-27B", None, "magi2/text_encoder"),
         ("Wan-AI/Wan2.2-TI2V-5B", ["Wan2.2_VAE.pth"], "magi2/vae"), ("earlab/EAR_VAE", ["pretrained_weight/ear_vae_44k.pyt"], "magi2/ear_vae")]
LTX = ["text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors", "vae/ltx-2.5-video-vae-bf16.safetensors", "vae/ltx-2.5-audio-vae-bf16.safetensors",
       "latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"]
LAYOUT = ("Lightricks/LTX-2.5-22b-IC-LoRA-Layout-To-Render", ["*.safetensors"], "ltx-2.5/loras")
H3 = ["transformer_ref/*", "text_encoder/*", "vae/*", "audio_vae/*", "processor/*", "tokenizer/*", "scheduler/*", "audio_scheduler/*", "*.json", "LICENSE"]
FILES = {
    "magi2-bf16": [("sand-ai/MAGI-2", None, "magi2/base"), *MAGI2],
    "magi2-nvfp4": [("mesmertech/MAGI-2-NVFP4", ["*.safetensors", "*.json", "LICENSE", "NOTICE"], "magi2-nvfp4"),
                    ("sand-ai/MAGI-2", ["audio_latent_stats.safetensors", "LICENSE", "NOTICE"], "magi2/base"), *MAGI2],
    "h3-bf16": [("MiniMaxAI/MiniMax-H3", H3, "minimax-h3"),
                ("lightx2v/Minimax-H3-Turbo-Fusion", ["minimax_h3_ref2v_turbo_fusion_8step_v1.0.safetensors", "LICENSE"], "minimax-h3-turbo")],
    "h3-nvfp4": [("FastVideo/FastH3-Omni-NVFP4-QAD", ["transformer_ref/*", "text_encoder/*", "scheduler/*", "audio_scheduler/*", "processor/*", "tokenizer/*",
                                                       "vae_decoder_nvfp4/*", "*.json"], "fasth3-omni-nvfp4"),
                 ("MiniMaxAI/MiniMax-H3", ["vae/*", "audio_vae/*", "LICENSE"], "minimax-h3")],
    "ltx-bf16": [("Lightricks/LTX-2.5", ["diffusion_models/ltx-2.5-22b-distilled-transformer-bf16.safetensors", *LTX], "ltx-2.5"), LAYOUT],
    "ltx-nvfp4": [("Lightricks/LTX-2.5", ["diffusion_models/ltx-2.5-22b-distilled-transformer-nvfp4.safetensors", *LTX], "ltx-2.5"), LAYOUT],
    "sr": [("kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers", ["*.json", "*.safetensors", "*.txt"], "kandinsky-vsr2")],
}

names = sys.argv[1:]
if not names or any(n not in FILES for n in names): raise SystemExit(__doc__)
for n in names:
    for repo, allow, to in FILES[n]:
        snapshot_download(repo, allow_patterns=allow, local_dir=CKPT / to, max_workers=8); print("downloaded", repo, "to", CKPT / to, flush=True)

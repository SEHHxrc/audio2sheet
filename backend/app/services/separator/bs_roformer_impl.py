# -*- coding: utf-8 -*-
import os
import re
import shutil
import subprocess
import sys

import librosa
import soundfile as sf
import torch

from backend.app import config
from backend.app.services.base import AudioSeparator


class BSRoformerSeparator(AudioSeparator):
    """BS-RoFormer 高质量多乐器分离；模型资产在首次使用时自动下载。"""

    MODELS = {
        "bs_roformer_6s": "roformer-model-bs-roformer-sw-by-jarredou",
        "bs_roformer_53s": "roformer-model-bs-roformer-mvsep-mega-53-stems",
    }

    def __init__(self, model_name: str = "bs_roformer_6s"):
        if model_name not in self.MODELS:
            raise ValueError(f"不支持的 BS-RoFormer 模型: {model_name}")
        self.model_name = model_name

    def separate(self, audio_path: str, output_dir: str) -> dict:
        if not os.path.isfile(audio_path):
            raise FileNotFoundError(f"未找到输入混音音频文件: {audio_path}")
        if (
                self.model_name == "bs_roformer_53s"
                and not torch.cuda.is_available()
                and os.getenv("ALLOW_BS_ROFORMER_53S_CPU") != "1"
        ):
            raise RuntimeError(
                "BS-RoFormer 53S 至少建议 16GB NVIDIA 显存；当前 Torch 无 CUDA。"
                "请改用 YourMT3 直接转录原始混音，或在 CUDA 环境中运行。"
                "确认拥有足够内存并愿意承担极慢 CPU 推理时，可设置 "
                "ALLOW_BS_ROFORMER_53S_CPU=1 强制运行。"
            )
        os.makedirs(output_dir, exist_ok=True)
        input_dir = os.path.join(output_dir, "_bs_input")
        os.makedirs(input_dir, exist_ok=True)
        normalized_input = os.path.join(input_dir, "mixture.wav")

        audio, sample_rate = librosa.load(audio_path, sr=None, mono=False)
        if audio.ndim == 2:
            audio = audio.T
        sf.write(normalized_input, audio, sample_rate, subtype="FLOAT")

        env = os.environ.copy()
        env["BS_ROFORMER_MODELS_PATH"] = config.BS_ROFORMER_CACHE_DIR
        command = [
            sys.executable, "-m", "backend.app.services.separator.bs_roformer_runner",
            "--model", self.MODELS[self.model_name],
            "--input_folder", input_dir,
            "--store_dir", output_dir,
        ]
        try:
            subprocess.run(command, check=True, env=env)
        finally:
            shutil.rmtree(input_dir, ignore_errors=True)

        output_paths = {}
        for file_name in os.listdir(output_dir):
            if not file_name.startswith("mixture_") or not file_name.lower().endswith(".wav"):
                continue
            raw_stem = file_name[len("mixture_"):-4]
            stem = re.sub(r"[^a-z0-9]+", "_", raw_stem.lower()).strip("_")
            if not stem:
                continue
            source_path = os.path.join(output_dir, file_name)
            target_path = os.path.join(output_dir, f"{stem}.wav")
            if os.path.abspath(source_path) != os.path.abspath(target_path):
                os.replace(source_path, target_path)
            output_paths[stem] = os.path.abspath(target_path)
        if not output_paths:
            raise RuntimeError("BS-RoFormer 推理结束，但没有找到输出音轨")
        return output_paths

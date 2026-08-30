# -*- coding: utf-8 -*-
import os
import subprocess

from backend.app import config
from backend.app.services.base import AudioTranscriber


class MT3Transcriber(AudioTranscriber):
    """通过独立环境运行 YourMT3 多乐器、多轨转录。"""

    def transcribe(self, audio_path: str, output_midi_path: str, **kwargs) -> None:
        executable = config.MT3_EXECUTABLE
        if not os.path.isfile(executable):
            raise RuntimeError(
                "未找到 YourMT3 独立环境。请执行项目根目录 setup_mt3.ps1 后再选择 YourMT3。"
            )
        os.makedirs(os.path.dirname(output_midi_path), exist_ok=True)
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["MT3_CHECKPOINT_DIR"] = config.MT3_CHECKPOINT_DIR
        subprocess.run(
            [executable, "transcribe", audio_path, "-o", output_midi_path, "-m", "yourmt3"],
            check=True,
            env=env,
            cwd=config.BASE_DIR,
        )
        if not os.path.isfile(output_midi_path):
            raise RuntimeError("YourMT3 推理结束，但没有生成 MIDI 文件")

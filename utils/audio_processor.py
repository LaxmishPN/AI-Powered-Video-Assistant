
import os
import sys
import shutil
import subprocess
import yt_dlp

from pydub import AudioSegment


# ==========================================
# CONFIGURATION
# ==========================================

DOWNLOAD_DIR = "downloades"

os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# ==========================================
# RUNTIME DIAGNOSTICS
# ==========================================

def check_runtime():
    """Check Python, yt-dlp, FFmpeg and Deno availability."""

    print("\n========== RUNTIME DIAGNOSTICS ==========")

    print("Python:", sys.executable)
    print("yt-dlp version:", yt_dlp.version.__version__)

    # Check Deno
    deno_path = shutil.which("deno")
    print("Deno location:", deno_path)

    if deno_path:
        try:
            result = subprocess.run(
                [deno_path, "--version"],
                capture_output=True,
                text=True,
                check=True
            )
            print("Deno version:", result.stdout.strip())

        except subprocess.SubprocessError as e:
            print("Deno execution error:", e)

    else:
        print("WARNING: Deno is not installed or not in PATH.")

    # Check FFmpeg
    print("FFmpeg location:", shutil.which("ffmpeg"))

    print("========================================\n")


# Run diagnostics when this module is imported
check_runtime()


# ==========================================
# YOUTUBE AUDIO DOWNLOADER
# ==========================================

def download_youtube_audio(url: str) -> str:
    """
    Download audio from YouTube and convert it to WAV.
    Uses Deno as the JavaScript runtime for yt-dlp.
    """

    output_path = os.path.join(
        DOWNLOAD_DIR,
        "%(title)s.%(ext)s"
    )

    ydl_opts = {
        "format": "bestaudio/best",

        "outtmpl": output_path,

        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],

        "quiet": True,

        # JavaScript runtime
        "js_runtimes": {
            "deno": {}
        },

        # EJS challenge solver
        "remote_components": [
            "ejs:npm"
        ],

        # Network retry settings
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 30,
    }

    try:
        print("Starting YouTube audio download...")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:

            info = ydl.extract_info(
                url,
                download=True
            )

            downloaded_file = ydl.prepare_filename(info)

            wav_path = (
                os.path.splitext(downloaded_file)[0] + ".wav"
            )

            if not os.path.exists(wav_path):
                raise FileNotFoundError(
                    f"Converted WAV file not found: {wav_path}"
                )

            print("Download completed:", wav_path)

            return wav_path

    except Exception as e:
        raise RuntimeError(
            f"YouTube audio download failed: {str(e)}"
        ) from e


# ==========================================
# LOCAL AUDIO / VIDEO TO WAV CONVERSION
# ==========================================

def convert_to_wav(input_path: str) -> str:
    """
    Convert an audio or video file to WAV.
    Output:
    - Mono audio
    - 16 kHz sample rate
    """

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Input file not found: {input_path}"
        )

    output_path = (
        os.path.splitext(input_path)[0] + "_converted.wav"
    )

    try:
        audio = AudioSegment.from_file(input_path)

        audio = (
            audio
            .set_channels(1)
            .set_frame_rate(16000)
        )

        audio.export(
            output_path,
            format="wav"
        )

        print("Conversion completed:", output_path)

        return output_path

    except Exception as e:
        raise RuntimeError(
            f"Audio conversion failed: {str(e)}"
        ) from e


# ==========================================
# AUDIO CHUNKING
# ==========================================

def chunk_audio(
    wav_path: str,
    chunk_minutes: int = 10
) -> list:
    """
    Split WAV audio into smaller chunks.
    Default duration: 10 minutes per chunk.
    """

    if not os.path.exists(wav_path):
        raise FileNotFoundError(
            f"Audio file not found: {wav_path}"
        )

    if chunk_minutes <= 0:
        raise ValueError(
            "Chunk duration must be greater than zero."
        )

    audio = AudioSegment.from_wav(wav_path)

    chunk_ms = chunk_minutes * 60 * 1000

    chunks = []

    for i, start in enumerate(
        range(0, len(audio), chunk_ms)
    ):

        chunk = audio[start:start + chunk_ms]

        chunk_path = f"{wav_path}_chunk_{i}.wav"

        chunk.export(
            chunk_path,
            format="wav"
        )

        chunks.append(chunk_path)

    print(f"Created {len(chunks)} audio chunks.")

    return chunks


# ==========================================
# MAIN INPUT PROCESSING FUNCTION
# ==========================================

def process_input(source: str) -> list:
    """
    Process either:
    1. YouTube video URL
    2. Local audio/video file

    Returns a list of audio chunk paths.
    """

    if not source or not source.strip():
        raise ValueError(
            "Please provide a valid video URL or file path."
        )

    source = source.strip()

    # YouTube URL
    if source.startswith(("http://", "https://")):

        print("Detected YouTube URL.")

        wav_path = download_youtube_audio(source)

    # Local file
    else:

        print("Detected local audio/video file.")

        wav_path = convert_to_wav(source)

    # Audio chunking
    print("Starting audio chunking...")

    chunks = chunk_audio(wav_path)

    print(
        f"Audio ready — {len(chunks)} chunk(s) created."
    )

    return chunks


# ==========================================
# OPTIONAL LOCAL TEST
# ==========================================

if __name__ == "__main__":

    source = input(
        "Enter YouTube URL or local file path: "
    ).strip()

    try:
        result = process_input(source)

        print("\nProcessing completed successfully.")

        for chunk in result:
            print(chunk)

    except Exception as e:
        print("\nERROR:", e)

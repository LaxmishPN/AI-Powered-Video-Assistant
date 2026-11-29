
import yt_dlp
from pydub import AudioSegment
import os

# ==========================================
# CONFIGURATION
# ==========================================

DOWNLOAD_DIR = "downloades"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


# ==========================================
# YOUTUBE AUDIO DOWNLOADER
# ==========================================

def download_youtube_audio(url: str) -> str:
    """
    Download audio from a YouTube video and convert it to WAV.
    Uses Node.js as the JavaScript runtime for yt-dlp.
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

        # JavaScript runtime support
        "js_runtimes": {
            "node": {}
        },

        # Enable yt-dlp EJS challenge solver
        "remote_components": ["ejs:npm"],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:

            info = ydl.extract_info(url, download=True)

            # Get the downloaded filename and change extension to WAV
            downloaded_file = ydl.prepare_filename(info)
            wav_path = os.path.splitext(downloaded_file)[0] + ".wav"

            if not os.path.exists(wav_path):
                raise FileNotFoundError(
                    f"Converted WAV file not found: {wav_path}"
                )

            return wav_path

    except Exception as e:
        raise RuntimeError(
            f"YouTube audio download failed: {str(e)}"
        ) from e


# ==========================================
# LOCAL FILE TO WAV CONVERSION
# ==========================================

def convert_to_wav(input_path: str) -> str:
    """
    Convert any supported audio/video file to WAV format.
    Converts audio to mono and 16 kHz.
    """

    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Input file not found: {input_path}"
        )

    output_path = (
        os.path.splitext(input_path)[0] + "_converted.wav"
    )

    audio = AudioSegment.from_file(input_path)

    audio = (
        audio
        .set_channels(1)
        .set_frame_rate(16000)
    )

    audio.export(output_path, format="wav")

    return output_path


# ==========================================
# AUDIO CHUNKING
# ==========================================

def chunk_audio(
    wav_path: str,
    chunk_minutes: int = 10
) -> list:
    """
    Split WAV audio into smaller chunks.
    Default chunk duration: 10 minutes.
    """

    if not os.path.exists(wav_path):
        raise FileNotFoundError(
            f"Audio file not found: {wav_path}"
        )

    if chunk_minutes <= 0:
        raise ValueError(
            "chunk_minutes must be greater than zero."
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

    return chunks


# ==========================================
# MAIN INPUT PROCESSING FUNCTION
# ==========================================

def process_input(source: str) -> list:
    """
    Process either a YouTube URL or a local audio/video file.
    Returns a list of audio chunk paths.
    """

    if not source or not source.strip():
        raise ValueError("Please provide a valid input.")

    source = source.strip()

    if source.startswith(("http://", "https://")):

        print("Detected YouTube URL. Downloading audio...")

        wav_path = download_youtube_audio(source)

    else:

        print("Detected local file. Converting to WAV...")

        wav_path = convert_to_wav(source)

    print("Chunking audio...")

    chunks = chunk_audio(wav_path)

    print(
        f"Audio ready — {len(chunks)} chunk(s) created."
    )

    return chunks

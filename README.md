# SATYA-SETU

## Video analyzer setup

The video analyzer requires the `ffmpeg` and `ffprobe` command-line
executables. Installing Python requirements alone does not install them.

On Windows, install FFmpeg with:

```powershell
winget install --id Gyan.FFmpeg.Shared --exact
```

Restart VS Code so it reloads `PATH`, then verify both commands are available:

```powershell
ffmpeg -version
ffprobe -version
```

Install the Python dependencies with:

```powershell
python -m pip install -r backend/video_analyzer/requirements.txt
```
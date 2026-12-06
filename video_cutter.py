import subprocess
import os
import sys
import json
import tempfile


def _get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resolve_bin(name):
    """
    Resolves ffmpeg/ffprobe binary path from the application directory first,
    falling back to PATH lookup by name.
    """
    app_dir = _get_app_dir()
    candidate = os.path.join(app_dir, f"{name}.exe" if sys.platform == "win32" else name)
    if os.path.isfile(candidate):
        return candidate
    return name


def _safe_local_path(path):
    if not path:
        return path
    return os.path.abspath(path)


def format_time_ffmpeg(ms):
    """
    Converts milliseconds to HH:MM:SS.mmm format for FFmpeg.
    """
    ms = max(0, int(round(ms)))
    seconds = (ms // 1000) % 60
    minutes = (ms // 60000) % 60
    hours = (ms // 3600000)
    milliseconds = ms % 1000
    return f"{hours:02}:{minutes:02}:{seconds:02}.{milliseconds:03}"


def probe_keyframes_in_range(file_path, start_sec, end_sec, timeout=5):
    """
    Uses ffprobe packet headers (no video decoding) to extract sorted unique
    keyframe timestamps in seconds within [start_sec, end_sec].
    """
    file_path = _safe_local_path(file_path)
    s = max(0.0, float(start_sec))
    e = max(s + 1.0, float(end_sec))
    interval = f"{s:.3f}%+{e - s:.3f}"
    cmd = [
        resolve_bin("ffprobe"),
        "-v", "quiet",
        "-select_streams", "v:0",
        "-read_intervals", interval,
        "-show_entries", "packet=pts_time,dts_time,flags",
        "-of", "csv=p=0",
        file_path,
    ]
    try:
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = subprocess.CREATE_NO_WINDOW

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True,
            encoding="utf-8",
            errors="ignore",
            creationflags=creation_flags,
            timeout=timeout,
        )
        raw_kfs = []
        for line in result.stdout.splitlines():
            parts = line.split(",")
            if len(parts) >= 3 and "K" in parts[2]:
                ts_str = parts[0].strip()
                if not ts_str or ts_str == "N/A":
                    ts_str = parts[1].strip()
                if not ts_str or ts_str == "N/A":
                    continue
                try:
                    t = float(ts_str)
                except ValueError:
                    continue
                if t >= 0.0:
                    raw_kfs.append(t)

        if not raw_kfs:
            return []

        raw_kfs.sort()
        deduped = [raw_kfs[0]]
        for t in raw_kfs[1:]:
            if t - deduped[-1] > 0.0005:
                deduped.append(t)
        return deduped
    except Exception:
        return []


class KeyframeIndex:
    """
    On-demand cached keyframe timestamp index for a single media file.
    Avoids scanning an entire long video at startup by probing intervals on demand.
    """

    def __init__(self, file_path, duration_sec=None):
        self.file_path = _safe_local_path(file_path)
        self.duration_sec = float(duration_sec) if (duration_sec is not None and duration_sec > 0) else None
        self._intervals = []
        self._keyframes = []

    def set_duration(self, duration_sec):
        if duration_sec is not None and duration_sec > 0:
            self.duration_sec = float(duration_sec)

    def _is_covered(self, a, b):
        for s, e in self._intervals:
            if s <= a + 1e-6 and b - 1e-6 <= e:
                return True
        return False

    def _merge_interval(self, s, e):
        s = max(0.0, float(s))
        e = max(s, float(e))
        intervals = sorted(self._intervals + [[s, e]], key=lambda x: x[0])
        merged = []
        for cur_s, cur_e in intervals:
            if not merged or cur_s > merged[-1][1] + 0.1:
                merged.append([cur_s, cur_e])
            else:
                merged[-1][1] = max(merged[-1][1], cur_e)
        self._intervals = merged

    def _add_keyframes(self, kfs):
        if not kfs:
            return
        combined = sorted(self._keyframes + list(kfs))
        deduped = [combined[0]]
        for t in combined[1:]:
            if t - deduped[-1] > 0.0005:
                deduped.append(t)
        self._keyframes = deduped

    def _probe_and_cache(self, s, e, timeout=5):
        s = max(0.0, float(s))
        e = max(s + 1.0, float(e))
        kfs = probe_keyframes_in_range(self.file_path, s, e, timeout=timeout)
        self._add_keyframes(kfs)
        self._merge_interval(s, e)

    def find_next(self, current_sec, eps=0.005):
        current_sec = max(0.0, float(current_sec))
        for kf in self._keyframes:
            if kf > current_sec + eps:
                if self._is_covered(current_sec, kf):
                    return kf
                break

        windows = [20.0, 60.0, 240.0]
        if self.duration_sec is not None and self.duration_sec > current_sec + 240.0:
            windows.append(self.duration_sec - current_sec + 1.0)

        for w in windows:
            probe_s = max(0.0, current_sec - 1.0)
            probe_e = current_sec + w
            if self.duration_sec is not None and probe_e >= self.duration_sec:
                probe_e = self.duration_sec + 1.0
            if not self._is_covered(probe_s, probe_e):
                self._probe_and_cache(probe_s, probe_e)
            for kf in self._keyframes:
                if kf > current_sec + eps:
                    return kf
            if self.duration_sec is not None and probe_e >= self.duration_sec:
                break
        return None

    def find_prev(self, current_sec, eps=0.005):
        current_sec = float(current_sec)
        if current_sec <= eps:
            return None

        prev_cached = None
        for kf in self._keyframes:
            if kf < current_sec - eps:
                prev_cached = kf
            else:
                break
        if prev_cached is not None and self._is_covered(prev_cached, current_sec):
            return prev_cached

        for w in [20.0, 60.0, 240.0, current_sec + 1.0]:
            probe_s = max(0.0, current_sec - w)
            probe_e = current_sec + 1.0
            if not self._is_covered(probe_s, probe_e):
                self._probe_and_cache(probe_s, probe_e)
            prev_kf = None
            for kf in self._keyframes:
                if kf < current_sec - eps:
                    prev_kf = kf
                else:
                    break
            if prev_kf is not None:
                return prev_kf
            if probe_s <= 0.0:
                break
        return None

    def find_enclosing(self, target_sec, on_kf_tol=0.015, timeout=5):
        target_sec = max(0.0, float(target_sec))
        init_s = max(0.0, target_sec - 20.0)
        init_e = target_sec + 20.0
        if self.duration_sec is not None:
            init_e = min(init_e, self.duration_sec + 1.0)
        if not self._is_covered(init_s, init_e):
            self._probe_and_cache(init_s, init_e, timeout=timeout)

        if target_sec > 20.0 and not any(kf <= target_sec + on_kf_tol for kf in self._keyframes):
            s60 = max(0.0, target_sec - 60.0)
            if not self._is_covered(s60, target_sec + 1.0):
                self._probe_and_cache(s60, target_sec + 1.0, timeout=timeout)
            if s60 > 0.0 and not any(kf <= target_sec + on_kf_tol for kf in self._keyframes):
                if not self._is_covered(0.0, target_sec + 1.0):
                    self._probe_and_cache(0.0, s60 + 1.0, timeout=timeout)

        if not any(kf > target_sec + on_kf_tol for kf in self._keyframes):
            if self.duration_sec is None or init_e < self.duration_sec:
                fwd_s = max(0.0, target_sec - 1.0)
                fwd_e = target_sec + 60.0
                if self.duration_sec is not None:
                    fwd_e = min(fwd_e, self.duration_sec + 1.0)
                if not self._is_covered(fwd_s, fwd_e):
                    self._probe_and_cache(fwd_s, fwd_e, timeout=timeout)

        if not self._keyframes:
            return (None, None, False)

        on_kfs = [kf for kf in self._keyframes if abs(kf - target_sec) <= on_kf_tol]
        if on_kfs:
            prev_kf = min(on_kfs, key=lambda kf: abs(kf - target_sec))
            is_on_kf = True
            next_candidates = [kf for kf in self._keyframes if kf > prev_kf + 0.001]
            next_kf = next_candidates[0] if next_candidates else None
        else:
            prev_candidates = [kf for kf in self._keyframes if kf <= target_sec]
            prev_kf = prev_candidates[-1] if prev_candidates else None
            is_on_kf = False
            next_candidates = [kf for kf in self._keyframes if kf > target_sec]
            next_kf = next_candidates[0] if next_candidates else None

        return (prev_kf, next_kf, is_on_kf)

    def compute_effective_ss_ms(self, start_ms, end_ms=None):
        if start_ms is None or start_ms <= 0:
            return start_ms
        start_sec = start_ms / 1000.0
        end_sec = end_ms / 1000.0 if end_ms is not None else None
        prev_kf, next_kf, _ = self.find_enclosing(start_sec)
        if prev_kf is None:
            return start_ms
        if prev_kf <= 0.001:
            return 0
        gap = (next_kf - prev_kf) if (next_kf is not None and next_kf > prev_kf) else 1.0
        safe_offset = min(0.150, gap * 0.5)
        eff_sec = max(start_sec, prev_kf + safe_offset)
        if next_kf is not None:
            eff_sec = min(eff_sec, next_kf - min(0.010, gap * 0.25))
        if end_sec is not None and end_sec > prev_kf:
            eff_sec = min(eff_sec, max(prev_kf, end_sec - 0.005))
        return int(round(eff_sec * 1000))

def get_media_tracks(file_path):
    """
    Uses ffprobe to extract media streams information.
    Returns a list of dictionaries with stream details.
    """
    file_path = _safe_local_path(file_path)
    cmd = [
        resolve_bin("ffprobe"),
        "-v", "quiet",
        "-analyzeduration", "5000000",
        "-probesize", "5000000",
        "-print_format", "json",
        "-show_streams",
        file_path
    ]
    try:
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = subprocess.CREATE_NO_WINDOW
            
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True, 
            encoding='utf-8', errors='ignore', 
            creationflags=creation_flags, timeout=5
        )
        data = json.loads(result.stdout)
        streams = data.get('streams', [])
        tracks = []
        for stream in streams:
            track = {
                'id': stream.get('index'),
                'codec': stream.get('codec_name', 'Unknown'),
                'type': stream.get('codec_type', 'Unknown'),
                'language': stream.get('tags', {}).get('language', 'und'),
                'title': stream.get('tags', {}).get('title', ''),
                'channels': int(stream.get('channels', 0) or 0),
                'channel_layout': stream.get('channel_layout', ''),
                'default': stream.get('disposition', {}).get('default', 0) == 1,
                'forced': stream.get('disposition', {}).get('forced', 0) == 1
            }
            tracks.append(track)
        return tracks
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        return []

FASTSTART_MAX_BYTES = 500 * 1024 * 1024  # 500 MB: avoid slow 2nd-pass rewrite on large files/HDDs
MP4_INCOMPATIBLE_AUDIO_CODECS = {"flac", "dts", "truehd", "mlp", "vorbis", "opus"}
SUPPORTED_AUDIO_EXTENSIONS = {
    ".aac", ".m4a", ".eac3", ".ec3", ".ac3", ".flac", ".dts", ".dtshd",
    ".wav", ".mp3", ".ogg", ".opus", ".mka", ".thd", ".mlp", ".wma",
}


def _append_audio_encode_opts(cmd, out_a_idx, mode, channels=0):
    """Appends per-output-stream audio encoder flags to an ffmpeg command list."""
    mode = (mode or "copy").lower()
    ch = int(channels or 0)
    if mode == "eac3":
        cmd.extend([f"-c:a:{out_a_idx}", "eac3", f"-b:a:{out_a_idx}", "640k"])
        if ch > 6:
            cmd.extend([f"-ac:a:{out_a_idx}", "6"])
    elif mode == "ac3":
        cmd.extend([f"-c:a:{out_a_idx}", "ac3", f"-b:a:{out_a_idx}", "640k"])
        if ch > 6:
            cmd.extend([f"-ac:a:{out_a_idx}", "6"])
    elif mode == "aac":
        cmd.extend([f"-c:a:{out_a_idx}", "aac", f"-b:a:{out_a_idx}", "384k"])


def is_mp4_incompatible_audio(codec_name):
    """Returns True if the audio codec is incompatible with standard MP4/TV playback."""
    c = (codec_name or "").strip().lower()
    return c in MP4_INCOMPATIBLE_AUDIO_CODECS or c.startswith("pcm_")


def _should_use_faststart(input_paths, start_ms=None, end_ms=None, total_duration_ms=None):
    """
    Returns True only when the estimated output size is <= 500 MB.
    Large MP4 exports (e.g. 10-40 GB 4K movies) skip ffmpeg's 2nd-pass +faststart
    so remuxing stays strictly 1-pass without rewriting the whole file on HDDs.
    """
    try:
        total_bytes = 0
        for p in input_paths:
            if p and os.path.isfile(p):
                total_bytes += os.path.getsize(p)
        if total_bytes <= 0:
            return False
        if (
            start_ms is not None
            and end_ms is not None
            and end_ms > start_ms
            and total_duration_ms is not None
            and total_duration_ms > 0
        ):
            ratio = min(1.0, max(0.0, (end_ms - start_ms) / float(total_duration_ms)))
            estimated_bytes = int(total_bytes * ratio)
        else:
            estimated_bytes = total_bytes
        return estimated_bytes <= FASTSTART_MAX_BYTES
    except OSError:
        return False


def build_cut_cmd(
    input_path,
    start_ms,
    end_ms,
    output_path,
    selected_track_ids=None,
    has_video=True,
    keyframe_index=None,
    video_codec=None,
    total_duration_ms=None,
    faststart=False,
    audio_conversions=None,
    track_types=None,
    track_channels=None,
    track_specs=None,
):
    """
    Builds the ffmpeg command for cutting video/audio, remuxing containers,
    or exporting subtitles. Returns the command list.
    """
    input_path = _safe_local_path(input_path)
    output_path = _safe_local_path(output_path)
    cmd = [resolve_bin("ffmpeg"), "-y"]
    
    has_range = (start_ms is not None and end_ms is not None and (start_ms > 0 or end_ms > 0))
    out_ext = os.path.splitext(output_path)[1].lower()
    is_mp4_family = out_ext in [".mp4", ".mov", ".m4v"]
    
    start_str = None
    end_str = None
    # Only add -ss and -to if a valid range is provided
    if has_range:
        effective_start_ms = start_ms
        if has_video and out_ext not in [".srt", ".ass", ".ssa", ".vtt", ".sup", ".mks"] and start_ms > 0:
            if keyframe_index is not None and os.path.abspath(keyframe_index.file_path) == input_path:
                kf_idx = keyframe_index
            else:
                kf_idx = KeyframeIndex(input_path)
            effective_start_ms = kf_idx.compute_effective_ss_ms(start_ms, end_ms)
        start_str = format_time_ffmpeg(effective_start_ms)
        end_str = format_time_ffmpeg(end_ms)
        cmd.extend(["-ss", start_str, "-to", end_str])
        
    cmd.extend(["-i", input_path])

    ext_input_map = {}
    if track_specs is not None:
        ext_inputs = []
        for spec in track_specs:
            sp = spec.get("source_path")
            if sp:
                abs_sp = _safe_local_path(sp)
                if abs_sp != input_path and abs_sp not in ext_input_map:
                    ext_input_map[abs_sp] = 1 + len(ext_inputs)
                    ext_inputs.append(abs_sp)
        for ext_p in ext_inputs:
            if has_range:
                cmd.extend(["-ss", start_str, "-to", end_str])
            cmd.extend(["-i", ext_p])

        for spec in track_specs:
            sp = spec.get("source_path")
            abs_sp = _safe_local_path(sp) if sp else None
            in_idx = 0 if (not abs_sp or abs_sp == input_path) else ext_input_map[abs_sp]
            cmd.extend(["-map", f"{in_idx}:{spec['source_stream_id']}"])
    elif selected_track_ids is not None:
        for track_id in selected_track_ids:
            cmd.extend(["-map", f"0:{track_id}"])
    else:
        cmd.extend(["-map", "0"]) # Map all streams
        
    # Subtitle specific codec/format handling
    if out_ext == ".srt":
        cmd.extend(["-c:s", "srt"])
    elif out_ext in [".ass", ".ssa"]:
        cmd.extend(["-c:s", "ass"])
    elif out_ext == ".vtt":
        cmd.extend(["-c:s", "webvtt"])
    elif out_ext == ".sup":
        cmd.extend(["-c:s", "copy"])
    elif out_ext == ".mks":
        cmd.extend(["-c", "copy", "-f", "matroska"])
        if has_range:
            cmd.extend(["-avoid_negative_ts", "make_zero"])
    else:
        cmd.extend(["-c", "copy", "-max_muxing_queue_size", "4096"])
        if track_specs is not None:
            out_a_idx = 0
            for out_idx, spec in enumerate(track_specs):
                if spec.get("type") == "audio":
                    mode = (spec.get("mode") or "copy").lower()
                    if mode != "copy":
                        _append_audio_encode_opts(cmd, out_a_idx, mode, spec.get("channels", 0))
                    out_a_idx += 1

                title = spec.get("title")
                if title is not None:
                    cmd.extend([f"-metadata:s:{out_idx}", f"title={title}"])
                    if is_mp4_family and title:
                        cmd.extend([f"-metadata:s:{out_idx}", f"handler_name={title}"])

                lang = (spec.get("language") or "").strip()
                if lang:
                    cmd.extend([f"-metadata:s:{out_idx}", f"language={lang}"])

                is_def = bool(spec.get("default"))
                is_forced = bool(spec.get("forced"))
                if is_def and is_forced:
                    disp = "default+forced"
                elif is_def:
                    disp = "default"
                elif is_forced:
                    disp = "forced"
                else:
                    disp = "0"
                cmd.extend([f"-disposition:{out_idx}", disp])
        else:
            audio_conversions = audio_conversions or {}
            track_types = track_types or {}
            track_channels = track_channels or {}
            if audio_conversions:
                if selected_track_ids is not None:
                    mapped_audio_ids = [
                        tid for tid in selected_track_ids
                        if track_types.get(tid) == "audio" or (not track_types and tid in audio_conversions)
                    ]
                elif track_types:
                    mapped_audio_ids = [tid for tid in sorted(track_types.keys()) if track_types.get(tid) == "audio"]
                else:
                    mapped_audio_ids = sorted(audio_conversions.keys())

                for out_a_idx, tid in enumerate(mapped_audio_ids):
                    mode = (audio_conversions.get(tid) or "copy").lower()
                    if mode != "copy":
                        _append_audio_encode_opts(cmd, out_a_idx, mode, track_channels.get(tid, 0))
        if has_video and is_mp4_family:
            codec_lower = (video_codec or "").strip().lower()
            if codec_lower in ("hevc", "h265", "h.265"):
                cmd.extend(["-tag:v", "hvc1"])
            elif codec_lower in ("h264", "avc", "avc1"):
                cmd.extend(["-tag:v", "avc1"])
            cmd.extend(["-strict", "unofficial"])
            if faststart:
                cmd.extend(["-movflags", "+faststart"])
        if has_range:
            cmd.extend(["-avoid_negative_ts", "make_zero"])
        
    cmd.append(output_path)
    return cmd

def build_merge_cmd(input_files, output_path, has_video=True, video_codec=None, faststart=False):
    """
    Builds the ffmpeg command for merging multiple video files.
    Returns (cmd_list, list_file_path) or (None, error_msg).
    """
    if not input_files:
        return None, "No input files provided for merging."

    output_path = _safe_local_path(output_path)
    normalized_files = []
    for file_path in input_files:
        abs_path = _safe_local_path(file_path)
        if "\n" in abs_path or "\r" in abs_path:
            return None, "Invalid file path containing newline."
        normalized_files.append(abs_path)

    # Create a secure temporary concat list file
    list_file_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".txt",
            prefix="mkvsplitter_concat_",
            delete=False,
        ) as f:
            list_file_path = f.name
            for file_path in normalized_files:
                # Escape single quotes and backslashes for ffmpeg concat file syntax
                safe_path = file_path.replace("\\", "/").replace("'", "'\\''")
                f.write(f"file '{safe_path}'\n")
    except Exception as e:
        if list_file_path and os.path.exists(list_file_path):
            try:
                os.remove(list_file_path)
            except Exception:
                pass
        return None, f"Failed to create concat list file: {e}"

    out_ext = os.path.splitext(output_path)[1].lower()
    is_mp4_family = out_ext in [".mp4", ".mov", ".m4v"]
    cmd = [
        resolve_bin("ffmpeg"),
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_file_path,
    ]
    if out_ext == ".mks":
        cmd.extend(["-c", "copy", "-f", "matroska", output_path])
    else:
        cmd.extend(["-c", "copy", "-max_muxing_queue_size", "4096"])
        if has_video and is_mp4_family:
            codec_lower = (video_codec or "").strip().lower()
            if codec_lower in ("hevc", "h265", "h.265"):
                cmd.extend(["-tag:v", "hvc1"])
            elif codec_lower in ("h264", "avc", "avc1"):
                cmd.extend(["-tag:v", "avc1"])
            cmd.extend(["-strict", "unofficial"])
            if faststart:
                cmd.extend(["-movflags", "+faststart"])
        cmd.append(output_path)

    return cmd, list_file_path

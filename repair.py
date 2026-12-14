"""Frame cadence detection and targeted motion interpolation."""
import argparse
import contextlib
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import threading
from fractions import Fraction


class Cancelled(Exception):
    pass


class Runner:
    def __init__(self, ffmpeg='ffmpeg', ffprobe='ffprobe'):
        self.ffmpeg = ffmpeg
        self.ffprobe = ffprobe
        self.cancelled = threading.Event()
        self.lock = threading.Lock()
        self.processes = set()

    def cancel(self):
        with self.lock:
            self.cancelled.set()
            for process in self.processes:
                if process.poll() is None:
                    with contextlib.suppress(ProcessLookupError):
                        process.kill()

    @contextlib.contextmanager
    def process(self, args, stdin=None, stdout=subprocess.PIPE):
        with tempfile.TemporaryFile() as errors:
            with self.lock:
                if self.cancelled.is_set():
                    raise Cancelled()
                process = subprocess.Popen(
                    args, stdin=stdin, stdout=stdout, stderr=errors,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
                )
                self.processes.add(process)
            try:
                yield process
                code = process.wait()
                if self.cancelled.is_set():
                    raise Cancelled()
                if code:
                    errors.seek(0)
                    raise ValueError(errors.read().decode(errors='replace').strip()
                                     or f'Video tool exited with code {code}.')
            finally:
                with self.lock:
                    if process.poll() is None:
                        process.kill()
                    self.processes.discard(process)
                process.wait()
                for pipe in (process.stdin, process.stdout):
                    if pipe is not None:
                        pipe.close()

    def query(self, path, *args):
        with self.process([self.ffprobe, '-v', 'error', *args, '-of', 'json',
                           str(path)]) as process:
            data = process.stdout.read()
        return json.loads(data)

    def decode(self, path, *filters):
        return [self.ffmpeg, '-v', 'error', '-nostdin', '-noautorotate',
                '-i', str(path), '-map', '0:v:0', *filters,
                '-fps_mode', 'passthrough', '-f', 'rawvideo', 'pipe:1']


def inspect(runner, path):
    info = runner.query(path, '-show_streams')
    videos = [s for s in info['streams'] if s['codec_type'] == 'video']
    if not videos or videos[0].get('disposition', {}).get('attached_pic'):
        raise ValueError('This MP4 needs a primary video stream.')
    video = videos[0]
    audio = [s for s in info['streams'] if s['codec_type'] == 'audio']
    frames = runner.query(
        path, '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'frame=best_effort_timestamp',
    ).get('frames', [])
    timestamps = [int(f['best_effort_timestamp']) for f in frames]
    return video, audio, timestamps


def detect_near_repeats(scores):
    """Infer a phase using local contrast between repeats and moving frames."""
    votes = [[] for _ in range(4)]
    for index in range(2, len(scores)):
        previous, current, following = scores[index - 2:index + 1]
        if current <= 0.35 and min(previous, following) >= max(0.16, 5 * current):
            votes[index % 4].append(index)
    phases = sorted(votes, key=len, reverse=True)
    best = phases[0]
    if len(best) < 4 or len(best) < 3 * len(phases[1]):
        return None, [], []
    phase = best[0] % 4
    expected = list(range(phase or 4, len(scores) + 1, 4))
    if len(best) < 0.65 * len(expected) or best[-1] - best[0] < len(scores) / 2:
        return None, [], []
    typical = statistics.median(v for i, v in enumerate(scores, 1)
                                if i % 4 != phase)
    observed = [i for i in expected if i in best or
                (i == len(scores) and scores[i - 1] <= min(0.15, typical / 6))]
    cut_threshold = max(6.0, typical * 6)
    eligible = [i for i in observed if i < len(scores) and
                scores[i] < cut_threshold]
    return phase, observed, eligible


STRENGTHS = {'Low': 0.40, 'Medium': 0.65, 'High': 0.80}


def detect(scores, strength='Medium'):
    """Recognize strict repeats or a highly consistent weak-motion phase."""
    phase, observed, eligible = detect_near_repeats(scores)
    if phase is not None:
        return phase, observed, eligible
    groups = [scores[i:i + 4] for i in range(0, len(scores) - 3, 4)]
    if len(groups) < 12:
        return None, [], []
    weakest = [min(range(4), key=group.__getitem__) for group in groups]
    slot = statistics.mode(weakest)
    if weakest.count(slot) < 0.9 * len(groups):
        return None, [], []
    ratios = {}
    for i in range(slot, len(scores) - 1, 4):
        if i > 0 and (neighbor := min(scores[i - 1], scores[i + 1])) >= 0.16:
            ratios[i + 1] = scores[i] / neighbor
    # Establish the cadence at the same confidence for every strength.
    if sum(ratio < STRENGTHS['Medium'] for ratio in ratios.values()) < 0.65 * len(groups):
        return None, [], []
    observed = [i for i, ratio in ratios.items() if ratio < STRENGTHS[strength]]
    eligible = [i for i in observed if i >= 2 and i + 1 < len(scores) and
                scores[i] < 2 * statistics.median((scores[i - 2], scores[i + 1]))]
    return (slot + 1) % 4, observed, eligible


EXPORT_QUALITIES = {'Standard': 16, 'High': 10}


def detect_motion_jumps(scores):
    """Find a recurring oversized change on a single phase at 24 fps."""
    period = 24
    votes = [[] for _ in range(period)]
    for i in range(2, len(scores)):
        nearby = scores[i - 2:i] + scores[i + 1:i + 3]
        baseline = statistics.median(nearby)
        # Exclude very quiet sections and extreme changes consistent with cuts.
        if (baseline >= 2.0 and 1.24 * baseline <= scores[i] <= 1.95 * baseline
                and scores[i] > 1.12 * max(nearby)):
            frame = i + 1
            votes[frame % period].append(frame)
    phases = sorted(range(period), key=lambda phase: len(votes[phase]), reverse=True)
    phase = phases[0]
    observed = votes[phase]
    opportunities = len(range(phase or period, len(scores) + 1, period))
    if (len(observed) < max(4, 0.8 * opportunities)
            or len(observed) < 2 * len(votes[phases[1]])):
        return None, [], []
    # At the last frame, interpolate the preceding frame using the last one
    # as the right endpoint so the full original timestamp grid is retained.
    return phase, observed, [min(frame, len(scores) - 1) for frame in observed]


def source_fingerprint(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def analyse(runner, path, progress=lambda _: None):
    fingerprint = source_fingerprint(path)
    video, audio, times = inspect(runner, path)
    timebase = Fraction(video['time_base'])
    fps = Fraction(video.get('avg_frame_rate', '0/1').replace('0/0', '0/1'))
    result = dict(video=video, audio=audio, times=times, fps=fps, phase=None,
                  observed=[], eligible=[], choices={}, cadence='', reason='', fingerprint=fingerprint)
    width, height = video['width'], video['height']
    if fps != 24 or any(abs((b - a) * timebase - Fraction(1, 24)) > timebase
                        for a, b in zip(times, times[1:])):
        result['reason'] = 'Repair requires constant 24.000 fps footage.'
        return result
    if width % 2 or height % 2:
        result['reason'] = 'H.264 export currently requires even dimensions.'
        return result
    if video.get('pix_fmt') != 'yuv420p':
        result['reason'] = 'Repair currently supports 8-bit 4:2:0 footage.'
        return result
    # Decimate by sampling every eighth luma byte without rescaling or
    # converting limited-range luma to full-range grayscale.
    size = width * height * 3 // 2
    previous = None
    scores = []
    with runner.process(runner.decode(path, '-pix_fmt', 'yuv420p')) as process:
        while frame := process.stdout.read(size):
            if len(frame) != size:
                raise ValueError('Decoded an incomplete video frame.')
            current = frame[:width * height:8]
            if previous is not None:
                scores.append(sum(abs(a - b) for a, b in zip(previous, current))
                              / len(current))
                progress(min(99, len(scores) * 100 // max(1, len(times) - 1)))
            previous = current
    if previous is None or len(scores) != len(times) - 1:
        raise ValueError('Decoded frames did not match the presentation timestamps.')
    if source_fingerprint(path) != fingerprint:
        raise ValueError('The source changed during analysis. Load it again.')
    result['choices'] = {strength: detect(scores, strength) for strength in STRENGTHS}
    if any(choice[2] for choice in result['choices'].values()):
        result['cadence'] = 'One-in-four repeat cadence detected'
    else:
        jumps = detect_motion_jumps(scores)
        if jumps[2]:
            result['cadence'] = 'Once-per-second motion jumps detected'
            result['choices'] = dict.fromkeys(STRENGTHS, jumps)
        else:
            result['reason'] = 'No clear repeat or motion-jump cadence was found.'
    result['phase'], result['observed'], result['eligible'] = result['choices']['Medium']
    return result


def midpoint(runner, before, after, width, height):
    args = [runner.ffmpeg, '-v', 'error', '-nostdin', '-f', 'rawvideo',
            '-pixel_format', 'yuv420p', '-video_size', f'{width}x{height}',
            '-framerate', '24', '-i', 'pipe:0', '-vf',
            "minterpolate=fps=48:mi_mode=mci:mc_mode=aobmc:vsbmc=1:scd=none,"
            "select=eq(n\\,3)", '-frames:v', '1', '-fps_mode', 'passthrough',
            '-f', 'rawvideo', 'pipe:1']
    # Padding gives the filter enough context. Output frame 3 is at t=1.5
    # input slots, exactly midway between input frames 1 and 2.
    with runner.process(args, stdin=subprocess.PIPE) as process:
        frame, _ = process.communicate(before * 2 + after * 3)
    if len(frame) != len(before):
        raise ValueError('Motion interpolation did not return a complete frame.')
    return frame


def repair(runner, source, target, result, progress=lambda _: None, temp=None, *, crf=16):
    if not result['eligible']:
        raise ValueError('There are no frames eligible for repair.')
    if target.exists():
        raise FileExistsError('Choose a new output filename.')
    if source_fingerprint(source) != result['fingerprint']:
        raise ValueError('The source changed after analysis. Load it again.')
    video = result['video']
    width, height = video['width'], video['height']
    size = width * height * 3 // 2
    repairs = set(result['eligible'])
    with tempfile.TemporaryDirectory(prefix='HappyWanJob-', dir=temp) as work:
        track = Path(work) / 'video.mp4'
        sar = video.get('sample_aspect_ratio', '1:1')
        if sar in ('N/A', '0:1'):
            sar = '1:1'
        encode = [runner.ffmpeg, '-v', 'error', '-nostdin', '-f', 'rawvideo',
                  '-pixel_format', 'yuv420p', '-video_size', f'{width}x{height}',
                  '-framerate', '24', '-i', 'pipe:0', '-vf',
                  f"setsar={sar.replace(':', '/')}:max=65535",
                  '-c:v', 'libx264', '-crf', str(crf), '-preset', 'fast']
        for field in ('color_range', 'color_space', 'color_transfer', 'color_primaries'):
            if video.get(field) not in (None, 'unknown', 'reserved'):
                flag = dict(color_space='colorspace', color_transfer='color_trc').get(field, field)
                encode.extend([f'-{flag}', video[field]])
        encode.append(str(track))
        with runner.process(encode, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL) as writer:
            with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool, runner.process(
                    runner.decode(source, '-pix_fmt', 'yuv420p')) as reader:
                original = reader.stdout.read(size)
                previous = None
                pending = deque()
                for index in range(len(result['times'])):
                    following = reader.stdout.read(size)
                    if len(original) != size:
                        raise ValueError('Source no longer matches the analysed clip.')
                    job = (pool.submit(midpoint, runner, previous, following, width, height)
                           if index in repairs else original)
                    pending.append(job)
                    if len(pending) >= 16:
                        item = pending.popleft()
                        writer.stdin.write(item if isinstance(item, bytes) else item.result())
                    previous, original = original, following
                    progress((index + 1) * 95 // len(result['times']))
                while pending:
                    item = pending.popleft()
                    writer.stdin.write(item if isinstance(item, bytes) else item.result())
                if original:
                    raise ValueError('Source no longer matches the analysed clip.')
            writer.stdin.close()
        fd, scratch = tempfile.mkstemp(prefix='.HappyWan-', suffix='.mp4', dir=target.parent)
        os.close(fd)
        try:
            offset = result['times'][0] * Fraction(video['time_base'])
            rotation = next((s['rotation'] for s in video.get('side_data_list', [])
                             if 'rotation' in s), None)
            mux = [runner.ffmpeg, '-v', 'error', '-nostdin', '-y', '-copyts',
                   '-itsoffset', f'{float(offset):.9f}']
            if rotation is not None:
                mux.extend(['-display_rotation:v:0', str(rotation)])
            mux.extend(['-i', str(track), '-i', str(source), '-map', '0:v:0',
                        '-map', '1:a?', '-map_metadata', '1', '-c', 'copy'])
            for index, audio in enumerate(result['audio']):
                if audio['codec_name'] not in ('aac', 'mp3', 'alac'):
                    mux.extend([f'-c:a:{index}', 'aac'])
            mux.extend(['-avoid_negative_ts', 'disabled', '-movflags', '+faststart', scratch])
            with runner.process(mux, stdout=subprocess.DEVNULL):
                pass
            exported, audio, times = inspect(runner, scratch)
            source_grid = [(t - result['times'][0]) * Fraction(video['time_base'])
                           for t in result['times']]
            output_grid = [(t - times[0]) * Fraction(exported['time_base']) for t in times]
            tolerance = max(Fraction(video['time_base']), Fraction(exported['time_base']))
            if (len(source_grid) != len(output_grid) or
                    any(abs(a - b) > tolerance for a, b in zip(source_grid, output_grid)) or
                    len(audio) != len(result['audio'])):
                raise ValueError('Export verification found a frame timing or stream mismatch.')
            output_offset = times[0] * Fraction(exported['time_base'])
            for original_audio, output_audio in zip(result['audio'], audio):
                original_start = Fraction(original_audio.get('start_time', '0')) - offset
                output_start = Fraction(output_audio.get('start_time', '0')) - output_offset
                if abs(original_start - output_start) > Fraction(1, 1000):
                    raise ValueError('Export verification found a change in audio sync offset.')
            if source_fingerprint(source) != result['fingerprint']:
                raise ValueError('The source changed during repair. Load it again.')
            with runner.lock:
                if runner.cancelled.is_set():
                    raise Cancelled()
                # Hard-link publishes the complete file without replacing an
                # existing destination. NTFS supports this on the same volume.
                if os.name == 'nt':
                    os.rename(scratch, target)
                else:
                    os.link(scratch, target)
        finally:
            Path(scratch).unlink(missing_ok=True)
    progress(100)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--strength', choices=STRENGTHS, default='Medium')
    parser.add_argument('--crf', type=int, choices=range(52), default=16,
                        metavar='0–51', help='H.264 output quality (default: 16)')
    cli = parser.parse_args()
    runner = Runner()
    result = analyse(runner, cli.source)
    if result['choices']:
        result['phase'], result['observed'], result['eligible'] = result['choices'][cli.strength]
    print(f"{len(result['times'])} frames at {result['fps']} fps")
    print(result['cadence'] or result['reason'])
    print(f"Detected {result['observed']}\nEligible {result['eligible']}")
    if cli.output:
        repair(runner, cli.source, cli.output, result, crf=cli.crf)

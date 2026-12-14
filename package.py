"""Cross-build the portable Windows x64 launcher from official runtime archives."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


def package(python_zip, tcl_root, ffmpeg_zip, go, output):
    source = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='HappyWanBuild-') as scratch:
        build = Path(scratch)
        shutil.copyfile(source / 'launcher' / 'main.go', build / 'main.go')
        with ZipFile(build / 'payload.zip', 'w', ZIP_DEFLATED, compresslevel=3) as bundle:
            with ZipFile(python_zip) as runtime:
                for entry in runtime.infolist():
                    if not entry.is_dir() and entry.filename != 'python312._pth':
                        bundle.writestr(entry.filename, runtime.read(entry))
            bundle.writestr('python312._pth', 'python312.zip\r\n.\r\nLib\r\n')
            for path in (tcl_root / 'DLLs').iterdir():
                if path.suffix.lower() in ('.dll', '.pyd'):
                    bundle.write(path, path.name)
            for directory in ('tcl/tcl8.6', 'tcl/tcl8', 'tcl/tk8.6', 'Lib/tkinter'):
                for path in (tcl_root / directory).rglob('*'):
                    if path.is_file():
                        bundle.write(path, path.relative_to(tcl_root).as_posix())
            with ZipFile(ffmpeg_zip) as ffmpeg:
                for name in ('ffmpeg.exe', 'ffprobe.exe', 'LICENSE'):
                    match = next(entry for entry in ffmpeg.namelist()
                                 if entry.rsplit('/', 1)[-1] == name)
                    with ffmpeg.open(match) as incoming, bundle.open(
                            name if name.endswith('.exe') else 'FFmpeg-LICENSE.txt', 'w') as outgoing:
                        shutil.copyfileobj(incoming, outgoing)
            for name in ('app.py', 'repair.py', 'THIRD-PARTY.md'):
                bundle.write(source / name, name)
        subprocess.run([go, 'build', '-trimpath', '-ldflags', '-s -w -H windowsgui',
                        '-o', str(output.resolve()), 'main.go'], cwd=build, check=True,
                       env={**os.environ, 'GOOS': 'windows', 'GOARCH': 'amd64',
                            'CGO_ENABLED': '0', 'GOTOOLCHAIN': 'local'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--python', type=Path, required=True)
    parser.add_argument('--tcl', type=Path, required=True)
    parser.add_argument('--ffmpeg', type=Path, required=True)
    parser.add_argument('--go', default='go')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    package(args.python, args.tcl, args.ffmpeg, args.go, args.output)

#!/usr/bin/env python3
"""Check release APK contains the unchanged runtime assets and native code."""
import hashlib
from pathlib import Path
import zipfile


def digest(stream):
    value = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        value.update(chunk)
    return value.hexdigest()


def verify(apk):
    assets = (
        'rootfs.tzst', 'rootfs_patches.tzst', 'container_pattern.tzst',
        'container_addons.tzst', 'dotnet.tzst', 'nls.tzst', 'xkb.tzst',
        'gst_codecs.tzst', 'wfm.tzst', 'pulseaudio.tzst',
    )
    lines = [f'APK: {apk.name}', f'Bytes: {apk.stat().st_size}']
    with zipfile.ZipFile(apk) as archive:
        for name in ('AndroidManifest.xml', 'classes.dex',
                     'lib/arm64-v8a/libwinlator.so', 'lib/arm64-v8a/libXlorie.so'):
            info = archive.getinfo(name)
            if info.file_size <= 0:
                raise RuntimeError(f'Empty APK entry: {name}')
            lines.append(f'OK {name}: {info.file_size} bytes')
        for name in assets:
            entry = 'assets/' + name
            with archive.open(entry) as stream, open('app/src/main/' + entry, 'rb') as source:
                expected = digest(source)
                actual = digest(stream)
            if actual != expected:
                raise RuntimeError(f'Asset SHA256 mismatch: {entry}')
            lines.append(f'OK {entry}: SHA256 {actual}')
    report = '\n'.join(lines) + '\n'
    Path('APK-CONTENTS.txt').write_text(report)
    print(report, end='')


if __name__ == '__main__':
    packages = list(Path('.').glob('Winlator-native-*.apk'))
    if len(packages) != 1:
        raise RuntimeError(f'Expected exactly one release APK, got {len(packages)}')
    verify(packages[0])

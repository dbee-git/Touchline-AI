"""Resume interrupted downloads. Promote only verified files."""
import hashlib
import subprocess

def verified(path, digest):
    if not path.is_file():
        return False
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest() == digest

def download(url, target, digest):
    if verified(target, digest):
        return
    partial = target.with_suffix(".partial")
    if not verified(partial, digest):
        print("Downloading", target.name, flush=True)
        for attempt in range(2):
            proc = subprocess.run(["curl", "-fL", "--progress-bar", "--retry", "4",
                "--connect-timeout", "20", "--speed-limit", "500", "--speed-time", "60",
                "-C", "-", "-o", str(partial), url])
            if verified(partial, digest):
                break
            if proc.returncode not in (0, 33, 22):
                proc.check_returncode()
            if attempt:
                raise ValueError("Download failed verification for " + target.name)
            partial.replace(partial.with_suffix(".rejected"))
            print("Retrying from the beginning", flush=True)
    partial.replace(target)

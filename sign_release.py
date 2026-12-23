"""Offline release signing. Keep the private key outside the project."""
from pathlib import Path
import sys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from core import folder, protect

def signing_key():
    path = folder/'release-ed25519.dpapi'
    if not path.exists():
        with path.open('xb') as f:
            f.write(protect(Ed25519PrivateKey.generate().private_bytes_raw()))
    return Ed25519PrivateKey.from_private_bytes(protect(path.read_bytes(),decrypt=True))

if __name__ == '__main__':
    key = signing_key()
    public = key.public_key().public_bytes_raw().hex()
    if len(sys.argv)==1:
        print(public)
    else:
        from updater import PUBLIC, version, payload
        if public != PUBLIC:
            raise SystemExit('Signing key mismatch')
        exe = Path(sys.argv[1])
        version(exe.name.removeprefix('CODEGA-RADAR-BOT-').removeprefix('AksoyRadar-').removesuffix('.exe'))
        exe.with_suffix('.exe.sig').write_bytes(key.sign(payload(exe.name,exe.read_bytes())))

"""Signed, versioned Windows releases. Never use exchange credentials here."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

BRAND = 'CODEGA RADAR - BOT'
CURRENT = '2.6.0'
REPO = 'codegatr/codegaradar'
PUBLIC = '0329d929834de49dc253bdaa7ee505e5d50e2bbb7b3ebd24f501bb8d4e6804ec'


def version(s):
    if not re.fullmatch(r'[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}', s):
        raise ValueError('Invalid version')
    return tuple(map(int, s.split('.')))


def payload(name, data):
    return (REPO+'/'+name).encode()+b'\0'+hashlib.sha256(data).digest()


def verify(name, data, sig):
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC)).verify(sig, payload(name,data))


def fetch(url, limit):
    req = urllib.request.Request(url, headers={'User-Agent':'CodegaRadarBot/'+CURRENT})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(limit+1)
    if len(data)>limit:
        raise ValueError('Oversized download')
    return data


def check(directory, current=CURRENT):
    try:
        info = json.loads(fetch('https://api.github.com/repos/'+REPO+'/releases/latest', 1048576))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if info.get('draft') or info.get('prerelease'):
        return None
    tag = info['tag_name']
    if not tag.startswith('v') or version(tag[1:]) <= version(current):
        return None
    name = 'CODEGA-RADAR-BOT-'+tag[1:]+'.exe'
    url = 'https://github.com/'+REPO+'/releases/download/'+tag+'/'+name
    sig = fetch(url+'.sig',64)
    data = fetch(url,150*1024*1024)
    verify(name,data,sig)
    dest = directory/name
    if not dest.exists() or dest.read_bytes()!=data:
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as tmp:
            tmp.write(data)
        try:
            os.replace(tmp.name,dest)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    return dest,sig


def launch(update, marker):
    path,sig = update
    verify(path.name,path.read_bytes(),sig)
    env = os.environ.copy()
    env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    return subprocess.Popen([str(path),'--handoff',marker],env=env,cwd=path.parent)


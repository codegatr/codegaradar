"""Signed, versioned Windows releases. Never use exchange credentials here."""
import hashlib
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

BRAND = 'CODEGA RADAR - BOT'
CURRENT = '4.18.1'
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


def windows_fetch(url,limit,progress):
    """Use Windows HTTPS validation independently of Python's trust chain."""
    if not url.startswith(('https://api.github.com/repos/'+REPO+'/',
                           'https://github.com/'+REPO+'/releases/download/')):
        raise ValueError('Unexpected release URL')
    cmd=[str(Path(os.environ['SystemRoot'])/'System32'/'curl.exe'),
         '-q','--fail','--silent','--location','--proto','=https','--proto-redir','=https',
         '--max-redirs','5','--connect-timeout','15','--max-time','180',
         '--max-filesize',str(limit),'--user-agent','CodegaRadarBot/'+CURRENT,url]
    buf=bytearray()
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        try:
            while True:
                part=proc.stdout.read(min(262144,limit+1-len(buf)))
                if not part:break
                buf.extend(part)
                if len(buf)>limit:raise ValueError('Oversized download')
                if progress:progress(len(buf),0)
            code=proc.wait(timeout=10)
            if code or not buf:raise OSError('Windows HTTPS failed',code)
        finally:
            if proc.poll() is None:proc.kill()
    return bytes(buf)


def fetch(url, limit, progress=None):
    req = urllib.request.Request(url, headers={'User-Agent':'CodegaRadarBot/'+CURRENT})
    try:
        response=urllib.request.urlopen(req, timeout=25)
    except urllib.error.URLError as exc:
        if sys.platform!='win32' or not isinstance(exc.reason,ssl.SSLCertVerificationError):
            raise
        return windows_fetch(url,limit,progress)
    with response as r:
        if not progress:
            data=r.read(limit+1)
        else:
            size=int(r.headers.get('Content-Length') or 0)
            if size>limit:raise ValueError('Oversized download')
            buf=bytearray()
            while True:
                part=r.read(256*1024)
                if not part:break
                buf.extend(part)
                if len(buf)>limit:raise ValueError('Oversized download')
                progress(len(buf),size)
            if size and len(buf)!=size:raise ValueError('Short download')
            data=bytes(buf)
    if len(data)>limit:
        raise ValueError('Oversized download')
    return data


def check(directory, current=CURRENT, notify=None):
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
    if notify:notify('found',tag,0,0)
    sig = fetch(url+'.sig',64)
    if notify:
        data=fetch(url,150*1024*1024,lambda done,size:notify('download',tag,done,size))
        notify('verify',tag,0,0)
    else:data=fetch(url,150*1024*1024)
    verify(name,data,sig)
    dest = directory/name
    if not dest.exists() or dest.read_bytes()!=data:
        with tempfile.NamedTemporaryFile(dir=directory,delete=False) as tmp:
            tmp.write(data)
        try:
            os.replace(tmp.name,dest)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    # Cache the signature so a shortcut to the installed base version can
    # verify an already downloaded release even when GitHub is offline.
    dest.with_suffix('.exe.sig').write_bytes(sig)
    return dest,sig

def cached(directory,current=CURRENT):
    candidates=[]
    for path in directory.glob('CODEGA-RADAR-BOT-*.exe'):
        try:
            v=version(path.stem.removeprefix('CODEGA-RADAR-BOT-'))
            if v>version(current):candidates.append((v,path))
        except ValueError:continue
    for _,path in sorted(candidates,reverse=True):
        try:
            sig=path.with_suffix('.exe.sig').read_bytes()
            verify(path.name,path.read_bytes(),sig)
            return path,sig
        except Exception:continue
    return None


def launch(update, marker):
    path,sig = update
    verify(path.name,path.read_bytes(),sig)
    env = os.environ.copy()
    env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    return subprocess.Popen([str(path),'--handoff',marker],env=env,cwd=path.parent)


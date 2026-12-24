"""Windows user-session startup and recovery. No exchange access."""
import os,sys,time,subprocess,json
from pathlib import Path

NAME='CODEGA RADAR - BOT'
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'

def enabled():
    if sys.platform!='win32':return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as k:
            return winreg.QueryValueEx(k,NAME)[0].endswith(' --background')
    except OSError:return False

def startup(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        if on:winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,'"'+sys.executable+'" --background')
        else:
            try:winreg.DeleteValue(key,NAME)
            except FileNotFoundError:pass

def spawn(*args):
    env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT='1')
    subprocess.Popen([sys.executable,*args],env=env,cwd=Path(sys.executable).parent)

def supervise(pid):
    import ctypes
    from ctypes import wintypes as w
    dll=ctypes.WinDLL('kernel32',use_last_error=True)
    dll.OpenProcess.restype=w.HANDLE
    dll.OpenProcess.argtypes=(w.DWORD,w.BOOL,w.DWORD)
    dll.WaitForSingleObject.argtypes=(w.HANDLE,w.DWORD)
    dll.GetExitCodeProcess.argtypes=(w.HANDLE,ctypes.POINTER(w.DWORD))
    dll.CloseHandle.argtypes=(w.HANDLE,)
    h=dll.OpenProcess(0x00101000,False,pid)
    if not h:return
    start=time.monotonic()
    try:
        code=w.DWORD()
        if dll.WaitForSingleObject(h,0xffffffff)!=0:return
        if not dll.GetExitCodeProcess(h,ctypes.byref(code)) or not code.value:return
    finally:dll.CloseHandle(h)
    # A startup crash must not cause an unbounded restart loop.
    if time.monotonic()-start<20:return
    time.sleep(5)
    if enabled():spawn('--background')

def begin(folder,plan,now):
    path=folder/'oturum.json'
    try:
        old=json.loads(path.read_text('utf8'))
        if old['end'] is None and 0<old['start']<=now:return old['start']
    except (ValueError,TypeError,KeyError,OSError):pass
    start=now
    try:
        if not path.exists() and plan.exists():start=min(now,int(plan.stat().st_ctime*1000))
    except OSError:pass
    save(folder,start,None,None)
    return start

def save(folder,start,end,values):
    path=folder/'oturum.json'
    tmp=path.with_suffix('.tmp')
    record=dict(start=start,end=end,totals=[str(v) for v in values] if values else None)
    try:
        tmp.write_text(json.dumps(record),'utf8')
        tmp.replace(path)
        if end:
            with (folder/'oturumlar.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(record)+chr(10))
    except OSError:pass

"""Serialize plain-text SAPI playback across local terminals."""
from contextlib import contextmanager
import time

@contextmanager
def audio_slot():
    import win32event, win32api
    handle = win32event.CreateMutex(None, False, r'Local\XembraSpeechQueueV1')
    acquired = False
    try:
        status = win32event.WaitForSingleObject(handle, 90000)
        acquired = status in (0,128)  # normal or abandoned by a closing terminal
        if not acquired:
            raise TimeoutError("Other Xembra voice still busy. Skipping this line.")
        yield
    finally:
        if acquired:
            win32event.ReleaseMutex(handle)
        win32api.CloseHandle(handle)

def play(text, factory=None):
    if factory is None:
        from win32com.client import Dispatch
        factory = lambda: Dispatch("SAPI.SpVoice")
    with audio_slot():
        for attempt in range(4):
            voice = None
            try:
                voice = factory()
                voice.Speak(str(text),16)
                return
            except Exception as exc:
                info = getattr(exc,'excepinfo',None)
                code = info[-1] if info else getattr(exc,'hresult',None)
                if code not in (-2147201018,0x80045006):
                    raise
                if attempt==3:
                    raise RuntimeError('Windows audio device is busy. Skipping this line.') from exc
            finally:
                voice = None
            time.sleep(.2*(attempt+1))

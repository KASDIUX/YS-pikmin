"""Private subprocess connection for the iOS 27 Wi-Fi tunnel."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys


def uses_modern_wifi(target):
    major = str(target.get('ios') or '').partition('.')[0]
    return target['transport'] in ('Network', 'WiFiIP') and major.isdecimal() and int(major) >= 27


class WifiWorker:
    def __init__(self):
        self.process = None

    async def __aenter__(self):
        if getattr(sys, 'frozen', False):
            worker = Path(sys._MEIPASS) / 'WiFi Service' / 'WiFi Service.exe'
            command = [str(worker)]
        else:
            root = Path(__file__).resolve().parents[3]
            worker = root / 'work' / 'ios2721-probe-env' / 'Scripts' / 'python.exe'
            script = Path(__file__).resolve().parents[1] / 'wifi_worker.py'
            command = [str(worker), str(script)]
        if not worker.is_file():
            raise ValueError('找不到新版 Wi-Fi 元件，請完整解壓縮程式資料。')
        self.process = await asyncio.create_subprocess_exec(
            *command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return self

    async def call(self, action, **data):
        try:
            self.process.stdin.write((json.dumps({'action': action, **data}) + '\n').encode())
            await self.process.stdin.drain()
            raw = await self.process.stdout.readline()
        except (ConnectionError, ValueError, asyncio.CancelledError):
            self.stop()
            raise
        if not raw:
            raise ConnectionError('新版 Wi-Fi 元件已結束。')
        reply = json.loads(raw)
        if not reply['ok']:
            raise ValueError(reply['error'])
        return reply.get('result')

    def stop(self):
        if self.process and self.process.returncode is None:
            try:
                self.process.kill()
            except ProcessLookupError:
                pass

    async def __aexit__(self, *_):
        if self.process:
            self.process.stdin.close()
            try:
                await asyncio.wait_for(self.process.wait(), .25)
            except (TimeoutError, asyncio.CancelledError):
                self.stop()

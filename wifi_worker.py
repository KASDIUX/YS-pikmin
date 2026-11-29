"""One already-paired Wi-Fi tunnel per process, controlled through private pipes."""
import asyncio
from contextlib import AsyncExitStack
import json
import sys

from leafroute.device import same_id
from leafroute.geo import point
from leafroute.wifi import WifiHeartbeat, open_paired_wifi
from pymobiledevice3.remote.tunnel_service import CoreDeviceTunnelProxy
from pymobiledevice3.remote.userspace_tunnel import TunnelProvider, UserspaceRsdTunnel
from pymobiledevice3.services.dvt.instruments.device_info import DeviceInfo
from pymobiledevice3.services.dvt.instruments.dvt_provider import DvtProvider
from pymobiledevice3.services.dvt.instruments.location_simulation import LocationSimulation


async def main(reply):
    location = health = None
    async with AsyncExitStack() as stack:
        while raw := await asyncio.to_thread(sys.stdin.buffer.readline, 4096):
            stage = '讀取請求'
            try:
                request = json.loads(raw)
                action = request['action']
                result = None
                if action == 'connect' and location is None:
                    stage = '驗證既有配對'
                    identity = request['id']
                    client = await stack.enter_async_context(await open_paired_wifi(request['host'], identity))
                    stage = '手機保活'
                    await stack.enter_async_context(WifiHeartbeat(client))

                    async def provider():
                        return TunnelProvider(await CoreDeviceTunnelProxy.create(client))

                    stage = '建立開發者通道'
                    rsd = await stack.enter_async_context(UserspaceRsdTunnel(provider_factory=provider))
                    if not same_id(rsd.udid, identity):
                        raise ValueError('裝置識別碼不符')
                    stage = '開啟定位服務'
                    dvt = await stack.enter_async_context(DvtProvider(rsd))
                    location = await stack.enter_async_context(LocationSimulation(dvt))
                    health = await stack.enter_async_context(DeviceInfo(dvt))
                    result = rsd.product_version
                elif location is not None:
                    stage = '操作定位服務'
                    if action == 'set':
                        await location.set(*point(request['position']))
                    elif action == 'clear':
                        await location.clear()
                    elif action == 'check':
                        await health.mach_time_info()
                    else:
                        raise ValueError('不支援的操作')
                else:
                    raise ValueError('尚未連接')
                reply({'ok': True, 'result': result})
            except Exception as error:
                reply({'ok': False, 'error': f'Wi-Fi {stage}失敗（{type(error).__name__}）。'})
                if location is None:
                    return


if __name__ == '__main__':
    protocol = sys.stdout
    sys.stdout = sys.stderr

    def reply(value):
        print(json.dumps(value), file=protocol, flush=True)

    asyncio.run(main(reply))

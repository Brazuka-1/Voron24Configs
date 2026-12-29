# Temporary, read only: shows the shutoff script and what the plug supports. Never prints the login file.
import asyncio, json, os, sys
from pathlib import Path
base = Path.home() / 'tapo-p100'
sys.path.insert(0, str(base))
print('FILES', sorted(p.name for p in base.iterdir()))
for n in ('auto_power_off.py', 'tapo_p100.py'):
    print('=====', n); print((base / n).read_text())
import tapo_p100 as t
async def main():
    cred = json.loads(t.CONFIG.read_text())
    dev = await t.Discover.discover_single(t.HOST, **cred)
    await dev.update()
    print('MODEL', dev.model, 'ON', dev.is_on, type(dev).__name__)
    print('MODULES', [str(k) for k in dev.modules])
    for q in ('get_countdown_rules', 'get_auto_off_config', 'component_nego'):
        try:
            print(q, await dev.protocol.query({q: None}))
        except Exception as e:
            print(q, 'ERR', type(e).__name__, str(e)[:200])
asyncio.run(main())

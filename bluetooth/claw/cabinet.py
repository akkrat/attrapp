#!/usr/bin/env python3
"""A claw machine on the Mac. Open http://127.0.0.1:5813 and connect the controller on port 5812."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import peripherals as ble

ID = "AB232640-447A-481C-BA13-6009B4500001"
SERVICE = "AB232640-447A-481C-BA13-6009B4500002"
CONTROL, DISPLAY = 2, 3
LEFT, RIGHT, DROP = 1, 2, 3
PRIZES = ("Pip", "Mochi", "Bean", "Miso", "Boba")
FULL = (1 << len(PRIZES)) - 1
CYCLE = 4.2
CLAW = ble.Peripheral(dict(identifier=ID, name="Claw Club", services=[
    dict(uuid=SERVICE, characteristics=[
        dict(uuid="AB232640-447A-481C-BA13-6009B4500003", properties=["write"]),
        dict(uuid="AB232640-447A-481C-BA13-6009B4500004", properties=["read", "notify"]),
    ])
]))


class Cabinet:
    """The rail has nine stops. Odd stops are gaps between toys."""
    def __init__(self):
        self.position = 1
        self.stock = FULL
        self.result = self.score = self.turn = 0
        self.dropped = None
        self.controller = None
        self.changed = asyncio.Event()

    def move(self, command, now):
        if self.dropped is not None:
            return False
        if command == DROP:
            self.turn += 1
            self.dropped = now
        elif command in (LEFT, RIGHT):
            delta = -1 if command == LEFT else 1
            self.position = max(0, min(8, self.position + delta))
        else:
            return False
        self.result = 0
        self.changed.set()
        return True

    def settle(self, now):
        if self.dropped is None or now - self.dropped < CYCLE:
            return
        slot, gap = divmod(self.position, 2)
        caught = not gap and self.stock & (1 << slot)
        self.result = slot + 2 if caught else 1
        if caught:
            self.score = min(255, self.score + 1)
            self.stock = (self.stock ^ (1 << slot)) or FULL
        self.dropped = None
        self.changed.set()

    def display(self):
        return bytes([self.position, self.dropped is not None, self.stock, self.result, self.score])

    def view(self, now):
        return dict(position=self.position, mask=self.stock, result=self.result, score=self.score,
                    turn=self.turn, connected=self.controller is not None,
                    elapsed=None if self.dropped is None else now - self.dropped)


class Player(ble.Session):
    """Reuse the lab host for scanning, discovery and subscriptions. One controller owns the cabinet."""
    def __init__(self, game, reader, writer):
        super().__init__({ID: CLAW}, reader, writer)
        self.game = game

    def value(self, peripheral, handle):
        return self.game.display() if handle == DISPLAY else super().value(peripheral, handle)

    async def notify(self, peripheral, handle):
        try:
            while True:
                self.game.changed.clear()
                await self.send(event="value", peripheral=ID, handle=handle, notification=True,
                                value=self.game.display().hex())
                await self.game.changed.wait()
        except ConnectionError:
            pass

    async def handle(self, message):
        op = message.get("op")
        if message.get("peripheral") == ID:
            if op == "connect":
                if self.game.controller not in (None, self):
                    return await self.send(event="failed", peripheral=ID, error=10)
                self.game.controller = self
            if op == "disconnect" and self.game.controller is self:
                self.game.controller = None
            if op == "write" and ID in self.connected and message.get("handle") == CONTROL:
                value = bytes.fromhex(message.get("value", ""))
                error = 13 if len(value) != 1 else 0
                if not error and not self.game.move(value[0], time.monotonic()):
                    error = 6
                if message.get("response"):
                    await self.send(event="written", peripheral=ID, handle=CONTROL, **({"error": error} if error else {}))
                return
        await super().handle(message)

    async def run(self):
        try:
            await super().run()
        finally:
            if self.game.controller is self:
                self.game.controller = None


async def serve(game, port, web):
    loopback = "127.0.0.1"
    files = {path: (mime, (HERE / name).read_bytes()) for path, mime, name in (
        ("/", "text/html", "index.html"), ("/cabinet.js", "text/javascript", "cabinet.js"))}

    async def page(reader, writer):
        try:
            request = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 3)
            head, *headers = request.decode("latin-1").split("\r\n")
            method, target, _ = head.split()
            path = target.split("?")[0]
            direct = method == "POST" and path in ("/1", "/2", "/3")
            if direct:
                # A cross-origin form cannot supply this header. Ignore local controls during BLE play.
                if "x-claw: play" not in map(str.lower, headers) or game.controller is not None:
                    return
                game.move(int(path[1]), time.monotonic())
            if direct or (method == "GET" and path == "/state"):
                mime, body = "application/json", json.dumps(game.view(time.monotonic())).encode()
            elif method == "GET" and path in files:
                mime, body = files[path]
            else:
                writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")
                return
            writer.write(f"HTTP/1.1 200 OK\r\nContent-Type: {mime}; charset=utf-8\r\nCache-Control: no-store\r\n"
                         f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body)
            await writer.drain()
        except (ValueError, OSError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            writer.close()

    radio = await asyncio.start_server(lambda r, w: Player(game, r, w).run(), loopback, port, limit=ble.LONGEST)
    async with radio, await asyncio.start_server(page, loopback, web):
        print(f"Claw Club at http://{loopback}:{web}/   Bluetooth at {loopback}:{port}", flush=True)
        while True:
            await asyncio.sleep(.02)
            game.settle(time.monotonic())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5812)
    parser.add_argument("--web", type=int, default=5813)
    args = parser.parse_args()
    try:
        asyncio.run(serve(Cabinet(), args.port, args.web))
    except KeyboardInterrupt:
        pass

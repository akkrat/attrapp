"""The arcade cabinet, including the Bluetooth exchanges, without booting a device."""
import asyncio
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bluetooth"))
from claw import cabinet


class CabinetTests(unittest.TestCase):
    def setUp(self):
        self.game = cabinet.Cabinet()

    def drop(self):
        self.assertTrue(self.game.move(cabinet.DROP, 10))
        self.game.settle(15)
        return self.game.result

    def test_move_limits_and_reject_input_until_the_claw_returns(self):
        for _ in range(10):
            self.game.move(cabinet.RIGHT, 0)
        self.assertEqual(self.game.position, 8)
        self.game.move(cabinet.DROP, 0)
        self.game.settle(3)
        self.assertFalse(self.game.move(cabinet.LEFT, 3))
        self.assertFalse(self.game.move(cabinet.DROP, 3))
        self.assertEqual(self.game.display(), bytes([8, 1, 31, 0, 0]))
        self.game.settle(5)
        self.assertEqual(self.game.display(), bytes([8, 0, 15, 6, 1]))

    def test_gaps_and_empty_stops_miss_and_a_full_clear_restocks(self):
        self.assertEqual(self.drop(), 1)
        self.game.move(cabinet.LEFT, 0)
        self.game.move(cabinet.LEFT, 0)
        self.assertEqual(self.drop(), 2)
        self.assertEqual(self.drop(), 1)
        for result in range(3, 7):
            self.game.move(cabinet.RIGHT, 0)
            self.game.move(cabinet.RIGHT, 0)
            self.assertEqual(self.drop(), result)
        self.assertEqual(self.game.display(), bytes([8, 0, 31, 6, 5]))


class RemoteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        quiet = patch.object(cabinet.ble, "say")
        quiet.start()
        self.addCleanup(quiet.stop)
        self.game = cabinet.Cabinet()
        self.server = await asyncio.start_server(
            lambda r, w: cabinet.Player(self.game, r, w).run(), "127.0.0.1", 0)
        self.addCleanup(self.server.close)
        self.port = self.server.sockets[0].getsockname()[1]
        self.reader, self.writer = await self.open_remote()

    async def open_remote(self):
        r, w = await asyncio.open_connection("127.0.0.1", self.port)
        self.addAsyncCleanup(w.wait_closed)
        self.addCleanup(w.close)
        return r, w

    async def exchange(self, op=None, **fields):
        if op:
            message = dict(op=op, peripheral=cabinet.ID, **fields)
            self.writer.write((json.dumps(message) + "\n").encode())
        return json.loads(await asyncio.wait_for(self.reader.readline(), 3))

    async def test_real_wire_write_and_result_notification(self):
        self.assertEqual((await self.exchange("hello", version=1))["event"], "hello")
        self.assertEqual((await self.exchange("connect"))["event"], "connected")
        self.assertEqual((await self.exchange("notify", handle=3, on=True))["event"], "notifying")
        self.assertEqual((await self.exchange())["value"], "01001f0000")
        for value, expected in [("02", "02001f0000"), ("03", "02011f0000")]:
            reply = await self.exchange("write", handle=2, value=value, response=True)
            self.assertEqual(reply["event"], "written")
            self.assertNotIn("error", reply)
            self.assertEqual((await self.exchange())["value"], expected)
        self.game.settle(self.game.dropped + 5)
        prize = await self.exchange()
        self.assertTrue(prize["notification"])
        self.assertEqual(prize["value"], "02001d0301")

    async def test_another_remote_must_wait_and_invalid_moves_do_not_start_a_round(self):
        self.assertEqual((await self.exchange("connect"))["event"], "connected")
        for value, code in [("04", 6), ("0203", 13)]:
            reply = await self.exchange("write", handle=2, value=value, response=True)
            self.assertEqual(reply["error"], code)
        first = self.reader, self.writer
        second = await self.open_remote()
        self.reader, self.writer = second
        self.assertEqual((await self.exchange("connect"))["event"], "failed")
        self.reader, self.writer = first
        self.assertEqual((await self.exchange("disconnect"))["event"], "disconnected")
        self.reader, self.writer = second
        self.assertEqual((await self.exchange("connect"))["event"], "connected")
        self.assertEqual((await self.exchange("read", handle=3))["value"], "01001f0000")

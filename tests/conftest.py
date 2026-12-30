"""Test setup: a simulated S21 speaking Modbus TCP on localhost."""
import asyncio
import struct

import pytest
import pytest_socket

# The tests talk to the simulated unit over a real local socket.
pytest_socket.disable_socket = lambda *args, **kwargs: None
pytest_socket.socket_allow_hosts = lambda *args, **kwargs: None


class FakeUnit:
    """Registers of a three-speed unit, plus switches to make it misbehave."""

    def __init__(self) -> None:
        self.holding = [0] * 130
        self.holding[0:23] = [
            0, 3, 2, 20, 100, 20, 20, 45, 30, 71, 55, 100,
            80, 100, 100, 100, 100, 66, 50, 100, 100, 65, 30,
        ]
        self.holding[43], self.holding[44], self.holding[57] = 1, 24, 5
        self.inputs = [0] * 60
        self.inputs[37] = 1
        self.coils = [1] + [0] * 30
        self.writes: list[tuple[int, int]] = []
        self.fail_writes_after: int | None = None
        self.offline = False
        self.port = 0

    def presets(self) -> list[int]:
        return self.holding[7:13]

    async def handle(self, reader, writer) -> None:
        try:
            while not self.offline:
                tid, _, length = struct.unpack(">HHH", await reader.readexactly(6))
                body = await reader.readexactly(length)
                function, address, value = struct.unpack(">BHH", body[1:6])
                if function in (3, 4):
                    source = self.holding if function == 3 else self.inputs
                    data = struct.pack(f">{value}H", *source[address : address + value])
                    reply = bytes([function, len(data)]) + data
                elif function in (1, 2):
                    bits = self.coils if function == 1 else [0] * 80
                    packed = bytearray((value + 7) // 8)
                    for i, bit in enumerate(bits[address : address + value]):
                        packed[i // 8] |= bit << (i % 8)
                    reply = bytes([function, len(packed)]) + bytes(packed)
                elif (
                    self.fail_writes_after is not None
                    and len(self.writes) >= self.fail_writes_after
                ):
                    reply = bytes([function | 0x80, 4])
                else:
                    self.writes.append((address, value))
                    if function == 6:
                        self.holding[address] = value
                    reply = body[1:6]
                writer.write(struct.pack(">HHH", tid, 0, len(reply) + 1) + body[:1] + reply)
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()


@pytest.fixture
async def unit(socket_enabled):
    fake = FakeUnit()
    server = await asyncio.start_server(fake.handle, "127.0.0.1", 0)
    fake.port = server.sockets[0].getsockname()[1]
    yield fake
    server.close()


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations, monkeypatch):
    from custom_components.blauberg_s21_ext.pybls21 import client

    monkeypatch.setattr(client, "_RETRY_BACKOFF", (0.01, 0.01))

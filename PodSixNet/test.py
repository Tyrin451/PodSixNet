import unittest
import asyncio
from PodSixNet.Server import Server
from PodSixNet.Channel import Channel
from PodSixNet.Connection import ConnectionListener
from PodSixNet import Connection as PodSixNetConnection
from PodSixNet.EndPoint import EndPoint


class FailConnectionTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_connection_refused(self):
        """
        Tests that a client correctly handles a connection refused error.
        """
        class ErrorListener(ConnectionListener):
            def __init__(self):
                super().__init__()
                self.error_event = asyncio.Event()
                self.error_data = None

            def Network_error(self, data):
                self.error_data = data
                self.error_event.set()

        listener = ErrorListener()
        await listener.Connect(("127.0.0.1", 31429))

        await asyncio.wait_for(listener.error_event.wait(), timeout=1)
        
        self.assertIsNotNone(listener.error_data)
        self.assertIn("Connect call failed", str(listener.error_data['error']))

    async def asyncTearDown(self):
        PodSixNetConnection.connection = EndPoint()


class EndToEndTestCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.outgoing = [
            {"action": "hello", "data": {"a": 321, "b": [2, 3, 4]}},
            {"action": "hello", "data": [454, 35, 43, 543, "aabv"]},
        ]
        self.server_received = []
        self.client_received = []
        self.server_connected = asyncio.Event()
        self.client_connected = asyncio.Event()
        self.server_done = asyncio.Event()
        self.client_done = asyncio.Event()

    async def asyncSetUp(self):
        class ServerChannel(Channel):
            def Network_hello(self, data):
                self._server.test_case.server_received.append(data)
                asyncio.create_task(
                    self.Send({"action": "gotit", "data": f"got {len(data['data'])} elements"})
                )
                if len(self._server.test_case.server_received) == len(self._server.test_case.outgoing):
                    self._server.test_case.server_done.set()

        class TestServer(Server):
            channelClass = ServerChannel
            def __init__(self, test_case, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.test_case = test_case
                self.ready_event = asyncio.Event()

            def Connected(self, channel, addr):
                self.test_case.server_connected.set()
            
            async def run(self):
                host, port = self.localaddr
                self._server = await asyncio.start_server(
                    self._handle_connection, host, port, backlog=self.listeners
                )
                self.ready_event.set()
                async with self._server:
                    await self._server.serve_forever()

        class TestClient(ConnectionListener):
            def __init__(self, test_case):
                super().__init__()
                self.test_case = test_case

            def Network_socketConnect(self, data):
                self.test_case.client_connected.set()

            def Network_gotit(self, data):
                self.test_case.client_received.append(data)
                if len(self.test_case.client_received) == len(self.test_case.outgoing):
                    self.test_case.client_done.set()
        
        self.server = TestServer(self, localaddr=("127.0.0.1", 31426))
        self.server_task = asyncio.create_task(self.server.run())
        self.client = TestClient(self)

    async def test_end_to_end_communication(self):
        await asyncio.wait_for(self.server.ready_event.wait(), timeout=1)
        
        await self.client.Connect(("127.0.0.1", 31426))

        await asyncio.wait_for(self.client_connected.wait(), timeout=1)
        await asyncio.wait_for(self.server_connected.wait(), timeout=1)

        for msg in self.outgoing:
            await self.client.Send(msg)

        await asyncio.wait_for(self.server_done.wait(), timeout=1)
        await asyncio.wait_for(self.client_done.wait(), timeout=1)

        self.assertEqual(len(self.server_received), len(self.outgoing))
        for i, msg in enumerate(self.outgoing):
            self.assertEqual(self.server_received[i], msg)

        self.assertEqual(len(self.client_received), len(self.outgoing))
        for i, msg in enumerate(self.outgoing):
            expected_response = f"got {len(msg['data'])} elements"
            self.assertEqual(self.client_received[i]['data'], expected_response)

    async def asyncTearDown(self):
        self.server.close()
        self.server_task.cancel()
        try:
            await self.server_task
        except asyncio.CancelledError:
            pass
        PodSixNetConnection.connection = EndPoint()


if __name__ == "__main__":
    unittest.main()
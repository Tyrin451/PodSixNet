import asyncio
from functools import partial
from PodSixNet.Channel import Channel

class Server:
    """
    This class is a wrapper around an asyncio server.
    """
    channelClass = Channel

    def __init__(self, channelClass=None, localaddr=("127.0.0.1", 5071), listeners=5):
        if channelClass:
            self.channelClass = channelClass
        self.localaddr = localaddr
        self.listeners = listeners  # Corresponds to the 'backlog' parameter in asyncio
        self.channels = []
        self._server = None

    def _on_client_disconnect(self, task, channel):
        """
        Callback for when a client task is finished.
        Removes the channel from the list of active channels.
        """
        if channel in self.channels:
            self.channels.remove(channel)

    async def _handle_connection(self, reader, writer):
        """
        This is the callback for when a new client connects to the server.
        """
        addr = writer.get_extra_info('peername')

        # Instantiate the user-defined channel class
        channel = self.channelClass(reader, writer, addr, self)
        self.channels.append(channel)

        # Call the user's Connected method if it exists
        if hasattr(self, "Connected"):
            self.Connected(channel, addr)

        # Create a task to run the channel's loop method
        task = asyncio.create_task(channel.loop())

        # Add a callback to clean up the channel from the list when it disconnects
        task.add_done_callback(
            partial(self._on_client_disconnect, channel=channel)
        )

    async def run(self):
        """
        Starts the server and runs the event loop until the server is stopped.
        """
        host, port = self.localaddr
        print(f"Starting server on {host}:{port}")
        self._server = await asyncio.start_server(
            self._handle_connection, host, port, backlog=self.listeners
        )

        async with self._server:
            await self._server.serve_forever()

    def close(self):
        """
        Stops the server and closes all client connections.
        """
        if self._server:
            self._server.close()

        for channel in self.channels:
            channel.close()
        self.channels = []
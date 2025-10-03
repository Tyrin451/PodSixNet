import asyncio
from PodSixNet.rencode import loads, dumps

class EndPoint:
    """
    The EndPoint is the client-side object for connecting to a server.
    It is a singleton that is used by ConnectionListener objects to
    interact with the network.
    """
    endchars = b'\0---\0'

    def __init__(self):
        self.reader = None
        self.writer = None
        self.isConnected = False
        self.listeners = []
        self._loop_task = None

    def register_listener(self, listener):
        """
        Adds a new listener to the list of objects that will receive
        network events.
        """
        if listener not in self.listeners:
            self.listeners.append(listener)

    def unregister_listener(self, listener):
        """
        Removes a listener from the list of objects that receive
        network events.
        """
        if listener in self.listeners:
            self.listeners.remove(listener)

    async def Connect(self, address=("127.0.0.1", 31425)):
        """
        Connects to the server and starts the event loop.
        """
        if self.isConnected:
            return

        try:
            self.reader, self.writer = await asyncio.open_connection(
                address[0], address[1]
            )
            self.isConnected = True
            self._dispatch_event({"action": "socketConnect"})

            # Start the main loop as a concurrent task
            self._loop_task = asyncio.create_task(self._loop())

        except (ConnectionRefusedError, OSError) as e:
            self._dispatch_event({"action": "error", "error": e.args})

    async def _loop(self):
        """
        The main loop that reads data from the connection and handles it.
        """
        try:
            while self.isConnected:
                data = await self.reader.readuntil(self.endchars)
                if not data:
                    self.close()
                    break

                data = data[:-len(self.endchars)]

                try:
                    data = loads(data)
                except Exception as e:
                    print(f"Error decoding data from server: {e}")
                    continue

                self._dispatch_event(data)

        except (asyncio.IncompleteReadError, ConnectionResetError, BrokenPipeError):
            pass  # Server disconnected
        except Exception as e:
            self._dispatch_event({"action": "error", "error": e})
        finally:
            self.close()

    def _dispatch_event(self, data):
        """
        Calls the Network_* methods on all registered listeners.
        """
        if isinstance(data, dict) and 'action' in data:
            action = data['action']
            handler_names = ('Network_' + action, 'Network')
        else:
            handler_names = ('Network',)

        for listener in self.listeners:
            for handler_name in handler_names:
                if hasattr(listener, handler_name):
                    getattr(listener, handler_name)(data)

    async def Send(self, data):
        """
        Sends data to the server.
        """
        if not self.isConnected:
            return 0
        try:
            outgoing = dumps(data) + self.endchars
            self.writer.write(outgoing)
            await self.writer.drain()
            return len(outgoing)
        except (ConnectionResetError, BrokenPipeError) as e:
            self._dispatch_event({"action": "error", "error": e})
            self.close()
            return 0

    def close(self):
        """
        Closes the connection to the server.
        """
        if not self.isConnected:
            return
        self.isConnected = False

        if self._loop_task:
            self._loop_task.cancel()
            self._loop_task = None

        try:
            self.writer.close()
        except Exception:
            pass

        self._dispatch_event({"action": "disconnected"})
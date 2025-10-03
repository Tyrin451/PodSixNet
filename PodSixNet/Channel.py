import asyncio
from PodSixNet.rencode import loads, dumps

class Channel:
    """
    This is a wrapper around an asyncio reader and writer.
    It is used by the Server to represent a single client connection.
    """
    endchars = b'\0---\0'

    def __init__(self, reader, writer, addr=(), server=None):
        self.reader = reader
        self.writer = writer
        self.addr = addr
        self._server = server
        self.active = True
        # Call the user's Connected method if it exists
        if hasattr(self, "Connected"):
            self.Connected()

    async def loop(self):
        """
        The main loop that reads data from the connection and handles it.
        """
        try:
            while self.active:
                data = await self.reader.readuntil(self.endchars)
                if not data:
                    self.close()
                    break

                data = data[:-len(self.endchars)]

                try:
                    data = loads(data)
                except Exception as e:
                    print(f"Error decoding data from {self.addr}: {e}")
                    continue

                if isinstance(data, dict) and 'action' in data:
                    action = data['action']
                    # This logic is preserved from the original version.
                    # It will call both the specific Network_action and the
                    # generic Network method if both exist.
                    handler_names = ('Network_' + action, 'Network')
                    for handler_name in handler_names:
                        if hasattr(self, handler_name):
                            getattr(self, handler_name)(data)
                else:
                    print(f"OOB data from {self.addr}: {data}")

        except (asyncio.IncompleteReadError, ConnectionResetError, BrokenPipeError):
            pass # Client disconnected
        except Exception as e:
            if hasattr(self, "Error"):
                self.Error(e)
            else:
                print(f"Channel error with {self.addr}: {e}")
        finally:
            self.close()

    async def Send(self, data):
        """
        Sends data to the connection.
        """
        if not self.active:
            return 0
        try:
            outgoing = dumps(data) + self.endchars
            self.writer.write(outgoing)
            await self.writer.drain()
            return len(outgoing)
        except (ConnectionResetError, BrokenPipeError) as e:
            if hasattr(self, "Error"):
                self.Error(e)
            else:
                print(f"Channel Send error with {self.addr}: {e}")
            self.close()
            return 0

    def close(self):
        """
        Closes the connection.
        """
        if not self.active:
            return
        self.active = False

        if hasattr(self, "Close"):
            self.Close()

        try:
            self.writer.close()
        except Exception:
            pass
import asyncio
from PodSixNet.EndPoint import EndPoint

# This is a singleton instance of the EndPoint.
connection = EndPoint()

class ConnectionListener:
    """
    A class that listens for network events.
    Subclass this to create your own network event handlers.
    """
    def __init__(self):
        connection.register_listener(self)

    async def Connect(self, *args, **kwargs):
        """
        Connects to the server. This is an async method.
        """
        await connection.Connect(*args, **kwargs)

    async def Send(self, data):
        """
        Sends data to the server. This is an async method.
        """
        await connection.Send(data)

    def close(self):
        """
        Unregisters the listener from the connection.
        """
        connection.unregister_listener(self)

if __name__ == "__main__":
    from sys import exit

    class ConnectionTest(ConnectionListener):
        def __init__(self):
            super().__init__()
            self.connected = asyncio.Event()

        def Network_socketConnect(self, data):
            print("Connected to the server")
            self.connected.set()

        def Network_error(self, data):
            print('error:', data['error'])
            exit()

        def Network_disconnected(self, data):
            print('Server disconnected')
            exit()

        def Network(self, data):
            print("Network:", data)

    async def main():
        ct = ConnectionTest()
        await ct.Connect()

        # Wait until the connection is established
        await ct.connected.wait()
        
        print("Sending 'hello'")
        await ct.Send({"action": "hello", "message": "hello from client"})
        
        # Keep the client running to receive messages
        while True:
            await asyncio.sleep(1)

    if __name__ == '__main__':
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            print("Client stopped.")
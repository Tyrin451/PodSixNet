import asyncio
import sys

from PodSixNet.Connection import ConnectionListener, connection

class LagTimeClient(ConnectionListener):
    """
    This example client connects to a LagTimeServer which then sends pings back.
    This client responds to 10 pings, and the server measures the round-trip time of each ping and outputs it.
    """
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.done = asyncio.Event()

    async def run(self):
        """
        Connects to the server and waits until the ping test is complete.
        """
        await self.Connect((self.host, self.port))
        print("LagTimeClient started")

        try:
            await self.done.wait()
        except asyncio.CancelledError:
            pass
        finally:
            print("LagTimeClient finished.")

    #######################################
    ### Network event/message callbacks ###
    #######################################
    
    async def Network_ping(self, data):
        print("got:", data)
        if data["count"] == 10:
            self.close()
            self.done.set()
        else:
            await self.Send(data)
    
    # built-in stuff
    
    def Network_socketConnect(self, data):
        print("Connected to the server")
    
    def Network_error(self, data):
        print('error:', data['error'])
        self.done.set()
        sys.exit()
    
    def Network_disconnected(self, data):
        print('Server disconnected')
        self.done.set()
        sys.exit()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage:", sys.argv[0], "host:port")
        print("e.g.", sys.argv[0], "localhost:31425")
    else:
        host, port = sys.argv[1].split(":")
        client = LagTimeClient(host, int(port))
        try:
            asyncio.run(client.run())
        except (KeyboardInterrupt, SystemExit):
            print("Client shutting down.")
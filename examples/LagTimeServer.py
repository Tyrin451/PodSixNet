import asyncio
import sys
from time import time

from PodSixNet.Server import Server
from PodSixNet.Channel import Channel

class LagTimeChannel(Channel):
    """
    This is the server representation of a single connected client.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.count = 0
        self.times = []
    
    def Close(self):
        print(self, 'Client disconnected')
    
    ##################################
    ### Network specific callbacks ###
    ##################################
    
    async def Network_ping(self, data):
        print(self, "ping %d round trip time was %f" % (data["count"], time() - self.times[data["count"]]))
        await self.Ping()
    
    async def Ping(self):
        print(self, "Ping:", self.count)
        self.times.append(time())
        await self.Send({"action": "ping", "count": self.count})
        self.count += 1

class LagTimeServer(Server):
    channelClass = LagTimeChannel
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        print('Server launched')
    
    def Connected(self, channel, addr):
        print(channel, "Channel connected")
        asyncio.create_task(channel.Ping())

async def main(host, port):
    s = LagTimeServer(localaddr=(host, int(port)))
    await s.run()

# get command line argument of server, port
if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage:", sys.argv[0], "host:port")
        print("e.g.", sys.argv[0], "localhost:31425")
    else:
        host, port = sys.argv[1].split(":")
        try:
            asyncio.run(main(host, port))
        except KeyboardInterrupt:
            print("Server shutting down.")
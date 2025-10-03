import asyncio
import sys
from weakref import WeakKeyDictionary

from PodSixNet.Server import Server
from PodSixNet.Channel import Channel

class ServerChannel(Channel):
    """
    This is the server representation of a single connected client.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.id = str(self._server.NextId())
        intid = int(self.id)
        self.color = [(intid + 1) % 3 * 84, (intid + 2) % 3 * 84, (intid + 3) % 3 * 84]
        self.lines = []
    
    async def PassOn(self, data):
        # pass on what we received to all connected clients
        data.update({"id": self.id})
        await self._server.SendToAll(data)
    
    def Close(self):
        self._server.DelPlayer(self)
    
    ##################################
    ### Network specific callbacks ###
    ##################################
    
    def Network_startline(self, data):
        self.lines.append([data['point']])
        asyncio.create_task(self.PassOn(data))
    
    def Network_drawpoint(self, data):
        self.lines[-1].append(data['point'])
        asyncio.create_task(self.PassOn(data))

class WhiteboardServer(Server):
    channelClass = ServerChannel
    
    def __init__(self, *args, **kwargs):
        self.id = 0
        super().__init__(*args, **kwargs)
        self.players = WeakKeyDictionary()
        print('Server launched')
    
    def NextId(self):
        self.id += 1
        return self.id
    
    def Connected(self, channel, addr):
        asyncio.create_task(self.AddPlayer(channel))
    
    async def AddPlayer(self, player):
        print("New Player" + str(player.addr))
        self.players[player] = True
        await player.Send({"action": "initial", "lines": dict([(p.id, {"color": p.color, "lines": p.lines}) for p in self.players])})
        await self.SendPlayers()
    
    def DelPlayer(self, player):
        print("Deleting Player" + str(player.addr))
        del self.players[player]
        asyncio.create_task(self.SendPlayers())
    
    async def SendPlayers(self):
        await self.SendToAll({"action": "players", "players": dict([(p.id, p.color) for p in self.players])})
    
    async def SendToAll(self, data):
        tasks = [p.Send(data) for p in self.players]
        await asyncio.gather(*tasks)

async def main(host, port):
    s = WhiteboardServer(localaddr=(host, int(port)))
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
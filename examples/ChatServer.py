import asyncio
import sys
from weakref import WeakKeyDictionary

from PodSixNet.Server import Server
from PodSixNet.Channel import Channel

class ClientChannel(Channel):
    """
    This is the server representation of a single connected client.
    """
    def __init__(self, *args, **kwargs):
        self.nickname = "anonymous"
        super().__init__(*args, **kwargs)
    
    def Close(self):
        self._server.DelPlayer(self)
    
    ##################################
    ### Network specific callbacks ###
    ##################################
    
    def Network_message(self, data):
        asyncio.create_task(
            self._server.SendToAll({"action": "message", "message": data['message'], "who": self.nickname})
        )
    
    def Network_nickname(self, data):
        self.nickname = data['nickname']
        asyncio.create_task(self._server.SendPlayers())

class ChatServer(Server):
    channelClass = ClientChannel
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.players = WeakKeyDictionary()
        print('Server launched')
    
    def Connected(self, channel, addr):
        self.AddPlayer(channel)
    
    def AddPlayer(self, player):
        print("New Player" + str(player.addr))
        self.players[player] = True
        asyncio.create_task(self.SendPlayers())
        print("players", [p for p in self.players])
    
    def DelPlayer(self, player):
        print("Deleting Player" + str(player.addr))
        del self.players[player]
        asyncio.create_task(self.SendPlayers())
    
    async def SendPlayers(self):
        await self.SendToAll({"action": "players", "players": [p.nickname for p in self.players]})
    
    async def SendToAll(self, data):
        tasks = [p.Send(data) for p in self.players]
        await asyncio.gather(*tasks)

async def main(host, port):
    s = ChatServer(localaddr=(host, int(port)))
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
import asyncio
import sys
import pygame

from PodSixNet.Connection import ConnectionListener
from Whiteboard import Whiteboard

class Client(ConnectionListener, Whiteboard):
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.players = {}
        self.down = False
    
    async def run(self):
        """
        The main loop for the client. Connects to the server and then enters
        a loop to handle Pygame events and update the display.
        """
        await self.Connect((self.host, self.port))
        
        while True:
            self.Events()
            self.Draw([(self.players[p]['color'], self.players[p]['lines']) for p in self.players])

            if "connecting" in self.statusLabel:
                self.statusLabel = "connecting" + "".join(["." for s in range(int(pygame.time.get_ticks() / 300) % 4)])

            await asyncio.sleep(0.001)

    def Events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == 27):
                sys.exit()

            if event.type == pygame.MOUSEBUTTONDOWN:
                self.down = True
                asyncio.create_task(self.PenDown(event))

            if event.type == pygame.MOUSEMOTION and self.down:
                asyncio.create_task(self.PenMove(event))

            if event.type == pygame.MOUSEBUTTONUP:
                self.down = False
                asyncio.create_task(self.PenUp(event))
    
    #######################    
    ### Event callbacks ###
    #######################
    
    async def PenDown(self, e):
        await self.Send({"action": "startline", "point": e.pos})
    
    async def PenMove(self, e):
        await self.Send({"action": "drawpoint", "point": e.pos})
    
    async def PenUp(self, e):
        await self.Send({"action": "drawpoint", "point": e.pos})
    
    ###############################
    ### Network event callbacks ###
    ###############################
    
    def Network_initial(self, data):
        self.players = data['lines']
    
    def Network_drawpoint(self, data):
        self.players[data['id']]['lines'][-1].append(data['point'])
    
    def Network_startline(self, data):
        self.players[data['id']]['lines'].append([data['point']])
    
    def Network_players(self, data):
        self.playersLabel = str(len(data['players'])) + " players"
        mark = []
        
        for i in data['players']:
            if i not in self.players:
                self.players[i] = {'color': data['players'][i], 'lines': []}
        
        for i in self.players:
            if i not in data['players']:
                mark.append(i)
        
        for m in mark:
            del self.players[m]
    
    def Network_socketConnect(self, data):
        self.statusLabel = "connected"
    
    def Network_error(self, data):
        print(data)
        self.statusLabel = data['error'][1]
        self.close()
    
    def Network_disconnected(self, data):
        self.statusLabel += " - disconnected"
        sys.exit()

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage:", sys.argv[0], "host:port")
        print("e.g.", sys.argv[0], "localhost:31425")
    else:
        host, port = sys.argv[1].split(":")
        client = Client(host, int(port))
        try:
            asyncio.run(client.run())
        except (KeyboardInterrupt, SystemExit):
            print("Client shutting down.")
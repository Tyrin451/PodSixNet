import asyncio
import sys
from PodSixNet.Connection import ConnectionListener

class Client(ConnectionListener):
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.input_task = None

    async def run(self):
        """
        Connects to the server and starts a loop to handle user input.
        """
        await self.Connect((self.host, self.port))
        print("Chat client started")
        print("Ctrl-C to exit")

        print("Enter your nickname: ")
        # Use an executor for the blocking stdin read
        loop = asyncio.get_event_loop()
        nickname = await loop.run_in_executor(None, sys.stdin.readline)
        await self.Send({"action": "nickname", "nickname": nickname.rstrip("\n")})

        # Start a task to read user input from the console
        self.input_task = asyncio.create_task(self._input_loop())

        # Keep the main task alive to allow the input loop and network loop to run
        try:
            await self.input_task
        except asyncio.CancelledError:
            pass

    async def _input_loop(self):
        """
        Handles user input from stdin in a separate task.
        """
        loop = asyncio.get_event_loop()
        while True:
            message = await loop.run_in_executor(None, sys.stdin.readline)
            await self.Send({"action": "message", "message": message.rstrip("\n")})

    #######################################
    ### Network event/message callbacks ###
    #######################################
    
    def Network_players(self, data):
        print("*** players: " + ", ".join([p for p in data['players']]))
    
    def Network_message(self, data):
        print(data['who'] + ": " + data['message'])
    
    # built in stuff

    def Network_socketConnect(self, data):
        print("You are now connected to the server")
    
    def Network_error(self, data):
        print('error:', data['error'])
        if self.input_task:
            self.input_task.cancel()
        sys.exit()
    
    def Network_disconnected(self, data):
        print('Server disconnected')
        if self.input_task:
            self.input_task.cancel()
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
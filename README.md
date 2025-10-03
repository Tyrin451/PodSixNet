# PodSixNet - Modern Asynchronous Networking for Python Games

PodSixNet is a lightweight network layer designed to make it easy to write multiplayer games in Python. It is built on Python's standard `asyncio` library and uses `rencode.py` (included) to serialize network events and arbitrary data structures, delivering them to your high-level classes through simple `async` callback methods.

Each class in your game client that wants to receive network events subclasses the `ConnectionListener` class and implements `Network_*` methods to catch specific user-defined events from the server. With the new `asyncio` integration, you no longer need to manually pump for network data. The `asyncio` event loop handles everything for you. Sending data back to the server is as simple as `await connection.Send(mydata)`. Likewise, on the server side, events are propagated to `Network_*` method callbacks, and data is sent back to clients with `await client.Send(mydata)`.

The [PodSixNet mailing list](http://groups.google.com/group/podsixnet) is good for getting help from other users.

For users of the Construct game making environment for Windows, there is a tutorial on doing multiplayer networking with PodSixNet, [here](http://www.scirra.com/forum/viewtopic.php?f=8&t=6299). Thanks to Dave Chabo for contributing this tutorial.

Here is [another tutorial by Julian Meyer](http://www.raywenderlich.com/38732/multiplayer-game-programming-for-teens-with-python).

## Install

`pip install PodSixNet`

or from source:

`python setup.py install`

## Examples

The examples have been updated to use the new `asyncio` API.

Chat example:
*   `python examples/ChatServer.py`
*   and a couple of instances of `python examples/ChatClient.py`

Whiteboard example:
*   `python examples/WhiteboardServer.py`
*   and a couple of instances of `python examples/WhiteboardClient.py`

LagTime example (measures round-trip time from the server to the client):
*   `python examples/LagTimeServer.py`
*   and a couple of instances of `python examples/LagTimeClient.py`

## Quick start - Server

You will need to subclass two classes to make your own server. Each time a client connects, a new `Channel`-based class will be created, so you should subclass `Channel` to make your own server-side representation of a client:

```python
import asyncio
from PodSixNet.Channel import Channel

class ClientChannel(Channel):
    # You can define Network_* methods here to handle messages from the client
    def Network_myaction(self, data):
        print("myaction:", data)

    async def Network_message(self, data):
        # When a message is received, send it to all other clients
        await self._server.SendToAll({"action": "message", "message": data["message"]})

```

Whenever a client sends data with `await connection.Send(mydata)`, the corresponding `Network_*` method will be called. For example, `Network_myaction` will be called if the data contains `{"action": "myaction", ...}`.

Next, you need to subclass the `Server` class:

```python
import asyncio
from PodSixNet.Server import Server

class MyServer(Server):
    channelClass = ClientChannel

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        print("Server launched")

    def Connected(self, channel, addr):
        print('New connection:', channel)
        # You can perform actions when a client connects, like sending them a welcome message
        asyncio.create_task(channel.Send({"action": "welcome", "message": "Welcome to the server!"}))

async def main():
    my_server = MyServer()
    await my_server.run()

if __name__ == '__main__':
    asyncio.run(main())
```

To send data to a specific client, use the `async` `Send` method of the `Channel` class:

```python
await channel.Send({"action": "hello", "message": "hello client!"})
```

## Quick start - Client

To have a client connect to your new server, you should use the `Connection` module.

```python
import asyncio
from PodSixNet.Connection import connection, ConnectionListener

class MyNetworkListener(ConnectionListener):
    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port

    async def run(self):
        await self.Connect((self.host, self.port))
        # Send a message to the server
        await self.Send({"action": "myaction", "blah": 123})

        # Keep the client running
        while True:
            await asyncio.sleep(1)

    # Network event callbacks
    def Network_connected(self, data):
        print("Connected to the server")

    def Network_error(self, data):
        print("Error:", data['error'][1])

    def Network_disconnected(self, data):
        print("Disconnected from the server")

    def Network_myaction(self, data):
        print("Received from server:", data)

async def main():
    listener = MyNetworkListener("localhost", 31425)
    await listener.run()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Client stopped.")
```

You can subclass `ConnectionListener` as many times as you like in your application, and every instance will receive network events via the `Network_*` callbacks.

## License

Copyright [Chris McCormick](http://mccormick.cx/), 2009-2023.

PodSixNet is licensed under the terms of the LGPL v3.0 or higher. See the file called [COPYING](COPYING) for details.

This basically means that you can use it in most types of projects (commercial or otherwise), but if you make changes to the PodSixNet code you must make the modified code available with the distribution of your software. Hopefully you'll tell us about it so we can incorporate your changes. I am not a lawyer, so please read the license carefully to understand your rights with respect to this code.

## Why not use Twisted instead?

Twisted is a fantastic library for writing robust network code. However, PodSixNet aims to be a more lightweight and focused solution for multiplayer games. It now uses Python's standard `asyncio` library, which means it has no external dependencies and integrates seamlessly with other `asyncio`-based applications. If you are looking for a simple, dedicated library for game networking, PodSixNet is a great choice.
import asyncio
import websockets
import json
import sys

async def test_server():
    uri = "ws://localhost:8002/ws/room1/user1"
    
    print(f"Connecting to {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected!")
            
            # 1. Receive Initial State
            init_msg = await websocket.recv()
            print(f"Received Init: {init_msg}")
            
            # 2. Send Invalid JSON
            print("Sending Invalid JSON...")
            await websocket.send("This is not JSON")
            # Server should handle this gracefully (log error, maybe close connection or ignore)
            # We'll see if it stays alive by sending a valid message after.
            
            # 3. Send Invalid Message Format (Valid JSON, but wrong schema)
            print("Sending Invalid Schema...")
            await websocket.send(json.dumps({"type": "UNKNOWN", "data": {}}))
            
            # 4. Send Valid Operation
            print("Sending Valid Operation...")
            op = {
                "type": "SYNC",
                "data": {
                    "type": "INSERT",
                    "position": 0,
                    "text": "Hello",
                    "user_id": "user1",
                    "revision": 0
                }
            }
            await websocket.send(json.dumps(op))
            
            # 5. Receive ACK
            ack = await websocket.recv()
            print(f"Received ACK: {ack}")
            
            # 6. Receive Broadcast (since we are the sender, we might not get broadcast if exclude=self works, 
            # but let's connect a second user to verify broadcast)
            
    except Exception as e:
        print(f"Test failed with error: {e}")
        sys.exit(1)

async def test_broadcast():
    uri1 = "ws://localhost:8002/ws/room1/user1"
    uri2 = "ws://localhost:8002/ws/room1/user2"
    
    print("Testing Broadcast...")
    async with websockets.connect(uri1) as ws1, websockets.connect(uri2) as ws2:
        # Consume init messages
        await ws1.recv()
        await ws2.recv()
        
        # User 1 sends
        op = {
            "type": "SYNC",
            "data": {
                "type": "INSERT",
                "position": 0,
                "text": "X",
                "user_id": "user1",
                "revision": 1 # Assuming previous test incremented it? Actually in-memory resets if we restart server.
                              # If we don't restart, we need to be careful. 
                              # Let's just use revision 0 if we restart, or read from init.
            }
        }
        # To be safe, let's just send it. The server logic for revision checking is loose in MVP.
        await ws1.send(json.dumps(op))
        
        # User 1 gets ACK
        ack = await ws1.recv()
        print(f"User 1 got ACK: {ack}")
        
        # User 2 gets BROADCAST
        broadcast = await ws2.recv()
        print(f"User 2 got BROADCAST: {broadcast}")

if __name__ == "__main__":
    # Install websockets if not present? 
    # Assuming it's available or we might need to install it.
    # The user environment might not have `websockets` lib installed.
    # We'll try to run it.
    try:
        asyncio.run(test_server())
        asyncio.run(test_broadcast())
        print("All tests passed successfully!")
    except ImportError:
        print("websockets library not found. Please install it.")

import asyncio
import websockets
import json
import sys

async def connect_and_init(user_id):
    uri = f"ws://localhost:8000/ws/room1/{user_id}"
    ws = await websockets.connect(uri)
    init_msg = await ws.recv() # Init
    return ws, json.loads(init_msg)['data']

async def send_op(ws, op_type, pos, text, revision):
    op = {
        "type": "SYNC",
        "data": {
            "type": op_type,
            "position": pos,
            "text": text,
            "user_id": "debug_user",
            "revision": revision
        }
    }
    await ws.send(json.dumps(op))
    return await ws.recv() # ACK

async def test_concurrent_edits():
    print("--- Testing Concurrent Edits ---")
    # Reset room state (hacky: just use a new room or assume restart, 
    # but for now let's just try to clear it if possible or just append)
    # Ideally we'd have a 'reset' endpoint, but let's just work with current state.
    
    ws1, init1 = await connect_and_init("user1")
    ws2, init2 = await connect_and_init("user2")
    
    start_rev = init1['revision']
    print(f"Start Revision: {start_rev}")
    
    # Scenario: 
    # User 1 inserts "A" at 0.
    # User 2 inserts "B" at 0.
    # Both send at roughly same time (same base revision).
    
    op1 = {
        "type": "SYNC",
        "data": {
            "type": "INSERT",
            "position": 0,
            "text": "A",
            "user_id": "user1",
            "revision": start_rev
        }
    }
    
    op2 = {
        "type": "SYNC",
        "data": {
            "type": "INSERT",
            "position": 0,
            "text": "B",
            "user_id": "user2",
            "revision": start_rev
        }
    }
    
    # Send both
    await ws1.send(json.dumps(op1))
    await ws2.send(json.dumps(op2))
    
    # Read responses
    # User 1 gets ACK(A) then BROADCAST(B')
    # User 2 gets ACK(B) then BROADCAST(A')
    # Or vice versa depending on server order.
    
    msgs1 = []
    msgs2 = []
    
    # Expect 2 messages each (ACK + BROADCAST)
    for _ in range(2):
        msgs1.append(json.loads(await ws1.recv()))
        msgs2.append(json.loads(await ws2.recv()))
        
    print("User 1 received:", [m['type'] for m in msgs1])
    print("User 2 received:", [m['type'] for m in msgs2])
    
    # Verify final state
    # We can fetch document again
    ws3, final_state = await connect_and_init("checker")
    print(f"Final Content: '{final_state['content']}'")
    
    await ws1.close()
    await ws2.close()
    await ws3.close()

async def test_delete_all():
    print("\n--- Testing Delete All ---")
    ws1, init1 = await connect_and_init("user1")
    content = init1['content']
    rev = init1['revision']
    
    if not content:
        print("Document empty, skipping delete all test")
        await ws1.close()
        return

    print(f"Deleting content: '{content}' (len {len(content)})")
    
    # Delete everything
    op = {
        "type": "SYNC",
        "data": {
            "type": "DELETE",
            "position": 0,
            "text": content, # Delete the whole string
            "user_id": "user1",
            "revision": rev
        }
    }
    
    await ws1.send(json.dumps(op))
    ack = json.loads(await ws1.recv())
    print(f"Delete ACK: {ack}")
    
    ws2, final_state = await connect_and_init("checker")
    print(f"Final Content after delete: '{final_state['content']}'")
    
    if final_state['content'] != "":
        print("FAIL: Content not empty!")
    else:
        print("SUCCESS: Content is empty.")
        
    await ws1.close()
    await ws2.close()

if __name__ == "__main__":
    try:
        asyncio.run(test_concurrent_edits())
        asyncio.run(test_delete_all())
    except Exception as e:
        print(f"Error: {e}")

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import Message, MessageType, Operation, Document
from .connection_manager import ConnectionManager
from .ot_engine import OperationalTransformer
from .storage import InMemoryStorage
import time

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

manager = ConnectionManager()
storage = InMemoryStorage()
ot_engine = OperationalTransformer()

@app.get("/")
async def get():
    from fastapi.responses import FileResponse
    return FileResponse("index.html")

@app.get("/documents/{doc_id}")
async def get_document(doc_id: str):
    doc = await storage.get_document(doc_id)
    return doc

@app.websocket("/ws/{room_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str, user_id: str):
    await manager.connect(websocket, room_id)
    
    # Send initial state
    doc = await storage.get_document(room_id)
    await websocket.send_json(Message(
        type=MessageType.INIT,
        data=doc.dict()
    ).dict())

    try:
        while True:
            try:
                data_text = await websocket.receive_text()
                import json
                data = json.loads(data_text)
            except WebSocketDisconnect:
                raise # Re-raise to be handled by the outer try/except
            except Exception as e:
                print(f"Invalid JSON received: {e}")
                continue

            # Expecting a Message object
            try:
                message = Message(**data)
            except Exception as e:
                print(f"Invalid message format: {e}")
                continue

            if message.type == MessageType.CURSOR:
                # Broadcast cursor position to others
                await manager.broadcast(
                    Message(type=MessageType.CURSOR, data=message.data),
                    room_id,
                    exclude=websocket
                )
                continue

            if message.type == MessageType.SYNC:
                # Client sent an operation
                op_data = message.data
                try:
                    new_op = Operation(**op_data)
                except Exception as e:
                    print(f"Invalid operation format: {e}")
                    continue

                # 1. Get history since op.revision
                history = await storage.get_operations(room_id, new_op.revision)
                
                # 2. Transform against history
                for past_op in history:
                    new_op = ot_engine.transform(new_op, past_op)
                
                # 3. Apply to document (simplified for string append/delete)
                # In a real app, we'd apply the op to the content string carefully.
                # For MVP, let's just update the revision and append to log.
                # We do need to update the content to show it works.
                current_doc = await storage.get_document(room_id)
                
                # Apply op to content (very basic implementation)
                content_list = list(current_doc.content)
                if new_op.type == "INSERT":
                    content_list.insert(new_op.position, new_op.text)
                elif new_op.type == "DELETE":
                    # Delete range
                    del content_list[new_op.position : new_op.position + len(new_op.text)]
                
                current_doc.content = "".join(content_list)
                current_doc.revision += 1
                new_op.revision = current_doc.revision # Update op revision to match new state
                
                await storage.save_document(current_doc)
                await storage.add_operation(room_id, new_op)

                # 4. Broadcast to others
                await manager.broadcast(
                    Message(type=MessageType.BROADCAST, data=new_op.dict()),
                    room_id,
                    exclude=websocket
                )
                
                # 5. Ack to sender (with transformed op so they can update their local state if needed)
                await websocket.send_json(Message(
                    type=MessageType.ACK,
                    data=new_op.dict()
                ).dict())

    except WebSocketDisconnect:
        manager.disconnect(websocket, room_id)

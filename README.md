# Hermes

## What was Built

A __fully functional real-time collaborative text editor__ implementing Operational Transformation (OT) for conflict-free concurrent editing. The system demonstrates distributed systems concepts including:
- __Real-time synchronization__ via WebSockets
- __Operational Transformation__ for conflict resolution
- __Client-side and server-side OT__ for convergence guarantees
- __Real-time cursor tracking__ showing collaborators' positions
- __User identification__ with unique IDs and colors

---

## System Architecture

### Backend(Python/FastAPI)

Components Implemented:

1. `src/models.py`
- `Operation`: INSERT/DELETE operations with `position`, `text`, `user_id`, `timestamp`, `revision`
- `Document`: Content with revision tracking
- `Message`: WebSocket message types (INIT, SYNC, ACK, BROADCAST, CURSOR, ERROR)

2. `src/ot_engine.py`
- `Operational Transformer` class implementing the core OT algorithm
- Handles all 4 transformation cases:
    - INSERT vs INSERT (with user_id tie-breaking)
    - INSERT vs DELETE
    - DELETE vs INSERT
    - DELETE vs DELETE

3. `src/storage.py`
- Abstract `Storage` interface
- `InMemoryStorage` Implementation for now
- Stores documents and operation history per room

4. `src/connection_manger.py`
- Manages WebSocket connections by room
- Handles broadcasting to all clients except sender

5. `src/main.py`
- FastAPI application with WebSocket endpoint
- Implements server-side OT transformation pipeline:
    1. Receive operation from client
    2. Transform against historical operations
    3. Apply to document



### Frontend (HTML/JavaScript)

`index.html` - Single-page collaborative editor
Key features:
- __Opeartion Queue__: Prevents race conditions be serializing local operations
- __Client-Side OT__: Transforms incoming remote operations against pending local operations
- __Cursor Tracking__: Mirror-div technique to calculate pixel coordinates
- __Visual Feedback__: User-specific colors for identification
- __Operation Log__: Real-time display of all operations


---

## How to Use

__Start the Server__

```bash
git clone https://github.com/Ashish-Reddy-T/HermesEngine.git
cd HermesEngine/
uvicorn src.main:app --reload
```

__Open Multiple Clients__
1. Open `http://localhost:8000` in multiple browser tabs
2. Each tab represents a different user (auto-generated UUID+color)
3. Start typing in any tab - changes appear in real-time across all tabs

__What You'll See__
- __Header__: User ID with unique color
- __Text Editor__: Collaborative editing area
- __Remote Cursors__: Colored vertical bars showing other users' positions
- __Operation Log__: Real-time feed of operations received


---

## Current Limitations & Future Enhancements

| Feature | Current | Future |
| -- |-- | -- |
Cursor Positioning | Cursor rendering uses "mirror div" technique with extensive CSS matching. May be slightly off (~1-2 pixels) due to browser rendering differences | Use a library like `textarea-caret` or switch to `contenteditable` div
Scalability | In-memory storage (data lost on server restart) | Integrate Redis for operation log, PostgreSQL for documents
Advanced OT | Character-level INSERT/DELETE only | Support for formatting, rich text, multi-character operations
Performance | Re-renders all remote cursors on every operation | Transform cursor positions via OT, selective updates
Security | No authentication or authorization | User accounts, room permissions, operation validation

---
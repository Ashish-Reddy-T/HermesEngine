from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field
import time

class OperationType(str, Enum):
    INSERT = "INSERT"
    DELETE = "DELETE"

class Operation(BaseModel):
    type: OperationType
    position: int = Field(..., ge=0)
    text: str = Field(..., min_length=1)
    user_id: str
    timestamp: float = Field(default_factory=time.time)
    revision: int = 0  # The revision this operation is based on

class Document(BaseModel):
    id: str
    content: str = ""
    revision: int = 0
    last_modified: float = Field(default_factory=time.time)

class MessageType(str, Enum):
    INIT = "INIT"  # Server -> Client: Initial state
    SYNC = "SYNC"  # Client -> Server: New operation
    ACK = "ACK"    # Server -> Client: Operation accepted
    BROADCAST = "BROADCAST" # Server -> Client: Operation from another user
    CURSOR = "CURSOR" # Client <-> Server: Cursor position update
    ERROR = "ERROR"

class Message(BaseModel):
    type: MessageType
    data: dict

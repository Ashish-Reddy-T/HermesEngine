from abc import ABC, abstractmethod
from typing import List, Optional
from .models import Document, Operation

class Storage(ABC):
    @abstractmethod
    async def get_document(self, doc_id: str) -> Document:
        pass

    @abstractmethod
    async def save_document(self, document: Document):
        pass

    @abstractmethod
    async def add_operation(self, doc_id: str, operation: Operation):
        pass

    @abstractmethod
    async def get_operations(self, doc_id: str, from_revision: int) -> List[Operation]:
        pass

class InMemoryStorage(Storage):
    def __init__(self):
        self.documents = {}
        self.operations = {} # doc_id -> list[Operation]

    async def get_document(self, doc_id: str) -> Document:
        if doc_id not in self.documents:
            self.documents[doc_id] = Document(id=doc_id)
            self.operations[doc_id] = []
        return self.documents[doc_id]

    async def save_document(self, document: Document):
        self.documents[document.id] = document

    async def add_operation(self, doc_id: str, operation: Operation):
        if doc_id not in self.operations:
            self.operations[doc_id] = []
        self.operations[doc_id].append(operation)

    async def get_operations(self, doc_id: str, from_revision: int) -> List[Operation]:
        if doc_id not in self.operations:
            return []
        # Revisions are 0-indexed based on the list length for this simple MVP
        # If document is at rev 0, and we have 1 op, that op is op #0 (rev 1)
        # So if we want ops FROM revision 0, we return all.
        # If we want ops FROM revision 1, we return from index 1.
        return self.operations[doc_id][from_revision:]

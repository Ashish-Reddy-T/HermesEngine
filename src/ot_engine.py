from .models import Operation, OperationType

class OperationalTransformer:
    def transform(self, new_op: Operation, applied_op: Operation) -> Operation:
        """
        Transforms new_op against applied_op such that new_op can be applied
        after applied_op while preserving the original intent.
        """
        if new_op.type == OperationType.INSERT and applied_op.type == OperationType.INSERT:
            return self._transform_insert_insert(new_op, applied_op)
        elif new_op.type == OperationType.INSERT and applied_op.type == OperationType.DELETE:
            return self._transform_insert_delete(new_op, applied_op)
        elif new_op.type == OperationType.DELETE and applied_op.type == OperationType.INSERT:
            return self._transform_delete_insert(new_op, applied_op)
        elif new_op.type == OperationType.DELETE and applied_op.type == OperationType.DELETE:
            return self._transform_delete_delete(new_op, applied_op)
        else:
            raise ValueError("Unknown operation type")

    def _transform_insert_insert(self, op1: Operation, op2: Operation) -> Operation:
        new_pos = op1.position
        if op1.position < op2.position:
            pass # op1 is to the left, no change
        elif op1.position > op2.position:
            new_pos += len(op2.text)
        else:
            # Conflict: use user_id as tie breaker
            if op1.user_id < op2.user_id:
                pass # op1 wins left position
            else:
                new_pos += len(op2.text)
        
        return Operation(
            type=op1.type,
            position=new_pos,
            text=op1.text,
            user_id=op1.user_id,
            timestamp=op1.timestamp,
            revision=op1.revision
        )

    def _transform_insert_delete(self, op1: Operation, op2: Operation) -> Operation:
        # op1 is INSERT, op2 is DELETE
        new_pos = op1.position
        if op1.position <= op2.position:
            pass # Insert is before delete, no change
        elif op1.position > op2.position + len(op2.text):
            new_pos -= len(op2.text) # Insert is after delete range
        else:
             # Insert is inside delete range - this is tricky.
             # In standard OT, we might say the insert "wins" and shifts left to the start of delete.
             new_pos = op2.position
        
        return Operation(
            type=op1.type,
            position=new_pos,
            text=op1.text,
            user_id=op1.user_id,
            timestamp=op1.timestamp,
            revision=op1.revision
        )

    def _transform_delete_insert(self, op1: Operation, op2: Operation) -> Operation:
        # op1 is DELETE, op2 is INSERT
        new_pos = op1.position
        if op1.position < op2.position:
            pass # Delete starts before insert
            # If delete overlaps insert, we need to split? 
            # For MVP, let's assume atomic operations or simple shifts.
            # If delete range covers insert position, the insert effectively expands the document
            # so the delete range might need to be split or expanded?
            # Simplified: if delete is fully before, no change.
        elif op1.position >= op2.position:
             new_pos += len(op2.text)
        
        return Operation(
            type=op1.type,
            position=new_pos,
            text=op1.text,
            user_id=op1.user_id,
            timestamp=op1.timestamp,
            revision=op1.revision
        )

    def _transform_delete_delete(self, op1: Operation, op2: Operation) -> Operation:
        new_pos = op1.position
        if op1.position < op2.position:
            pass
        elif op1.position > op2.position:
            new_pos -= len(op2.text)
        else:
             # Same position
             pass
             
        return Operation(
            type=op1.type,
            position=new_pos,
            text=op1.text,
            user_id=op1.user_id,
            timestamp=op1.timestamp,
            revision=op1.revision
        )

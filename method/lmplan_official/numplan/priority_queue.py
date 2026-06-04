import heapq

from numplan.planning.node import SearchNode


class PriorityQueue:
    def __init__(self):
        """Initialise an empty priority queue."""
        self._queue: list[SearchNode] = []
        self._index = 0  # Used to break ties in priority

    def push(self, item: SearchNode, priority: int) -> None:
        """
        Add an item to the queue with given priority.
        Lower values indicate higher priority.
        """
        # The priority comes first in the tuple so that heapq will use it for ordering
        # We use negative priority because heapq implements a min-heap
        # The _index ensures stable sorting for items with equal priority
        heapq.heappush(self._queue, (priority, self._index, item))
        self._index += 1

    def pop(self) -> SearchNode:
        """
        Remove and return the highest priority item.
        Raises IndexError if queue is empty.
        """
        if self.is_empty():
            raise IndexError("Priority queue is empty")
        # Return just the item, not the priority or index
        return heapq.heappop(self._queue)[-1]

    def peek(self) -> SearchNode:
        """
        Return the highest priority item without removing it.
        Raises IndexError if queue is empty.
        """
        if self.is_empty():
            raise IndexError("Priority queue is empty")
        return self._queue[0][-1]

    def is_empty(self) -> bool:
        """Return True if the queue is empty."""
        return len(self._queue) == 0

    def __len__(self) -> int:
        """Return the number of items in the queue."""
        return len(self._queue)

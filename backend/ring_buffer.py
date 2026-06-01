import threading

class RingBuffer:
    def __init__(self, capacity=30):
        self.capacity = capacity
        self.buffer = [None] * capacity
        self.head = 0
        self.tail = 0
        self.count = 0
        self._mutex = threading.Lock()
        self._not_empty = threading.Condition(self._mutex)

    def write(self, item):
        """Never blocks — drops oldest if full"""
        with self._mutex:
            if self.count == self.capacity:
                # Drop oldest frame instead of blocking producer
                self.tail = (self.tail + 1) % self.capacity
                self.count -= 1

            self.buffer[self.head] = item
            self.head = (self.head + 1) % self.capacity
            self.count += 1
            self._not_empty.notify()

    def read(self, timeout=0.033):
        """Blocks consumer until frame available (max 1 frame interval)"""
        with self._not_empty:
            if self.count == 0:
                self._not_empty.wait(timeout=timeout)
            if self.count == 0:
                return None
            item = self.buffer[self.tail]
            self.tail = (self.tail + 1) % self.capacity
            self.count -= 1
            return item

    def get_state(self):
        with self._mutex:
            return {"head": self.head, "tail": self.tail, "count": self.count}

#include <iostream>
#include <vector>

class MultimediaBuffer {
private:
    int* buffer;      // The "Storage Tank"
    int capacity;     // Total slots
    int head;         // Write pointer
    int tail;         // Read pointer
    int count;        // Current number of frames stored

public:
    // Initialize the buffer with a specific size
    MultimediaBuffer(int size) {
        capacity = size;
        buffer = new int[capacity];
        head = 0;
        tail = 0;
        count = 0;
    }

    ~MultimediaBuffer() {
        delete[] buffer;
    }
    bool produce(int frameData) {
        if (count == capacity) {
            std::cout << "[SYSTEM] Buffer Overflow! Disk must wait.\n";
            return false; // Buffer is full
        }

        buffer[head] = frameData;
        // The Magic: Wrap around to 0 if we hit the end
        head = (head + 1) % capacity; 
        count++;
        return true;
    }
    int consume() {
        if (count == 0) {
            std::cout << "[ALERT] Buffer Underrun! Stuttering detected.\n";
            return -1; // No data to read
        }

        int data = buffer[tail];
        // Wrap around logic
        tail = (tail + 1) % capacity;
        count--;
        return data;
    }
    float getHealthPercentage() {
        return ((float)count / capacity) * 100;
    }
};
int main() {
    MultimediaBuffer stream(5); // Small buffer for testing

    // Simulate steady playback
    stream.produce(101); // Frame 1
    stream.produce(102); // Frame 2
    
    std::cout << "Buffer Health: " << stream.getHealthPercentage() << "%\n";

    std::cout << "Playing Frame: " << stream.consume() << "\n";
    std::cout << "Playing Frame: " << stream.consume() << "\n";
    
    // Simulate a failure
    stream.consume(); // This will trigger the "Underrun" alert!

    return 0;
}
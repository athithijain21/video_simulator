// ============================================================
//  Multimedia OS Simulator — Complete Backend
//  Demonstrates: Circular Buffer, Semaphores, Mutex,
//                Producer-Consumer, A/V Sync, Priority Scheduling
//  Build:  g++ -std=c++17 -pthread -o simulator multimedia_simulator.cpp
//  Run:    ./simulator
// ============================================================

#include <iostream>
#include <vector>
#include <string>
#include <thread>
#include <mutex>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <iomanip>
#include <csignal>

// POSIX semaphore (Linux / WSL)
#include <semaphore.h>
#include <pthread.h>   // for pthread_setschedparam (priority scheduling)
#include <sched.h>

// ============================================================
//  SECTION 1 — Frame struct  (Step 2)
// ============================================================

struct Frame {
    int         frame_id;
    int64_t     timestamp_ms;   // presentation timestamp — drives A/V sync
    std::string type;           // "VIDEO" or "AUDIO"
    uint8_t     data[64];       // simulated payload (64-byte dummy)
};

// ============================================================
//  SECTION 2 — Circular Buffer  (Step 2 / Task 1)
// ============================================================

class CircularBuffer {
public:
    explicit CircularBuffer(int capacity)
        : capacity_(capacity), head_(0), tail_(0), count_(0)
    {
        buffer_.resize(capacity_);
    }

    // Called by producer (inside mutex lock)
    void push(const Frame& f) {
        buffer_[tail_] = f;
        tail_ = (tail_ + 1) % capacity_;
        ++count_;
    }

    // Called by consumer (inside mutex lock)
    Frame pop() {
        Frame f = buffer_[head_];
        head_ = (head_ + 1) % capacity_;
        --count_;
        return f;
    }

    int  size()     const { return count_; }
    int  capacity() const { return capacity_; }
    bool isEmpty()  const { return count_ == 0; }
    bool isFull()   const { return count_ == capacity_; }
    int  writePtr() const { return tail_; }
    int  readPtr()  const { return head_; }

private:
    int                capacity_;
    std::vector<Frame> buffer_;
    int                head_, tail_, count_;
};

// ============================================================
//  SECTION 3 — Synchronisation primitives  (Step 3 / Task 2)
// ============================================================

const int BUFFER_SIZE = 10;

sem_t      empty_slots;   // starts at BUFFER_SIZE — blocks producer when full
sem_t      filled_slots;  // starts at 0           — blocks consumer when empty
std::mutex buffer_mutex;  // guards actual read/write to buffer array

// ============================================================
//  SECTION 4 — Shared Simulation State  (Step 8)
//  Atomics = lock-free reads by any thread / frontend
// ============================================================

struct SimulationState {
    std::atomic<int>      buffer_fill      {0};
    std::atomic<int64_t>  av_sync_offset   {0};
    std::atomic<int>      frames_dropped   {0};
    std::atomic<int>      frames_rendered  {0};
    std::atomic<int>      cpu_load_pct     {0};   // simulated
    std::atomic<bool>     producer_blocked {false};
    std::atomic<bool>     consumer_blocked {false};
    std::atomic<bool>     mutex_locked     {false};

    // Stress injection flags — toggled by user input (Step 9)
    std::atomic<bool>     disk_lag_active  {false};
    std::atomic<bool>     tabs50_active    {false};

    std::atomic<bool>     running          {true};
} g_state;

// ============================================================
//  SECTION 5 — Logging (thread-safe console output)
// ============================================================

std::mutex log_mutex;

enum LogLevel { INFO, WARN, ERROR_L, SUCCESS };

void log_msg(const std::string& who, const std::string& msg, LogLevel level = INFO) {
    std::lock_guard<std::mutex> lk(log_mutex);

    // ANSI colours
    const char* colour = "\033[0m";
    if      (level == SUCCESS) colour = "\033[32m";  // green
    else if (level == WARN)    colour = "\033[33m";  // yellow
    else if (level == ERROR_L) colour = "\033[31m";  // red
    else                       colour = "\033[36m";  // cyan

    auto now  = std::chrono::system_clock::now();
    auto ms   = std::chrono::duration_cast<std::chrono::milliseconds>(
                    now.time_since_epoch()) % 1000;
    auto time = std::chrono::system_clock::to_time_t(now);
    auto tm   = *std::localtime(&time);

    std::cout << colour
              << "[" << std::put_time(&tm, "%H:%M:%S")
              << "." << std::setw(3) << std::setfill('0') << ms.count()
              << "] [" << std::setw(8) << std::left << who << "] "
              << msg
              << "\033[0m\n";
}

// ============================================================
//  SECTION 6 — Producer Thread  (Step 4)
// ============================================================

void producer_thread(CircularBuffer& buf) {
    int frame_id = 0;

    log_msg("PRODUCER", "Thread started. sem_post will fill filled_slots.", SUCCESS);

    while (g_state.running) {
        // --- Simulate decode work (30ms base for 30fps) ---
        std::this_thread::sleep_for(std::chrono::milliseconds(30));

        // --- Step 9: Disk lag stress injection ---
        if (g_state.disk_lag_active) {
            g_state.producer_blocked = true;
            log_msg("PRODUCER",
                "Disk lag active — decode stalled 250ms (buffer underrun incoming!)",
                ERROR_L);
            std::this_thread::sleep_for(std::chrono::milliseconds(250));
        }

        // --- Step 9: 50-tabs CPU stress ---
        if (g_state.tabs50_active) {
            std::this_thread::sleep_for(std::chrono::milliseconds(60));
        }

        g_state.producer_blocked = false;

        // --- Build the frame ---
        Frame f;
        f.frame_id     = frame_id;
        f.timestamp_ms = (int64_t)frame_id * 33; // 33ms per frame @ ~30fps
        f.type         = (frame_id % 2 == 0) ? "VIDEO" : "AUDIO";
        std::memset(f.data, frame_id & 0xFF, sizeof(f.data));

        // --- Semaphore: wait for a free slot (blocks if buffer full) ---
        log_msg("PRODUCER",
            "sem_wait(empty_slots) — current fill: " +
            std::to_string(g_state.buffer_fill.load()),
            INFO);

        sem_wait(&empty_slots);   // BLOCKS here if buffer is full

        // --- Critical section: mutex protects buffer array access ---
        g_state.mutex_locked = true;
        {
            std::lock_guard<std::mutex> lock(buffer_mutex);
            buf.push(f);
            g_state.buffer_fill = buf.size();
        }
        g_state.mutex_locked = false;

        // --- Semaphore: signal consumer that a frame is ready ---
        sem_post(&filled_slots);

        log_msg("PRODUCER",
            "Pushed " + f.type + " frame #" + std::to_string(frame_id) +
            " (ts=" + std::to_string(f.timestamp_ms) + "ms)" +
            "  Buffer: " + std::to_string(g_state.buffer_fill.load()) +
            "/" + std::to_string(BUFFER_SIZE),
            SUCCESS);

        frame_id++;
    }

    log_msg("PRODUCER", "Thread exiting.", WARN);
}

// ============================================================
//  SECTION 7 — Consumer Thread  (Step 5 + Step 6 A/V Sync)
// ============================================================

void consumer_thread(CircularBuffer& buf) {
    int64_t audio_pts = 0;
    int64_t video_pts = 0;

    log_msg("CONSUMER", "Thread started. sem_wait will drain filled_slots.", SUCCESS);

    while (g_state.running) {
        // --- Semaphore: wait for a filled frame (blocks if buffer empty) ---
        g_state.consumer_blocked = true;
        log_msg("CONSUMER",
            "sem_wait(filled_slots) — waiting for frame...", INFO);

        sem_wait(&filled_slots);  // BLOCKS here if buffer is empty (underrun)
        g_state.consumer_blocked = false;

        // --- Critical section: pop frame from buffer ---
        Frame f;
        g_state.mutex_locked = true;
        {
            std::lock_guard<std::mutex> lock(buffer_mutex);
            f = buf.pop();
            g_state.buffer_fill = buf.size();
        }
        g_state.mutex_locked = false;

        // --- Signal producer that a slot is free ---
        sem_post(&empty_slots);

        // -------------------------------------------------------
        //  Step 6: A/V Sync Logic
        //  Track separate timestamps for AUDIO and VIDEO streams
        // -------------------------------------------------------
        if (f.type == "VIDEO") video_pts = f.timestamp_ms;
        if (f.type == "AUDIO") audio_pts = f.timestamp_ms;

        int64_t offset = video_pts - audio_pts;
        g_state.av_sync_offset = offset;

        if (offset > 50) {
            // Video is AHEAD of audio — slow video thread down
            log_msg("CONSUMER",
                "A/V drift: video ahead by " + std::to_string(offset) +
                "ms — inserting delay to re-sync",
                WARN);
            std::this_thread::sleep_for(std::chrono::milliseconds(15));

        } else if (offset < -50) {
            // Audio is AHEAD — drop this video frame
            g_state.frames_dropped++;
            log_msg("CONSUMER",
                "A/V drift: audio ahead by " + std::to_string(-offset) +
                "ms — DROPPING frame #" + std::to_string(f.frame_id) +
                " (total dropped: " + std::to_string(g_state.frames_dropped.load()) + ")",
                ERROR_L);
            continue;  // skip render, loop back immediately
        }

        // --- Simulate render / playback time (33ms = 30fps) ---
        std::this_thread::sleep_for(std::chrono::milliseconds(33));

        g_state.frames_rendered++;
        log_msg("CONSUMER",
            "Rendered " + f.type + " frame #" + std::to_string(f.frame_id) +
            "  sync_offset=" + std::to_string(offset) + "ms" +
            "  Buffer: " + std::to_string(g_state.buffer_fill.load()) +
            "/" + std::to_string(BUFFER_SIZE),
            SUCCESS);
    }

    log_msg("CONSUMER", "Thread exiting.", WARN);
}

// ============================================================
//  SECTION 8 — Priority Scheduler  (Task 3 — The VIP Lane)
//  Sets consumer thread to real-time SCHED_FIFO priority
//  so it pre-empts background/dummy threads
// ============================================================

void set_thread_priority(std::thread& t, int priority) {
    // Only works on Linux / WSL with root or CAP_SYS_NICE
    sched_param sch_params;
    sch_params.sched_priority = priority;
    int result = pthread_setschedparam(
        t.native_handle(), SCHED_FIFO, &sch_params);
    if (result != 0) {
        log_msg("SCHEDULER",
            "Could not set priority (run as sudo or on Linux for real-time). "
            "Error: " + std::string(strerror(result)),
            WARN);
    } else {
        log_msg("SCHEDULER",
            "Consumer thread priority set to SCHED_FIFO level " +
            std::to_string(priority) + " (VIP lane active)",
            SUCCESS);
    }
}

// ============================================================
//  SECTION 9 — Dummy Background Thread  (for stress demo)
//  Simulates background OS tasks (disk I/O, updates)
// ============================================================

void dummy_background_thread(int id) {
    log_msg("DUMMY-" + std::to_string(id), "Background thread started (low priority).", WARN);
    while (g_state.running) {
        // Busy-wait to simulate CPU load from background tasks
        volatile double x = 1.0;
        for (int i = 0; i < 500000; ++i) x *= 1.000001;
        (void)x;
        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }
}

// ============================================================
//  SECTION 10 — Reporter Thread  (Step 8 — Frontend Bridge)
//  Prints JSON state at 60Hz — pipe this to your frontend
// ============================================================

void reporter_thread() {
    while (g_state.running) {
        // Simulate CPU load reading (real impl would read /proc/stat)
        int simulated_cpu = 20;
        if (g_state.disk_lag_active) simulated_cpu += 40;
        if (g_state.tabs50_active)   simulated_cpu += 35;
        if (g_state.producer_blocked) simulated_cpu += 10;
        g_state.cpu_load_pct = std::min(simulated_cpu, 100);

        // JSON output — your frontend reads this via pipe or WebSocket
        std::ostringstream json;
        json << "{"
             << "\"buffer_fill\":"    << g_state.buffer_fill.load()      << ","
             << "\"buffer_cap\":"     << BUFFER_SIZE                      << ","
             << "\"av_sync_offset\":" << g_state.av_sync_offset.load()   << ","
             << "\"frames_dropped\":" << g_state.frames_dropped.load()   << ","
             << "\"frames_rendered\":"<< g_state.frames_rendered.load()  << ","
             << "\"cpu_load\":"       << g_state.cpu_load_pct.load()     << ","
             << "\"prod_blocked\":"   << (g_state.producer_blocked.load() ? "true" : "false") << ","
             << "\"cons_blocked\":"   << (g_state.consumer_blocked.load() ? "true" : "false") << ","
             << "\"mutex_locked\":"   << (g_state.mutex_locked.load()     ? "true" : "false") << ","
             << "\"disk_lag\":"       << (g_state.disk_lag_active.load()  ? "true" : "false") << ","
             << "\"tabs50\":"         << (g_state.tabs50_active.load()    ? "true" : "false")
             << "}";

        // Uncomment the line below to pipe JSON to frontend:
        // std::cout << json.str() << std::endl;

        std::this_thread::sleep_for(std::chrono::milliseconds(16)); // ~60Hz
    }
}

// ============================================================
//  SECTION 11 — Stress Injection Input Thread  (Step 9)
//  Reads single-key commands from terminal during runtime
// ============================================================

void input_thread() {
    std::cout << "\n\033[1;37m=== STRESS CONTROLS ===\033[0m\n";
    std::cout << "  [d] Toggle disk lag\n";
    std::cout << "  [t] Toggle 50-tabs CPU stress\n";
    std::cout << "  [q] Quit\n\n";

    while (g_state.running) {
        char c;
        std::cin >> c;
        switch (c) {
            case 'd':
            case 'D':
                g_state.disk_lag_active = !g_state.disk_lag_active;
                log_msg("INPUT",
                    std::string("Disk lag ") +
                    (g_state.disk_lag_active ? "INJECTED" : "removed"),
                    g_state.disk_lag_active ? ERROR_L : SUCCESS);
                break;

            case 't':
            case 'T':
                g_state.tabs50_active = !g_state.tabs50_active;
                log_msg("INPUT",
                    std::string("50-tabs CPU stress ") +
                    (g_state.tabs50_active ? "ACTIVATED" : "deactivated"),
                    g_state.tabs50_active ? WARN : SUCCESS);
                break;

            case 'q':
            case 'Q':
                g_state.running = false;
                // Unblock semaphores so threads can exit cleanly
                sem_post(&filled_slots);
                sem_post(&empty_slots);
                log_msg("INPUT", "Shutting down simulation...", WARN);
                break;

            default:
                break;
        }
    }
}

// ============================================================
//  SIGNAL HANDLER — clean exit on Ctrl+C
// ============================================================

void handle_signal(int) {
    g_state.running = false;
    sem_post(&filled_slots);
    sem_post(&empty_slots);
    std::cout << "\n\033[33m[SIGNAL] Ctrl+C received — shutting down.\033[0m\n";
}

// ============================================================
//  MAIN — wires everything together  (Step 7)
// ============================================================

int main() {
    std::signal(SIGINT, handle_signal);

    std::cout << "\033[1;37m";
    std::cout << "╔══════════════════════════════════════════════╗\n";
    std::cout << "║   Multimedia OS Simulator — Backend Engine   ║\n";
    std::cout << "║   Producer-Consumer | Semaphores | A/V Sync  ║\n";
    std::cout << "╚══════════════════════════════════════════════╝\n";
    std::cout << "\033[0m\n";

    // --- Step 3: Init semaphores ---
    sem_init(&empty_slots,  0, BUFFER_SIZE);  // BUFFER_SIZE free slots
    sem_init(&filled_slots, 0, 0);            // 0 frames ready
    log_msg("MAIN", "Semaphores initialised: empty_slots=" +
        std::to_string(BUFFER_SIZE) + ", filled_slots=0", SUCCESS);

    // --- Step 2: Create shared circular buffer ---
    CircularBuffer shared_buffer(BUFFER_SIZE);
    log_msg("MAIN", "Circular buffer created (capacity=" +
        std::to_string(BUFFER_SIZE) + ")", SUCCESS);

    // --- Step 7: Launch threads ---
    std::thread prod(producer_thread, std::ref(shared_buffer));
    std::thread cons(consumer_thread, std::ref(shared_buffer));
    std::thread rep(reporter_thread);

    // --- Task 3: Priority scheduling — give consumer VIP priority ---
    //  Consumer = priority 80 (highest, renders frames)
    //  Producer = priority 50 (medium, decodes frames)
    //  Dummy background threads = priority 1 (lowest, gets starved)
    set_thread_priority(cons, 80);
    set_thread_priority(prod, 50);

    // --- Step 9: Background dummy threads (simulate OS load) ---
    std::thread bg1(dummy_background_thread, 1);
    std::thread bg2(dummy_background_thread, 2);

    // --- Input thread for live stress injection ---
    std::thread inp(input_thread);

    // --- Wait for all threads ---
    if (prod.joinable()) prod.join();
    if (cons.joinable()) cons.join();
    if (rep.joinable())  rep.detach();
    if (bg1.joinable())  bg1.join();
    if (bg2.joinable())  bg2.join();
    if (inp.joinable())  inp.detach();

    // --- Cleanup semaphores ---
    sem_destroy(&empty_slots);
    sem_destroy(&filled_slots);

    std::cout << "\n\033[1;37m=== Final Statistics ===\033[0m\n";
    std::cout << "  Frames rendered : " << g_state.frames_rendered.load() << "\n";
    std::cout << "  Frames dropped  : " << g_state.frames_dropped.load()  << "\n";
    std::cout << "  Final A/V offset: " << g_state.av_sync_offset.load()  << " ms\n";
    std::cout << "\033[32mSimulation complete.\033[0m\n";

    return 0;
}
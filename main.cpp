#include <iostream>
#include <thread>
#include <vector>
#include <atomic>
#include <chrono>
#include <cmath>
#include <windows.h>

// Global control states
std::atomic<bool> g_running(true);
std::atomic<int> g_audio_buffer(100);     // Simulated buffer %
std::atomic<int> g_video_fps(0);          // Live frame rate
std::atomic<int> g_stress_intensity(0);   // Visualizer for load

// Simple helper to set text colors in Windows Terminal
void set_color(int color_code) {
    SetConsoleTextAttribute(GetStdHandle(STD_OUTPUT_HANDLE), color_code);
}

// 1. VIDEO THREAD: Reads webcam data over the OS Named Pipe
void video_thread_func() {
    // Set this thread's priority to ABOVE_NORMAL by default
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_ABOVE_NORMAL);

    // Connect to the Windows Named Pipe created by Python
    HANDLE hPipe = CreateFileA(
        "\\\\.\\pipe\\WebcamPipe", 
        GENERIC_READ, 0, NULL, OPEN_EXISTING, 0, NULL
    );

    if (hPipe == INVALID_HANDLE_VALUE) {
        g_running = false;
        return;
    }

    // Expected frame size from our 160x120 stream (Width * Height * 3 channels)
    const int frame_size = 160 * 120 * 3;
    char* frame_buffer = new char[frame_size];
    DWORD bytes_read;

    auto last_time = std::chrono::high_resolution_clock::now();
    int frame_count = 0;

    while (g_running) {
        // Read raw frame data out of the OS pipe buffer
        if (ReadFile(hPipe, frame_buffer, frame_size, &bytes_read, NULL) && bytes_read > 0) {
            frame_count++;
            
            // Calculate live frame rate every 1 second
            auto now = std::chrono::high_resolution_clock::now();
            auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(now - last_time).count();
            if (elapsed >= 1000) {
                g_video_fps = frame_count;
                frame_count = 0;
                last_time = now;
            }

            // Simulate minor frame processing/rendering delay
            std::this_thread::sleep_for(std::chrono::milliseconds(5));
        }
    }

    CloseHandle(hPipe);
    delete[] frame_buffer;
}

// 2. AUDIO THREAD: Simulates time-critical multimedia playback
void audio_thread_func() {
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_HIGHEST);

    while (g_running) {
        // Drain the buffer naturally as "playback" occurs
        if (g_audio_buffer > 10) g_audio_buffer -= 5;
        
        // Simulating high priority quick refills
        std::this_thread::sleep_for(std::chrono::milliseconds(60));
        if (g_audio_buffer <= 95) g_audio_buffer += 5;
    }
}

// 3. CPU STRESS THREADS: Thrash the CPU to induce thread contention
void stress_thread_func(int thread_id, int priority_level) {
    // Dynamically assign priority to stress out lower priority threads
    SetThreadPriority(GetCurrentThread(), priority_level);

    double dummy = 0.0;
    while (g_running) {
        // Heavy mathematical workload to steal CPU time-slices
        for (int i = 0; i < 500000; ++i) {
            dummy += std::sqrt(i * 3.14159);
        }
        g_stress_intensity++;
        // Tiny yield to prevent an absolute system freeze
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
}

// 4. MONITOR THREAD: The Live Dashboard Visualizer
void dashboard_thread_func() {
    while (g_running) {
        // Clear screen position safely without flickering system("cls")
        COORD cursor_position = {0, 0};
        SetConsoleCursorPosition(GetStdHandle(STD_OUTPUT_HANDLE), cursor_position);

        set_color(11); // Cyan
        std::cout << "========================================================\n";
        std::cout << "      PRIORITY SCHEDULING MULTIMEDIA SIMULATOR          \n";
        std::cout << "========================================================\n\n";

        set_color(15); // White
        std::cout << "Multimedia Thread States:\n";
        std::cout << "  - Audio Thread Status : "; set_color(10); std::cout << "RUNNING "; set_color(14); std::cout << "[HIGHEST PRIORITY]\n";
        set_color(15); std::cout << "  - Video Thread Status : "; set_color(10); std::cout << "RUNNING "; set_color(14); std::cout << "[ABOVE_NORMAL]\n\n";

        set_color(15); std::cout << "Live Metrics:\n";
        std::cout << "  - Audio Buffer Health : ";
        int b = g_audio_buffer;
        if (b < 40) set_color(12); else if (b < 70) set_color(14); else set_color(10);
        std::cout << b << "% " << (b < 40 ? "[WARNING: STUTTERING]" : "[STABLE]") << "          \n";

        set_color(15); std::cout << "  - Video Frame Rate    : ";
        int fps = g_video_fps;
        if (fps < 12) set_color(12); else if (fps < 24) set_color(14); else set_color(10);
        std::cout << fps << " FPS " << (fps < 15 ? "[LAGGING / FRAMES DROPPED]" : "[SMOOTH]") << "          \n\n";

        set_color(12); // Red
        std::cout << "Background Contention Load:\n";
        set_color(15); std::cout << "  - Active Stress Threads: 3 ";
        set_color(12); std::cout << "[NORMAL PRIORITY]\n";
        
        set_color(8); // Gray
        std::cout << "\nPress [Ctrl + C] in this window to stop simulation.\n";

        std::this_thread::sleep_for(std::chrono::milliseconds(200));
    }
}

int main() {
    // Set console title
    SetConsoleTitleA("OS Scheduler Live Dashboard");

    std::cout << "Searching for Video Stream Named Pipe... (Please run Python script)" << std::endl;

    // Launch core threads
    std::thread video_worker(video_thread_func);
    
    // Safety check if pipe isn't ready yet
    std::this_thread::sleep_for(std::chrono::milliseconds(500));
    if (!g_running) {
        set_color(12);
        std::cerr << "\nError: Named Pipe connection failed. Run the Python script first!\n";
        set_color(15);
        return -1;
    }

    std::thread audio_worker(audio_thread_func);
    std::thread dashboard_worker(dashboard_thread_func);

    // Launch 3 Heavy Background Stress Threads to provoke contention
    std::vector<std::thread> stress_workers;
    for (int i = 0; i < 3; ++i) {
        stress_workers.push_back(std::thread(stress_thread_func, i, THREAD_PRIORITY_NORMAL));
    }

    // Keep primary main thread waiting until shutdown
    video_worker.join();
    audio_worker.join();
    dashboard_worker.join();
    for (auto& th : stress_workers) {
        th.join();
    }

    return 0;
}
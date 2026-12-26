import threading  # Multithreading support.
import msvcrt  # Windows keyboard input.
import queue  # Thread-safe data transfer.
import time  # Monotonic clock for cycle scheduling.

# Initialize shared state and communication queues.
cycle = 0
stop_event = threading.Event()  # Stop signal for threads

auto_enabled = threading.Event()  # Automatic cycle enable flag.
auto_enabled.set()  # Enable automatic cycling by default.

cycle_queue = queue.Queue()  # Store pending cycle reports.

cycle_interval = 5  # Time between automatic cycles.

next_cycle_at = time.monotonic() + cycle_interval  # Schedule the next automatic cycle.
scheduler_lock = threading.Lock()  # Protect shared scheduler state.

adviser_response_queue = queue.Queue()  # Store responses from the adviser.
adviser_request_queue = queue.Queue()  # Store requests to the adviser.


def automatic_cycle():
    """
    Advance the cycle counter at the configured interval when AUTO is enabled.
    Send each completed cycle number to the main thread.
    Stop when the shutdown signal is set.
    """
    global cycle, next_cycle_at
    while not stop_event.wait(0.05):
        with scheduler_lock:
            now = time.monotonic()
            if auto_enabled.is_set() and now >= next_cycle_at:
                cycle += 1
                cycle_queue.put(cycle)
                next_cycle_at = now + cycle_interval


def adviser_worker():
    """
    Receive operator requests from the request queue.
    Simulate adviser processing.
    Send mock responses to the response queue.
    Stop when the shutdown signal is set.
    """
    while not stop_event.is_set():  # Continue until stop signal is set
        try:
            request = adviser_request_queue.get(timeout=0.1)  # Wait for a request.
        except queue.Empty:
            continue  # Check the shutdown condition again.
        # Simulate processing with an interruptible delay.
        if stop_event.wait(12):
            break
        # Generate and send a mock response.
        adviser_response_queue.put(f"Processed: {request}")


def render_input(input_buffer):
    """
    Clear the current terminal line.
    Display the operator prompt and input buffer.
    Keep the cursor on the current line.
    """
    print("\r\033[2K", end="")
    print(f"Operator input: {input_buffer}", end="", flush=True)


# Start the automatic cycle worker.
cycle_thread = threading.Thread(target=automatic_cycle)
cycle_thread.start()
# Initialize operator input and adviser status.
input_buffer = ""
adviser_busy = False
# Start the adviser worker thread.
adviser_thread = threading.Thread(target=adviser_worker)
adviser_thread.start()

try:
    render_input(input_buffer)
    while True:
        if msvcrt.kbhit():  # Check for pending keyboard input.
            char = msvcrt.getwch()
            if char.isprintable():  # Append printable characters to the input buffer
                input_buffer += char
                render_input(input_buffer)
            elif char == "\b":  # Backspace handling for the text input
                input_buffer = input_buffer[:-1]  # Remove last char
                render_input(input_buffer)  # Restore the input prompt.
            elif char == "\r":  # Enter key handling
                if input_buffer.lower() == "q":
                    break

                elif input_buffer.lower() == "off":
                    with scheduler_lock:
                        auto_enabled.clear()
                    print("\nAutomatic cycling disabled.")
                    input_buffer = ""
                    render_input(input_buffer)
                elif input_buffer.lower() == "on":
                    with scheduler_lock:
                        if not auto_enabled.is_set():
                            next_cycle_at = time.monotonic() + cycle_interval
                            auto_enabled.set()
                    print("\nAutomatic cycling enabled.")
                    input_buffer = ""
                    render_input(input_buffer)

                elif input_buffer.lower() == "a":  # Handle an adviser request.
                    if adviser_busy:
                        print("\nAdviser is busy. Try again later.")
                    else:  # Adviser is not busy, send request
                        adviser_request_queue.put(input_buffer)
                        adviser_busy = True
                        print("\nAdviser request sent.")
                    input_buffer = ""
                    render_input(input_buffer)
                else:  # Handle other commands.
                    print(f"\nInput received: {input_buffer}")
                    input_buffer = ""
                    render_input(input_buffer)

        # Retrieve the oldest pending cycle report without blocking.
        try:
            current_cycle = cycle_queue.get_nowait()
        # No pending cycle report.
        except queue.Empty:
            pass
        else:
            print("\r\033[2K", end="")  # Clear the current line before printing
            print(f"Current cycle: {current_cycle}")
            render_input(input_buffer)
        # Retrieve a completed adviser response without blocking.
        try:
            adviser_response = adviser_response_queue.get_nowait()
        except queue.Empty:
            pass
        else:
            print("\r\033[2K", end="")
            print(f"Adviser responded: {adviser_response}")
            adviser_busy = False  # Allow the next adviser request.
            render_input(input_buffer)
        stop_event.wait(0.05)  # Limit the main loop polling rate.

except KeyboardInterrupt:
    print("Exiting...")

finally:
    stop_event.set()  # Signal both workers to stop.
    cycle_thread.join()  # Wait for the cycle worker to finish
    adviser_thread.join()  # Wait for the adviser worker to finish

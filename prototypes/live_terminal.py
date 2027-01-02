import msvcrt
import queue
import threading
import time

# Configuration.
CYCLE_INTERVAL = 5  # Seconds between auto cycles.

# Workers control.
stop_event = threading.Event()
auto_enabled = threading.Event()
auto_enabled.set()

# Communication queues.
message_queue = queue.Queue()  # Workers -> main thread.
adviser_request_queue = queue.Queue()  # Main thread -> adviser worker.


def mock_hub_request():
    """
    Simulate Hub processing with an interruptible delay.
    Return False if shutdown interrupts processing.
    """
    return not stop_event.wait(1)


def automatic_cycle():
    """
    Schedule and execute automatic cycle requests.
    Send completed cycle reports to the main thread.
    """
    # The cycle worker owns its counter and deadline.
    cycle = 0
    next_cycle_at = time.monotonic() + CYCLE_INTERVAL
    was_enabled = True

    while not stop_event.wait(0.05):
        enabled = auto_enabled.is_set()

        # Reset the deadline when the worker detects AUTO reactivation.
        if enabled and not was_enabled:
            next_cycle_at = time.monotonic() + CYCLE_INTERVAL

        was_enabled = enabled

        if enabled and time.monotonic() >= next_cycle_at:
            if mock_hub_request():
                cycle += 1
                message_queue.put(("cycle", f"Current cycle: {cycle}"))

                # Start a new interval after successful processing.
                next_cycle_at = time.monotonic() + CYCLE_INTERVAL


def adviser_worker():
    """
    Process operator requests independently of AUTO cycles.
    Send completed responses to the main thread.
    """
    while not stop_event.is_set():
        try:
            request = adviser_request_queue.get(timeout=0.1)
        except queue.Empty:
            continue

        # Simulate adviser processing with an interruptible delay.
        if stop_event.wait(12):
            break

        message_queue.put(("adviser", f"Adviser responded: Processed: {request}"))


def render_input(input_buffer):
    """
    Clear the current terminal line.
    Display the prompt and preserve the operator input.
    """
    print(f"\r\033[2KOperator input: {input_buffer}", end="", flush=True)


def print_above_input(text, input_buffer):
    """
    Display a message above the operator input.
    Restore the prompt and unfinished input.
    """
    print("\r\033[2K", end="")
    print(text)
    render_input(input_buffer)


# Start the worker threads.
threads = [
    threading.Thread(target=automatic_cycle),
    threading.Thread(target=adviser_worker),
]

for thread in threads:
    thread.start()

# Initialize operator input and adviser status.
input_buffer = ""
adviser_busy = False

try:
    render_input(input_buffer)

    # The main thread owns keyboard input and terminal output.
    while True:
        if msvcrt.kbhit():
            char = msvcrt.getwch()

            # Consume extended key codes without modifying the input.
            if char in ("\x00", "\xe0"):
                msvcrt.getwch()

            elif char == "\r":
                command = input_buffer.strip().lower()
                input_buffer = ""

                if command == "q":
                    break

                elif command == "off":
                    auto_enabled.clear()
                    print_above_input("Automatic cycling disabled.", input_buffer)

                elif command == "on":
                    auto_enabled.set()
                    print_above_input("Automatic cycling enabled.", input_buffer)

                elif command == "a":
                    # Allow only one outstanding adviser request.
                    if adviser_busy:
                        print_above_input(
                            "Adviser is busy. Try again later.", input_buffer
                        )
                    else:
                        adviser_request_queue.put(command)
                        adviser_busy = True
                        print_above_input("Adviser request sent.", input_buffer)

                else:
                    print_above_input(f"Input received: {command}", input_buffer)

            elif char == "\b":
                input_buffer = input_buffer[:-1]
                render_input(input_buffer)

            elif char.isprintable():
                input_buffer += char
                render_input(input_buffer)

        # Process pending worker messages in arrival order.
        while True:
            try:
                kind, text = message_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "adviser":
                adviser_busy = False

            print_above_input(text, input_buffer)

        # Limit the main loop polling rate.
        stop_event.wait(0.05)

except KeyboardInterrupt:
    print("\nExiting...")

finally:
    # Signal shutdown and wait for all workers to stop.
    stop_event.set()

    for thread in threads:
        thread.join()

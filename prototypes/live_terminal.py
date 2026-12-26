import threading
import msvcrt
import queue

# Transfer completed cycle reports between threads.

cycle = 0
stop_event = threading.Event()
cycle_queue = queue.Queue()  # Store pending cycle reports.


def automatic_cycle():
    global cycle
    while not stop_event.wait(5):
        cycle += 1
        cycle_queue.put(cycle)  # Send the completed cycle to the main thread.


def render_input(input_buffer):
    print("\r\033[2K", end="")
    print(f"Operator input: {input_buffer}", end="", flush=True)


cycle_thread = threading.Thread(target=automatic_cycle)
cycle_thread.start()
input_buffer = ""
try:
    render_input(input_buffer)
    while True:
        if msvcrt.kbhit():
            char = msvcrt.getwch()
            if char.isprintable():
                input_buffer += char
                render_input(input_buffer)
            elif char == "\b":
                input_buffer = input_buffer[:-1]
                render_input(input_buffer)
            elif char == "\r":
                if input_buffer.lower() == "q":
                    break
                else:
                    print(f"\nInput received: {input_buffer}")
                    input_buffer = ""
                    render_input(input_buffer)

        try:
            current_cycle = cycle_queue.get_nowait()  # Retrieve oldest pending cycle.
        except queue.Empty:
            pass  # No new cycle, continue loop
        else:
            print("\r\033[2K", end="")  # Clear the current line before printing
            print(f"Current cycle: {current_cycle}")
            render_input(input_buffer)  # Re-render the input buffer
        stop_event.wait(0.05)

except KeyboardInterrupt:
    print("Exiting...")

finally:
    stop_event.set()
    cycle_thread.join()
